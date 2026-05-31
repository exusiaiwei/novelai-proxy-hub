import logging
from datetime import datetime

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from jose import JWTError, jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from database import get_db, async_session
from models import GenerationLog, User

logger = logging.getLogger(__name__)

router = APIRouter(tags=["proxy"])

NAI_IMAGE_BASE = "https://image.novelai.net"
NAI_API_BASE = "https://api.novelai.net"

PROXY_ROUTES = {
    "/ai/generate-image": NAI_IMAGE_BASE,
    "/ai/generate-image-stream": NAI_IMAGE_BASE,
    "/ai/encode-vibe": NAI_IMAGE_BASE,
    "/ai/augment-image": NAI_IMAGE_BASE,
    "/ai/annotate-image": NAI_IMAGE_BASE,
    "/ai/classify": NAI_IMAGE_BASE,
    "/ai/upscale": NAI_IMAGE_BASE,
}

GENERATION_PATHS = {"/ai/generate-image", "/ai/generate-image-stream"}


async def get_proxy_user(request: Request, db: AsyncSession) -> User:
    auth = request.headers.get("authorization", "")
    if not auth.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing token")

    token = auth[7:]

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

    from datetime import date
    today = date.today()
    if user.quota_reset_date < today:
        user.quota_used_today = 0
        user.quota_reset_date = today
        await db.commit()

    return user


async def log_proxy_request(user_id: int, path: str, body: bytes, status_str: str):
    try:
        import json
        data = json.loads(body) if body else {}
        prompt = data.get("input", "")
        params = data.get("parameters", {})
        async with async_session() as db:
            log = GenerationLog(
                user_id=user_id,
                prompt=prompt[:2000] if prompt else "",
                negative_prompt=params.get("negative_prompt", "")[:1000] if params.get("negative_prompt") else None,
                model=data.get("model", "unknown"),
                sampler=params.get("sampler", "unknown"),
                steps=params.get("steps", 0),
                scale=params.get("scale", 0),
                width=params.get("width", 0),
                height=params.get("height", 0),
                seed=params.get("seed"),
                status=status_str,
                cost_anlas=0,
                created_at=datetime.now(),
                completed_at=datetime.now() if status_str in ("completed", "failed") else None,
            )
            db.add(log)
            await db.commit()
    except Exception as e:
        logger.warning("Failed to log proxy request: %s", e)


@router.api_route("/ai/{path:path}", methods=["GET", "POST"])
async def proxy_nai(request: Request, path: str):
    full_path = f"/ai/{path}"

    matched_base = None
    for route_path, base_url in PROXY_ROUTES.items():
        if full_path == route_path:
            matched_base = base_url
            break

    if not matched_base:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unknown endpoint")

    async with async_session() as db:
        user = await get_proxy_user(request, db)

        is_generation = full_path in GENERATION_PATHS
        if is_generation:
            if user.quota_used_today >= user.quota_daily:
                raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Daily quota exceeded")
            user.quota_used_today += 1
            await db.commit()

    body = await request.body()

    headers = {
        "Authorization": f"Bearer {settings.nai_api_token}",
        "Content-Type": request.headers.get("content-type", "application/json"),
        "Accept": request.headers.get("accept", "*/*"),
    }

    target_url = f"{matched_base}{full_path}"
    logger.info("Proxy %s %s -> %s (user=%s)", request.method, full_path, target_url, user.username)

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.request(
                method=request.method,
                url=target_url,
                headers=headers,
                content=body,
            )

        if is_generation:
            status_str = "completed" if resp.status_code == 200 else "failed"
            await log_proxy_request(user.id, full_path, body, status_str)

        excluded_headers = {"content-encoding", "transfer-encoding", "connection"}
        response_headers = {
            k: v for k, v in resp.headers.items() if k.lower() not in excluded_headers
        }

        return Response(
            content=resp.content,
            status_code=resp.status_code,
            headers=response_headers,
        )

    except httpx.TimeoutException:
        if is_generation:
            await log_proxy_request(user.id, full_path, body, "failed")
        raise HTTPException(status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail="NAI request timed out")
    except Exception as e:
        logger.error("Proxy error: %s", e)
        if is_generation:
            await log_proxy_request(user.id, full_path, body, "failed")
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Proxy error")
