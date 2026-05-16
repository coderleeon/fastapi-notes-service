from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import EmailAlreadyRegisteredError, InvalidCredentialsError
from app.core.security import create_access_token, hash_password, verify_password
from app.core.config import settings
from app.models.user import User
from app.repositories.user_repo import UserRepository
from app.schemas.user import RegisterResponse, TokenResponse, UserCreate, UserRead


class AuthService:
    """
    Handles all authentication business logic.

    Design: The service owns the transaction (commits via session).
    The repository only flushes so this layer controls atomicity.
    """

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.user_repo = UserRepository(session)

    async def register(self, payload: UserCreate) -> RegisterResponse:
        """
        Register a new user.

        Raises:
            EmailAlreadyRegisteredError: if the email is already taken.
        """
        if await self.user_repo.email_exists(payload.email):
            raise EmailAlreadyRegisteredError()

        hashed = hash_password(payload.password)
        user = await self.user_repo.create_user(
            email=payload.email,
            hashed_password=hashed,
            full_name=payload.full_name,
        )
        await self.session.commit()
        await self.session.refresh(user)

        token = create_access_token(subject=str(user.id))
        return RegisterResponse(
            user=UserRead.model_validate(user),
            access_token=token,
            token_type="bearer",
        )

    async def login(self, email: str, password: str) -> TokenResponse:
        """
        Authenticate a user and return a JWT.

        Raises:
            InvalidCredentialsError: if email not found OR password wrong.
            (Same error for both — prevents email enumeration attacks)
        """
        user = await self.user_repo.get_by_email(email)
        if user is None or not verify_password(password, user.hashed_password):
            raise InvalidCredentialsError()

        token = create_access_token(subject=str(user.id))
        return TokenResponse(
            access_token=token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        )

    async def get_current_user_by_id(self, user_id: str) -> User:
        """
        Resolve a user from a validated JWT subject claim.

        Called from the auth dependency (deps.py).
        """
        from uuid import UUID
        from app.core.exceptions import InvalidTokenError
        try:
            uid = UUID(user_id)
        except ValueError:
            raise InvalidTokenError()

        user = await self.user_repo.get_by_id(uid)
        if user is None or not user.is_active:
            raise InvalidTokenError()
        return user
