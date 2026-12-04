import os, secrets, uuid, re, hmac, base64
from datetime import datetime, date
from functools import wraps
from io import BytesIO
import qrcode
from flask import Flask, render_template, redirect, url_for, request, flash, abort, send_file
from flask_login import current_user, login_user, logout_user, login_required
from flask_wtf.csrf import CSRFProtect
from sqlalchemy import func
from config import Config
from extensions import db, login_manager
from models import Student, Event, Booking, BookingMember, Snack, SnackOrder, Attendance, Announcement

app = Flask(__name__)
app.config.from_object(Config)
if not app.config.get("SECRET_KEY") or len(str(app.config["SECRET_KEY"])) < 32:
    raise RuntimeError("Set a random SECRET_KEY (at least 32 characters) in .env.")
if not app.config.get("ADMIN_SETUP_CODE") or len(str(app.config["ADMIN_SETUP_CODE"])) < 24:
    raise RuntimeError("Set a random ADMIN_SETUP_CODE (at least 24 characters) in .env.")
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=(os.getenv("FLASK_ENV") == "production" or os.getenv("RENDER") == "true"),
    REMEMBER_COOKIE_SECURE=(os.getenv("FLASK_ENV") == "production" or os.getenv("RENDER") == "true"),
    REMEMBER_COOKIE_HTTPONLY=True,
    REMEMBER_COOKIE_SAMESITE="Lax",
    MAX_CONTENT_LENGTH=5 * 1024 * 1024,
)
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
db.init_app(app)
login_manager.init_app(app)
CSRFProtect(app)

