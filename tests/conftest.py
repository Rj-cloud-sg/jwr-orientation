import os
from pathlib import Path

# app.db reads DATABASE_URL when it is imported. Tests must never touch the
# real database, so default to an in-memory SQLite one if nothing is set.
os.environ.setdefault("DATABASE_URL", "sqlite://")

os.environ.setdefault("JWT_SECRET", "test-secret-not-for-production-use-0123456789")

# Use the small sample course in tests/content, not the real lessons and quizzes.
os.environ["CONTENT_DIR"] = str(Path(__file__).parent / "content")
