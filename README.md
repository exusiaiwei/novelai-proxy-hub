# NAI Site

A self-hosted NovelAI image generation proxy with user management, quota control, and API distribution.

Share a single NovelAI Opus subscription with a small community (50-100 users) through a web interface and NAI-compatible API proxy.

## Features

- **Web UI** — Built-in image generation interface with prompt editor, parameter controls, character prompts (V4+), and image metadata parsing (drag & drop)
- **NAI API Proxy** — Transparent reverse proxy at `/ai/*` that accepts the same request format as NovelAI's official API. Any client that supports custom endpoints can connect directly
- **User Management** — Invite-code registration, per-user daily quotas, admin panel
- **API Tokens** — Each user gets a persistent `nsk-` API token for client authentication
- **Generation Queue** — Serial queue ensures only one image generates at a time (NAI Opus constraint), with WebSocket status updates
- **Generation Logs** — All prompts and parameters logged for compliance (images are NOT stored)
- **Dark/Light Theme** — Switchable UI theme

## Architecture

```
Client (Web UI or NAI client)
    │
    ▼
FastAPI (single container)
    ├── /api/*         Web UI endpoints (auth, generate, admin)
    ├── /ai/*          NAI API proxy (transparent reverse proxy)
    └── /*             Vue 3 static files
    │
    ▼
NovelAI API (image.novelai.net)
```

Single Docker container running FastAPI with one worker. The generation queue is in-process (`asyncio.Queue`), so single worker is intentional — not a limitation.

## Quick Start

### Prerequisites

- Docker and Docker Compose
- A NovelAI Opus subscription with a persistent API token
- A reverse proxy (nginx, Nginx Proxy Manager, etc.) for HTTPS

### Deploy

```bash
git clone https://github.com/YOUR_USERNAME/nai-site.git
cd nai-site

# Configure
cp .env.example .env
# Edit .env: set NAI_API_TOKEN, JWT_SECRET, ADMIN_PASSWORD

# Build and start
docker compose up -d

# Check logs
docker compose logs -f
```

The service starts on port 8000. Point your reverse proxy to it.

### Nginx Proxy Manager

- Forward Hostname: `nai-site` (container name)
- Forward Port: `8000`
- **Enable WebSocket Support** (required for generation status updates)
- SSL: Let's Encrypt

## Usage

### Web UI

1. Visit your domain
2. Login with admin credentials (set in `.env`)
3. Go to Admin → Invite Codes → Generate codes
4. Share codes with users for registration
5. Users can generate images from the web interface

### API Proxy

For clients that support custom endpoints (or when NAI-Utility-Tool adds endpoint configuration):

1. User logs in via web UI, goes to Dashboard
2. Copies their `nsk-` API token
3. In the NAI client:
   - Set endpoint/base URL to `https://your-domain.com`
   - Set token to `nsk-xxxx`
4. All NAI API features work transparently (txt2img, img2img, vibe transfer, inpainting, etc.)

### API Token Authentication

All endpoints accept both JWT (web session) and API tokens:

```
Authorization: Bearer nsk-xxxxxxxxxxxx
```

## Tech Stack

- **Backend**: Python 3.11, FastAPI, SQLAlchemy (async), SQLite, novelai-python SDK
- **Frontend**: Vue 3, Vite, Pinia, Naive UI
- **Deployment**: Docker (multi-stage build), single container

## Configuration

| Variable | Description | Default |
|---|---|---|
| `NAI_API_TOKEN` | NovelAI persistent API token (`pst-xxx`) | required |
| `JWT_SECRET` | Secret for JWT signing | required |
| `ADMIN_USERNAME` | Primary admin username | `admin` |
| `ADMIN_PASSWORD` | Primary admin password | required |
| `ADMIN2_USERNAME` | Secondary admin username | empty (skip) |
| `ADMIN2_PASSWORD` | Secondary admin password | empty (skip) |
| `DEFAULT_DAILY_QUOTA` | Default daily image quota for new users | `30` |

## Proxy Endpoints

The following NAI API endpoints are proxied:

| Path | Description |
|---|---|
| `POST /ai/generate-image` | Image generation |
| `POST /ai/generate-image-stream` | Streaming generation |
| `POST /ai/encode-vibe` | Vibe transfer encoding |
| `POST /ai/augment-image` | Image augmentation |
| `POST /ai/annotate-image` | Image annotation |
| `POST /ai/classify` | Image classification |
| `POST /ai/upscale` | Image upscaling |

All requests require authentication and consume quota (generation endpoints only).

## Legal Notice

- Sharing a NovelAI account violates their Terms of Service. Use at your own risk.
- This project does NOT store generated images. Only prompts and parameters are logged.
- Operators are responsible for content moderation and compliance with local laws.

## License

MIT
