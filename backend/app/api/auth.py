from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import Optional

from app.database import get_db
from app.models.db_models import User
from app.auth import hash_password, verify_password, create_token, get_current_user, require_role, FOUNDER_EMAIL

router = APIRouter(prefix="/api/auth", tags=["Auth"])

KNOWN_PRODUCTS = {"tvvs", "edu", "ivas"}
VALID_ROLES = {"founder", "product_owner", "product_admin", "admin", "reviewer", "analyst", "client"}

# Which roles each actor is allowed to create
_CAN_CREATE: dict[str, set] = {
    "founder":       {"product_owner", "product_admin", "admin", "reviewer", "analyst", "client"},
    "product_owner": {"product_admin", "admin", "reviewer", "analyst", "client"},
    "product_admin": {"reviewer", "analyst", "client"},
    "admin":         {"reviewer", "analyst", "client"},
}


class UserCreate(BaseModel):
    email: str
    full_name: str
    password: str
    role: str = "analyst"
    product: Optional[str] = None
    client_org: Optional[str] = None


class UserResponse(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    product: Optional[str]
    client_org: Optional[str]
    is_active: bool

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


@router.post("/login", response_model=TokenResponse)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == form.username).first()
    if not user or not verify_password(form.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account disabled")
    # founder role is locked to one email — reject if someone else has been assigned it
    if user.role == "founder" and user.email != FOUNDER_EMAIL:
        raise HTTPException(status_code=403, detail="Account disabled")
    token = create_token({"sub": user.id, "role": user.role, "name": user.full_name})
    return {"access_token": token, "user": user}


@router.get("/me", response_model=UserResponse)
def me(current_user: User = Depends(get_current_user)):
    return current_user


@router.get("/users", response_model=list[UserResponse])
def list_users(current_user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    return db.query(User).all()


@router.post("/users", response_model=UserResponse)
def create_user(data: UserCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    # Must be logged in as founder, product_owner, product_admin, or admin
    allowed_to_create = _CAN_CREATE.get(current_user.role, set())
    if not allowed_to_create:
        raise HTTPException(403, "Your role cannot create users")

    if data.role not in VALID_ROLES:
        raise HTTPException(400, f"Invalid role. Must be one of: {', '.join(sorted(VALID_ROLES))}")

    # Only founder can create product_owner; nobody can create founder
    if data.role == "founder":
        raise HTTPException(400, "founder role cannot be assigned via API")
    if data.role not in allowed_to_create:
        raise HTTPException(403, f"Your role ('{current_user.role}') cannot create '{data.role}' users")

    # product_owner and product_admin require a valid product
    if data.role in {"product_owner", "product_admin"}:
        if not data.product or data.product not in KNOWN_PRODUCTS:
            raise HTTPException(400, f"product is required for this role. Must be one of: {', '.join(sorted(KNOWN_PRODUCTS))}")
        # product_owner and product_admin can only manage their own product
        if current_user.role in {"product_owner", "product_admin"} and data.product != current_user.product:
            raise HTTPException(403, f"You can only create users under your own product ({current_user.product})")
        # only one owner per product
        if data.role == "product_owner":
            existing = db.query(User).filter(User.role == "product_owner", User.product == data.product).first()
            if existing:
                raise HTTPException(400, f"Product '{data.product}' already has an owner ({existing.email}). Remove them first.")

    if data.role == "client" and not data.client_org:
        raise HTTPException(400, "client_org is required for client-role users")
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(400, "Email already registered")

    user = User(
        email=data.email,
        full_name=data.full_name,
        role=data.role,
        product=data.product,
        client_org=data.client_org,
        hashed_password=hash_password(data.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


class PasswordChange(BaseModel):
    current_password: str
    new_password: str


@router.post("/change-password")
def change_password(
    data: PasswordChange,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(data.current_password, current_user.hashed_password):
        raise HTTPException(400, "Current password is incorrect")
    if len(data.new_password) < 8:
        raise HTTPException(400, "New password must be at least 8 characters")
    current_user.hashed_password = hash_password(data.new_password)
    db.commit()
    return {"message": "Password changed successfully"}


@router.post("/google", response_model=TokenResponse)
def google_login(payload: dict, db: Session = Depends(get_db)):
    """Sign in with Google — verifies Google ID token, returns TVVS JWT."""
    from google.oauth2 import id_token
    from google.auth.transport import requests as google_requests
    from app.config import settings

    credential = payload.get("credential")
    if not credential:
        raise HTTPException(400, "Missing Google credential")

    try:
        info = id_token.verify_oauth2_token(
            credential,
            google_requests.Request(),
            settings.GOOGLE_OAUTH_CLIENT_ID,
        )
    except Exception:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid Google token")

    email = info.get("email", "").lower()
    if not info.get("email_verified"):
        raise HTTPException(401, "Google account email not verified")

    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(403, "No TVVS account found for this Google account")
    if not user.is_active:
        raise HTTPException(403, "Account disabled")

    token = create_token({"sub": user.id, "role": user.role, "name": user.full_name})
    return {"access_token": token, "user": user}


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(current_user: User = Depends(get_current_user)):
    """Issue a fresh token for an already-authenticated user."""
    token = create_token({"sub": current_user.id, "role": current_user.role, "name": current_user.full_name})
    return {"access_token": token, "user": current_user}


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    role: Optional[str] = None
    product: Optional[str] = None
    client_org: Optional[str] = None


@router.patch("/users/{user_id}", response_model=UserResponse)
def update_user(user_id: str, data: UserUpdate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if current_user.role not in {"founder", "product_owner", "product_admin", "admin"}:
        raise HTTPException(403, "Not authorized to update users")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(404, "User not found")
    if user.role == "founder":
        raise HTTPException(403, "Founder account cannot be modified via API")
    if data.full_name is not None:
        user.full_name = data.full_name
    if data.role is not None:
        if data.role in {"founder", "product_owner"}:
            raise HTTPException(400, "Cannot reassign to founder or product_owner via update — use user creation")
        if data.role not in VALID_ROLES:
            raise HTTPException(400, f"Invalid role. Must be one of: {', '.join(sorted(VALID_ROLES))}")
        user.role = data.role
    if data.product is not None:
        user.product = data.product
    if data.client_org is not None:
        user.client_org = data.client_org
    db.commit()
    db.refresh(user)
    return user


@router.patch("/users/{user_id}/toggle")
def toggle_user(user_id: str, current_user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(404, "User not found")
    user.is_active = not user.is_active
    db.commit()
    return {"id": user.id, "is_active": user.is_active}
