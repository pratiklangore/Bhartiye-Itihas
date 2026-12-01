"""Database initializer and optional admin setup.

Usage:
    python init_db.py
        Creates/migrates all tables safely and seeds baseline sample records if missing.
    python init_db.py --admin you@mail.com YourPassword "Your Name"
        Creates or updates an admin account (also supports ADMIN_EMAIL / ADMIN_PASSWORD env vars).
    python init_db.py --seed
        Re-runs sample data backfill for missing new fields without erasing edits.
"""
import sys
from flask import Flask
import config
import db as dbm
from helpers import hash_password
from seed_data import ensure_seed_data


def sync_admin_account(email, password, name="Admin"):
    email = (email or "").strip().lower()
    if not email or not password or len(password.encode("utf-8")) < 8:
        raise ValueError("Admin email and a password of at least 8 characters are required.")
    row = dbm.qone("SELECT id FROM users WHERE email=%s", [email])
    if row:
        dbm.qexec(
            "UPDATE users SET name=%s, password=%s, role='admin', blocked=0 WHERE id=%s",
            [name, hash_password(password), row["id"]],
        )
        return "updated"
    dbm.qexec(
        "INSERT INTO users (name,email,password,role) VALUES (%s,%s,%s,'admin')",
        [name, email, hash_password(password)],
    )
    return "created"


def main():
    dbm.init_schema()
    print("Tables and schema migrations are ready.")

    app = Flask(__name__)
    with app.app_context():
        ensure_seed_data(force=("--seed" in sys.argv))
        print("Baseline sample data and translations verified.")

        if "--admin" in sys.argv:
            i = sys.argv.index("--admin")
            if i + 2 >= len(sys.argv):
                print("Usage: python init_db.py --admin email password [name]")
                sys.exit(1)
            email = sys.argv[i + 1]
            pw = sys.argv[i + 2]
            name = sys.argv[i + 3] if len(sys.argv) > i + 3 else "Admin"
            res = sync_admin_account(email, pw, name)
            print(f"Admin account {res}: {email}")
        elif config.ADMIN_EMAIL and config.ADMIN_PASSWORD:
            res = sync_admin_account(config.ADMIN_EMAIL, config.ADMIN_PASSWORD, config.ADMIN_NAME)
            print(f"Env-configured admin account {res}: {config.ADMIN_EMAIL}")


if __name__ == "__main__":
    main()
