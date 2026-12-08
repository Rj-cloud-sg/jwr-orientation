import secrets

# No 0/O, 1/I/L: HR reads these aloud and caregivers type them from paper.
ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
CODE_LENGTH = 8


def generate_access_code(length: int = CODE_LENGTH) -> str:
    """A random code from the OS's secure random source (never `random`)."""
    return "".join(secrets.choice(ALPHABET) for _ in range(length))


def normalize_access_code(code: str) -> str:
    """Codes are compared ignoring case and surrounding spaces."""
    return code.strip().upper()
