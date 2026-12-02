from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from auth import create_token, get_current_user, hash_password, verify_password
from config import settings
from database import get_db
from limiter import limiter
from models import GenerationLog, InviteCode, User, current_iso_week, generate_api_token
from schemas import (
    GenerationLogResponse,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserDashboardResponse,
    UserResponse,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


def build_user_response(user: User, inviter_name: str | None = None, include_token: bool = False) -> UserResponse:
    return UserResponse(
        id=user.id,
        username=user.username,
        role=user.role,
        is_vip=bool(user.is_vip or user.role == "admin"),
        quota_daily=user.quota_daily,
        quota_used_today=user.quota_used_today,
        quota_reset_date=user.quota_reset_date,
        v5_quota_daily=user.v5_quota_daily,
        v5_used_today=user.v5_used_today,
        v5_quota_weekly=user.v5_quota_weekly,
        v5_used_week=user.v5_used_week,
        v5_reset_week=user.v5_reset_week,
        anlas_monthly=user.anlas_monthly,
        anlas_used_month=user.anlas_used_month,
        anlas_reset_month=user.anlas_reset_month,
        is_active=user.is_active,
        created_at=user.created_at,
        invited_by_username=inviter_name,
        api_token=user.api_token if include_token else None,
    )


async def resolve_inviter_name(db: AsyncSession, invited_by: int | None = None) -> str | None:
    if not invited_by:
        return None
    result = await db.execute(select(User).where(User.id == invited_by))
    inviter = result.scalar_one_or_none()
    return inviter.username if inviter else None


@router.post("/register", response_model=TokenResponse)
@limiter.limit("5/minute")
async def register(request: Request, req: RegisterRequest, db: AsyncSession = Depends(get_db)):
    if not req.agree_tos:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You must agree to the Terms of Service and Privacy Policy",
        )

    result = await db.execute(select(InviteCode).where(InviteCode.code == req.invite_code))
    invite = result.scalar_one_or_none()
    if not invite or invite.used_by is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or used invite code")

    result = await db.execute(select(User).where(User.username == req.username))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Username already taken")

    grants_vip = bool(invite.grants_vip)
    v5_daily = (
        invite.vip_v5_daily
        if invite.vip_v5_daily is not None
        else (settings.default_vip_v5_daily_quota if grants_vip else 0)
    )
    v5_weekly = (
        invite.vip_v5_weekly
        if invite.vip_v5_weekly is not None
        else (settings.default_vip_v5_weekly_quota if grants_vip else 0)
    )

    user = User(
        username=req.username,
        password_hash=hash_password(req.password),
        role="user",
        is_vip=grants_vip,
        quota_daily=settings.default_daily_quota,
        quota_used_today=0,
        quota_reset_date=date.today(),
        v5_quota_daily=v5_daily,
        v5_used_today=0,
        v5_quota_weekly=v5_weekly,
        v5_used_week=0,
        v5_reset_week=current_iso_week(),
        invited_by=invite.created_by,
        invite_code_used=req.invite_code,
        created_at=datetime.now(),
        is_active=True,
        agreed_tos=True,
        agreed_at=datetime.now(),
    )
    db.add(user)
    await db.flush()

    invite.used_by = user.id
    invite.used_at = datetime.now()
    await db.commit()

    token = create_token(user.id, user.role)
    return TokenResponse(access_token=token)


@router.post("/login", response_model=TokenResponse)
@limiter.limit("10/minute")
async def login(request: Request, req: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.username == req.username))
    user = result.scalar_one_or_none()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is disabled")

    token = create_token(user.id, user.role)
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserResponse)
async def me(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    inviter_name = await resolve_inviter_name(db, user.invited_by)
    return build_user_response(user, inviter_name, include_token=True)


@router.post("/regenerate-token")
async def regenerate_token(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    user.api_token = generate_api_token()
    await db.commit()
    return {"api_token": user.api_token}


@router.get("/dashboard", response_model=UserDashboardResponse)
async def dashboard(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    inviter_name = await resolve_inviter_name(db, user.invited_by)

    total = await db.execute(
        select(func.count(GenerationLog.id)).where(GenerationLog.user_id == user.id)
    )

    v5_total = await db.execute(
        select(func.count(GenerationLog.id)).where(
            GenerationLog.user_id == user.id,
            GenerationLog.is_v5 == True,
        )
    )

    today = date.today()
    today_start = datetime(today.year, today.month, today.day)
    today_count = await db.execute(
        select(func.count(GenerationLog.id)).where(
            GenerationLog.user_id == user.id,
            GenerationLog.created_at >= today_start,
        )
    )

    recent = await db.execute(
        select(GenerationLog)
        .where(GenerationLog.user_id == user.id)
        .order_by(GenerationLog.created_at.desc())
        .limit(30)
    )

    logs = [
        GenerationLogResponse(
            id=log.id,
            username=user.username,
            prompt=log.prompt,
            negative_prompt=log.negative_prompt,
            model=log.model,
            sampler=log.sampler,
            steps=log.steps,
            scale=log.scale,
            width=log.width,
            height=log.height,
            seed=log.seed,
            status=log.status,
            error_message=log.error_message,
            cost_anlas=log.cost_anlas,
            source=log.source or "web",
            endpoint=log.endpoint or "/api/generate",
            is_v5=bool(log.is_v5),
            created_at=log.created_at,
            completed_at=log.completed_at,
        )
        for log in recent.scalars().all()
    ]

    return UserDashboardResponse(
        user=build_user_response(user, inviter_name, include_token=True),
        total_generations=total.scalar() or 0,
        generations_today=today_count.scalar() or 0,
        v5_generations_total=v5_total.scalar() or 0,
        recent_logs=logs,
    )
