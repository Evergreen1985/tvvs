from datetime import datetime, timedelta
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models.db_models import User

pwd_context = CryptContext(schemes=["sha256_crypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_token(data: dict, expires_minutes: int = 60 * 8) -> str:
    payload = data.copy()
    payload["exp"] = datetime.utcnow() + timedelta(minutes=expires_minutes)
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_token(token: str) -> dict:
    return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    creds_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_token(token)
        user_id: str = payload.get("sub")
        if not user_id:
            raise creds_error
    except JWTError:
        raise creds_error

    user = db.query(User).filter(User.id == user_id).first()
    if not user or not user.is_active:
        raise creds_error
    return user


FOUNDER_EMAIL = "gowrisainath@intelliverify.ai"


def require_role(*roles: str):
    def checker(current_user: User = Depends(get_current_user)):
        # founder has full access everywhere admin is accepted
        effective_roles = set(roles) | ({"admin"} if "admin" in roles else set())
        if current_user.role == "founder" and "admin" in effective_roles:
            return current_user
        if current_user.role not in roles and current_user.role != "founder":
            raise HTTPException(status_code=403, detail=f"Role '{current_user.role}' not allowed here")
        return current_user
    return checker
