import asyncio
import base64
import json
import logging

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, status
from jose import JWTError, jwt
from sqlalchemy.ext.asyncio import AsyncSession

from auth import get_current_user
from config import settings
from database import get_db
from models import User
from schemas import GenerateRequest, GenerateResponse, TaskStatusResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/generate", tags=["generate"])

generation_queue = None


def set_queue(q):
    global generation_queue
    generation_queue = q


@router.post("", response_model=GenerateResponse)
async def submit_generation(
    req: GenerateRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if user.quota_used_today >= user.quota_daily:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Daily quota exceeded")

    if req.width % 64 != 0 or req.height % 64 != 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Dimensions must be multiples of 64")

    if req.width * req.height > 1536 * 1024:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Total pixel count too large")

    params = {
        "prompt": req.prompt,
        "negative_prompt": req.negative_prompt,
        "model": req.model,
        "sampler": req.sampler,
        "steps": req.steps,
        "scale": req.scale,
        "width": req.width,
        "height": req.height,
        "seed": req.seed,
        "quality_toggle": req.quality_toggle,
        "character_prompts": req.character_prompts,
    }

    try:
        task = await generation_queue.submit(user.id, params)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(e))

    user.quota_used_today += 1
    await db.commit()

    return GenerateResponse(
        task_id=task.task_id,
        position=task.position,
        estimated_wait=task.position * generation_queue._avg_time,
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
    if not generation_queue.cancel(task_id, user.id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot cancel this task")
    return {"detail": "Cancelled"}


@router.websocket("/ws/{task_id}")
async def websocket_queue(websocket: WebSocket, task_id: str):
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=4001, reason="Missing token")
        return

    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        user_id = int(payload.get("sub", 0))
    except (JWTError, ValueError):
        await websocket.close(code=4001, reason="Invalid token")
        return

    task = generation_queue.get_task(task_id)
    if not task or task.user_id != user_id:
        await websocket.close(code=4004, reason="Task not found")
        return

    await websocket.accept()

    sub_queue = generation_queue.subscribe(task_id)

    try:
        if task.status == "completed" and task.result:
            encoded = base64.b64encode(task.result).decode("ascii")
            await websocket.send_text(json.dumps({
                "type": "result",
                "status": "completed",
                "image": encoded,
                "seed": task.seed,
                "cost_anlas": task.cost_anlas,
            }))
            return

        if task.status == "failed":
            await websocket.send_text(json.dumps({
                "type": "error",
                "status": "failed",
                "error": task.error,
            }))
            return

        await websocket.send_text(json.dumps({
            "type": "queue_update",
            "status": task.status,
            "position": task.position,
            "estimated_wait": task.position * generation_queue._avg_time,
        }))

        while True:
            try:
                msg = await asyncio.wait_for(sub_queue.get(), timeout=30)
            except asyncio.TimeoutError:
                try:
                    await websocket.send_text(json.dumps({"type": "ping"}))
                except Exception:
                    break
                continue

            if msg.get("type") == "result":
                current_task = generation_queue.get_task(task_id)
                if current_task and current_task.result:
                    encoded = base64.b64encode(current_task.result).decode("ascii")
                    msg["image"] = encoded
                await websocket.send_text(json.dumps(msg))
                break
            elif msg.get("type") == "error":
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
