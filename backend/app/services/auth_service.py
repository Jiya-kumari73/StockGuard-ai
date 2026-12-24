import re
import secrets
import smtplib
from datetime import datetime, timedelta
from typing import Optional, Tuple
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from sqlalchemy import func, or_
from fastapi import HTTPException, status

from app.core.config import settings
from app.models.entities import User, PasswordReset
from app.security.passwords import get_password_hash, verify_password

def is_valid_email(email: str) -> bool:
    """Validates email format using RFC-compliant regex."""
    if not email or not isinstance(email, str):
        return False
    pattern = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
    return bool(re.match(pattern, email.strip()))

def has_admin(db: Session) -> bool:
    """Returns True if at least one administrator exists."""
    return db.query(User.id).filter(User.role == "admin").first() is not None

def send_password_reset_email(to_email: str, recipient_name: str, reset_code: str) -> Tuple[bool, str]:
    """Sends a password reset code via SMTP if configured."""
    if not settings.SMTP_SERVER:
        return False, "SMTP server is not configured in environment variables."

    subject = "Your StockGuard AI Password Reset Verification Code"
    body_text = f"""Hello {recipient_name},

A password reset request was received for your StockGuard AI account.

Your 6-digit security verification code is: {reset_code}

This code is valid for 15 minutes. If you did not request a password reset, please ignore this email.

Best regards,
{settings.FROM_NAME}
"""
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"{settings.FROM_NAME} <{settings.FROM_EMAIL}>"
    msg["To"] = to_email
    msg.attach(MIMEText(body_text, "plain", "utf-8"))

    try:
        if settings.SMTP_PORT == 465:
            server = smtplib.SMTP_SSL(settings.SMTP_SERVER, settings.SMTP_PORT, timeout=10)
        else:
            server = smtplib.SMTP(settings.SMTP_SERVER, settings.SMTP_PORT, timeout=10)
            if settings.SMTP_USE_TLS:
                server.starttls()

        if settings.SMTP_USERNAME and settings.SMTP_PASSWORD:
            server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)

        server.sendmail(settings.FROM_EMAIL, [to_email], msg.as_string())
        server.quit()
        return True, "Verification email sent successfully."
    except Exception as e:
        return False, f"Failed to send email via SMTP: {str(e)}"

def create_first_admin(db: Session, full_name: str, email: str, password: str, confirm_password: str, setup_token: Optional[str] = None) -> User:
    """Registers the first store administrator. Permanently locked once an admin exists."""
    if has_admin(db):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Initial administrator setup has already been completed. Public setup is closed."
        )

    if settings.ADMIN_SETUP_TOKEN:
        if not setup_token or setup_token.strip() != settings.ADMIN_SETUP_TOKEN:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid Admin Bootstrap Setup Token."
            )

    full_name = full_name.strip() if full_name else ""
    email = email.strip().lower() if email else ""
    password = password.strip() if password else ""
    confirm_password = confirm_password.strip() if confirm_password else ""

    if not full_name or not email or not password:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="All fields are required.")
    if len(full_name) < 2:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Full name must be at least 2 characters long.")
    if not is_valid_email(email):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Please enter a valid email address.")
    if len(password) < 6:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Password must be at least 6 characters long.")
    if password != confirm_password:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Passwords do not match.")

    # Check for existing user with this email (do not silently promote; return 409 Conflict)
    existing_by_email = db.query(User).filter(User.email == email).first()
    if existing_by_email:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"An account with email '{email}' already exists. Setup cannot use an existing email address."
        )

    base_user = email.split("@")[0]
    clean_base = re.sub(r"[^a-zA-Z0-9_]", "_", base_user).lower() or "admin"
    username = clean_base
    attempts = 0
    while db.query(User.id).filter(User.username == username).first() and attempts < 10:
        username = f"{clean_base}_{secrets.token_hex(2)}"
        attempts += 1

    hashed = get_password_hash(password)
    user = User(
        username=username,
        email=email,
        password_hash=hashed,
        full_name=full_name,
        role="admin"
    )

    try:
        db.add(user)
        db.commit()
        db.refresh(user)
        return user
    except IntegrityError:
        db.rollback()
        # Verify if an admin was created concurrently
        if has_admin(db):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Initial administrator setup has already been completed. Public setup is closed."
            )
        # Verify if the email or username exists
        if db.query(User.id).filter(User.email == email).first():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"An account with email '{email}' already exists. Setup cannot use an existing email address."
            )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A database conflict occurred during initial administrator setup. Please verify your details."
        )
    except Exception:
        db.rollback()
        raise

