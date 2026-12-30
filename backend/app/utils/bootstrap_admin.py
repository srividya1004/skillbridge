"""One-time CLI script to provision an admin user from environment variables.
Admin accounts can never be created through public registration.
Usage: python -m app.utils.bootstrap_admin
"""
import os
import sys
from datetime import datetime, timezone
from dotenv import load_dotenv
from app.models.db import create_mongo_client, ensure_indexes
from app.security.passwords import hash_password
from app.security.sanitize import is_valid_email, normalize_email, validate_password_strength


def main():
    load_dotenv()
    uri = os.getenv("MONGODB_URI", "").strip()
    db_name = os.getenv("MONGODB_DB_NAME", "skillbridge_pilot").strip()
    email = os.getenv("ADMIN_BOOTSTRAP_EMAIL", "").strip()
    password = os.getenv("ADMIN_BOOTSTRAP_PASSWORD", "")
    name = os.getenv("ADMIN_BOOTSTRAP_NAME", "SkillBridge Admin").strip()

    if not uri:
        print("ERROR: MONGODB_URI is not set.", file=sys.stderr)
        return 1
    email_norm = normalize_email(email)
    if not is_valid_email(email_norm):
        print("ERROR: ADMIN_BOOTSTRAP_EMAIL is invalid.", file=sys.stderr)
        return 1
    pw_ok, pw_msg = validate_password_strength(password)
    if not pw_ok:
        print(f"ERROR: ADMIN_BOOTSTRAP_PASSWORD invalid: {pw_msg}", file=sys.stderr)
        return 1

    expected_db = os.getenv("BOOTSTRAP_EXPECTED_DB", "").strip()
    if expected_db and db_name != expected_db:
        print(f"ERROR: Effective database '{db_name}' does not match expected '{expected_db}'. Aborting.", file=sys.stderr)
        return 1

    client = create_mongo_client(uri)
    db = client[db_name]

    expected_user = os.getenv("BOOTSTRAP_EXPECTED_DB_USER", "").strip()
    if expected_user:
        conn_status = client.admin.command("connectionStatus")
        auth_users = [u.get("user") for u in conn_status.get("authInfo", {}).get("authenticatedUsers", [])]
        if expected_user not in auth_users:
            print(
                f"ERROR: Authenticated database user {auth_users} does not include '{expected_user}'. Aborting.",
                file=sys.stderr,
            )
            return 1
        print(f"Verified database='{db.name}' and authenticated user='{expected_user}'.")

    ensure_indexes(db)

    if db.users.find_one({"email_normalized": email_norm}):
        print("Admin user already exists. No changes made.")
        return 0

    now = datetime.now(timezone.utc)
    db.users.insert_one(
        {
            "name": name,
            "email": email,
            "email_normalized": email_norm,
            "password_hash": hash_password(password),
            "role": "admin",
            "status": "active",
            "email_verified": True,
            "created_at": now,
            "updated_at": now,
        }
    )
    print(f"Admin user provisioned for {email_norm}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
