import os

# app.db reads DATABASE_URL when it is imported. Tests must never touch the
# real database, so default to an in-memory SQLite one if nothing is set.
os.environ.setdefault("DATABASE_URL", "sqlite://")