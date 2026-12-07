import jwt
import pytest

from app.security import create_token, hash_access_code, read_token, verify_access_code


def test_hash_is_not_the_plain_code_and_verifies():
    hashed = hash_access_code("123456")
    assert hashed != "123456"
    assert verify_access_code("123456", hashed)


def test_wrong_code_does_not_verify():
    assert not verify_access_code("654321", hash_access_code("123456"))


def test_token_round_trip():
    assert read_token(create_token(42)) == 42


def test_expired_token_is_rejected():
    with pytest.raises(jwt.InvalidTokenError):
        read_token(create_token(42, minutes=-1))


def test_tampered_token_is_rejected():
    token = create_token(42)
    with pytest.raises(jwt.InvalidTokenError):
        read_token(token[:-2] + "xx")

def test_hr_token_round_trip():
    assert read_token(create_token(7, role="hr"), role="hr") == 7


def test_hr_token_is_not_a_learner_token():
    with pytest.raises(jwt.InvalidTokenError):
        read_token(create_token(1, role="hr"))


def test_learner_token_is_not_an_hr_token():
    with pytest.raises(jwt.InvalidTokenError):
        read_token(create_token(1), role="hr")