@app.after_request
def add_security_headers(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(self), microphone=(), geolocation=()")
    if request.is_secure:
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response

def clean_text(value, maximum=200, required=True):
    value = (value or "").strip()
    if required and not value:
        raise ValueError("A required field is missing.")
    if len(value) > maximum:
        raise ValueError("A field is longer than allowed.")
    return value

def valid_email(value):
    value = clean_text(value, maximum=254).lower()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
        raise ValueError("Enter a valid email address.")
    return value

def positive_int(value, maximum=100000):
    number = int(value)
    if number < 1 or number > maximum:
        raise ValueError("Enter a valid positive number.")
    return number

def nonnegative_money(value, maximum=1000000):
    amount = float(value)
    if not (0 <= amount <= maximum):
        raise ValueError("Enter a valid amount.")
    return round(amount, 2)

@login_manager.user_loader
def load_user(user_id):
    try:
        return db.session.get(Student, int(user_id))
    except (TypeError, ValueError):
        return None

def admin_required(fn):
    @wraps(fn)
    @login_required
    def wrapped(*args, **kwargs):
        if current_user.role != "admin": abort(403)
        return fn(*args, **kwargs)
    return wrapped

def student_required(fn):
    @wraps(fn)
    @login_required
    def wrapped(*args, **kwargs):
        if current_user.role != "student": abort(403)
        return fn(*args, **kwargs)
    return wrapped

@app.context_processor
def inject_globals(): return {"today": date.today()}

@app.route("/")
def index():
    events = Event.query.filter(Event.event_date >= date.today(), Event.registration_open.is_(True)).order_by(Event.event_date).limit(6).all()
    return render_template("index.html", events=events)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        fields = ["full_name", "roll_number", "email", "phone", "department", "year", "username"]
        try:
            limits = {
                "full_name": 120, "roll_number": 40, "email": 160,
                "phone": 25, "department": 80, "year": 20, "username": 50
            }
            data = {key: clean_text(request.form.get(key), maximum=limits[key]) for key in fields}
            data["email"] = valid_email(data["email"])
            data["username"] = data["username"].lower()
            password = request.form.get("password", "")
            if not 12 <= len(password) <= 128:
                raise ValueError("Password must contain 12–128 characters.")
            if not re.fullmatch(r"[A-Za-z0-9_.-]{3,50}", data["username"]):
                raise ValueError("Username must be 3–50 letters, numbers, dots, dashes or underscores.")
        except ValueError as exc:
            flash(str(exc), "danger")
        else:
            duplicate = Student.query.filter(
                (func.lower(Student.username) == data["username"].lower()) |
                (Student.email == data["email"]) |
                (Student.roll_number == data["roll_number"])
            ).first()
            if duplicate:
                flash("Username, email or roll number already exists.", "danger")
            else:
                s = Student(**data, role="student")
                s.set_password(password)
                db.session.add(s)
                db.session.commit()
                flash("Registration successful. Please sign in.", "success")
                return redirect(url_for("student_login"))
    return render_template("register.html")

@app.route("/login", methods=["GET","POST"])
def student_login():
    if request.method == "POST":
        user = Student.query.filter(func.lower(Student.username) == (request.form.get("username") or "").strip().lower(), Student.role == "student").first()
        if user and user.check_password(request.form.get("password","")):
            login_user(user, fresh=True); return redirect(url_for("student_dashboard"))
        flash("Invalid student username or password.", "danger")
    return render_template("login.html", heading="Student Login", endpoint="student_login")

@app.route("/admin/login", methods=["GET","POST"])
def admin_login():
    if request.method == "POST":
        user = Student.query.filter(func.lower(Student.username) == (request.form.get("username") or "").strip().lower(), Student.role == "admin").first()
        if user and user.check_password(request.form.get("password","")):
            login_user(user, fresh=True); return redirect(url_for("admin_dashboard"))
        flash("Invalid administrator credentials.", "danger")
    return render_template("login.html", heading="Admin Login", endpoint="admin_login")

@app.route("/admin/setup", methods=["GET","POST"])
def admin_setup():
    if Student.query.filter_by(role="admin").first():
        abort(404)
    if request.method == "POST":
        try:
            supplied_code = request.form.get("setup_code", "")
            if not hmac.compare_digest(supplied_code, str(app.config["ADMIN_SETUP_CODE"])):
                raise ValueError("Invalid setup code.")
            username = clean_text(request.form.get("username"), maximum=50).lower()
            email = valid_email(request.form.get("email"))
            password = request.form.get("password", "")
            if not 12 <= len(password) <= 128:
                raise ValueError("Use a password with 12–128 characters.")
            if not re.fullmatch(r"[A-Za-z0-9_.-]{3,50}", username):
                raise ValueError("Enter a valid username.")
            if Student.query.filter((func.lower(Student.username) == username) | (func.lower(Student.email) == email)).first():
                raise ValueError("That username or email is already registered.")
        except ValueError as exc:
            flash(str(exc), "danger")
        else:
            admin = Student(
                full_name="FESTORA Administrator", roll_number="ADMIN-001",
                email=email, phone="N/A", department="Administration",
                year="Staff", username=username, role="admin"
            )
            admin.set_password(password)
            db.session.add(admin)
            db.session.commit()
            flash("Admin created. Sign in.", "success")
            return redirect(url_for("admin_login"))
    return render_template("admin_setup.html")

@app.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    return redirect(url_for("index"))

@app.route("/dashboard")
@student_required
def student_dashboard():
    today = date.today()
    bookings = Booking.query.filter_by(student_id=current_user.id).order_by(Booking.created_at.desc()).all()
    upcoming_events = Event.query.filter(Event.event_date >= today, Event.registration_open.is_(True)).order_by(Event.event_date, Event.start_time).limit(6).all()
    booked_event_ids = {b.event_id for b in bookings}
    recommended_events = [e for e in upcoming_events if e.id not in booked_event_ids][:3]
    confirmed_bookings = [b for b in bookings if b.status == "Confirmed"]
    upcoming_bookings = [b for b in confirmed_bookings if b.event.event_date >= today]
    snacks = Snack.query.filter_by(available=True).filter(Snack.stock > 0).order_by(Snack.name).limit(3).all()
    announcements = Announcement.query.order_by(Announcement.created_at.desc()).limit(3).all()
    attendance_count = Attendance.query.filter_by(student_id=current_user.id).count()
    return render_template("student/dashboard.html", bookings=bookings, events=upcoming_events,
        recommended_events=recommended_events, confirmed_bookings=confirmed_bookings,
        upcoming_bookings=upcoming_bookings, snacks=snacks, announcements=announcements,
        attendance_count=attendance_count)

@app.route("/events")
def events():
    q = Event.query.filter_by(registration_open=True)
    category = request.args.get("category")
    if category in ("Formal","Cultural"): q = q.filter_by(category=category)
    return render_template("events.html", events=q.order_by(Event.event_date).all())

@app.route("/events/<int:event_id>")
def event_detail(event_id):
    event = Event.query.get_or_404(event_id)
    return render_template("event_detail.html", event=event)

@app.route("/book/<int:event_id>", methods=["GET","POST"])
@student_required
def book(event_id):
    event = Event.query.get_or_404(event_id)
    snacks = Snack.query.filter_by(available=True).filter(Snack.stock > 0).all()
    if request.method == "POST":
        if not event.registration_open or event.event_date < date.today():
            abort(400)
        pass_type = request.form.get("pass_type", "Individual")
        count = {"Individual":1,"Group3":3,"Group4":4}.get(pass_type)
        if not count: abort(400)
        member_ids = [current_user.id]
        for i in range(2, count+1):
            raw = (request.form.get(f"member_{i}") or "").strip()
            member = Student.query.filter_by(roll_number=raw, role="student").first()
            if not member:
                flash("A group-member roll number was not found.", "danger")
                return render_template("booking.html", event=event, snacks=snacks)
            member_ids.append(member.id)
        if len(set(member_ids)) != count:
            flash("Each group member must be a different student.", "danger"); return render_template("booking.html", event=event, snacks=snacks)
        existing = db.session.query(BookingMember).join(Booking).filter(Booking.event_id==event.id, Booking.status.in_(["Pending","Confirmed"]), BookingMember.student_id.in_(member_ids)).first()
        if existing: flash("A participant already has a booking for this event.", "danger"); return render_template("booking.html", event=event, snacks=snacks)
        occupied = db.session.query(func.count(BookingMember.id)).join(Booking).filter(Booking.event_id == event.id, Booking.status == "Confirmed").scalar() or 0
        if occupied + count > event.capacity: flash("Not enough places remain.", "danger"); return render_template("booking.html", event=event, snacks=snacks)
        subtotal = event.price * count
        discount_rate = {1:0,3:0.10,4:0.15}[count]
        discount = round(subtotal * discount_rate,2)
        snack_ids = request.form.getlist("snack_id")
        quantities = request.form.getlist("quantity")
        selected = []
        for sid, qty in zip(snack_ids, quantities):
            try:
                snack = db.session.get(Snack, int(sid))
                qty = int(qty)
            except (ValueError, TypeError):
                continue
            if snack and 0 < qty <= 100 and snack.available and qty <= snack.stock:
                selected.append((snack, qty))
        total = subtotal-discount+sum(s.price*q for s,q in selected)
        booking = Booking(booking_code="FST-"+uuid.uuid4().hex[:10].upper(), event_id=event.id, student_id=current_user.id, pass_type=pass_type, subtotal=subtotal, discount=discount, total=total, status="Pending", payment_status="Pending")
        booking.qr_token=secrets.token_urlsafe(32)
        db.session.add(booking); db.session.flush()
        for sid in member_ids: db.session.add(BookingMember(booking_id=booking.id,student_id=sid))
        for snack,qty in selected: db.session.add(SnackOrder(order_code="FOOD-"+uuid.uuid4().hex[:8].upper(),booking_id=booking.id,snack_id=snack.id,quantity=qty,unit_price=snack.price))
        db.session.commit()
        return redirect(url_for("payment", booking_id=booking.id))
    return render_template("booking.html", event=event, snacks=snacks)

@app.route("/payment/<int:booking_id>", methods=["GET","POST"])
@student_required
def payment(booking_id):
    booking=Booking.query.get_or_404(booking_id)
    if booking.student_id != current_user.id: abort(403)
    if request.method=="POST":
        # Local simulated mode only. Live gateway payments require signed server-side verification.
        if app.config["PAYMENT_MODE"] != "simulated":
            abort(400)
        if booking.payment_status == "Successful" and booking.status == "Confirmed":
            return redirect(url_for("epass", booking_id=booking.id))
        if booking.status != "Pending" or booking.payment_status != "Pending":
            abort(400)
        for order in booking.snack_orders:
            if not order.snack or order.quantity > order.snack.stock:
                db.session.rollback()
                abort(409)
        for order in booking.snack_orders:
            order.snack.stock -= order.quantity
        booking.payment_status = "Successful"
        booking.status = "Confirmed"
        db.session.commit()
        return redirect(url_for("epass", booking_id=booking.id))
    return render_template("payment.html", booking=booking)

@app.route("/bookings")
@student_required
def my_bookings():
    return render_template("student/bookings.html", bookings=Booking.query.filter_by(student_id=current_user.id).order_by(Booking.created_at.desc()).all())

@app.route("/epass/<int:booking_id>")
@student_required
def epass(booking_id):
    booking=Booking.query.get_or_404(booking_id)
    if booking.student_id != current_user.id: abort(403)
    if booking.status!="Confirmed" or booking.payment_status!="Successful": abort(403)
    qr = qrcode.make(booking.qr_token)
    buf = BytesIO()
    qr.save(buf, format="PNG")
    buf.seek(0)
    return render_template("student/epass.html", booking=booking,
        qr_data="data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii"))

