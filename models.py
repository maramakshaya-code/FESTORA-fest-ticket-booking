from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db

class Student(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    roll_number = db.Column(db.String(40), unique=True, nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False)
    phone = db.Column(db.String(25), nullable=False)
    department = db.Column(db.String(80), nullable=False)
    year = db.Column(db.String(20), nullable=False)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="student", nullable=False)
    xp = db.Column(db.Integer, default=0)
    def set_password(self, password): self.password_hash = generate_password_hash(password)
    def check_password(self, password): return check_password_hash(self.password_hash, password)
    @property
    def is_admin(self): return self.role == "admin"

class Event(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(140), nullable=False)
    description = db.Column(db.Text, default="")
    category = db.Column(db.String(30), default="Cultural")
    subcategory = db.Column(db.String(80), default="")
    event_date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.String(10), default="09:00")
    end_time = db.Column(db.String(10), default="17:00")
    venue = db.Column(db.String(140), default="Main Campus")
    rules = db.Column(db.Text, default="")
    eligibility = db.Column(db.String(200), default="All students")
    participation = db.Column(db.String(20), default="Both")
    price = db.Column(db.Float, default=0)
    capacity = db.Column(db.Integer, default=200)
    registration_open = db.Column(db.Boolean, default=True)
    poster = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    @property
    def booked_count(self):
        return sum(b.participant_count for b in self.bookings if b.status == "Confirmed")

class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    booking_code = db.Column(db.String(24), unique=True, nullable=False)
    event_id = db.Column(db.Integer, db.ForeignKey("event.id"), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("student.id"), nullable=False)
    pass_type = db.Column(db.String(20), nullable=False)
    team_name = db.Column(db.String(100), default="")
    subtotal = db.Column(db.Float, nullable=False)
    discount = db.Column(db.Float, default=0)
    total = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default="Pending")
    payment_status = db.Column(db.String(20), default="Pending")
    qr_token = db.Column(db.String(64), unique=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    event = db.relationship("Event", backref="bookings")
    owner = db.relationship("Student", backref="bookings")
    members = db.relationship("BookingMember", cascade="all, delete-orphan", backref="booking")
    @property
    def participant_count(self): return len(self.members) or 1

class BookingMember(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("booking.id"), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("student.id"), nullable=False)
    present = db.Column(db.Boolean, default=False)
    student = db.relationship("Student")

class Snack(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, default="")
    price = db.Column(db.Float, nullable=False)
    stock = db.Column(db.Integer, default=0)
    category = db.Column(db.String(40), default="Snacks")
    stall = db.Column(db.String(100), default="Food Court")
    available = db.Column(db.Boolean, default=True)

class SnackOrder(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_code = db.Column(db.String(24), unique=True, nullable=False)
    booking_id = db.Column(db.Integer, db.ForeignKey("booking.id"), nullable=False)
    snack_id = db.Column(db.Integer, db.ForeignKey("snack.id"), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(30), default="Confirmed")
    snack = db.relationship("Snack")
    booking = db.relationship("Booking", backref="snack_orders")

class Attendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("booking.id"), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("student.id"), nullable=False)
    checked_in_at = db.Column(db.DateTime, default=datetime.utcnow)
    booking = db.relationship("Booking")
    student = db.relationship("Student")
    __table_args__ = (db.UniqueConstraint("booking_id", "student_id"),)

class Announcement(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(140), nullable=False)
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
