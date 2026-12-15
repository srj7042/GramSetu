from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.rate_limit import auth_rate_limit_dependency
from app.core.security import (
    clear_auth_cookies,
    create_access_token,
    hash_password,
    set_auth_cookies,
    verify_password,
)
from app.models import FarmerProfile, User
from app.modules.authentication.dependencies import get_current_user
from app.modules.authentication.schemas import (
    AuthUserResponse,
    LoginRequest,
    RegisterRequest,
)

router = APIRouter(prefix="/auth", tags=["authentication"])


def _build_user_response(user: User, profile: FarmerProfile | None) -> AuthUserResponse:
    return AuthUserResponse(
        id=user.id,
        phone=user.phone,
        email=user.email,
        role=user.role,
        is_demo=user.is_demo,
        farmer_profile_id=profile.id if profile else None,
        preferred_language=profile.preferred_language if profile else None,
        full_name=profile.full_name if profile else None,
        onboarding_completed=profile.onboarding_completed if profile else False,
    )


@router.post(
    "/register",
    response_model=AuthUserResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(auth_rate_limit_dependency)],
)
def register(payload: RegisterRequest, response: Response, db: Session = Depends(get_db)):
    filters = []
    if payload.phone:
        filters.append(User.phone == payload.phone.strip())
    if payload.email:
        filters.append(User.email == payload.email.strip().lower())

    if filters and db.query(User).filter(or_(*filters)).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this phone or email already exists.",
        )

    user = User(
        phone=payload.phone.strip() if payload.phone else None,
        email=payload.email.strip().lower() if payload.email else None,
        password_hash=hash_password(payload.password),
        role="farmer",
        is_demo=False,
    )
    db.add(user)
    db.flush()

    profile = FarmerProfile(
        user_id=user.id,
        full_name=payload.full_name.strip(),
        preferred_language=payload.preferred_language,
        onboarding_completed=False,
    )
    db.add(profile)
    db.commit()
    db.refresh(user)
    db.refresh(profile)

    token = create_access_token(str(user.id), user.role)
    set_auth_cookies(response, token)
    return _build_user_response(user, profile)


@router.post(
    "/login",
    response_model=AuthUserResponse,
    dependencies=[Depends(auth_rate_limit_dependency)],
)
def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)):
    ident = payload.identifier.strip()
    user = (
        db.query(User)
        .filter(or_(User.phone == ident, User.email == ident.lower()))
        .first()
    )
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive.",
        )

    profile = db.query(FarmerProfile).filter(FarmerProfile.user_id == user.id).first()
    token = create_access_token(str(user.id), user.role)
    set_auth_cookies(response, token)
    return _build_user_response(user, profile)


@router.post("/logout")
def logout(response: Response):
    clear_auth_cookies(response)
    return {"status": "logged_out"}


@router.get("/me", response_model=AuthUserResponse)
def me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(FarmerProfile).filter(FarmerProfile.user_id == current_user.id).first()
    return _build_user_response(current_user, profile)
