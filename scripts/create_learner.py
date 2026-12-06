"""Create a learner from the command line.

Usage:
    python -m scripts.create_learner DEMO-1 <access code> --name "Demo Learner"
"""
import argparse
import sys

from app.db import SessionLocal
from app.services.learners import LearnerExistsError, create_learner


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a learner.")
    parser.add_argument("employee_number")
    parser.add_argument("access_code")
    parser.add_argument("--name", default=None)
    args = parser.parse_args()

    with SessionLocal() as db:
        try:
            learner = create_learner(db, args.employee_number, args.access_code, args.name)
        except LearnerExistsError:
            print(f"Learner {args.employee_number} already exists.", file=sys.stderr)
            return 1
        print(f"Created learner {learner.employee_number} (id {learner.id}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())