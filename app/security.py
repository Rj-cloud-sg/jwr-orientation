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


def create_token(subject_id: int, role: str = "learner", minutes: int = TOKEN_MINUTES) -> str:
    """Sign a token for a learner or an HR user. The role is part of what is signed."""
    expires = datetime.now(timezone.utc) + timedelta(minutes=minutes)
    claims = {"sub": str(subject_id), "role": role, "exp": expires}
    return jwt.encode(claims, JWT_SECRET, algorithm=ALGORITHM)


def read_token(token: str, role: str = "learner") -> int:
    """Return the id, or raise jwt.InvalidTokenError (expired, tampered, malformed, wrong role)."""
    payload = jwt.decode(token, JWT_SECRET, algorithms=[ALGORITHM])
    if payload.get("role") != role:
        raise jwt.InvalidTokenError("wrong token type")
    return int(payload["sub"])
