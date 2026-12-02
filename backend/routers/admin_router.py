import secrets
from datetime import datetime, date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from auth import refresh_quotas, require_admin
from database import get_db
from models import GenerationLog, InviteCode, User
from schemas import (
    AdminUserUpdate,
    GenerationLogResponse,
    InviteCodeCreate,
    InviteCodeResponse,
    StatsResponse,
    UserResponse,
)

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/users", response_model=list[UserResponse])
async def list_users(
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User).order_by(User.created_at.desc()))
    users = result.scalars().all()

    for u in users:
        await refresh_quotas(u, db)

    inviter_ids = {u.invited_by for u in users if u.invited_by}
    inviter_map = {}
    if inviter_ids:
        inv_result = await db.execute(select(User).where(User.id.in_(inviter_ids)))
        inviter_map = {u.id: u.username for u in inv_result.scalars().all()}

    return [
        UserResponse(
            id=u.id,
            username=u.username,
            role=u.role,
            quota_daily=u.quota_daily,
            quota_used_today=u.quota_used_today,
            quota_reset_date=u.quota_reset_date,
            anlas_monthly=u.anlas_monthly,
            anlas_used_month=u.anlas_used_month,
            anlas_reset_month=u.anlas_reset_month,
            is_active=u.is_active,
            created_at=u.created_at,
            invited_by_username=inviter_map.get(u.invited_by),
            api_token=u.api_token,
        )
        for u in users
    ]


@router.patch("/users/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: int,
    update: AdminUserUpdate,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    if update.quota_daily is not None:
        user.quota_daily = update.quota_daily
    if update.anlas_monthly is not None:
        user.anlas_monthly = update.anlas_monthly
    if update.is_active is not None:
        user.is_active = update.is_active
    if update.role is not None and update.role in ("user", "admin"):
        user.role = update.role

    await db.commit()
    await db.refresh(user)

    inviter_name = None
    if user.invited_by:
        inv_result = await db.execute(select(User).where(User.id == user.invited_by))
        inviter = inv_result.scalar_one_or_none()
        if inviter:
            inviter_name = inviter.username

    return UserResponse(
        id=user.id,
        username=user.username,
        role=user.role,
        quota_daily=user.quota_daily,
        quota_used_today=user.quota_used_today,
        quota_reset_date=user.quota_reset_date,
        anlas_monthly=user.anlas_monthly,
        anlas_used_month=user.anlas_used_month,
        anlas_reset_month=user.anlas_reset_month,
        is_active=user.is_active,
        created_at=user.created_at,
        invited_by_username=inviter_name,
        api_token=user.api_token,
    )


@router.post("/invite-codes", response_model=list[InviteCodeResponse])
async def create_invite_codes(
    req: InviteCodeCreate,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    codes = []
    for _ in range(req.count):
        code = InviteCode(
            code=secrets.token_urlsafe(6),
            created_by=admin.id,
            created_at=datetime.now(),
        )
        db.add(code)
        codes.append(code)

    await db.commit()

    return [
        InviteCodeResponse(
            id=c.id,
            code=c.code,
            created_by_username=admin.username,
            used_by_username=None,
            used_at=None,
            created_at=c.created_at,
        )
        for c in codes
    ]


@router.get("/invite-codes", response_model=list[InviteCodeResponse])
async def list_invite_codes(
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(InviteCode).order_by(InviteCode.created_at.desc()))
    codes = result.scalars().all()
    return [
        InviteCodeResponse(
            id=c.id,
            code=c.code,
            created_by_username=c.creator.username if c.creator else "unknown",
            used_by_username=c.consumer.username if c.consumer else None,
            used_at=c.used_at,
            created_at=c.created_at,
        )
        for c in codes
    ]


@router.get("/logs", response_model=list[GenerationLogResponse])
async def list_logs(
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=200),
    username: str = Query(None),
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    query = select(GenerationLog).order_by(GenerationLog.created_at.desc())

    if username:
        query = query.join(User).where(User.username.ilike(f"%{username}%"))

    query = query.offset((page - 1) * size).limit(size)
    result = await db.execute(query)
    logs = result.scalars().all()

    return [
        GenerationLogResponse(
            id=log.id,
            username=log.user.username if log.user else "unknown",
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
            created_at=log.created_at,
            completed_at=log.completed_at,
        )
        for log in logs
    ]


@router.get("/stats", response_model=StatsResponse)
async def get_stats(
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    total = await db.execute(select(func.count(User.id)))
    active = await db.execute(select(func.count(User.id)).where(User.is_active == True))

    today = date.today()
    today_start = datetime(today.year, today.month, today.day)
    gen_today = await db.execute(
        select(func.count(GenerationLog.id)).where(GenerationLog.created_at >= today_start)
    )

    from routers.generate_router import generation_queue

    return StatsResponse(
        total_users=total.scalar() or 0,
        active_users=active.scalar() or 0,
        generations_today=gen_today.scalar() or 0,
        queue_length=generation_queue.queue_length if generation_queue else 0,
    )
