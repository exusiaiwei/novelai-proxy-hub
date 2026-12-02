---
name: NAI 画室
description: Matte darkroom and warm genga-paper key-animation light table for a shared NovelAI illustration studio.
colors:
  vermilion-stroke: "#d94e3b"
  vermilion-fill-dark: "#ce4532"
  vermilion-fill-dark-hover: "#ba3b29"
  vermilion-text-dark: "#eb6b58"
  vermilion-light: "#c5412f"
  vermilion-light-hover: "#b23726"
  cobalt-tech: "#4c7ef3"
  cobalt-text-dark: "#6a97f7"
  cobalt-text-light: "#2e5fd1"
  darkroom-stage: "#11100f"
  charcoal-base: "#161514"
  charcoal-plate: "#171614"
  drafting-rail: "#1b1a18"
  charcoal-elevated: "#24221f"
  charcoal-input: "#131210"
  ivory-ink: "#f1ede4"
  ivory-muted: "#b8b1a6"
  graphite-note: "#969086"
  paper-mat: "#ebe7de"
  paper-base: "#f5f2eb"
  paper-rail: "#fbf9f4"
  paper-sheet: "#fdfcf8"
  paper-elevated: "#eeebe2"
  paper-input: "#ffffff"
  sumi-ink: "#1f1d1a"
  sumi-muted: "#46413b"
  sumi-note: "#635d54"
  state-ok-dark: "#52b788"
  state-warn-dark: "#dca03a"
  state-ok-light: "#247a52"
  state-warn-light: "#945f0c"
  state-err-light: "#c23633"
typography:
  display:
    fontFamily: "\"IBM Plex Sans\", \"PingFang SC\", \"Hiragino Sans GB\", \"Noto Sans CJK SC\", \"Microsoft YaHei\", sans-serif"
    fontSize: "20px"
    fontWeight: 600
    lineHeight: 1.25
    letterSpacing: "0.01em"
  headline:
    fontFamily: "\"IBM Plex Mono\", ui-monospace, \"SFMono-Regular\", Menlo, Consolas, monospace"
    fontSize: "18px"
    fontWeight: 600
    lineHeight: 1.25
    letterSpacing: "0.02em"
    fontFeature: "\"tnum\""
  title:
    fontFamily: "\"IBM Plex Sans\", \"PingFang SC\", \"Hiragino Sans GB\", \"Noto Sans CJK SC\", \"Microsoft YaHei\", sans-serif"
    fontSize: "14px"
    fontWeight: 600
    lineHeight: 1.35
    letterSpacing: "0.02em"
  body:
    fontFamily: "\"IBM Plex Sans\", \"PingFang SC\", \"Hiragino Sans GB\", \"Noto Sans CJK SC\", \"Microsoft YaHei\", sans-serif"
    fontSize: "13px"
    fontWeight: 400
    lineHeight: 1.5
  label:
    fontFamily: "\"IBM Plex Sans\", \"PingFang SC\", \"Hiragino Sans GB\", \"Noto Sans CJK SC\", \"Microsoft YaHei\", sans-serif"
    fontSize: "12px"
    fontWeight: 500
    lineHeight: 1.4
  mono-readout:
    fontFamily: "\"IBM Plex Mono\", ui-monospace, \"SFMono-Regular\", Menlo, Consolas, monospace"
    fontSize: "11.5px"
    fontWeight: 600
    lineHeight: 1.4
    fontFeature: "\"tnum\""
rounded:
  xs: "3px"
  sm: "4px"
  md: "5px"
  lg: "6px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "12px"
  lg: "16px"
  xl: "24px"
