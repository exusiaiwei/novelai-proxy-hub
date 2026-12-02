import asyncio
import io
import os
import sqlite3
import sys
from datetime import date, datetime
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from PIL import Image

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


def _make_png_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), color=(20, 30, 50)).save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture()
def app_client(tmp_path, monkeypatch):
    db_file = tmp_path / "test_nai.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{db_file}")
    monkeypatch.setenv("JWT_SECRET", "a" * 64)
    monkeypatch.setenv("ADMIN_USERNAME", "admin")
    monkeypatch.setenv("ADMIN_PASSWORD", "adminpass123")
    monkeypatch.setenv("NAI_API_TOKEN", "pst-fake-token")
    monkeypatch.setenv("DEFAULT_DAILY_QUOTA", "5")
    monkeypatch.setenv("DEFAULT_VIP_V5_DAILY_QUOTA", "2")
    monkeypatch.setenv("DEFAULT_VIP_V5_WEEKLY_QUOTA", "3")

    # Reset already-imported backend modules so Settings & engine bind to tmp db
    for mod in list(sys.modules.keys()):
        if mod in {
            "config",
            "database",
            "models",
            "migrations",
            "auth",
            "quota",
            "schemas",
            "nai_client",
            "gen_queue",
            "limiter",
            "main",
        } or mod.startswith("routers"):
            sys.modules.pop(mod, None)

    import main as main_mod
    from nai_client import GenerationResult

    png = _make_png_bytes()

    async def fake_generate(self, **params):
        if params.get("prompt") == "FAIL_ME":
            raise RuntimeError("Upstream NAI error")
        return GenerationResult(image_bytes=png, images=[png], cost_anlas=0, seed=12345)

    with patch.object(main_mod.NAIClient, "generate", new=fake_generate):
        with TestClient(main_mod.app) as client:
            yield client, main_mod, db_file


