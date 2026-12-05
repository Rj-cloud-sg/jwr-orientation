import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import app
from app.models import Attempt, Learner
from app.security import hash_access_code
from app.services.content import answer_key, load_scenario

KEY = answer_key(load_scenario("scenario-1"))


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        s.add(Learner(employee_number="TEST-1", access_code_hash=hash_access_code("123456")))
        s.commit()

    def override_get_db():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    test_client = TestClient(app)
    test_client.engine = engine
    yield test_client
    app.dependency_overrides.clear()


def login_headers(client):
    r = client.post("/login", json={"employee_number": "TEST-1", "access_code": "123456"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_login_returns_token(client):
    r = client.post("/login", json={"employee_number": "TEST-1", "access_code": "123456"})
    assert r.status_code == 200
    assert r.json()["token_type"] == "bearer"


def test_wrong_code_and_unknown_employee_look_the_same(client):
    wrong = client.post("/login", json={"employee_number": "TEST-1", "access_code": "000000"})
    unknown = client.post("/login", json={"employee_number": "NOPE", "access_code": "123456"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_submit_requires_a_token(client):
    r = client.post("/attempts", json={"scenario_id": "scenario-1", "answers": KEY})
    assert r.status_code == 401


def test_submit_rejects_a_bad_token(client):
    r = client.post(
        "/attempts",
        json={"scenario_id": "scenario-1", "answers": KEY},
        headers={"Authorization": "Bearer not-a-real-token"},
    )
    assert r.status_code == 401


def test_perfect_submission(client):
    r = client.post(
        "/attempts",
        json={"scenario_id": "scenario-1", "answers": KEY},
        headers=login_headers(client),
    )
    assert r.status_code == 200
    body = r.json()
    assert (body["correct"], body["total"], body["perfect"], body["passed"]) == (5, 5, True, True)


def test_one_wrong_passes_but_not_perfect(client):
    r = client.post(
        "/attempts",
        json={"scenario_id": "scenario-1", "answers": dict(KEY, q5="Z")},
        headers=login_headers(client),
    )
    body = r.json()
    assert (body["passed"], body["perfect"], body["missed"]) == (True, False, ["q5"])


def test_malformed_submission_is_422_and_saves_nothing(client):
    r = client.post(
        "/attempts",
        json={"scenario_id": "scenario-1", "answers": {"q1": "B"}},
        headers=login_headers(client),
    )
    assert r.status_code == 422
    with Session(client.engine) as s:
        assert s.scalars(select(Attempt)).all() == []


def test_unknown_scenario_is_404(client):
    r = client.post(
        "/attempts",
        json={"scenario_id": "nope", "answers": KEY},
        headers=login_headers(client),
    )
    assert r.status_code == 404