components:
  button-primary:
    backgroundColor: "{colors.vermilion-fill-dark}"
    textColor: "#ffffff"
    typography: "{typography.title}"
    rounded: "{rounded.md}"
    height: "42px"
    padding: "0 16px"
  button-primary-hover:
    backgroundColor: "{colors.vermilion-fill-dark-hover}"
    textColor: "#ffffff"
  button-primary-light:
    backgroundColor: "{colors.vermilion-light}"
    textColor: "#ffffff"
    rounded: "{rounded.md}"
    height: "42px"
    padding: "0 16px"
  button-primary-disabled:
    backgroundColor: "#3c2a26"
    textColor: "#dcd6cc"
    rounded: "{rounded.md}"
  input-field:
    backgroundColor: "{colors.charcoal-input}"
    textColor: "{colors.ivory-ink}"
    typography: "{typography.body}"
    rounded: "{rounded.md}"
    padding: "7px 10px"
  input-field-light:
    backgroundColor: "{colors.paper-input}"
    textColor: "{colors.sumi-ink}"
    typography: "{typography.body}"
    rounded: "{rounded.md}"
    padding: "7px 10px"
  studio-header:
    backgroundColor: "{colors.drafting-rail}"
    textColor: "{colors.ivory-ink}"
    height: "46px"
    padding: "0 18px"
  vip-stamp:
    backgroundColor: "transparent"
    textColor: "{colors.vermilion-text-dark}"
    rounded: "{rounded.xs}"
    padding: "1px 5px"
  metric-strip:
    backgroundColor: "{colors.drafting-rail}"
    textColor: "{colors.ivory-ink}"
    rounded: "{rounded.lg}"
    padding: "14px 18px"
---

# Design System: NAI 画室

## Overview

**Creative North Star: "Genga Light Table (作画监督原画台)"**

NAI 画室 treats an AI illustration studio like a quiet, high-precision Japanese key-animation light table and photographic darkroom rather than a loud SaaS dashboard. Every surface steps back so the generated illustration remains the sole visual light source on screen. Instead of glowing gradients, purple-gold marketing badges, or nested card boxes, the workspace organizes dense creation controls with 1px drafting hairlines, strict tabular numerals, and calibrated warm-charcoal and warm genga-paper surfaces.

The interface supports two calibrated studio polarities: a default matte darkroom (`#11100f` stage, `#1b1a18` drafting rail) designed for long evening illustration sessions without glare, and an authentic warm genga-paper light mode (`#ebe7de` drafting desk mat, `#fdfcf8` lifted drawing sheet) for daylight work. A single vermilion hanko ink register anchors primary actions, active navigation, and VIP NAI V5 authority, paired with restrained technical cobalt for language and character-reference markers.

**Key Characteristics:**
- Warm-charcoal darkroom and warm genga-paper light polarity—never cool blue-slate darks or sterile pure-white light grounds.
- Zero nested cards inside the studio rail; structure is drawn with crisp 1px hairlines and deliberate section density so all core txt2img controls including aspect ratio fit above the fold on `1440×900`.
- Optical light-table stage featuring a theme-aware backlit plate / bright genga sheet, top 3-hole animation pegbar registration marks, 4-corner crop marks, and 4-edge center axis ticks.
- Unified `1.5px–1.6px` stroke `@lucide/vue` icons paired with a bespoke geometric SVG vermilion hanko (`画`) seal—zero emoji or glyph icons.
- Self-hosted `IBM Plex Sans` and `IBM Plex Mono` with strict `tabular-nums` alignment across quotas, seeds, sliders, dimensions, and admin metrics.

## Colors

A quiet warm-neutral studio palette anchored by a single Japanese vermilion seal accent and a secondary technical cobalt accent, tuned separately for darkroom and genga-paper modes so every text pair meets WCAG AA (`≥ 4.5:1`).

### Primary
- **Vermilion Stroke** (`#d94e3b` dark / `#c5412f` light): Active navigation indicator bars, slider tracks, switch active rails, focus borders, and active thumbnail framing.
- **Vermilion Button Fill** (`#ce4532` dark, hover `#ba3b29` / `#c5412f` light, hover `#b23726`): Solid primary CTA buttons (`开始作画`, `下载原图`) paired with pure white `#ffffff` text (`4.64:1` dark, `5.03:1` light).
- **Vermilion Text Ink** (`#eb6b58` dark / `#c5412f` light): Small-size vermilion text (`10–12px`) including `V5 不限`, `VIP` stamps, `VIP 账户` KPI readouts, and SVG hanko seal strokes (`5.61:1` on dark rail, `4.78:1` on light rail).

### Secondary
- **Technical Cobalt** (`#4c7ef3` dark stroke / `#6a97f7` dark text / `#2e5fd1` light text): Reserved strictly for non-primary technical affordances—Danbooru tag language toggle (`EN` / `日文`), active reference-tab indicators (`图生图` / `风格迁移` / `角色参考` counts), and API source tags.

