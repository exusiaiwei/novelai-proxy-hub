---
version: 1
slug: "frontend-src-views-generatepage-vue"
primary_target: "frontend/src/views/GeneratePage.vue"
related_targets: ["frontend/src/views/DashboardPage.vue","frontend/src/views/AdminPage.vue","frontend/src/views/LoginPage.vue","frontend/src/views/RegisterPage.vue"]
---

# Surface Brief: NAI 画室工作台

- **Scope & Mode**: Authenticated Web Studio (`/`), plus companion Dashboard (`/dashboard`), Admin Console (`/admin`), and Auth (`/login`, `/register`). Visitor mode: **Operate**.
- **Audience & Job**: 15–100 invited Chinese anime/illustration creators sharing one NovelAI Opus account (plus VIP V5 tier and 1–2 admins). Primary loop: draft/paste prompts & characters → tune V4.5/V5 parameters → generate (`Ctrl+Enter`) → inspect, download, lock seed, or send to Img2Img/Vibe/CharRef.
- **Constraints**: Simplified Chinese throughout; high-frequency txt2img controls always visible, secondary tools (PNG import, Img2Img, Vibe Transfer, Character Reference) tucked in a compact expandable strip; zero AI slop clichés (no purple-gold glow, no sparkle stars, no nested cards, no emoji icons, no Inter/Roboto).

## Direction contract

- **THESIS**: Treat the AI image generator as a quiet, high-precision Japanese key-animation light table (作画监督原画台) where the generated illustration is the sole visual light source, refusing the category default of glowing indigo-purple SaaS cards and floating neon badges.
- **OWN-WORLD**: Matte warm-charcoal drafting table (`#161514` canvas / `#1b1a18` rail / `#131210` recessed fields, with matching warm genga-paper `#f5f2eb` light mode), 1px drafting hairlines, zero nested cards, unified 1.5px Lucide stroke icons, strict `tabular-nums` alignment, a minimalist square vermilion seal `画` brand mark, vermilion `#d94e3b` reserved for the primary CTA, active frame, and VIP V5 stamp, and cobalt `#4c7ef3` for technical/character markers.
- **STORY**: Upon landing, the user immediately sees their remaining Free/V5/Anlas quotas in the slim 46px header, writes prompts with official Danbooru autocomplete and weight shortcuts in the unified left rail, adjusts characters and sampling without visual clutter, sees exact Opus Free vs V5 vs Anlas cost before clicking, and compares outputs on a distraction-free stage framed by optical crop marks.
- **FIRST VIEWPORT**: Full-height viewport-locked shell (`100vh` desktop): 46px top header (vermilion `画` seal + 3 nav tabs on left; tabular Free/V5/Anlas status, theme switch, logout on right); 392px unified left drafting rail with hairline sections (Prompts + UC/Quality, Characters, collapsible Import/Img2Img/Vibe/CharRef tabs, Model & Sampling + Size) and pinned bottom vermilion `开始作画` bar; centered darkroom stage displaying an aspect-ratio-reactive optical crop-mark viewfinder (empty) or full-bleed framed artwork + slim bottom action strip; 98px right session proof strip when history exists.
- **FORM**: Candidate #1 (`model-pick` / 作画监督原画台), code-led Operate build, `seed:dab48ccf9038e84d`, matching `.impeccable/mocks/decision/model-pick.html`.
- **FINISH**: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance.
