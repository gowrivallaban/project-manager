from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.core.deps import DB, AdminUser
from app.core.security import generate_temp_password, hash_password
from app.models.user import User
from app.schemas.user import ResetPasswordResponse, UserCreate, UserOut, UserUpdate

router = APIRouter(prefix="/users", tags=["users"])


def _get_user_or_404(db, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


@router.get("", response_model=list[UserOut])
def list_users(_: AdminUser, db: DB) -> list[UserOut]:
    users = db.scalars(select(User).order_by(User.username)).all()
    return [UserOut.model_validate(u) for u in users]


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(body: UserCreate, _: AdminUser, db: DB) -> UserOut:
    exists = db.scalar(select(User).where(User.username == body.username))
    if exists:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Username already exists"
        )
    user = User(
        username=body.username,
        email=body.email,
        full_name=body.full_name,
        employee_id=body.employee_id,
        role=body.role,
        hashed_password=hash_password(body.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.patch("/{user_id}", response_model=UserOut)
def update_user(user_id: int, body: UserUpdate, admin: AdminUser, db: DB) -> UserOut:
    user = _get_user_or_404(db, user_id)
    changes = body.model_dump(exclude_unset=True)

    # Guard rails: an admin cannot lock themselves out.
    if user.id == admin.id and changes.get("is_active") is False:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="You cannot deactivate yourself"
        )
    if user.id == admin.id and changes.get("role") == "user":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="You cannot demote yourself"
        )

    for field, value in changes.items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.post("/{user_id}/reset-password", response_model=ResetPasswordResponse)
def reset_password(user_id: int, _: AdminUser, db: DB) -> ResetPasswordResponse:
    user = _get_user_or_404(db, user_id)
    temp = generate_temp_password()
    user.hashed_password = hash_password(temp)
    user.must_change_password = True
    db.commit()
    # Returned exactly once; never stored in plaintext.
    return ResetPasswordResponse(temp_password=temp)
