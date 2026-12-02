import logging
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from models import current_iso_week

logger = logging.getLogger(__name__)

# Idempotent additive SQLite migrations for existing production databases.
_COLUMN_MIGRATIONS: list[tuple[str, str, str]] = [
    # users: v1 -> v2 columns
    ("users", "anlas_monthly", "INTEGER NOT NULL DEFAULT 0"),
    ("users", "anlas_used_month", "INTEGER NOT NULL DEFAULT 0"),
    ("users", "anlas_reset_month", "VARCHAR(7) NOT NULL DEFAULT '1970-01'"),
    ("users", "agreed_tos", "BOOLEAN NOT NULL DEFAULT 0"),
    ("users", "agreed_at", "DATETIME"),
    ("users", "is_vip", "BOOLEAN NOT NULL DEFAULT 0"),
    ("users", "v5_quota_daily", "INTEGER NOT NULL DEFAULT 0"),
    ("users", "v5_used_today", "INTEGER NOT NULL DEFAULT 0"),
    ("users", "v5_quota_weekly", "INTEGER NOT NULL DEFAULT 0"),
    ("users", "v5_used_week", "INTEGER NOT NULL DEFAULT 0"),
    ("users", "v5_reset_week", "VARCHAR(10) NOT NULL DEFAULT '1970-W01'"),
    # invite_codes: VIP invite support
    ("invite_codes", "grants_vip", "BOOLEAN NOT NULL DEFAULT 0"),
    ("invite_codes", "vip_v5_daily", "INTEGER"),
    ("invite_codes", "vip_v5_weekly", "INTEGER"),
    ("invite_codes", "note", "VARCHAR(100)"),
    # generation_logs: source, endpoint, V5 flag
    ("generation_logs", "source", "VARCHAR(16) NOT NULL DEFAULT 'web'"),
    ("generation_logs", "endpoint", "VARCHAR(64) NOT NULL DEFAULT '/api/generate'"),
    ("generation_logs", "is_v5", "BOOLEAN NOT NULL DEFAULT 0"),
]


async def run_migrations(engine: AsyncEngine) -> None:
    async with engine.begin() as conn:
        existing_cols: dict[str, set[str]] = {}
        for table in ("users", "invite_codes", "generation_logs"):
            res = await conn.execute(text(f"PRAGMA table_info({table})"))
            existing_cols[table] = {row[1] for row in res.fetchall()}

        added = 0
        for table, column, ddl in _COLUMN_MIGRATIONS:
            if column not in existing_cols.get(table, set()):
                await conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}"))
                existing_cols[table].add(column)
                added += 1
                logger.info("Migration added column %s.%s", table, column)

        # Backfill v5_reset_week for rows migrated with placeholder default
        week_now = current_iso_week()
        await conn.execute(
            text("UPDATE users SET v5_reset_week = :w WHERE v5_reset_week IS NULL OR v5_reset_week = ''"),
            {"w": week_now},
        )
        # Ensure existing admins have VIP flag enabled
        await conn.execute(
            text(
                "UPDATE users SET is_vip = 1, "
                "v5_quota_daily = CASE WHEN v5_quota_daily = 0 THEN 9999 ELSE v5_quota_daily END "
                "WHERE role = 'admin'"
            )
        )
        # Backfill is_v5 on historical logs if any exist
        await conn.execute(
            text("UPDATE generation_logs SET is_v5 = 1 WHERE model LIKE 'nai-diffusion-5%' AND is_v5 = 0")
        )

        if added:
            logger.info("Database migrations completed (%d columns added)", added)
