import os
from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

JWT_SECRET = os.environ["JWT_SECRET"]
ALGORITHM = "HS256"
TOKEN_MINUTES = 60

_hasher = PasswordHasher()


def hash_access_code(code: str) -> str:
    return _hasher.hash(code)


def verify_access_code(code: str, hashed: str) -> bool:
    try:
        return _hasher.verify(hashed, code)
    except VerifyMismatchError:
        return False


def create_token(learner_id: int, minutes: int = TOKEN_MINUTES) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=minutes)
    return jwt.encode({"sub": str(learner_id), "exp": expires}, JWT_SECRET, algorithm=ALGORITHM)


def read_token(token: str) -> int:
    """Return the learner id, or raise jwt.InvalidTokenError (expired, tampered, malformed)."""
    payload = jwt.decode(token, JWT_SECRET, algorithms=[ALGORITHM])
    return int(payload["sub"])