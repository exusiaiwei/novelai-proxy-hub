from datetime import date, datetime, timedelta

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from database import get_db
from models import User, current_iso_week

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_token(user_id: int, role: str) -> str:
    expire = datetime.now() + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {"sub": str(user_id), "role": role, "exp": expire}
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def can_use_v5(user: User) -> bool:
    return user.role == "admin" or bool(user.is_vip)


async def refresh_quotas(user: User, db: AsyncSession) -> None:
    changed = False
    today = date.today()
    current_month = today.strftime("%Y-%m")
    week_now = current_iso_week(today)

    if user.quota_reset_date < today:
        user.quota_used_today = 0
        user.v5_used_today = 0
        user.quota_reset_date = today
        changed = True

    if not user.v5_reset_week or user.v5_reset_week != week_now:
        user.v5_used_week = 0
        user.v5_reset_week = week_now
        changed = True

    if not user.anlas_reset_month or user.anlas_reset_month < current_month:
        user.anlas_used_month = 0
        user.anlas_reset_month = current_month
        changed = True

    if changed:
        await db.commit()


async def resolve_user_from_token(token: str, db: AsyncSession) -> User:
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing token")

    if token.startswith("nsk-"):
        result = await db.execute(select(User).where(User.api_token == token))
        user = result.scalar_one_or_none()
    else:
        try:
            payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
            user_id = int(payload.get("sub", 0))
        except (JWTError, ValueError):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
        result = await db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()

    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")

    await refresh_quotas(user, db)
    return user


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> User:
    return await resolve_user_from_token(credentials.credentials, db)


async def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return user
