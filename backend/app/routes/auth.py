from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.security import get_current_user
from app.database import get_db
from app.models import User
from app.security import hash_password, verify_password, create_access_token, get_current_user, require_admin 

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/signup")
def signup(user_data: dict, db: Session = Depends(get_db)):
    name = user_data.get("name", "").strip()
    email = user_data.get("email", "").strip().lower()
    password = user_data.get("password", "")

    if not name or not email or not password:
        raise HTTPException(
            status_code=400,
            detail="Name, email and password are required"
        )

    if len(password) < 8:
        raise HTTPException(
            status_code=400,
            detail="Password must contain at least 8 characters"
        )

    existing_user = db.query(User).filter(User.email == email).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    new_user = User(
        name=name,
        email=email,
        hashed_password=hash_password(password),
        role="fan"
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    token = create_access_token({
        "sub": str(new_user.id),
        "role": new_user.role
    })

    return {
        "token": token,
        "user": {
            "id": new_user.id,
            "name": new_user.name,
            "email": new_user.email,
            "role": new_user.role
        }
    }


@router.post("/login")
def login(user_data: dict, db: Session = Depends(get_db)):
    email = user_data.get("email", "").strip().lower()
    password = user_data.get("password", "")

    user = db.query(User).filter(User.email == email).first()

    if not user or not verify_password(password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    token = create_access_token({
        "sub": str(user.id),
        "role": user.role
    })

    return {
        "token": token,
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "role": user.role
        }
    }
    
@router.get("/me")
def get_my_profile(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "name": current_user.name,
        "email": current_user.email,
        "role": current_user.role
    }

@router.get("/admin-check")
def admin_check(current_user: User = Depends(require_admin)):
    return {
        "message": "Admin access granted",
        "role": current_user.role
    }