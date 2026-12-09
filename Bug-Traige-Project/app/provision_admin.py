"""Provision or reset an administrator from a trusted local terminal."""
from getpass import getpass

from app.auth import get_password_hash
from app.database import SessionLocal, migrate_sqlite
from app.models_db import UserDB


def main():
    username = input("Administrator username: ").strip()
    email = input("Administrator email: ").strip()
    password = getpass("New password: ")
    if not username or not email or len(password) < 12:
        raise SystemExit("Provide a username, email, and at least 12 password characters.")
    migrate_sqlite()
    with SessionLocal() as db:
        user = db.query(UserDB).filter_by(username=username).first()
        if user is None:
            user = UserDB(username=username, email=email, role="admin")
            db.add(user)
        elif user.role != "admin" or user.email != email:
            raise SystemExit("Existing account does not match the administrator details.")
        user.hashed_password = get_password_hash(password)
        user.disabled = False
        db.commit()


if __name__ == "__main__":
    main()
