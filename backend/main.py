import logging
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from sqlalchemy import select, text

from auth import hash_password
from config import settings
from database import Base, async_session, engine
from gen_queue import GenerationQueue
from limiter import limiter
from migrations import run_migrations
from models import GenerationLog, User, current_iso_week, generate_api_token
from nai_client import NAIClient
from quota import QuotaReservation, is_v5_model, refund_quota
from routers import admin_router, auth_router, generate_router, info_router, proxy_router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)


async def log_generation(task, status_str: str, error_msg: str | None = None):
    model = task.params.get("model", "")
    prompt_val = task.params.get("prompt", "") if settings.log_prompts else "[redacted]"
    neg_val = task.params.get("negative_prompt") if settings.log_prompts else None
    async with async_session() as db:
        log = GenerationLog(
            user_id=task.user_id,
            prompt=prompt_val,
            negative_prompt=neg_val,
            model=model,
            sampler=task.params.get("sampler", ""),
            steps=task.params.get("steps", 0),
            scale=task.params.get("scale", 0),
            width=task.params.get("width", 0),
            height=task.params.get("height", 0),
            seed=task.seed,
            status=status_str,
            error_message=error_msg,
            cost_anlas=task.cost_anlas if status_str == "completed" else 0,
            source="web",
            endpoint="/api/generate",
            is_v5=is_v5_model(model),
            created_at=task.created_at,
            completed_at=datetime.now() if status_str in ("completed", "failed") else None,
        )
        db.add(log)
        await db.commit()


async def handle_refund(reservation: QuotaReservation | None):
    if not reservation or reservation.is_empty:
        return
    async with async_session() as db:
        await refund_quota(db, reservation)


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.jwt_secret == "change-me" or len(settings.jwt_secret) < 32:
        logger.warning(
            "SECURITY WARNING: JWT_SECRET is weak (length=%d). Generate a strong random secret with `openssl rand -hex 32`.",
            len(settings.jwt_secret),
        )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await run_migrations(engine)

    async with async_session() as db:
        admins = [
            (settings.admin_username, settings.admin_password),
        ]
        if settings.admin2_username and settings.admin2_password:
            admins.append((settings.admin2_username, settings.admin2_password))

        for username, password in admins:
            result = await db.execute(select(User).where(User.username == username))
            existing = result.scalar_one_or_none()
            if existing:
                existing.password_hash = hash_password(password)
                existing.role = "admin"
                existing.is_vip = True
                if existing.v5_quota_daily == 0:
                    existing.v5_quota_daily = 9999
                existing.is_active = True
                logger.info("Admin user '%s' synced from env", username)
            else:
                user = User(
                    username=username,
                    password_hash=hash_password(password),
                    role="admin",
                    is_vip=True,
                    quota_daily=9999,
                    v5_quota_daily=9999,
                    v5_quota_weekly=0,
                    v5_reset_week=current_iso_week(),
                    anlas_monthly=99999,
                    is_active=True,
                )
                db.add(user)
                logger.info("Admin user '%s' created", username)
        await db.commit()

        result = await db.execute(select(User).where(User.api_token == None))
        for user in result.scalars().all():
            user.api_token = generate_api_token()
            logger.info("Generated API token for user '%s'", user.username)
        await db.commit()

    nai_client = NAIClient(settings.nai_api_token)
    gen_queue = GenerationQueue(nai_client, on_log=log_generation, on_refund=handle_refund)
    gen_queue.start()
    generate_router.set_queue(gen_queue)
    proxy_router.set_queue(gen_queue)
    info_router.set_nai_client(nai_client)
    admin_router.set_nai_client(nai_client)
    app.state.gen_queue = gen_queue
    app.state.nai_client = nai_client
    logger.info("Unified generation queue and NAI SDK client started")

    yield

    await gen_queue.stop()
    await nai_client.close()
    await engine.dispose()


app = FastAPI(title="NAI Studio Proxy", lifespan=lifespan)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

cors_origins = settings.parsed_cors_origins
if cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
else:
    # Same-origin by default; allow non-credentialed cross-origin API calls if needed
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Accept"],
    )

app.include_router(proxy_router.router)
app.include_router(auth_router.router)
app.include_router(generate_router.router)
app.include_router(admin_router.router)
app.include_router(info_router.router)


@app.get("/api/health")
async def health_check():
    try:
        async with async_session() as db:
            await db.execute(text("SELECT 1"))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=f"DB unhealthy: {e}")

    q = getattr(app.state, "gen_queue", None)
    return {
        "status": "ok",
        "queue_running": bool(q and q.is_running),
        "queue_length": q.queue_length if q else 0,
    }


static_dir = Path(__file__).parent / "static"
if static_dir.exists():
    app.mount("/assets", StaticFiles(directory=static_dir / "assets"), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(request: Request, full_path: str):
        if full_path.startswith("api/") or full_path.startswith("ai/"):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
        file_path = (static_dir / full_path).resolve()
        if file_path.is_file() and str(file_path).startswith(str(static_dir.resolve())):
            return FileResponse(file_path)
        return FileResponse(
            static_dir / "index.html",
            headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
        )