def _login(client: TestClient, username: str, password: str) -> dict[str, str]:
    r = client.post("/api/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_health_and_admin_bootstrap(app_client):
    client, _, _ = app_client
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["queue_running"] is True

    headers = _login(client, "admin", "adminpass123")
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["role"] == "admin"
    assert me.json()["is_vip"] is True


def test_legacy_sqlite_migration(tmp_path):
    """Ensure migrations cleanly upgrade a production Hetzner v1 SQLite database."""
    db_path = tmp_path / "legacy.db"
    conn = sqlite3.connect(db_path)
    conn.executescript(
        """
        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            username VARCHAR(50) UNIQUE NOT NULL,
            password_hash VARCHAR(128) NOT NULL,
            role VARCHAR(10) NOT NULL DEFAULT 'user',
            quota_daily INTEGER NOT NULL DEFAULT 30,
            quota_used_today INTEGER NOT NULL DEFAULT 0,
            quota_reset_date DATE NOT NULL,
            invited_by INTEGER,
            invite_code_used VARCHAR(20),
            api_token VARCHAR(60) UNIQUE NOT NULL,
            created_at DATETIME NOT NULL,
            is_active BOOLEAN NOT NULL DEFAULT 1,
            anlas_monthly INTEGER NOT NULL DEFAULT 0,
            anlas_used_month INTEGER NOT NULL DEFAULT 0,
            anlas_reset_month VARCHAR(7) NOT NULL DEFAULT '2026-11',
            agreed_tos BOOLEAN NOT NULL DEFAULT 0,
            agreed_at DATETIME
        );
        CREATE TABLE invite_codes (
            id INTEGER PRIMARY KEY,
            code VARCHAR(20) UNIQUE NOT NULL,
            created_by INTEGER NOT NULL,
            used_by INTEGER,
            used_at DATETIME,
            created_at DATETIME NOT NULL
        );
        CREATE TABLE generation_logs (
            id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL,
            prompt TEXT NOT NULL,
            negative_prompt TEXT,
            model VARCHAR(50) NOT NULL,
            sampler VARCHAR(30) NOT NULL,
            steps INTEGER NOT NULL,
            scale FLOAT NOT NULL,
            width INTEGER NOT NULL,
            height INTEGER NOT NULL,
            seed INTEGER,
            status VARCHAR(20) NOT NULL,
            error_message TEXT,
            cost_anlas INTEGER NOT NULL DEFAULT 0,
            created_at DATETIME NOT NULL,
            completed_at DATETIME
        );
        INSERT INTO users (id, username, password_hash, role, quota_daily, quota_used_today, quota_reset_date, api_token, created_at, is_active)
        VALUES (1, 'old_admin', 'hash', 'admin', 9999, 0, '2026-11-01', 'nsk-oldadmin', '2026-06-01 00:00:00', 1);
        INSERT INTO users (id, username, password_hash, role, quota_daily, quota_used_today, quota_reset_date, api_token, created_at, is_active)
        VALUES (2, 'old_user', 'hash', 'user', 30, 0, '2026-11-01', 'nsk-olduser', '2026-06-01 00:00:00', 1);
        """
    )
    conn.commit()
    conn.close()

    from sqlalchemy.ext.asyncio import create_async_engine
    from migrations import run_migrations

    async def _run():
        eng = create_async_engine(f"sqlite+aiosqlite:///{db_path}")
        try:
            await run_migrations(eng)
            # Idempotent second run must also succeed
            await run_migrations(eng)
        finally:
            await eng.dispose()

    asyncio.run(_run())

    conn = sqlite3.connect(db_path)
    user_cols = {row[1] for row in conn.execute("PRAGMA table_info(users)")}
    invite_cols = {row[1] for row in conn.execute("PRAGMA table_info(invite_codes)")}
    log_cols = {row[1] for row in conn.execute("PRAGMA table_info(generation_logs)")}
    assert {"is_vip", "v5_quota_daily", "v5_used_today", "v5_quota_weekly", "v5_used_week", "v5_reset_week"} <= user_cols
    assert {"grants_vip", "vip_v5_daily", "vip_v5_weekly", "note"} <= invite_cols
    assert {"source", "endpoint", "is_v5"} <= log_cols
    admin_vip = conn.execute("SELECT is_vip FROM users WHERE id = 1").fetchone()[0]
    user_vip = conn.execute("SELECT is_vip FROM users WHERE id = 2").fetchone()[0]
    assert admin_vip == 1
    assert user_vip == 0
    conn.close()


def test_vip_invite_and_v5_access_control(app_client):
    client, _, _ = app_client
    admin_headers = _login(client, "admin", "adminpass123")

    # 1. Create one standard invite and one VIP invite
    std_code = client.post(
        "/api/admin/invite-codes",
        headers=admin_headers,
        json={"count": 1, "grants_vip": False},
    ).json()[0]["code"]

    vip_code = client.post(
        "/api/admin/invite-codes",
        headers=admin_headers,
        json={"count": 1, "grants_vip": True, "vip_v5_daily": 2, "vip_v5_weekly": 3, "note": "VIP tester"},
    ).json()[0]["code"]
    assert vip_code.startswith("VIP-")

    # 2. Register standard user & VIP user
    r1 = client.post(
        "/api/auth/register",
        json={"username": "std_user", "password": "password123", "invite_code": std_code, "agree_tos": True},
    )
    assert r1.status_code == 200
    std_headers = {"Authorization": f"Bearer {r1.json()['access_token']}"}

    r2 = client.post(
        "/api/auth/register",
        json={"username": "vip_user", "password": "password123", "invite_code": vip_code, "agree_tos": True},
    )
    assert r2.status_code == 200
    vip_headers = {"Authorization": f"Bearer {r2.json()['access_token']}"}

    # 3. Verify model catalog lock flag
    std_models = {m["id"]: m for m in client.get("/api/info/models", headers=std_headers).json()}
    vip_models = {m["id"]: m for m in client.get("/api/info/models", headers=vip_headers).json()}
    assert std_models["nai-diffusion-5-full"]["locked"] is True
    assert std_models["nai-diffusion-4-5-full"]["locked"] is False
    assert vip_models["nai-diffusion-5-full"]["locked"] is False

    # 4. Standard user is blocked from V5 in both estimate and generate
    est_std = client.post(
        "/api/generate/estimate",
        headers=std_headers,
        json={"model": "nai-diffusion-5-full", "steps": 28, "width": 832, "height": 1216},
    )
    assert est_std.status_code == 200
    assert est_std.json()["requires_vip"] is True
    assert est_std.json()["can_afford"] is False

    gen_std = client.post(
        "/api/generate",
        headers=std_headers,
        json={"prompt": "1girl", "model": "nai-diffusion-5-full"},
    )
    assert gen_std.status_code == 403

    # 5. VIP user can generate on V5 up to daily limit (2)
    for i in range(2):
        g = client.post(
            "/api/generate",
            headers=vip_headers,
            json={"prompt": f"1girl test {i}", "model": "nai-diffusion-5-full"},
        )
        assert g.status_code == 200, g.text
        tid = g.json()["task_id"]
        with client.websocket_connect(f"/api/generate/ws/{tid}") as ws:
            ws.send_json({"type": "auth", "token": r2.json()["access_token"]})
            while True:
                msg = ws.receive_json()
                if msg["type"] == "result":
                    assert msg["seed"] == 12345
                    assert len(msg["images"]) == 1
                    break

    # 3rd V5 generation on the same day must hit 429
    g3 = client.post(
        "/api/generate",
        headers=vip_headers,
        json={"prompt": "1girl third", "model": "nai-diffusion-5-full"},
    )
    assert g3.status_code == 429

    # 6. Admin promotes std_user to VIP -> gets default V5 quotas
    users = client.get("/api/admin/users", headers=admin_headers).json()
    std_id = next(u["id"] for u in users if u["username"] == "std_user")
    promoted = client.patch(
        f"/api/admin/users/{std_id}",
        headers=admin_headers,
        json={"is_vip": True},
    )
    assert promoted.status_code == 200
    assert promoted.json()["is_vip"] is True
    assert promoted.json()["v5_quota_daily"] == 2
    assert promoted.json()["v5_quota_weekly"] == 3


def test_failed_generation_refunds_quota(app_client):
    client, _, _ = app_client
    admin_headers = _login(client, "admin", "adminpass123")
    code = client.post("/api/admin/invite-codes", headers=admin_headers, json={"count": 1, "grants_vip": False}).json()[0]["code"]
    reg = client.post(
        "/api/auth/register",
        json={"username": "refund_user", "password": "password123", "invite_code": code, "agree_tos": True},
    )
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    g = client.post("/api/generate", headers=headers, json={"prompt": "FAIL_ME", "model": "nai-diffusion-4-5-full"})
    assert g.status_code == 200
    tid = g.json()["task_id"]

    with client.websocket_connect(f"/api/generate/ws/{tid}") as ws:
        ws.send_json({"type": "auth", "token": token})
        while True:
            msg = ws.receive_json()
            if msg["type"] == "error":
                break

    me = client.get("/api/auth/me", headers=headers).json()
    assert me["quota_used_today"] == 0


def test_proxy_v5_and_anlas_enforcement_and_refund(app_client):
    client, _, _ = app_client
    admin_headers = _login(client, "admin", "adminpass123")

    std_code = client.post("/api/admin/invite-codes", headers=admin_headers, json={"count": 1, "grants_vip": False}).json()[0]["code"]
    vip_code = client.post("/api/admin/invite-codes", headers=admin_headers, json={"count": 1, "grants_vip": True}).json()[0]["code"]

    r_std = client.post(
        "/api/auth/register",
        json={"username": "proxy_std", "password": "password123", "invite_code": std_code, "agree_tos": True},
    )
    std_me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {r_std.json()['access_token']}"}).json()
    std_nsk = {"Authorization": f"Bearer {std_me['api_token']}"}

    r_vip = client.post(
        "/api/auth/register",
        json={"username": "proxy_vip", "password": "password123", "invite_code": vip_code, "agree_tos": True},
    )
    vip_me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {r_vip.json()['access_token']}"}).json()
    vip_nsk = {"Authorization": f"Bearer {vip_me['api_token']}"}

    # Standard user blocked on V5 via /ai/generate-image
    resp = client.post(
        "/ai/generate-image",
        headers=std_nsk,
        json={"input": "1girl", "model": "nai-diffusion-5-full", "action": "generate", "parameters": {"width": 832, "height": 1216, "steps": 28, "n_samples": 1}},
    )
    assert resp.status_code == 403

    # Standard user without Anlas is blocked on /ai/encode-vibe (costs 2 Anlas)
    vibe_resp = client.post(
        "/ai/encode-vibe",
        headers=std_nsk,
        json={"image": "abc", "information_extracted": 0.7, "model": "nai-diffusion-4-5-full"},
    )
    assert vibe_resp.status_code == 403

    # Standard user without Anlas is blocked on /ai/upscale
    up_resp = client.post(
        "/ai/upscale",
        headers=std_nsk,
        json={"image": "abc", "width": 1024, "height": 1024, "scale": 4},
    )
    assert up_resp.status_code == 403

    # VIP user calling V5 via proxy succeeds (mocking httpx upstream 200)
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.content = b"FAKEZIP"
    mock_resp.headers = {"content-type": "application/x-zip-compressed"}
    mock_resp.text = ""

    mock_http_client = AsyncMock()
    mock_http_client.request = AsyncMock(return_value=mock_resp)
    mock_http_client.__aenter__ = AsyncMock(return_value=mock_http_client)
    mock_http_client.__aexit__ = AsyncMock(return_value=None)

    with patch("routers.proxy_router.httpx.AsyncClient", return_value=mock_http_client):
        ok_resp = client.post(
            "/ai/generate-image",
            headers=vip_nsk,
            json={"input": "1girl", "model": "nai-diffusion-5-full", "action": "generate", "parameters": {"width": 832, "height": 1216, "steps": 28, "n_samples": 1}},
        )
        assert ok_resp.status_code == 200
        assert ok_resp.content == b"FAKEZIP"

    vip_after = client.get("/api/auth/me", headers={"Authorization": f"Bearer {r_vip.json()['access_token']}"}).json()
    assert vip_after["v5_used_today"] == 1
    assert vip_after["v5_used_week"] == 1

    # Upstream 500 on proxy must automatically refund V5 quota
    mock_fail = MagicMock()
    mock_fail.status_code = 500
    mock_fail.content = b"err"
    mock_fail.headers = {"content-type": "text/plain"}
    mock_fail.text = "internal error"
    mock_http_client.request = AsyncMock(return_value=mock_fail)

    with patch("routers.proxy_router.httpx.AsyncClient", return_value=mock_http_client):
        fail_resp = client.post(
            "/ai/generate-image",
            headers=vip_nsk,
            json={"input": "1girl fail", "model": "nai-diffusion-5-full", "action": "generate", "parameters": {"width": 832, "height": 1216, "steps": 28, "n_samples": 1}},
        )
        assert fail_resp.status_code == 500

    vip_after_fail = client.get("/api/auth/me", headers={"Authorization": f"Bearer {r_vip.json()['access_token']}"}).json()
    assert vip_after_fail["v5_used_today"] == 1
    assert vip_after_fail["v5_used_week"] == 1


def test_sdk_param_building_all_models_and_modes(app_client):
    _, _, _ = app_client
    import base64
    from nai_client import MODEL_CATALOG, build_sdk_params, estimate_web_cost

    b64_png = "data:image/png;base64," + base64.b64encode(_make_png_bytes()).decode("ascii")

    for entry in MODEL_CATALOG:
        model_id = entry["id"]
        params = {
            "prompt": "1girl, solo",
            "negative_prompt": "lowres",
            "model": model_id,
            "sampler": "k_euler_ancestral",
            "noise_schedule": "karras",
            "steps": 28,
            "scale": 5.5,
            "cfg_rescale": 0.1,
            "variety_boost": True,
            "width": 832,
            "height": 1216,
            "seed": 42,
            "n_samples": 1,
            "quality_toggle": True,
            "uc_preset": "none",
            "straight_alpha": entry["supports_straight_alpha"],
            "character_prompts": (
                [{"prompt": "girl, silver hair", "uc": "", "position": "0.25,0.60" if entry["supports_free_coords"] else "C3", "enabled": True}]
                if entry["supports_characters"]
                else None
            ),
        }
        sdk_p = build_sdk_params(params)
        assert sdk_p.model == model_id
        assert estimate_web_cost(params) == 0

    # Paid modes: Img2Img + Vibe + CharRef on V4.5
    paid_params = {
        "prompt": "1girl",
        "model": "nai-diffusion-4-5-full",
        "width": 1024,
        "height": 1536,
        "steps": 32,
        "n_samples": 2,
        "i2i": {"image_base64": b64_png, "strength": 0.7, "noise": 0.1},
        "vibe_transfers": [{"image_base64": b64_png, "strength": 0.6, "info_extracted": 0.7}],
        "character_references": [{"image_base64": b64_png, "type": "character&style", "strength": 1.0, "fidelity": 0.9}],
    }
    sdk_paid = build_sdk_params(paid_params)
    assert sdk_paid.i2i is not None
    assert sdk_paid.controlnet is not None
    assert sdk_paid.character_references is not None
    assert estimate_web_cost(paid_params) > 0


def test_unified_serial_queue_and_cancel_refund(app_client):
    _, main_mod, _ = app_client
    from gen_queue import GenerationQueue
    from nai_client import GenerationResult
    from quota import QuotaReservation

    png = _make_png_bytes()

    async def _run():
        active = 0
        max_active = 0
        refunded = []

        class SlowNAI:
            async def generate(self, **params):
                nonlocal active, max_active
                active += 1
                max_active = max(max_active, active)
                await asyncio.sleep(0.08)
                active -= 1
                return GenerationResult(image_bytes=png, images=[png], cost_anlas=0, seed=99)

        async def on_refund(res):
            refunded.append(res)

        q = GenerationQueue(SlowNAI(), on_refund=on_refund)
        q.start()
        try:
            # Submit web task 1 (starts running immediately)
            t1 = await q.submit(1, {"prompt": "a"}, reservation=QuotaReservation(user_id=1, free_delta=1))
            await asyncio.sleep(0.01)

            # Submit web task 2 (queued) and cancel it before worker picks it up
            t2 = await q.submit(2, {"prompt": "b"}, reservation=QuotaReservation(user_id=2, v5_delta=1))
            ok_cancel = await q.cancel(t2.task_id, 2)
            assert ok_cancel is True
            assert len(refunded) == 1
            assert refunded[0].v5_delta == 1

            # Concurrently launch a proxy job through run_serial while t1 is still active
            async def proxy_call():
                nonlocal active, max_active
                active += 1
                max_active = max(max_active, active)
                await asyncio.sleep(0.05)
                active -= 1
                return "proxy_ok"

            proxy_result = await q.run_serial(proxy_call)
            assert proxy_result == "proxy_ok"
            assert t1.status == "completed"
            assert max_active == 1
        finally:
            await q.stop()

    asyncio.run(_run())


def test_proxy_refreshes_stale_monthly_and_weekly_quotas(app_client):
    client, _, db_file = app_client
    admin_headers = _login(client, "admin", "adminpass123")
    vip_code = client.post("/api/admin/invite-codes", headers=admin_headers, json={"count": 1, "grants_vip": True}).json()[0]["code"]
    reg = client.post(
        "/api/auth/register",
        json={"username": "stale_vip", "password": "password123", "invite_code": vip_code, "agree_tos": True},
    )
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {reg.json()['access_token']}"}).json()
    uid = me["id"]
    nsk_headers = {"Authorization": f"Bearer {me['api_token']}"}

    # Simulate exhausted quotas from an old month/week directly in SQLite
    conn = sqlite3.connect(db_file)
    conn.execute(
        "UPDATE users SET anlas_monthly = 20, anlas_used_month = 20, anlas_reset_month = '2025-01', "
        "v5_used_week = 99, v5_reset_week = '2025-W01' WHERE id = ?",
        (uid,),
    )
    conn.commit()
    conn.close()

    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.content = b"VIBE"
    mock_resp.headers = {"content-type": "application/octet-stream"}
    mock_resp.text = ""

    mock_http_client = AsyncMock()
    mock_http_client.request = AsyncMock(return_value=mock_resp)
    mock_http_client.__aenter__ = AsyncMock(return_value=mock_http_client)
    mock_http_client.__aexit__ = AsyncMock(return_value=None)

    # /ai/encode-vibe costs 2 Anlas -> should succeed because proxy refreshes stale anlas_reset_month!
    with patch("routers.proxy_router.httpx.AsyncClient", return_value=mock_http_client):
        r = client.post(
            "/ai/encode-vibe",
            headers=nsk_headers,
            json={"image": "abc", "information_extracted": 0.7, "model": "nai-diffusion-4-5-full"},
        )
        assert r.status_code == 200, r.text

    after = client.get("/api/auth/me", headers={"Authorization": f"Bearer {reg.json()['access_token']}"}).json()
    assert after["anlas_used_month"] == 2
    assert after["v5_used_week"] == 0
