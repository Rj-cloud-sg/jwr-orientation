"""Create an HR user from the command line.

Usage:
    python -m scripts.create_hr_user hr-demo <password> --name "Demo HR"
"""
import argparse
import sys

from app.db import SessionLocal
from app.services.hr_auth import HrUserExistsError, create_hr_user


def main() -> int:
    parser = argparse.ArgumentParser(description="Create an HR user.")
    parser.add_argument("username")
    parser.add_argument("password")
    parser.add_argument("--name", default=None)
    args = parser.parse_args()

    with SessionLocal() as db:
        try:
            user = create_hr_user(db, args.username, args.password, args.name)
        except HrUserExistsError:
            print(f"HR user {args.username} already exists.", file=sys.stderr)
            return 1
        print(f"Created HR user {user.username} (id {user.id}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
