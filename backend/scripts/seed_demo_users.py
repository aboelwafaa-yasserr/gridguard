import sys
from pathlib import Path

# Add project root directory to sys.path to enable clean imports when running standalone
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT_DIR))

# noqa: E402 - imports must follow the project root path setup
from backend.scripts.seed_roles import seed_roles  # noqa: E402
from backend.src.database import SessionLocal  # noqa: E402
from backend.src.helpers.auth import hash_password  # noqa: E402
from backend.src.models import Role, User  # noqa: E402


# Demo accounts mirrored by the web dashboard login screen.
# Passwords satisfy the backend password policy (>=8 chars, upper, lower, digit, special).
DEMO_USERS = [
    {
        "email": "operator@gridguard.ai",
        "password": "GridOperator2026!",
        "full_name": "Cairo Central Dispatch",
        "role_name": "Engineer",
    },
    {
        "email": "ai-engineer@gridguard.ai",
        "password": "AIEngineer2026!",
        "full_name": "Ahmed Mousa",
        "role_name": "Engineer",
    },
    {
        "email": "appsec@gridguard.ai",
        "password": "SecurityLead2026!",
        "full_name": "Substation Security",
        "role_name": "Admin",
    },
    {
        "email": "technician@gridguard.ai",
        "password": "Technician2026!",
        "full_name": "Mobile Dispatch Team",
        "role_name": "Technician",
    },
]


def seed_demo_users() -> None:
    """
    Idempotently create the demo accounts used by the web dashboard login.
    Safe to execute repeatedly without duplicating records.
    """
    # Ensure baseline roles and permissions exist before assigning them.
    seed_roles()

    db = SessionLocal()
    try:
        print("--- Seeding GridGuard Demo Users ---")
        for demo in DEMO_USERS:
            existing = db.query(User).filter(User.email == demo["email"]).first()
            if existing:
                print(f" [=] User already exists: {demo['email']}")
                continue

            role = db.query(Role).filter(Role.name == demo["role_name"]).first()
            if not role:
                print(
                    f" [!] Skipping {demo['email']}: role '{demo['role_name']}' not found"
                )
                continue

            db.add(
                User(
                    email=demo["email"],
                    hashed_password=hash_password(demo["password"]),
                    full_name=demo["full_name"],
                    role_id=role.id,
                    is_active=True,
                )
            )
            print(f" [+] Created demo user: {demo['email']} ({demo['role_name']})")

        db.commit()
        print("--- Demo User Seeding Completed Successfully ---")
    except Exception as error:
        db.rollback()
        print(f"[!] Seeding failed: {error}")
        raise error
    finally:
        db.close()


if __name__ == "__main__":
    seed_demo_users()
