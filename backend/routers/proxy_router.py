import asyncio
import json
import logging
from datetime import datetime
from typing import Optional

import httpx
from fastapi import APIRouter, HTTPException, Request, Response, status

from auth import resolve_user_from_token
from config import settings
from database import async_session
from models import GenerationLog
from nai_client import (
    estimate_proxy_augment_cost,
    estimate_proxy_generation_cost,
    estimate_proxy_upscale_cost,
)
from quota import QuotaReservation, is_allowed_model, is_v5_model, refund_quota, reserve_quota

logger = logging.getLogger(__name__)

router = APIRouter(tags=["proxy"])

NAI_IMAGE_BASE = "https://image.novelai.net"
NAI_API_BASE = "https://api.novelai.net"

PROXY_ROUTES = {
    "/ai/generate-image": NAI_IMAGE_BASE,
    "/ai/generate-image-stream": NAI_IMAGE_BASE,
    "/ai/generate-image/suggest-tags": NAI_IMAGE_BASE,
    "/ai/encode-vibe": NAI_IMAGE_BASE,
    "/ai/augment-image": NAI_IMAGE_BASE,
    "/ai/annotate-image": NAI_IMAGE_BASE,
    "/ai/classify": NAI_IMAGE_BASE,
    "/ai/upscale": NAI_IMAGE_BASE,
}

GENERATION_PATHS = {"/ai/generate-image", "/ai/generate-image-stream"}
SERIALIZED_PATHS = {
    "/ai/generate-image",
    "/ai/generate-image-stream",
    "/ai/encode-vibe",
    "/ai/augment-image",
    "/ai/upscale",
}
VIBE_ENCODE_ANLAS = 2

generation_queue = None


def set_queue(q):
    global generation_queue
    generation_queue = q


async def _log_proxy_request(
    *,
    user_id: int,
    endpoint: str,
    req_data: dict,
    status_str: str,
    cost_anlas: int,
    error_msg: Optional[str] = None,
) -> None:
    try:
        params = req_data.get("parameters") or {}
        raw_prompt = req_data.get("input", "")
        raw_neg = params.get("negative_prompt", "") if isinstance(params, dict) else ""
        model = req_data.get("model") or req_data.get("req_type") or endpoint.rsplit("/", 1)[-1]

        prompt_text = (raw_prompt[:2000] if raw_prompt else f"[{endpoint}]") if settings.log_prompts else "[redacted]"
        neg_text = (raw_neg[:1000] if raw_neg else None) if settings.log_prompts else None

        async with async_session() as db:
            log = GenerationLog(
                user_id=user_id,
                prompt=prompt_text,
                negative_prompt=neg_text,
                model=str(model)[:64],
                sampler=str(params.get("sampler", "-"))[:30] if isinstance(params, dict) else "-",
                steps=int(params.get("steps", 0)) if isinstance(params, dict) else 0,
                scale=float(params.get("scale", 0)) if isinstance(params, dict) else 0.0,
                width=int(params.get("width", req_data.get("width", 0))) if isinstance(params, dict) else int(req_data.get("width", 0)),
                height=int(params.get("height", req_data.get("height", 0))) if isinstance(params, dict) else int(req_data.get("height", 0)),
                seed=params.get("seed") if isinstance(params, dict) else None,
                status=status_str,
                error_message=error_msg[:500] if error_msg else None,
                cost_anlas=cost_anlas,
                source="proxy",
                endpoint=endpoint[:64],
                is_v5=is_v5_model(str(model)),
                created_at=datetime.now(),
                completed_at=datetime.now() if status_str in ("completed", "failed") else None,
            )
            db.add(log)
            await db.commit()
    except Exception as e:
        logger.warning("Failed to log proxy request: %s", e)


async def _do_refund(reservation: Optional[QuotaReservation]) -> None:
    if not reservation or reservation.is_empty:
        return
    try:
        async with async_session() as db:
            await refund_quota(db, reservation)
    except Exception as e:
        logger.error("Failed to refund proxy quota: %s", e)


