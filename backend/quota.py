from dataclasses import dataclass
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from auth import can_use_v5, refresh_quotas
from config import settings
from models import User, current_iso_week

ALLOWED_MODEL_PREFIXES = (
    "nai-diffusion-3",
    "nai-diffusion-furry-3",
    "nai-diffusion-4",
    "nai-diffusion-5",
)


def is_v5_model(model: str) -> bool:
    return bool(model) and model.startswith("nai-diffusion-5")


def is_allowed_model(model: str) -> bool:
    return bool(model) and any(model.startswith(p) for p in ALLOWED_MODEL_PREFIXES)


@dataclass
class QuotaReservation:
    user_id: int
    free_delta: int = 0
    v5_delta: int = 0
    anlas_delta: int = 0

    @property
    def is_empty(self) -> bool:
        return self.free_delta == 0 and self.v5_delta == 0 and self.anlas_delta == 0


async def _global_v5_weekly_used(db: AsyncSession) -> int:
    week_now = current_iso_week()
    res = await db.execute(
        select(func.coalesce(func.sum(User.v5_used_week), 0)).where(
            User.role != "admin",
            User.v5_reset_week == week_now,
        )
    )
    return int(res.scalar() or 0)


async def evaluate_affordability(
    db: AsyncSession,
    user: User,
    *,
    model: str,
    cost_anlas: int,
    consume_free: bool = True,
) -> tuple[bool, Optional[str], int]:
    """Return (can_afford, reason, http_status_code) without mutating DB."""
    await refresh_quotas(user, db)

    if model and not is_allowed_model(model):
        return False, f"Model '{model}' is not supported by this proxy", status.HTTP_403_FORBIDDEN

    v5 = is_v5_model(model)
    is_admin = user.role == "admin"

    if v5 and not can_use_v5(user):
        return (
            False,
            "NAI Diffusion V5 requires a VIP account. Contact an admin for VIP access.",
            status.HTTP_403_FORBIDDEN,
        )

    if v5 and not is_admin:
        if user.v5_quota_daily <= 0 or user.v5_used_today >= user.v5_quota_daily:
            return (
                False,
                f"Daily VIP V5 quota exceeded ({user.v5_used_today}/{user.v5_quota_daily})",
                status.HTTP_429_TOO_MANY_REQUESTS,
            )
        if user.v5_quota_weekly > 0 and user.v5_used_week >= user.v5_quota_weekly:
            return (
                False,
                f"Weekly VIP V5 quota exceeded ({user.v5_used_week}/{user.v5_quota_weekly})",
                status.HTTP_429_TOO_MANY_REQUESTS,
            )
        if settings.global_v5_weekly_limit > 0:
            global_used = await _global_v5_weekly_used(db)
            if global_used >= settings.global_v5_weekly_limit:
                return (
                    False,
                    "Global weekly V5 pool has been reached; please try again next week or use V4.5",
                    status.HTTP_429_TOO_MANY_REQUESTS,
                )

    if cost_anlas > 0:
        if not is_admin:
            if user.anlas_monthly <= 0:
                return (
                    False,
                    f"This request costs {cost_anlas} Anlas, but Anlas generation is not enabled for this account",
                    status.HTTP_403_FORBIDDEN,
                )
            if user.anlas_used_month + cost_anlas > user.anlas_monthly:
                return (
                    False,
                    f"Monthly Anlas quota exceeded ({user.anlas_used_month}/{user.anlas_monthly}, need {cost_anlas})",
                    status.HTTP_429_TOO_MANY_REQUESTS,
                )
    elif not v5 and consume_free:
        if not is_admin and user.quota_used_today >= user.quota_daily:
            return (
                False,
                f"Daily free quota exceeded ({user.quota_used_today}/{user.quota_daily})",
                status.HTTP_429_TOO_MANY_REQUESTS,
            )

    return True, None, status.HTTP_200_OK


async def reserve_quota(
    db: AsyncSession,
    user: User,
    *,
    model: str,
    cost_anlas: int,
    consume_free: bool = True,
) -> QuotaReservation:
    ok, reason, code = await evaluate_affordability(
        db, user, model=model, cost_anlas=cost_anlas, consume_free=consume_free
    )
    if not ok:
        raise HTTPException(status_code=code, detail=reason)

    v5 = is_v5_model(model)
    res = QuotaReservation(user_id=user.id)

    if v5:
        user.v5_used_today += 1
        user.v5_used_week += 1
        res.v5_delta = 1

    if cost_anlas > 0:
        user.anlas_used_month += cost_anlas
        res.anlas_delta = cost_anlas
    elif not v5 and consume_free:
        user.quota_used_today += 1
        res.free_delta = 1

    await db.commit()
    return res


async def refund_quota(db: AsyncSession, reservation: Optional[QuotaReservation]) -> None:
    if not reservation or reservation.is_empty:
        return
    result = await db.execute(select(User).where(User.id == reservation.user_id))
    user = result.scalar_one_or_none()
    if not user:
        return
    if reservation.free_delta:
        user.quota_used_today = max(0, user.quota_used_today - reservation.free_delta)
    if reservation.v5_delta:
        user.v5_used_today = max(0, user.v5_used_today - reservation.v5_delta)
        user.v5_used_week = max(0, user.v5_used_week - reservation.v5_delta)
    if reservation.anlas_delta:
        user.anlas_used_month = max(0, user.anlas_used_month - reservation.anlas_delta)
    await db.commit()
