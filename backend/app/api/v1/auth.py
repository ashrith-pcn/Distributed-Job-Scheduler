from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.models.schema import User, Organization, OrganizationMember, UserRole
from app.schemas.schemas import UserRegister, UserLogin, UserResponse, Token
from app.core.security import verify_password, get_password_hash, create_access_token
from app.core.rbac import get_current_user

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
def register_user(user_in: UserRegister, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == user_in.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email already exists."
        )

    user = User(
        email=user_in.email,
        password_hash=get_password_hash(user_in.password),
        full_name=user_in.full_name,
        role=user_in.role or UserRole.MEMBER
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # Ensure default organization for new user
    org = Organization(name=f"{user.full_name}'s Organization")
    db.add(org)
    db.commit()
    db.refresh(org)

    mem = OrganizationMember(user_id=user.id, organization_id=org.id, role=user.role)
    db.add(mem)
    db.commit()

    token_str = create_access_token(subject=user.id, role=user.role.value)
    return Token(access_token=token_str, user=UserResponse.model_validate(user))

@router.post("/login", response_model=Token)
def login_user(login_in: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == login_in.email).first()
    if not user or not verify_password(login_in.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password."
        )

    token_str = create_access_token(subject=user.id, role=user.role.value)
    return Token(access_token=token_str, user=UserResponse.model_validate(user))

@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user