@router.api_route("/ai/{path:path}", methods=["GET", "POST"])
async def proxy_nai(request: Request, path: str):
    full_path = f"/ai/{path}"
    matched_base = PROXY_ROUTES.get(full_path)
    if not matched_base:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unknown endpoint")

    auth_header = request.headers.get("authorization", "")
    if not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing token")
    raw_token = auth_header[7:]

    body = await request.body()
    req_data: dict = {}
    if body:
        try:
            parsed = json.loads(body)
            if isinstance(parsed, dict):
                req_data = parsed
        except Exception:
            req_data = {}

    cost_anlas = 0
    reservation: Optional[QuotaReservation] = None
    should_log = full_path != "/ai/generate-image/suggest-tags"

    async with async_session() as db:
        user = await resolve_user_from_token(raw_token, db)
        user_id = user.id
        username = user.username

        if full_path in GENERATION_PATHS:
            model_name = str(req_data.get("model", ""))
            if not is_allowed_model(model_name):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Model '{model_name}' is not allowed by this proxy.",
                )
            cost_anlas = estimate_proxy_generation_cost(req_data)
            reservation = await reserve_quota(
                db, user, model=model_name, cost_anlas=cost_anlas, consume_free=True
            )
        elif full_path == "/ai/encode-vibe":
            model_name = str(req_data.get("model", "nai-diffusion-4-5-full"))
            cost_anlas = VIBE_ENCODE_ANLAS
            reservation = await reserve_quota(
                db, user, model=model_name, cost_anlas=cost_anlas, consume_free=False
            )
        elif full_path == "/ai/augment-image":
            cost_anlas = estimate_proxy_augment_cost(req_data)
            reservation = await reserve_quota(
                db, user, model="", cost_anlas=cost_anlas, consume_free=True
            )
        elif full_path == "/ai/upscale":
            cost_anlas = estimate_proxy_upscale_cost(req_data)
            reservation = await reserve_quota(
                db, user, model="", cost_anlas=cost_anlas, consume_free=False
            )

    headers = {
        "Authorization": f"Bearer {settings.nai_api_token}",
        "Accept": request.headers.get("accept", "*/*"),
    }
    if request.method != "GET":
        headers["Content-Type"] = request.headers.get("content-type", "application/json")

    query_str = request.url.query
    target_url = f"{matched_base}{full_path}" + (f"?{query_str}" if query_str else "")
    logger.info(
        "Proxy %s %s -> %s (user=%s, est_anlas=%d)",
        request.method,
        full_path,
        target_url,
        username,
        cost_anlas,
    )

    async def _send_upstream() -> httpx.Response:
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.request(
                method=request.method,
                url=target_url,
                headers=headers,
                content=body if request.method != "GET" else None,
            )
            if resp.status_code == 429 and "concurrent" in resp.text.lower():
                logger.warning("Proxy hit upstream concurrency limit, retrying once in 4s")
                await asyncio.sleep(4)
                resp = await client.request(
                    method=request.method,
                    url=target_url,
                    headers=headers,
                    content=body if request.method != "GET" else None,
                )
            return resp

    try:
        if full_path in SERIALIZED_PATHS and generation_queue is not None:
            try:
                resp = await generation_queue.run_serial(_send_upstream)
            except ValueError as e:
                await _do_refund(reservation)
                raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(e))
        else:
            resp = await _send_upstream()

        ok = 200 <= resp.status_code < 300
        if not ok:
            await _do_refund(reservation)

        if should_log:
            await _log_proxy_request(
                user_id=user_id,
                endpoint=full_path,
                req_data=req_data,
                status_str="completed" if ok else "failed",
                cost_anlas=cost_anlas if ok else 0,
                error_msg=None if ok else f"HTTP {resp.status_code}: {resp.text[:300]}",
            )

        excluded_headers = {"content-encoding", "transfer-encoding", "connection", "content-length"}
        response_headers = {
            k: v for k, v in resp.headers.items() if k.lower() not in excluded_headers
        }

        return Response(
            content=resp.content,
            status_code=resp.status_code,
            headers=response_headers,
        )

    except HTTPException:
        raise
    except httpx.TimeoutException:
        await _do_refund(reservation)
        if should_log:
            await _log_proxy_request(
                user_id=user_id,
                endpoint=full_path,
                req_data=req_data,
                status_str="failed",
                cost_anlas=0,
                error_msg="NAI request timed out",
            )
        raise HTTPException(status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail="NAI request timed out")
    except Exception as e:
        logger.error("Proxy error: %s", e)
        await _do_refund(reservation)
        if should_log:
            await _log_proxy_request(
                user_id=user_id,
                endpoint=full_path,
                req_data=req_data,
                status_str="failed",
                cost_anlas=0,
                error_msg=str(e),
            )
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Proxy error")
