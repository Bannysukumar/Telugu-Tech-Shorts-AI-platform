import argparse
import asyncio
import getpass
import sys

from app.core.security import hash_password
from app.database.indexes import ensure_indexes
from app.database.mongo import close_mongo, connect_mongo
from app.repositories.users import UserRepository
from app.services.seed import seed_defaults
from app.utils.time import utcnow


async def create_admin() -> None:
    email = input("Administrator email: ").strip().lower()
    name = input("Administrator name: ").strip() or "Administrator"
    password = getpass.getpass("Administrator password: ")
    confirm = getpass.getpass("Confirm password: ")
    if not email or "@" not in email:
        raise SystemExit("A valid email is required")
    if len(password) < 10:
        raise SystemExit("Password must be at least 10 characters")
    if password != confirm:
        raise SystemExit("Passwords do not match")

    db = await connect_mongo()
    await ensure_indexes(db)
    await seed_defaults()
    users = UserRepository(db)
    existing = await users.find_by_email(email)
    now = utcnow()
    doc = {
        "name": name,
        "email": email,
        "password_hash": hash_password(password),
        "role": "admin",
        "is_active": True,
        "updated_at": now,
    }
    if existing:
        await users.update_by_id(existing["_id"], doc)
        print(f"Updated administrator {email}")
    else:
        doc["created_at"] = now
        doc["last_login"] = None
        await users.insert(doc)
        print(f"Created administrator {email}")
    await close_mongo()


def main() -> None:
    parser = argparse.ArgumentParser(description="Telugu Tech Shorts AI CLI")
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("create-admin", help="Create or update the administrator account")
    args = parser.parse_args()
    if args.command == "create-admin":
        asyncio.run(create_admin())
        return
    parser.print_help()
    sys.exit(1)


if __name__ == "__main__":
    main()
