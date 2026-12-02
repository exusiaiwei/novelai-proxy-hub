# NAI Studio (novelai-proxy-hub)

Self-hosted NovelAI darkroom web studio and NAI-compatible API gateway with VIP NAI Diffusion V5 access control, per-user daily/weekly/Anlas quotas, and unified serial queueing.

## Key Features

- **Darkroom Web Studio** — Clean-room NovelAI-inspired workspace with official Danbooru tag autocomplete (`EN`/`JP`), `Ctrl+↑/↓` tag weight adjustment, `Ctrl+Enter` generation, V4/V4.5 5×5 & V5 free-canvas character positioning, UC presets, CFG Rescale, Variety+, Straight Alpha, session history gallery, fullscreen lightbox, and drag-and-drop PNG/stealth-watermark metadata import.
- **Image & Reference Workflows** — Built-in **Img2Img**, **Vibe Transfer** (V3/V4/V4.5), and **Character Reference** (V4.5/V5) with live pre-generation Anlas cost estimation.
- **VIP & NAI Diffusion V5 Tier** — Admins can grant VIP status inline or issue **VIP invite codes** (`VIP-...` with clickable registration links). VIP users unlock `nai-diffusion-5-full` and `nai-diffusion-5-curated` with independent daily & weekly V5 caps (plus optional global weekly safety cap) to protect the Opus V5 recharging allowance.
- **Unified Serial Queue & Accurate Billing** — Both Web UI and `/ai/*` proxy requests share a single FIFO execution worker to prevent Opus concurrent-generation errors, estimate Anlas via `novelai-sdk`, cover `/ai/encode-vibe`, `/ai/augment-image`, and `/ai/upscale`, and automatically refund quotas on failure, timeout, or queue cancellation.
- **Admin Console** — Live upstream Opus tier & Anlas balance status, user VIP/quota editor, standard & VIP invite code management, and filterable generation logs (`Web`/`API`, `V5 only`).
- **GitOps / GHCR Ready** — Multi-arch (`linux/amd64`, `linux/arm64`) GitHub Actions build pipeline to GHCR, `/api/health` endpoint, SQLite WAL mode, and idempotent startup schema migrations.

## Architecture

```
Client (Darkroom Web UI or NAI API Client)
    │
    ▼
FastAPI (single container, single worker)
    ├── /api/*         Web Studio, Auth, Estimate, Tag Suggest, Admin, Health
    ├── /ai/*          Transparent NAI API Proxy (shared FIFO queue + VIP/Anlas guard)
    └── /*             Vue 3 + Naive UI static SPA
    │
    ▼
NovelAI API (image.novelai.net) via novelai-sdk
```

## Quick Start

```bash
cp .env.example .env
# Set NAI_API_TOKEN, strong JWT_SECRET (`openssl rand -hex 32`), ADMIN_PASSWORD
docker compose up -d --build
```

## Development & Testing

```bash
# Frontend build check
cd frontend && npm ci && npm run build

# Backend tests
cd backend && pytest
```

## License

MIT
