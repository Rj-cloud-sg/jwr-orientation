from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_hr
from app.models import HrUser
from app.schemas import HrLoginRequest, SummaryRowOut, TokenResponse
from app.security import create_token
from app.services.hr import hr_summary
from app.services.hr_auth import authenticate_hr

router = APIRouter(prefix="/hr")


@router.post("/login", response_model=TokenResponse)
def hr_login(body: HrLoginRequest, db: Session = Depends(get_db)):
    user = authenticate_hr(db, body.username, body.password)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid username or password")
    return TokenResponse(access_token=create_token(user.id, role="hr"))


@router.get("/summary", response_model=list[SummaryRowOut])
def read_summary(db: Session = Depends(get_db), hr_user: HrUser = Depends(get_current_hr)):
    return [SummaryRowOut.model_validate(row) for row in hr_summary(db)]
