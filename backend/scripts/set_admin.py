"""Create or update the studio administrator. Run inside the backend container."""

from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

# Allow `python /tmp/set_admin.py` inside the container.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path and (ROOT / "app").exists():
    sys.path.insert(0, str(ROOT))
elif "/app" not in sys.path and Path("/app/app").exists():
    sys.path.insert(0, "/app")

from app.core.security import hash_password
from app.database.indexes import ensure_indexes
from app.database.mongo import close_mongo, connect_mongo
from app.repositories.users import UserRepository
from app.services.seed import seed_defaults
from app.utils.time import utcnow


async def main() -> None:
    email = (os.environ.get("ADMIN_EMAIL") or "").strip().lower()
    password = os.environ.get("ADMIN_PASSWORD") or ""
    name = (os.environ.get("ADMIN_NAME") or "Administrator").strip() or "Administrator"
    if not email or "@" not in email:
        raise SystemExit("ADMIN_EMAIL is required")
    if len(password) < 10:
        raise SystemExit("ADMIN_PASSWORD must be at least 10 characters")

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


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: {exc}", file=sys.stderr)
        raise
