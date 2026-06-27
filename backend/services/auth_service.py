"""
Authentication service — handles user registration, login, and JWT token management.
Separates business logic from the API route layer.
"""
from __future__ import annotations

import logging
from datetime import timedelta
from typing import Optional

from jose import JWTError, jwt
from passlib.context import CryptContext

from backend.database.repositories.user_repository import UserRepository
from backend.utils.config import get_settings
from backend.utils.helpers import utcnow

logger = logging.getLogger(__name__)

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(plain: str) -> str:
    return _pwd_context.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    return _pwd_context.verify(plain, hashed)


def create_access_token(user_id: str, email: str) -> tuple[str, int]:
    """Create a signed JWT access token. Returns (token, expires_in_seconds)."""
    settings = get_settings()
    expires = timedelta(minutes=settings.jwt_access_token_expire_minutes)
    now = utcnow()
    payload = {
        "sub": user_id,
        "email": email,
        "iat": now,
        "exp": now + expires,
        "type": "access",
    }
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    return token, int(expires.total_seconds())


def create_refresh_token(user_id: str) -> str:
    settings = get_settings()
    expires = timedelta(days=settings.jwt_refresh_token_expire_days)
    now = utcnow()
    payload = {
        "sub": user_id,
        "iat": now,
        "exp": now + expires,
        "type": "refresh",
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> Optional[dict]:
    """Decode and validate a JWT. Returns payload dict or None if invalid."""
    try:
        settings = get_settings()
        return jwt.decode(
            token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm]
        )
    except JWTError as e:
        logger.debug("Token decode failed: %s", e)
        return None


class AuthService:
    def __init__(self, user_repo: UserRepository) -> None:
        self._repo = user_repo

    async def register(self, email: str, password: str, full_name: str) -> dict:
        existing = await self._repo.find_by_email(email)
        if existing:
            raise ValueError("An account with this email already exists")

        hashed = hash_password(password)
        user = await self._repo.create(email, hashed, full_name)
        return user

    async def login(self, email: str, password: str) -> dict:
        user = await self._repo.find_by_email(email)
        if not user or not verify_password(password, user["hashed_password"]):
            raise ValueError("Invalid email or password")
        if not user.get("is_active", True):
            raise ValueError("Account is disabled")

        user_id = str(user["_id"])
        access_token, expires_in = create_access_token(user_id, email)
        refresh_token = create_refresh_token(user_id)

        await self._repo.update_last_login(user_id)
        logger.info("User %s logged in", email)

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": expires_in,
        }

    async def get_current_user(self, token: str) -> Optional[dict]:
        payload = decode_token(token)
        if not payload or payload.get("type") != "access":
            return None
        user_id = payload.get("sub")
        if not user_id:
            return None
        return await self._repo.find_by_id(user_id)
