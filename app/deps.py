import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import HrUser, Learner
from app.security import read_token

bearer = HTTPBearer(auto_error=False)


def get_current_learner(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> Learner:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Not logged in")
    try:
        learner_id = read_token(credentials.credentials)
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    learner = db.get(Learner, learner_id)
    if learner is None:
        raise HTTPException(status_code=401, detail="Unknown learner")
    return learner


def get_current_hr(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> HrUser:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Not logged in")
    try:
        hr_id = read_token(credentials.credentials, role="hr")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user = db.get(HrUser, hr_id)
    if user is None:
        raise HTTPException(status_code=401, detail="Unknown HR user")
    return user
