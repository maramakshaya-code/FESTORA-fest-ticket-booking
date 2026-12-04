"""Create database tables only; never create a known default administrator."""
from app import app
from extensions import db

with app.app_context():
    db.create_all()
    print("FESTORA database tables are ready.")
    print("Create the first administrator through /admin/setup using ADMIN_SETUP_CODE from .env.")