@app.route("/epass/<int:booking_id>/pdf")
@student_required
def epass_pdf(booking_id):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    booking=Booking.query.get_or_404(booking_id)
    if booking.student_id != current_user.id or booking.status != "Confirmed" or booking.payment_status != "Successful": abort(403)
    buf=BytesIO(); c=canvas.Canvas(buf,pagesize=A4)
    c.setFont("Helvetica-Bold",22); c.drawString(60,790,"FESTORA - E-PASS")
    c.setFont("Helvetica",12)
    lines=[f"Booking: {booking.booking_code}",f"Event: {booking.event.name}",f"Date: {booking.event.event_date}",f"Time: {booking.event.start_time}",f"Venue: {booking.event.venue}",f"Pass: {booking.pass_type}",f"Payment: {booking.payment_status}"]
    y=745
    for line in lines: c.drawString(60,y,line); y-=25
    c.drawString(60,y-15,"Present this pass at the entry gate.")
    c.save(); buf.seek(0)
    return send_file(buf,as_attachment=True,download_name=f"{booking.booking_code}.pdf",mimetype="application/pdf")
@app.route("/admin")
@admin_required
def admin_dashboard():
    today = date.today()
    stats = {
        "students": Student.query.filter_by(role="student").count(),
        "events": Event.query.count(),
        "upcoming_events": Event.query.filter(Event.event_date >= today).count(),
        "completed_events": Event.query.filter(Event.event_date < today).count(),
        "bookings": Booking.query.filter_by(status="Confirmed").count(),
        "pending": Booking.query.filter_by(status="Pending").count(),
        "revenue": db.session.query(
            func.coalesce(func.sum(Booking.total), 0)
        ).filter(Booking.payment_status == "Successful").scalar(),
        "snack_orders": SnackOrder.query.count(),
        "attendance": Attendance.query.count(),
    }
    recent_bookings = Booking.query.order_by(
        Booking.created_at.desc()
    ).limit(6).all()
    upcoming_events = Event.query.filter(
        Event.event_date >= today
    ).order_by(Event.event_date, Event.start_time).limit(5).all()
    announcements = Announcement.query.order_by(
        Announcement.created_at.desc()
    ).limit(3).all()
    return render_template(
        "admin/dashboard.html",
        stats=stats,
        recent_bookings=recent_bookings,
        upcoming_events=upcoming_events,
        announcements=announcements,
        today=today,
    )

