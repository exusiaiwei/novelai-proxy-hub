import logging
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select

from auth import hash_password
from config import settings
from database import Base, async_session, engine
from models import GenerationLog, User
from nai_client import NAIClient
from gen_queue import GenerationQueue
from routers import auth_router, generate_router, admin_router, info_router, proxy_router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)


async def log_generation(task, status_str, error_msg=None):
    async with async_session() as db:
        log = GenerationLog(
            user_id=task.user_id,
            prompt=task.params.get("prompt", ""),
            negative_prompt=task.params.get("negative_prompt"),
            model=task.params.get("model", ""),
            sampler=task.params.get("sampler", ""),
            steps=task.params.get("steps", 0),
            scale=task.params.get("scale", 0),
            width=task.params.get("width", 0),
            height=task.params.get("height", 0),
            seed=task.seed,
            status=status_str,
            error_message=error_msg,
            cost_anlas=task.cost_anlas,
            created_at=task.created_at,
            completed_at=datetime.now() if status_str in ("completed", "failed") else None,
        )
        db.add(log)
        await db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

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
                existing.is_active = True
                logger.info("Admin user '%s' password synced from env", username)
            else:
                user = User(
                    username=username,
                    password_hash=hash_password(password),
                    role="admin",
                    quota_daily=9999,
                    is_active=True,
                )
                db.add(user)
                logger.info("Admin user '%s' created", username)
        await db.commit()

        from models import generate_api_token
        result = await db.execute(select(User).where(User.api_token == None))
        for user in result.scalars().all():
            user.api_token = generate_api_token()
            logger.info("Generated API token for user '%s'", user.username)
        await db.commit()

    nai_client = NAIClient(settings.nai_api_token)
    gen_queue = GenerationQueue(nai_client, on_log=log_generation)
    gen_queue.start()
    generate_router.set_queue(gen_queue)
    logger.info("Generation queue started")

    yield

    await gen_queue.stop()
    await engine.dispose()


app = FastAPI(title="NAI Site", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(proxy_router.router)
app.include_router(auth_router.router)
app.include_router(generate_router.router)
app.include_router(admin_router.router)
app.include_router(info_router.router)

static_dir = Path(__file__).parent / "static"
if static_dir.exists():
    app.mount("/assets", StaticFiles(directory=static_dir / "assets"), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(request: Request, full_path: str):
        if full_path.startswith("api/") or full_path.startswith("ai/"):
            return
        file_path = static_dir / full_path
        if file_path.is_file():
            return FileResponse(file_path)
        return FileResponse(
            static_dir / "index.html",
            headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
        )
