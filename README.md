# FESTORA – Book • Attend • Enjoy

A Flask + SQLite college-fest booking demo. It includes student/admin login, event creation, individual/group booking, snack selection, clearly labelled simulated payment, QR e-passes, PDF downloads and admin attendance check-in.

## Requirements
- Python 3.10+
- VS Code (recommended)

## Windows setup (PowerShell)

Run these commands from the `FESTORA` folder:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
Copy-Item .env.example .env
pip install -r requirements.txt
```

Open `.env` in VS Code and replace **both** placeholder values:
- `SECRET_KEY`: generate with `python -c "import secrets; print(secrets.token_urlsafe(48))"`
- `ADMIN_SETUP_CODE`: generate with `python -c "import secrets; print(secrets.token_urlsafe(32))"`

Use a different generated value for each setting. Never commit `.env` or share its contents. Then initialize and run:

```powershell
python init_db.py
python app.py
```

If PowerShell blocks activation, use Command Prompt:

```cmd
venv\Scripts\activate.bat
```

Open http://127.0.0.1:5000.

## First administrator setup

1. Keep the generated `ADMIN_SETUP_CODE` in your private `.env` file.
2. Open http://127.0.0.1:5000/admin/setup.
3. Enter the setup code, an admin username/email and a unique password of at least 12 characters.
4. The setup page closes after the first administrator is created. Existing databases that already contain an administrator should use that administrator account instead of running first-admin setup again.

There is **no hardcoded default administrator username or password** in this version. After signing in, an administrator can open **Manage admins** from the dashboard to create additional administrator accounts. Public student registration always creates a student role; it cannot create administrators. The old demo credentials have been removed. If a previous copy of the project was run, change any old administrator password and remove/replace any database that contains real student data.

## Student test
Register a fictional student using an example-domain email such as `demo.student@example.com`. Do not use real student details in screenshots, GitHub, or sample databases.

## Security notes
- Passwords are stored as Werkzeug password hashes, never as plain text.
- Flask-WTF CSRF protection is enabled; every state-changing form must include a CSRF token.
- Logout uses POST rather than GET.
- User-submitted text is displayed with normal Jinja autoescaping; do not add `|safe` to database content.
- Secrets are loaded from `.env`; `.env` is excluded by `.gitignore`.
- Session cookies use HttpOnly and SameSite settings; Secure is enabled when `FLASK_ENV=production`.
- Debug mode is off by default. Never enable it on a public server.
- QR codes contain an opaque random token, not student details.
- The payment route is a **local simulation only** and does not process real payments.
- Deploy only behind HTTPS and use a production WSGI server; do not use Flask's development server in production.

## Important limitations
This is a student-project foundation, not a production-certified ticketing system. A real deployment still needs security testing, rate limiting and login lockout, database transaction/concurrency testing for event capacity and snack inventory, verified payment-provider integration, operational backups, and a privacy/retention policy. The camera scanner loads a third-party JavaScript library from a CDN; review and pin vendor assets before production use.


## Reset a forgotten local account password

From the project folder with the virtual environment activated, run:

```powershell
python password_reset.py
```

Choose `admin` or `student`, enter the username, then enter and confirm a new password. The script updates only that account's password hash; it does not delete the account or change its role. Keep this script local and do not expose shell access to untrusted users.