@app.route("/admin/manage-admins", methods=["GET", "POST"])
@admin_required
def manage_admins():
    if request.method == "POST":
        try:
            full_name = clean_text(request.form.get("full_name"), maximum=120)
            username = clean_text(request.form.get("username"), maximum=50).lower()
            email = valid_email(request.form.get("email"))
            password = request.form.get("password", "")
            if not re.fullmatch(r"[a-zA-Z0-9_.-]{3,50}", username):
                raise ValueError("Username must be 3–50 letters, numbers, dots, dashes or underscores.")
            if not 12 <= len(password) <= 128:
                raise ValueError("Password must contain 12–128 characters.")
            duplicate = Student.query.filter(
                (func.lower(Student.username) == username)
                | (func.lower(Student.email) == email)
            ).first()
            if duplicate:
                raise ValueError("That username or email is already registered.")
        except ValueError as exc:
            flash(str(exc), "danger")
        else:
            admin = Student(
                full_name=full_name,
                roll_number="ADMIN-" + secrets.token_hex(8).upper(),
                email=email,
                phone="N/A",
                department="Administration",
                year="Staff",
                username=username,
                role="admin",
            )
            admin.set_password(password)
            db.session.add(admin)
            try:
                db.session.commit()
                flash("Administrator account created successfully.", "success")
                return redirect(url_for("manage_admins"))
            except Exception:
                db.session.rollback()
                flash("Could not create the administrator. Check for duplicate details and try again.", "danger")
    admins = Student.query.filter_by(role="admin").order_by(Student.full_name.asc()).all()
    return render_template("admin/manage_admins.html", admins=admins)


