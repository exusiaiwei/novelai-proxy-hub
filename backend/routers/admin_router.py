import logging
import secrets
from datetime import date, datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from auth import refresh_quotas, require_admin
from config import settings
from database import get_db
from models import GenerationLog, InviteCode, User
from routers.auth_router import build_user_response
from schemas import (
    AdminUserUpdate,
    GenerationLogResponse,
    InviteCodeCreate,
    InviteCodeResponse,
    StatsResponse,
    UpstreamStatusResponse,
    UserResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/admin", tags=["admin"])

nai_client = None


def set_nai_client(client):
    global nai_client
    nai_client = client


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

    return [build_user_response(u, inviter_map.get(u.invited_by), include_token=True) for u in users]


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

    await refresh_quotas(user, db)

    if update.quota_daily is not None:
        user.quota_daily = update.quota_daily

    if update.is_vip is not None:
        was_vip = bool(user.is_vip)
        user.is_vip = update.is_vip
        # Auto-initialize sensible default V5 quotas when promoting a user to VIP
        if update.is_vip and not was_vip:
            if update.v5_quota_daily is None and user.v5_quota_daily == 0:
                user.v5_quota_daily = settings.default_vip_v5_daily_quota
            if update.v5_quota_weekly is None and user.v5_quota_weekly == 0:
                user.v5_quota_weekly = settings.default_vip_v5_weekly_quota

    if update.v5_quota_daily is not None:
        user.v5_quota_daily = update.v5_quota_daily
    if update.v5_quota_weekly is not None:
        user.v5_quota_weekly = update.v5_quota_weekly
    if update.anlas_monthly is not None:
        user.anlas_monthly = update.anlas_monthly
    if update.is_active is not None:
        user.is_active = update.is_active
    if update.role is not None and update.role in ("user", "admin"):
        user.role = update.role
        if update.role == "admin":
            user.is_vip = True

    await db.commit()
    await db.refresh(user)

    inviter_name = None
    if user.invited_by:
        inv_result = await db.execute(select(User).where(User.id == user.invited_by))
        inviter = inv_result.scalar_one_or_none()
        if inviter:
            inviter_name = inviter.username

    return build_user_response(user, inviter_name, include_token=True)


@router.post("/invite-codes", response_model=list[InviteCodeResponse])
async def create_invite_codes(
    req: InviteCodeCreate,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    codes = []
    for _ in range(req.count):
        prefix = "VIP-" if req.grants_vip else ""
        raw = secrets.token_urlsafe(6)
        code = InviteCode(
            code=f"{prefix}{raw}"[:20],
            created_by=admin.id,
            created_at=datetime.now(),
            grants_vip=req.grants_vip,
            vip_v5_daily=req.vip_v5_daily if req.grants_vip else None,
            vip_v5_weekly=req.vip_v5_weekly if req.grants_vip else None,
            note=req.note.strip() if req.note else None,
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
            grants_vip=bool(c.grants_vip),
            vip_v5_daily=c.vip_v5_daily,
            vip_v5_weekly=c.vip_v5_weekly,
            note=c.note,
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
            grants_vip=bool(c.grants_vip),
            vip_v5_daily=c.vip_v5_daily,
            vip_v5_weekly=c.vip_v5_weekly,
            note=c.note,
        )
        for c in codes
    ]


@router.delete("/invite-codes/{code_id}")
async def delete_invite_code(
    code_id: int,
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(InviteCode).where(InviteCode.id == code_id))
    code = result.scalar_one_or_none()
    if not code:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invite code not found")
    if code.used_by is not None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot delete used invite code")
    await db.delete(code)
    await db.commit()
    return {"detail": "Deleted"}


@router.get("/logs", response_model=list[GenerationLogResponse])
async def list_logs(
    page: int = Query(1, ge=1),
    size: int = Query(50, ge=1, le=200),
    username: Optional[str] = Query(None),
    source: Optional[str] = Query(None),
    v5_only: bool = Query(False),
    _: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    query = select(GenerationLog).order_by(GenerationLog.created_at.desc())

    if username:
        query = query.join(User).where(User.username.ilike(f"%{username}%"))
    if source in ("web", "proxy"):
        query = query.where(GenerationLog.source == source)
    if v5_only:
        query = query.where(GenerationLog.is_v5 == True)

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
            source=log.source or "web",
            endpoint=log.endpoint or "/api/generate",
            is_v5=bool(log.is_v5),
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
    vips = await db.execute(
        select(func.count(User.id)).where((User.is_vip == True) | (User.role == "admin"))
    )

    today = date.today()
    today_start = datetime(today.year, today.month, today.day)
    monday = today - timedelta(days=today.weekday())
    week_start = datetime(monday.year, monday.month, monday.day)

    gen_today = await db.execute(
        select(func.count(GenerationLog.id)).where(GenerationLog.created_at >= today_start)
    )
    v5_today = await db.execute(
        select(func.count(GenerationLog.id)).where(
            GenerationLog.created_at >= today_start,
            GenerationLog.is_v5 == True,
            GenerationLog.status == "completed",
        )
    )
    v5_week = await db.execute(
        select(func.count(GenerationLog.id)).where(
            GenerationLog.created_at >= week_start,
            GenerationLog.is_v5 == True,
            GenerationLog.status == "completed",
        )
    )

    from routers.generate_router import generation_queue

    return StatsResponse(
        total_users=total.scalar() or 0,
        active_users=active.scalar() or 0,
        vip_users=vips.scalar() or 0,
        generations_today=gen_today.scalar() or 0,
        v5_generations_today=v5_today.scalar() or 0,
        v5_generations_week=v5_week.scalar() or 0,
        queue_length=generation_queue.queue_length if generation_queue else 0,
    )


@router.get("/upstream-status", response_model=UpstreamStatusResponse)
async def get_upstream_status(
    refresh: bool = Query(False),
    _: User = Depends(require_admin),
):
    if not nai_client:
        return UpstreamStatusResponse(available=False, error="NAI client not initialized")
    try:
        data = await nai_client.get_upstream_subscription(force_refresh=refresh)
        return UpstreamStatusResponse(**data)
    except Exception as e:
        logger.warning("Failed to fetch upstream NAI subscription: %s", e)
        return UpstreamStatusResponse(available=False, error=str(e))