### Neutral
- **Darkroom Surfaces**: Matte darkroom stage (`#11100f`), app base (`#161514`), subtly backlit viewfinder plate (`#171614`), drafting rail & header (`#1b1a18`), elevated popovers (`#24221f`), and recessed input fields (`#131210`).
- **Darkroom Ink**: Warm ivory primary text (`#f1ede4`), secondary labels (`#b8b1a6`), and accessible graphite notes/counters (`#969086`, `5.49:1` on rail; `#8f897f` placeholders, `5.40:1` on recessed inputs).
- **Genga-Paper Surfaces**: Warm drafting mat (`#ebe7de`), page base (`#f5f2eb`), drafting rail & header (`#fbf9f4`), lifted genga drawing sheet (`#fdfcf8`), subtle elevated controls (`#eeebe2`), and crisp input fields (`#ffffff`).
- **Genga-Paper Ink**: Deep sumi primary ink (`#1f1d1a`), secondary text (`#46413b`), muted notes (`#635d54`, `6.19:1` on rail), and input placeholders (`#6b655c`, `5.77:1` on white).
- **Semantic Status**: Opus-free / active green (`#52b788` dark / `#247a52` light), Anlas / caution ochre (`#dca03a` dark / `#945f0c` light), and error crimson (`#eb6b58` dark / `#c23633` light).

### Named Rules
**The One-Vermilion Rule.** Vermilion marks only three things: the primary generation action (`开始作画` / `下载原图`), the active navigation/selection state, and VIP NAI V5 identity (`画` seal, `VIP`, `V5`). Everything else stays warm neutral or muted technical cobalt.
**The Split-Register Contrast Rule.** Never reuse a mid-tone fill hex verbatim for `10–12px` dark-mode text; pair solid CTA fills (`#ce4532`) with `#ffffff` text and lift small vermilion text on dark charcoal to `#eb6b58` so both exceed `4.5:1`.

## Typography

**Display & UI Font:** Self-hosted `IBM Plex Sans` (weights `400–700`, WOFF2) with CJK system stack (`PingFang SC`, `Hiragino Sans GB`, `Noto Sans CJK SC`, `Microsoft YaHei`, `sans-serif`).
**Technical / Mono Font:** Self-hosted `IBM Plex Mono` (weights `400, 500, 600`, WOFF2) with `ui-monospace, SFMono-Regular, Menlo, Consolas, monospace` fallback.

**Character:** Precision industrial Latin and numerals paired with clean humanist Simplified Chinese UI copy—legible at dense tool-rail sizes without theatrical display flourishes.

### Hierarchy
- **Display** (`600`, `20px`, `1.25` line-height): Page headers on `/dashboard` (`额度与接口`) and `/admin` (`后台管理`), plus auth sheet titles (`18px`).
- **Headline** (`IBM Plex Mono`, `600`, `18px–20px`, `1.25` line-height, `tabular-nums`): Optical viewfinder pixel readout (`832 × 1216`) and dashboard/admin KPI strip numerals.
- **Title** (`600`, `14px`, `1.35` line-height): Top-bar brand wordmark (`NAI 画室`), primary CTA text (`开始作画`), and panel subheadings.
- **Body** (`400`, `13px`, `1.5` line-height): Prompt editor textareas, navigation items, and table cells.
- **Label** (`500–600`, `12px–12.5px`, `1.4` line-height): Drafting rail section headers (`画面描述（正向）`, `模型与采样`, `画幅尺寸`), slider labels, and secondary tool buttons.
- **Mono Readout** (`IBM Plex Mono`, `500–600`, `11px–11.5px`, `tabular-nums`): Header quota counts (`9999/9999`), character counters (`0/4000`), megapixel badges (`1.01 MP`), seeds, and API tokens.

### Named Rules
**The Tabular Lock Rule.** Every numeric readout that updates or aligns vertically—header quotas, slider values, batch buttons, viewfinder dimensions, seeds, and admin table counts—must apply `font-variant-numeric: tabular-nums` and `IBM Plex Mono`.

## Layout