def register_staff(db: Session, full_name: str, email: str, password: str, confirm_password: str) -> User:
    """Public self-registration for staff members."""
    full_name = full_name.strip()
    email = email.strip().lower()
    password = password.strip()

    if not full_name or len(full_name) < 2:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Full name must be at least 2 characters long.")
    if not is_valid_email(email):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Please enter a valid email address.")
    if len(password) < 6:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Password must be at least 6 characters long.")
    if password != confirm_password:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Passwords do not match.")

    # Check for existing user
    existing = db.query(User).filter((User.email == email) | (User.username == email)).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"An account with email '{email}' already exists. Please log in or use password reset."
        )

    base_user = email.split("@")[0]
    clean_base = re.sub(r"[^a-zA-Z0-9_]", "_", base_user).lower()
    user_match = db.query(User).filter(User.username == clean_base).first()
    username = f"{clean_base}_{secrets.token_hex(2)}" if user_match else clean_base

    hashed = get_password_hash(password)
    new_user = User(
        username=username,
        email=email,
        password_hash=hashed,
        full_name=full_name,
        role="staff"
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

def authenticate_user(db: Session, identifier: str, password: str) -> Optional[User]:
    """Authenticates by username or email with case-insensitive matching."""
    if not identifier or not password:
        return None
    ident = identifier.strip().lower()
    if not ident:
        return None

    try:
        user = db.query(User).filter(
            or_(
                func.lower(User.username) == ident,
                func.lower(User.email) == ident
            )
        ).first()
        if not user:
            return None

        if verify_password(password, user.password_hash):
            return user
        return None
    except Exception as exc:
        print(f"[AUTH ERROR] Exception in authenticate_user: {exc}")
        return None

def create_password_reset_token(db: Session, identifier: str) -> Tuple[bool, str, Optional[str]]:
    """Generates an expiring 6-digit password reset verification code."""
    ident = identifier.strip().lower()
    user = db.query(User).filter(
        or_(
            func.lower(User.username) == ident,
            func.lower(User.email) == ident
        )
    ).first()
    if not user:
        return False, f"No registered account found matching '{ident}'.", None

    # Invalidate previous unused tokens
    db.query(PasswordReset).filter(PasswordReset.user_id == user.id, PasswordReset.used == 0).update({"used": 1})

    reset_code = f"{secrets.randbelow(900000) + 100000}"
    expires_at = datetime.utcnow() + timedelta(minutes=15)

    pr = PasswordReset(
        user_id=user.id,
        email=user.email or ident,
        reset_token=reset_code,
        expires_at=expires_at,
        used=0
    )
    db.add(pr)
    db.commit()

    if user.email and settings.SMTP_SERVER:
        send_password_reset_email(user.email, user.full_name, reset_code)

    return True, f"Reset verification code generated for {user.email or ident}.", reset_code

def verify_and_reset_password(db: Session, identifier: str, reset_token: str, new_password: str, confirm_password: str) -> Tuple[bool, str]:
    """Verifies reset code and updates user password."""
    ident = identifier.strip().lower()
    token_str = reset_token.strip()

    if len(new_password) < 6:
        return False, "New password must be at least 6 characters long."
    if new_password != confirm_password:
        return False, "Passwords do not match."

    user = db.query(User).filter(
        or_(
            func.lower(User.username) == ident,
            func.lower(User.email) == ident
        )
    ).first()
    if not user:
        return False, "Account not found."

    pr = (
        db.query(PasswordReset)
        .filter(PasswordReset.user_id == user.id, PasswordReset.reset_token == token_str, PasswordReset.used == 0)
        .order_by(PasswordReset.id.desc())
        .first()
    )
    if not pr:
        return False, "Invalid verification code or code already used."

    if datetime.utcnow() > pr.expires_at:
        pr.used = 1
        db.commit()
        return False, "Verification code has expired. Please request a fresh code."

    user.password_hash = get_password_hash(new_password)
    pr.used = 1
    db.commit()
    return True, f"Password for {user.full_name} updated successfully! You can now log in."

def change_password(db: Session, user: User, old_password: str, new_password: str, confirm_password: str) -> Tuple[bool, str]:
    """Allows an authenticated user to change their password."""
    if len(new_password) < 6:
        return False, "New password must be at least 6 characters long."
    if new_password != confirm_password:
        return False, "Passwords do not match."

    if not verify_password(old_password, user.password_hash):
        return False, "Current password verification failed."

    user.password_hash = get_password_hash(new_password)
    db.commit()
    return True, "Password updated successfully."

def admin_reset_password(db: Session, target_username: str, new_password: str) -> Tuple[bool, str]:
    """Admin function to reset any user's password."""
    if len(new_password) < 6:
        return False, "New password must be at least 6 characters long."

    user = db.query(User).filter(User.username == target_username.strip().lower()).first()
    if not user:
        return False, f"User '{target_username}' not found."

    user.password_hash = get_password_hash(new_password)
    db.commit()
    return True, f"Password for '{user.username}' ({user.full_name}) reset successfully."

def create_staff_user(db: Session, username: str, email: Optional[str], full_name: str, password: str, role: str) -> User:
    """Admin endpoint to create a user with a specific role."""
    uname = username.strip().lower()
    fname = full_name.strip()
    em = (email or f"{uname}@stockguard.local").strip().lower()
    r = "admin" if role == "admin" else "staff"

    if len(password) < 6:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Password must be at least 6 characters long.")

    existing = db.query(User).filter((User.username == uname) | (User.email == em)).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Username '{uname}' or email '{em}' is already taken.")

    user = User(
        username=uname,
        email=em,
        password_hash=get_password_hash(password),
        full_name=fname,
        role=r
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