@app.route("/admin/events",methods=["GET","POST"])
@admin_required
def admin_events():
    today = date.today()
    if request.method == "POST":
        try:
            event_date = datetime.strptime(request.form.get("event_date", ""), "%Y-%m-%d").date()
            name = clean_text(request.form.get("name"), maximum=140)
            category = clean_text(request.form.get("category", "Cultural"), maximum=30)
            if category not in ("Formal", "Cultural"):
                raise ValueError("Choose a valid category.")
            price = nonnegative_money(request.form.get("price", "0"))
            capacity = positive_int(request.form.get("capacity", "200"))
            start_time = clean_text(request.form.get("start_time", "09:00"), maximum=5)
            end_time = clean_text(request.form.get("end_time", "17:00"), maximum=5)
            if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", start_time) or not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", end_time):
                raise ValueError("Enter valid event times.")
            if event_date < today:
                raise ValueError("Past event dates are not allowed.")
            if end_time <= start_time:
                raise ValueError("Event end time must be after its start time.")
            e = Event(
                name=name,
                description=clean_text(request.form.get("description", ""), 5000, False),
                category=category,
                subcategory=clean_text(request.form.get("subcategory", ""), 80, False),
                event_date=event_date, start_time=start_time, end_time=end_time,
                venue=clean_text(request.form.get("venue", "Main Campus"), 140),
                rules=clean_text(request.form.get("rules", ""), 5000, False),
                eligibility=clean_text(request.form.get("eligibility", "All students"), 200),
                participation=clean_text(request.form.get("participation", "Both"), 20),
                price=price, capacity=capacity
            )
            db.session.add(e)
            db.session.commit()
            flash("Event created.", "success")
        except (ValueError, KeyError, TypeError):
            db.session.rollback()
            flash("Please check the event date and all event details.", "danger")
    upcoming_events = Event.query.filter(Event.event_date >= today).order_by(Event.event_date.asc(), Event.start_time.asc()).all()
    completed_events = Event.query.filter(Event.event_date < today).order_by(Event.event_date.desc(), Event.start_time.desc()).all()
    return render_template("admin/events.html", upcoming_events=upcoming_events, completed_events=completed_events, today=today)

@app.route("/admin/events/<int:event_id>/delete",methods=["POST"])
@admin_required
def delete_event(event_id):
    e=Event.query.get_or_404(event_id)
    if e.bookings: flash("Cannot delete an event that has bookings.","danger")
    else: db.session.delete(e); db.session.commit(); flash("Event deleted.","success")
    return redirect(url_for("admin_events"))

