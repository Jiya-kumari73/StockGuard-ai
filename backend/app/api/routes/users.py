from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.all import UserResponse, UserCreateRequest, AdminResetPasswordRequest
from app.services import auth_service
from app.security.deps import get_current_admin
from app.models.entities import User

router = APIRouter()

@router.get("/", response_model=List[UserResponse])
def list_users(
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """Lists all user accounts (Administrator access only)."""
    users = db.query(User).order_by(User.id.asc()).all()
    return users

@router.post("/", response_model=UserResponse)
def create_user(
    data: UserCreateRequest,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """Creates a new user account with designated role (Administrator access only)."""
    user = auth_service.create_staff_user(
        db,
        username=data.username,
        email=data.email,
        full_name=data.full_name,
        password=data.password,
        role=data.role
    )
    return user

@router.post("/reset-password")
def reset_user_password(
    data: AdminResetPasswordRequest,
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    """Administratively resets a password for any user account."""
    ok, msg = auth_service.admin_reset_password(db, data.username, data.new_password)
    if not ok:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=msg)
    return {"message": msg}
