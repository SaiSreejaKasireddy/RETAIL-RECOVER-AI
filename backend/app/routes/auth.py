from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.auth import User
from app.schemas.auth import LoginRequest, LoginResponse, RegisterRequest, UserRead
from app.services.auth_service import (
    DuplicateAccountError,
    InvalidCredentialsError,
    authenticate_user,
    register_customer,
)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
)
def register_endpoint(
    data: RegisterRequest, db: Session = Depends(get_db)
) -> UserRead:
    try:
        user = register_customer(db, data)
    except DuplicateAccountError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        ) from error
    return UserRead.from_user(user)


@router.post("/login", response_model=LoginResponse)
def login_endpoint(
    data: LoginRequest, db: Session = Depends(get_db)
) -> LoginResponse:
    try:
        user, token = authenticate_user(db, data)
    except InvalidCredentialsError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error
    return LoginResponse(access_token=token, user=UserRead.from_user(user))


@router.get("/me", response_model=UserRead)
def me_endpoint(user: User = Depends(get_current_user)) -> UserRead:
    return UserRead.from_user(user)
