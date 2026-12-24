from werkzeug.security import generate_password_hash, check_password_hash

def get_password_hash(password: str) -> str:
    """Generates a secure Scrypt cryptographic password hash."""
    return generate_password_hash(password, method="scrypt")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifies a plain-text password against a cryptographic hash."""
    if not plain_password or not hashed_password:
        return False
    try:
        return check_password_hash(hashed_password, plain_password)
    except Exception:
        return False

