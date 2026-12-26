from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.db import Base
from app.models import Attempt, Learner
from app.services.hr_auth import create_hr_user
from app.services.safety import open_flags
from app.services.signoff import signoff_status, waiting_reviews
from scripts.seed_demo import reset, seed


def test_seed_puts_people_at_every_stage_and_reset_removes_them():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        hr_user = create_hr_user(db, "hr", "password-1", None)
        codes = seed(db, hr_user)
        assert len({code for _, _, code in codes}) == 5
        states = {
            learner.employee_number: signoff_status(db, learner.id).state
            for learner in db.scalars(select(Learner))
        }
        assert states["DEMO-1"] == states["DEMO-3"] == "not_ready"
        assert (states["DEMO-4"], states["DEMO-5"]) == ("waiting", "approved")
        assert [w.employee_number for w in waiting_reviews(db)] == ["DEMO-4"]

        assert [f.employee_number for f in open_flags(db)] == ["DEMO-4"]

        reset(db)
        assert db.scalar(select(func.count()).select_from(Learner)) == 0
        assert db.scalar(select(func.count()).select_from(Attempt)) == 0