@app.route("/admin/snacks",methods=["GET","POST"])
@admin_required
def admin_snacks():
    if request.method == "POST":
        try:
            stock = int(request.form.get("stock", ""))
            if not 0 <= stock <= 100000:
                raise ValueError("Invalid stock.")
            snack = Snack(
                name=clean_text(request.form.get("name"), 100),
                description=clean_text(request.form.get("description", ""), 2000, False),
                price=nonnegative_money(request.form.get("price", "")),
                stock=stock,
                category=clean_text(request.form.get("category", "Snacks"), 40),
                stall=clean_text(request.form.get("stall", "Food Court"), 100)
            )
            db.session.add(snack)
            db.session.commit()
            flash("Snack added.", "success")
        except (ValueError, TypeError):
            db.session.rollback()
            flash("Please enter valid snack details.", "danger")
    return render_template("admin/snacks.html",snacks=Snack.query.all())

@app.route("/admin/scan",methods=["GET","POST"])
@admin_required
def scan():
    result=None
    if request.method=="POST":
        # Accept either the QR token or the human-readable Booking ID printed on the e-pass.
        scanned_value = (request.form.get("token") or request.form.get("code") or "").strip()[:128]
        # Also tolerate a simple FESTORA: prefix if a QR reader adds one.
        lookup_value=scanned_value
        if lookup_value.upper().startswith("FESTORA:"):
            lookup_value=lookup_value.split(":",1)[1].strip()
        b=Booking.query.filter_by(qr_token=lookup_value).first()
        if b is None:
            b=Booking.query.filter_by(booking_code=lookup_value.upper()).first()

        if not scanned_value or not b or b.status!="Confirmed" or b.payment_status!="Successful":
            result={"ok":False,"message":"INVALID OR UNPAID PASS. Check the Booking ID or scan the QR printed on the e-pass."}
        else:
            # A group pass represents each participant, not only the person who made the booking.
            participant_ids=[m.student_id for m in b.members] or [b.student_id]
            existing_ids={row.student_id for row in Attendance.query.filter_by(booking_id=b.id).all()}
            new_ids=[sid for sid in participant_ids if sid not in existing_ids]
            if not new_ids:
                result={"ok":False,"message":"ALREADY CHECKED IN — all participants on this pass have been checked in."}
            else:
                for sid in new_ids:
                    db.session.add(Attendance(booking_id=b.id,student_id=sid))
                    student=db.session.get(Student,sid)
                    if student:
                        student.xp=(student.xp or 0)+10
                db.session.commit()
                names=[db.session.get(Student,sid).full_name for sid in new_ids if db.session.get(Student,sid)]
                result={"ok":True,"message":f"VALID PASS — checked in {len(new_ids)} participant(s): {', '.join(names)} / {b.event.name}."}
    return render_template("admin/scan.html",result=result)

@app.route("/admin/announcements",methods=["GET","POST"])
@admin_required
def announcements():
    if request.method == "POST":
        try:
            title = clean_text(request.form.get("title"), 140)
            body = clean_text(request.form.get("body"), 10000)
            db.session.add(Announcement(title=title, body=body))
            db.session.commit()
            flash("Announcement published.", "success")
        except ValueError:
            db.session.rollback()
            flash("Enter a title and announcement body within the allowed length.", "danger")
    return render_template("admin/announcements.html",items=Announcement.query.order_by(Announcement.created_at.desc()).all())

@app.route("/announcements")
def public_announcements():
    return render_template("announcements.html",items=Announcement.query.order_by(Announcement.created_at.desc()).all())

@app.errorhandler(403)
def forbidden(e): return render_template("error.html",code=403,message="You do not have permission to view this page."),403
@app.errorhandler(404)
def missing(e): return render_template("error.html",code=404,message="Page not found."),404


# Initialize database tables for both local development and Render/Gunicorn
with app.app_context():
    db.create_all()

if __name__ == "__main__":
    is_production = os.getenv("FLASK_ENV") == "production"
    app.run(debug=(os.getenv("FLASK_DEBUG") == "1" and not is_production))
