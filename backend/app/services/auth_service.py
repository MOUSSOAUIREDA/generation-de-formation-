
from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.auth import UserCreate
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
)


def register_user(db: Session, user_data: UserCreate) -> User:
    email = str(user_data.email).lower()

    existing_user = db.query(User).filter(
        User.email == email
    ).first()

    if existing_user:
        raise ValueError("Cette adresse email est déjà utilisée.")

    new_user = User(
        first_name=user_data.first_name,
        last_name=user_data.last_name,
        email=email,
        password_hash=hash_password(user_data.password),
        is_active=True,
        is_platform_admin=False,
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user


def login_user(db: Session, email: str, password: str):
    user = db.query(User).filter(
        User.email == email.lower()
    ).first()

    if not user:
        return None

    if not verify_password(password, user.password_hash):
        return None

    if not user.is_active:
        return None

    return {
        "access_token": create_access_token(str(user.id)),
        "token_type": "bearer",
    }
