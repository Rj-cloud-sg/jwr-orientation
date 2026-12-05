from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas import LoginRequest, TokenResponse
from app.security import create_token
from app.services.auth import authenticate

router = APIRouter()


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    learner = authenticate(db, body.employee_number, body.access_code)
    if learner is None:
        raise HTTPException(status_code=401, detail="Invalid employee number or access code")
    return TokenResponse(access_token=create_token(learner.id))