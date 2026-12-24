"""Authentication and account profile endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_optional_current_user
from app.core.config import Settings, get_settings
from app.core.rate_limit import check_rate_limit
from app.core.security import clear_auth_cookies, set_auth_cookies
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import (
    AuthResponse,
    ChangePasswordRequest,
    LoginRequest,
    OnboardingActionRequest,
    RegisterRequest,
    UpdateProfileRequest,
    UserResponse,
)
from app.schemas.common import MessageResponse
from app.services import auth_service, automation_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthResponse:
    check_rate_limit(request, bucket="auth_register", max_requests=10, window_seconds=300)
    user, access_token, raw_refresh, expires_in = auth_service.register_user(
        db,
        payload=payload,
        settings=settings,
        user_agent=request.headers.get("user-agent"),
    )
    set_auth_cookies(
        response, access_token=access_token, refresh_token=raw_refresh, settings=settings
    )
    return AuthResponse(
        user=UserResponse.model_validate(user),
        access_token=access_token,
        expires_in=expires_in,
    )


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthResponse:
    check_rate_limit(request, bucket="auth_login", max_requests=15, window_seconds=300)
    user, access_token, raw_refresh, expires_in = auth_service.authenticate_user(
        db,
        payload=payload,
        settings=settings,
        user_agent=request.headers.get("user-agent"),
    )
    set_auth_cookies(
        response, access_token=access_token, refresh_token=raw_refresh, settings=settings
    )
    return AuthResponse(
        user=UserResponse.model_validate(user),
        access_token=access_token,
        expires_in=expires_in,
    )


@router.post("/refresh", response_model=AuthResponse)
def refresh(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> AuthResponse:
    raw_refresh = request.cookies.get(settings.refresh_cookie_name)
    try:
        user, access_token, new_refresh, expires_in = auth_service.rotate_refresh_session(
            db,
            raw_refresh_token=raw_refresh,
            settings=settings,
            user_agent=request.headers.get("user-agent"),
        )
    except Exception:
        clear_auth_cookies(response, settings)
        raise

    set_auth_cookies(
        response, access_token=access_token, refresh_token=new_refresh, settings=settings
    )
    return AuthResponse(
        user=UserResponse.model_validate(user),
        access_token=access_token,
        expires_in=expires_in,
    )


@router.post("/logout", response_model=MessageResponse)
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    actor: User | None = Depends(get_optional_current_user),
) -> MessageResponse:
    raw_refresh = request.cookies.get(settings.refresh_cookie_name)
    auth_service.logout_session(db, raw_refresh_token=raw_refresh, actor=actor)
    clear_auth_cookies(response, settings)
    return MessageResponse(message="You have been signed out safely.")


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(current_user)


@router.patch("/me", response_model=UserResponse)
def update_me(
    payload: UpdateProfileRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    user = auth_service.update_user_profile(db, user=current_user, payload=payload)
    return UserResponse.model_validate(user)


@router.post("/onboarding", response_model=UserResponse)
def update_onboarding(
    payload: OnboardingActionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    user = automation_service.update_onboarding_state(db, user=current_user, action=payload.action)
    return UserResponse.model_validate(user)


@router.post("/change-password", response_model=MessageResponse)
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    current_user: User = Depends(get_current_user),
) -> MessageResponse:
    check_rate_limit(request, bucket="auth_password", max_requests=8, window_seconds=300)
    access_token, raw_refresh, _expires_in = auth_service.change_user_password(
        db,
        user=current_user,
        payload=payload,
        settings=settings,
        user_agent=request.headers.get("user-agent"),
    )
    set_auth_cookies(
        response, access_token=access_token, refresh_token=raw_refresh, settings=settings
    )
    return MessageResponse(
        message="Your password was updated and all other sessions were signed out."
    )
