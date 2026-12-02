import asyncio
import base64
import json
import logging

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, status
from sqlalchemy.ext.asyncio import AsyncSession

from auth import can_use_v5, get_current_user, resolve_user_from_token
from database import async_session, get_db
from models import User
from nai_client import (
    MODELS,
    decode_base64_image,
    estimate_lightweight_cost,
    estimate_web_cost,
    normalize_model,
)
from quota import evaluate_affordability, is_v5_model, refund_quota, reserve_quota
from schemas import (
    CostEstimateResponse,
    EstimateRequest,
    GenerateRequest,
    GenerateResponse,
    TaskStatusResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/generate", tags=["generate"])

generation_queue = None


def set_queue(q):
    global generation_queue
    generation_queue = q


@router.post("/estimate", response_model=CostEstimateResponse)
async def estimate_generation(
    req: EstimateRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    model = normalize_model(req.model)
    if req.width % 64 != 0 or req.height % 64 != 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Dimensions must be multiples of 64")

    cost = estimate_lightweight_cost(
        model=model,
        width=req.width,
        height=req.height,
        steps=req.steps,
        n_samples=req.n_samples,
        has_i2i=req.has_i2i,
        i2i_strength=req.i2i_strength,
        vibe_count=req.vibe_count,
        char_ref_count=req.char_ref_count,
    )
    v5 = is_v5_model(model)
    ok, reason, _ = await evaluate_affordability(db, user, model=model, cost_anlas=cost)
    return CostEstimateResponse(
        cost_anlas=cost,
        is_v5=v5,
        requires_vip=v5 and not can_use_v5(user),
        opus_free=(cost == 0),
        can_afford=ok,
        reason=reason,
    )


@router.post("", response_model=GenerateResponse)
async def submit_generation(
    req: GenerateRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if req.width % 64 != 0 or req.height % 64 != 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Dimensions must be multiples of 64")

    if req.width * req.height > 1600 * 1600:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Total pixel count too large")

    model = normalize_model(req.model)
    if model not in MODELS:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported model")

    # Validate uploaded base64 images early before reserving quota
    try:
        if req.i2i:
            decode_base64_image(req.i2i.image_base64)
        for vb in req.vibe_transfers or []:
            decode_base64_image(vb.image_base64)
        for cr in req.character_references or []:
            decode_base64_image(cr.image_base64)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    params = {
        "prompt": req.prompt,
        "negative_prompt": req.negative_prompt,
        "model": model,
        "sampler": req.sampler,
        "noise_schedule": req.noise_schedule,
        "steps": req.steps,
        "scale": req.scale,
        "cfg_rescale": req.cfg_rescale,
        "variety_boost": req.variety_boost,
        "width": req.width,
        "height": req.height,
        "seed": req.seed,
        "n_samples": req.n_samples,
        "quality_toggle": req.quality_toggle,
        "uc_preset": req.uc_preset,
        "straight_alpha": req.straight_alpha,
        "character_prompts": [c.model_dump() for c in req.character_prompts] if req.character_prompts else None,
        "i2i": req.i2i.model_dump() if req.i2i else None,
        "vibe_transfers": [v.model_dump() for v in req.vibe_transfers] if req.vibe_transfers else None,
        "character_references": [r.model_dump() for r in req.character_references] if req.character_references else None,
    }

    cost_anlas = estimate_web_cost(params)
    reservation = await reserve_quota(db, user, model=model, cost_anlas=cost_anlas)

    try:
        task = await generation_queue.submit(user.id, params, reservation=reservation)
    except ValueError as e:
        await refund_quota(db, reservation)
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(e))

    return GenerateResponse(
        task_id=task.task_id,
        position=task.position,
        estimated_wait=task.position * generation_queue._avg_time,
        cost_anlas=cost_anlas,
        is_v5=is_v5_model(model),
    )


@router.get("/status/{task_id}", response_model=TaskStatusResponse)
async def get_status(task_id: str, user: User = Depends(get_current_user)):
    task = generation_queue.get_task(task_id)
    if not task or task.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    return TaskStatusResponse(
        task_id=task.task_id,
        status=task.status,
        position=task.position,
        estimated_wait=task.position * generation_queue._avg_time,
        error=task.error,
    )


@router.delete("/{task_id}")
async def cancel_task(task_id: str, user: User = Depends(get_current_user)):
    cancelled = await generation_queue.cancel(task_id, user.id)
    if not cancelled:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot cancel this task")
    return {"detail": "Cancelled"}


def _encode_task_result(task) -> dict:
    imgs = task.images if task.images else ([task.result] if task.result else [])
    encoded_list = [base64.b64encode(b).decode("ascii") for b in imgs]
    return {
        "type": "result",
        "status": "completed",
        "image": encoded_list[0] if encoded_list else "",
        "images": encoded_list,
        "seed": task.seed,
        "cost_anlas": task.cost_anlas,
    }


@router.websocket("/ws/{task_id}")
async def websocket_queue(websocket: WebSocket, task_id: str):
    token = websocket.query_params.get("token")
    await websocket.accept()

    if not token:
        try:
            raw_auth = await asyncio.wait_for(websocket.receive_text(), timeout=10)
            auth_payload = json.loads(raw_auth)
            if auth_payload.get("type") == "auth":
                token = auth_payload.get("token")
        except Exception:
            await websocket.close(code=4001, reason="Missing token")
            return

    try:
        async with async_session() as db:
            user = await resolve_user_from_token(token or "", db)
    except HTTPException:
        await websocket.close(code=4001, reason="Invalid token")
        return

    task = generation_queue.get_task(task_id)
    if not task or task.user_id != user.id:
        await websocket.close(code=4004, reason="Task not found")
        return

    sub_queue = generation_queue.subscribe(task_id)

    try:
        if task.status == "completed" and (task.images or task.result):
            await websocket.send_text(json.dumps(_encode_task_result(task)))
            return

        if task.status == "failed":
            await websocket.send_text(
                json.dumps({"type": "error", "status": "failed", "error": task.error})
            )
            return

        if task.status == "cancelled":
            await websocket.send_text(json.dumps({"type": "cancelled", "status": "cancelled"}))
            return

        await websocket.send_text(
            json.dumps(
                {
                    "type": "queue_update",
                    "status": task.status,
                    "position": task.position,
                    "estimated_wait": task.position * generation_queue._avg_time,
                }
            )
        )

        while True:
            try:
                msg = await asyncio.wait_for(sub_queue.get(), timeout=30)
            except asyncio.TimeoutError:
                try:
                    await websocket.send_text(json.dumps({"type": "ping"}))
                except Exception:
                    break
                continue

            msg_type = msg.get("type")
            if msg_type == "result":
                current_task = generation_queue.get_task(task_id)
                if current_task and (current_task.images or current_task.result):
                    await websocket.send_text(json.dumps(_encode_task_result(current_task)))
                else:
                    await websocket.send_text(json.dumps(msg))
                break
            elif msg_type in ("error", "cancelled"):
                await websocket.send_text(json.dumps(msg))
                break
            else:
                await websocket.send_text(json.dumps(msg))

    except WebSocketDisconnect:
        logger.debug("WebSocket disconnected for task %s", task_id)
    except Exception as e:
        logger.error("WebSocket error: %s", e)
    finally:
        generation_queue.unsubscribe(task_id, sub_queue)
