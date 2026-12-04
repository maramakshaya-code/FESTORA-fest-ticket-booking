"""Safely reset one FESTORA account password from the project folder."""
from getpass import getpass

from app import app
from extensions import db
from models import Student


def main():
    role = input("Account type (admin/student): ").strip().lower()
    if role not in {"admin", "student"}:
        print("Choose either admin or student.")
        return

    username = input("Username: ").strip()
    with app.app_context():
        account = Student.query.filter(
            db.func.lower(Student.username) == username.lower(),
            Student.role == role,
        ).first()
        if account is None:
            print("No account found for that username and account type.")
            return

        password = getpass("New password (12–128 characters): ")
        confirm = getpass("Confirm new password: ")
        if not 12 <= len(password) <= 128:
            print("Password must contain 12–128 characters.")
            return
        if password != confirm:
            print("Passwords do not match.")
            return

        account.set_password(password)
        db.session.commit()
        print(f"Password updated for {role} account '{account.username}'.")


if __name__ == "__main__":
    main()