- **Desktop Studio Shell (`> 960px`)**: Full-viewport locked `100vh` flex shell (`overflow: hidden`) with a `46px` hairline-bordered top header (`AppHeader`), a `392px` fixed-width left drafting rail (`padding: 10px 16px` per hairline-separated section, independently scrollable interior, pinned `64px` bottom CTA bar), a fluid centered darkroom/light-table stage (`~72.8%` width at `1440×900`), and a `98px` right session proof rail when history exists.
- **First-Viewport Density Budget (`1440×900`)**: Positive prompt (`3` rows), negative prompt (`1` row) + UC preset/quality toggle, single-line empty character header (`色指定 · 多角色`), 4-button compact reference strip (`导入 PNG`, `图生图`, `风格迁移`, `角色参考`), Model & Sampling controls, and `画幅尺寸` all land visibly above the pinned bottom CTA without requiring scrolling.
- **Mobile Studio Shell (`≤ 960px` / `≤ 768px`)**: Remains `100dvh`-locked (`overflow: hidden`). At `≤ 768px`, the header cleanly splits into Row 1 (SVG `画` seal + compact nav labels `画室`/`额度`/`后台` left, theme & logout icons right) and Row 2 (dedicated hairline quota strip). Directly below sits a 2-column `36px` view switcher (`参数设置` / `画布预览`) while the vermilion `开始作画` footer stays permanently pinned to the viewport bottom.
- **Companion Consoles (`/dashboard`, `/admin`)**: Centered scrolling content containers (`max-width: 1100px` dashboard, `max-width: 1260px` admin, `24px 28px` padding) leading with a single hairline-divided KPI strip (4 or 5 columns collapsing to 2 columns below `900px`) above full-width operational panels.

## Elevation & Depth

Surfaces are **flat and hairline-divided by default**. Depth is communicated primarily through warm tonal stepping (`#11100f` stage → `#161514` base → `#1b1a18` rail → `#24221f` popover in darkroom mode; `#ebe7de` mat → `#f5f2eb` base → `#fbf9f4` rail → `#fdfcf8` drawing sheet in light mode). Ambient shadows are reserved strictly for physical plates resting on the light table (the viewfinder genga sheet, generated artwork plates, auth sheets, and floating popovers/dropdowns).

### Named Rules
**The Hairline-Over-Shadow Rule.** Never wrap controls inside shadowed nested cards within the drafting rail; separate tool groups with `1px` hairlines (`rgba(241, 237, 228, 0.09)` dark / `rgba(31, 29, 26, 0.15)` light) and reserve elevation shadows for artwork plates and floating menus.

## Shapes

- **Architectural Micro-Radii**: Tight, restrained corner geometry across the entire workspace—`3px` on stamps, thumbnails, and keyboard caps (`<kbd>`); `4px` on small inline tool buttons; `5px` on inputs, selects, batch buttons, and primary CTAs; `6px` on console strips, modals, and auth sheets. No pill-shaped (`999px`) buttons or bloated `16px+` rounded cards.
- **Optical & Studio Geometry**: Sharp `0px`-radius viewfinder plates anchored by `14px × 14px` 4-corner `1px` registration crop marks, a top centered 3-hole animation pegbar (`14×4px` side slots flanking a `7px` center circle), and `7px` 4-edge center axis ticks.
- **Authored Brand Mark (`BrandSeal.vue`)**: Purpose-drawn `24×24` geometric SVG vermilion hanko (`画`) with crisp `1.2px–1.6px` architectural strokes inside a `2.5px`-radius square seal border.

## Components

Tactile, matte, and disciplined—controls feel like calibrated darkroom instruments with fast `0.15s` state transitions and zero ornamental bounce.

### Buttons
- **Shape:** Subtle architectural corners (`5px` primary/standard, `4px` compact inline tool buttons).
- **Primary (`开始作画` / `下载原图`):** Full-width `42px` solid vermilion (`#ce4532` dark / `#c5412f` light) with pure white `#ffffff` label left-aligned and tabular cost hint right-aligned. Stays active vermilion even when prompt is empty (clicking focuses `#pos-prompt` with a brief cue); disabled only when busy or quota-blocked (`#3c2a26` bg / `#dcd6cc` text dark, `9.37:1`; `#dfd9ce` bg / `#4a443d` text light, `6.84:1`; `opacity: 1`).
- **Hover / Focus:** Deepens slightly to `#ba3b29` (dark) or `#b23726` (light); keyboard focus uses a `1.5px solid var(--accent-primary)` outline with `2px` offset.
- **Secondary / Tool Buttons:** Recessed `var(--bg-input)` or transparent fill with `1px solid var(--border-subtle)`, lifting to `var(--border-strong)` and `var(--text-1)` on hover.

