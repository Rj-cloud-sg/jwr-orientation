import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import app
from app.models import HrUser, Learner
from app.security import hash_access_code
from app.services.content import answer_key, load_scenario
from tests.helpers import unlock_orientation

KEY = answer_key(load_scenario("scenario-1"))


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        s.add(Learner(employee_number="TEST-1", access_code_hash=hash_access_code("123456"), full_name="Test Learner"))
        s.add(HrUser(username="hr-demo", password_hash=hash_access_code("hr-password-1")))
        s.commit()

    def override_get_db():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


def learner_headers(client, unlock=True):
    r = client.post("/login", json={"employee_number": "TEST-1", "access_code": "123456"})
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}
    if unlock:
        unlock_orientation(client, headers)
    return headers


def hr_headers(client):
    r = client.post("/hr/login", json={"username": "hr-demo", "password": "hr-password-1"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_hr_login_returns_a_token(client):
    r = client.post("/hr/login", json={"username": "hr-demo", "password": "hr-password-1"})
    assert r.status_code == 200
    assert r.json()["token_type"] == "bearer"


def test_wrong_password_and_unknown_user_look_the_same(client):
    wrong = client.post("/hr/login", json={"username": "hr-demo", "password": "nope"})
    unknown = client.post("/hr/login", json={"username": "nobody", "password": "hr-password-1"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_summary_requires_a_token(client):
    assert client.get("/hr/summary").status_code == 401


def test_a_learner_token_cannot_open_the_hr_summary(client):
    assert client.get("/hr/summary", headers=learner_headers(client)).status_code == 401


def test_an_hr_token_cannot_submit_a_quiz(client):
    r = client.post(
        "/attempts",
        json={"scenario_id": "scenario-1", "answers": KEY},
        headers=hr_headers(client),
    )
    assert r.status_code == 401


def test_hr_summary_shows_what_learners_submitted(client):
    headers = learner_headers(client)
    for answers in (KEY, dict(KEY, q5="C")):
        client.post("/attempts", json={"scenario_id": "scenario-1", "answers": answers}, headers=headers)
    r = client.get("/hr/summary", headers=hr_headers(client))
    assert r.status_code == 200
    rows = {row["scenario_id"]: row for row in r.json()}
    row = rows["scenario-1"]
    assert rows["final-assessment"]["started"] is False  # the final quiz is listed too, not started
    assert row["employee_number"] == "TEST-1"
    assert row["attempts"] == 2
    assert (row["best_correct"], row["latest_correct"]) == (5, 4)
    assert row["passed"] is True and row["perfect"] is True
