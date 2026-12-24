from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.all import (
    LoginRequest, Token, AdminSetupRequest, StaffRegisterRequest,
    ChangePasswordRequest, ForgotPasswordRequest, ResetPasswordRequest,
    UserResponse
)
from app.services import auth_service
from app.security.tokens import create_access_token
from app.security.deps import get_current_user
from app.models.entities import User

router = APIRouter()

@router.get("/status")
def get_auth_status(db: Session = Depends(get_db)):
    """Returns system initialization status (whether an admin exists)."""
    admin_exists = auth_service.has_admin(db)
    return {
        "admin_exists": admin_exists,
        "setup_required": not admin_exists
    }

@router.post("/setup-admin", response_model=UserResponse)
def setup_first_admin(data: AdminSetupRequest, db: Session = Depends(get_db)):
    """Registers the initial administrator. Permanently locked once an admin exists."""
    user = auth_service.create_first_admin(
        db,
        full_name=data.full_name,
        email=data.email,
        password=data.password,
        confirm_password=data.confirm_password,
        setup_token=data.setup_token
    )
    return user

@router.post("/register", response_model=UserResponse)
def register_staff(data: StaffRegisterRequest, db: Session = Depends(get_db)):
    """Self-registration endpoint for store staff members."""
    user = auth_service.register_staff(
        db,
        full_name=data.full_name,
        email=data.email,
        password=data.password,
        confirm_password=data.confirm_password
    )
    return user

@router.post("/login", response_model=Token)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    """Verifies credentials and returns a secure JWT bearer token."""
    user = auth_service.authenticate_user(db, data.username_or_email, data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username, email, or password. Please verify your credentials.",
            headers={"WWW-Authenticate": "Bearer"}
        )

    try:
        token = create_access_token({"sub": user.username, "role": user.role})
        user_resp = UserResponse.model_validate(user)
        return Token(
            access_token=token,
            token_type="bearer",
            user=user_resp
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Session token generation failed. Please try again."
        )

@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    """Returns profile information for the authenticated user."""
    return current_user

@router.post("/change-password")
def change_password(
    data: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Allows authenticated user to update their account password."""
    ok, msg = auth_service.change_password(
        db, current_user, data.old_password, data.new_password, data.confirm_password
    )
    if not ok:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=msg)
    return {"message": msg}

@router.post("/forgot-password")
def forgot_password(data: ForgotPasswordRequest, db: Session = Depends(get_db)):
    """Generates an expiring 6-digit verification code for self-service password recovery."""
    ok, msg, code = auth_service.create_password_reset_token(db, data.email_or_username)
    if not ok:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=msg)
    return {
        "message": msg,
        "code_preview": code if not auth_service.settings.SMTP_SERVER else None
    }

@router.post("/reset-password")
def reset_password(data: ResetPasswordRequest, db: Session = Depends(get_db)):
    """Verifies reset code and securely updates user password."""
    ok, msg = auth_service.verify_and_reset_password(
        db, data.email_or_username, data.reset_code, data.new_password, data.confirm_password
    )
    if not ok:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=msg)
    return {"message": msg}
