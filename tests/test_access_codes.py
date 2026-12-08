from app.services.access_codes import ALPHABET, CODE_LENGTH, generate_access_code, normalize_access_code


def test_code_has_expected_length_and_characters():
    code = generate_access_code()
    assert len(code) == CODE_LENGTH
    assert set(code) <= set(ALPHABET)


def test_alphabet_has_no_look_alike_characters():
    assert not set("0O1IL") & set(ALPHABET)


def test_codes_are_not_repeated():
    assert len({generate_access_code() for _ in range(200)}) == 200


def test_normalize_ignores_case_and_spaces():
    assert normalize_access_code("  ab3k9x  ") == "AB3K9X"