### Inputs / Fields
- **Style:** Recessed surface (`#131210` dark / `#ffffff` light), `1px` hairline border, `5px` radius, vermilion caret, accessible placeholder contrast (`#8f897f` dark / `#6b655c` light).
- **Focus:** Border shifts to vermilion with a subtle `2px` low-opacity vermilion focus ring (`rgba(217, 78, 59, 0.18)` dark / `rgba(197, 65, 47, 0.14)` light).
- **Select Menus:** Explicitly themed via Naive UI `Select.peers.InternalSelection` and `InternalSelectMenu` so teleported dropdowns always match the active darkroom or genga-paper polarity.

### Cards / Containers
- **Corner Style:** `0px` inside the drafting rail; `6px` on top-level console strips and auth sheets.
- **Background:** `var(--bg-surface)` (`#1b1a18` dark / `#fbf9f4` light) with `1px solid var(--border-subtle)` outer border and internal hairline cell dividers (`.metric-strip`).
- **Shadow Strategy:** Flat on console panels; `var(--shadow-plate)` reserved for artwork plates and centered auth sheets.

### Navigation
- **Desktop (`AppHeader`):** Single `46px` bar; SVG `画` seal + `NAI 画室` + underline-active nav tabs (`2px solid var(--accent-primary)` bottom border) on left; tabular `普通` / `V5` / `Anlas` quota readout + user/VIP stamp + icon-only theme toggle and logout on right.
- **Mobile (`≤ 768px`):** Compact 2-row header (`画室`/`额度`/`后台` + right action icons on Row 1; dedicated hairline quota strip on Row 2) paired with the `参数设置 / 画布预览` tab bar on `/`.

### Optical Light-Table Viewfinder (`CanvasStage.vue`)
An aspect-ratio-reactive empty plate that dynamically resizes (`0.24s cubic-bezier(0.22, 1, 0.36, 1)`) whenever target width/height change. Renders as a subtly backlit `#171614` darkroom plate in dark mode and a crisp warm-white `#fdfcf8` genga drawing sheet resting over the `#ebe7de` desk mat in light mode, complete with 4-corner optical crop marks, top 3-hole pegbar marks, and 4-edge center registration ticks. Generated artworks expose onto the stage (`0.28s` opacity/scale reveal, disabled under `prefers-reduced-motion`) with a slim single-row action strip directly below.

## Do's and Don'ts

### Do:
- **Do** keep `开始作画` in solid vermilion (`#ce4532` dark / `#c5412f` light) on landing and guide empty clicks straight to `#pos-prompt`.
- **Do** use `IBM Plex Mono` with `.tabular` (`tabular-nums`) for every quota readout, slider value, seed, dimension, and KPI numeral.
- **Do** separate drafting-rail sections with `1px` hairlines and verify that all high-frequency txt2img controls plus `画幅尺寸` stay above the fold at `1440×900`.
- **Do** pair every darkroom token with a calibrated warm genga-paper counterpart on `:root.light` (including plate fills and `--overlay-scrim`) and keep every text pair `≥ 4.5:1`.
- **Do** use `@lucide/vue` icons (`1.5px–1.6px` stroke) and `<BrandSeal />` for brand identity.

### Don't:
- **Don't** introduce glowing purple/indigo gradients, neon drop shadows, sparkle icons, or nested card boxes inside the drafting rail.
- **Don't** use raw emoji or system-font characters as icons or brand marks.
- **Don't** pass `null` as Naive UI's light theme or scope `.light` CSS variables below `:root`, which breaks teleported dropdowns and popovers in light mode.
- **Don't** wash out disabled buttons with low opacity (`< 1`); assign explicit `≥ 4.5:1` muted surface/text tokens instead.
- **Don't** hardcode dark `rgba(17, 16, 15, ...)` scrims or plate fills directly inside components without theme variables.
