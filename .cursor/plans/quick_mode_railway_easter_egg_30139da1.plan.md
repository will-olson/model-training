---
name: Quick mode railway easter egg
overview: "Add a discoverable “railway scenery” mode in Quick mode: after hovering the theme toggle for 4s, a secondary control appears to layer five optimized train images into viewport gutters and key UI moments—without touching form layout or blocking interaction."
todos:
  - id: optimize-assets
    content: Create src/model_training/web/assets/railway/ with WebP/PNG from the five source images + naming convention
    status: pending
  - id: railway-js
    content: "Implement railway.js: 4s theme-toggle dwell, #railway-toggle, stage DOM, localStorage, phase listener"
    status: pending
  - id: quick-phase-events
    content: Dispatch mt-quick-phase from quick.js preview/launch/watch/display/error paths
    status: pending
  - id: css-layers
    content: "Add quick-mode railway CSS: gutters, track, tunnel arch, shock keyframes, reduced-motion"
    status: pending
  - id: wire-boot
    content: Call initRailwayEasterEgg() from app.js when quick mode boots
    status: pending
  - id: manual-verify
    content: Verify interaction, persistence, studio mode unaffected, no pointer blocking
    status: pending
isProject: false
---

# Quick mode railway easter egg

## Context

Quick mode ([`src/model_training/web/quick.js`](src/model_training/web/quick.js)) renders a narrow column (`max ~540px`) inside [`#view-root`](src/model_training/web/index.html); footer and several chrome pieces are hidden via [`.quick-mode` rules](src/model_training/web/styles.css). That leaves **large left/right gutters** and **vertical space below** `.q-links` as the primary canvas. Theme switching lives in [`initTheme()`](src/model_training/web/app.js) on `#theme-toggle`.

You chose to **commit optimized assets** under `web/assets/railway/` (note: third-party character IP—acceptable for your private use; add a one-line pointer in `NOTICE` or asset README if you ever make the repo public).

## Discovery and toggle UX

```mermaid
sequenceDiagram
  participant User
  participant ThemeBtn as theme_toggle
  participant Timer as dwell_timer_4s
  participant RailwayBtn as railway_toggle
  participant Stage as railway_stage

  User->>ThemeBtn: pointerenter
  ThemeBtn->>Timer: start 4000ms
  Note over ThemeBtn: subtle ring grows on icon only in quick-mode
  alt leave before 4s
    User->>ThemeBtn: pointerleave
    Timer->>Timer: cancel
  else dwell complete
    Timer->>RailwayBtn: reveal adjacent icon-btn
    User->>RailwayBtn: click
    RailwayBtn->>Stage: toggle data-railway on html
    RailwayBtn->>Stage: persist mt-railway localStorage
  end
```

**Behavior (specific):**

- Only active when `document.body` has `quick-mode` (initialize from [`init()`](src/model_training/web/app.js) after quick mode is selected, or lazy-init from `quick.js` export).
- `#theme-toggle`: `pointerenter` starts a **4s** timer; `pointerleave` clears it and hides the reveal affordance unless already unlocked this session.
- After 4s continuous hover: insert **`#railway-toggle`** immediately after `#theme-toggle` in the topbar (same `icon-btn` class). Fade/slide in over ~300ms. `title` / `aria-label`: e.g. “Railway scenery” (on/off).
- Click toggles `document.documentElement.dataset.railway = "on" | "off"` and `localStorage.setItem("mt-railway", ...)`. Default **off** for new users; respect saved preference on load.
- **Do not** trigger on touch-only devices unless long-press on theme toggle (optional `touchstart` + 4s) — otherwise keyboard users get a documented skip: focus theme toggle + `Shift+R` to reveal railway toggle (accessibility escape hatch).
- `prefers-reduced-motion: reduce`: show static layers only (no parallax / chug animation).

**Separation from theme:** Railway mode is independent of `data-theme`; both can be on. Decor layers use `opacity` + `filter` so they read in light and dark.

## Layout: one fixed stage, five asset roles

Add a single sibling under `body` (injected by JS or a minimal empty `<div id="railway-stage">` in [`index.html`](src/model_training/web/index.html)):

```text
#railway-stage  position:fixed; inset:0; z-index:0; pointer-events:none;
  .railway-horizon     …Illustration on tracks (wide crop)
  .railway-gutter      …Flat cartoon engine (small)
  .railway-tunnel      …Tunnel vignette (job in flight)
  .railway-surprise    …Shocked face (errors / bad news)
  .railway-station     …Crowd scene (results / success)
body.quick-mode .main-content, .topbar { position:relative; z-index:1; }
```

All imagery **fades in only when** `[data-railway="on"]`. Base opacity targets: **4–10%** in dark theme, **6–12%** in light—enough to feel lived-in, not wallpaper.

### Per-asset treatments (mapped to your five files)

| Asset | File (source) | Placement | Unique treatment |
|-------|----------------|-----------|------------------|
| Flat cartoon engine | `image-c3a9584d….png` | Left or right gutter, vertically centered-ish | **“Platform runner”**: ~120px wide, `mix-blend-mode: soft-light`, slow horizontal drift (30–45s loop) along an SVG **track rail** drawn in CSS at the bottom 8vh of the viewport (2px line + wooden sleepers at 3% opacity). Optional: position `%` tied to job phase (see below). |
| Landscape illustration | `image-dfb408f4….png` | Bottom corners, wide crop (`object-fit: cover`, `object-position: left center` / mirror for right) | **“Dual halftone horizons”**: mirrored L/R; `mask-image: linear-gradient(to center, black 0%, transparent 55%)` so imagery dies before the form; in dark mode add `grayscale(0.6) brightness(0.85)`. |
| Tunnel exit | `image-3ce9d087….png` | Behind `#q-progress` only when visible | **“Tunnel mouth”**: `border-radius` on progress section gets a soft arch overlay; top third of image as `::before` on `#q-progress` with `opacity: 0.15`; pair with **CSS steam** (`radial-gradient` blobs, blurred) animating upward—no extra image needed. |
| Shocked face | `image-5dbc7445….png` | Right gutter, small circular crop (~72px) | **“Buffer shock”**: hidden by default; on `role=alert` text changes (`#q-error`, `#q-auth-error`) or plan failure, play a **one-shot** 400ms peek (`opacity 0 → 0.35 → 0`) with `prefers-reduced-motion` collapsing to a static 0.2 opacity for 2s. Never covers the form. |
| Station crowd | `image-fb395cf0….jpg` | Lower third, full width, behind `#q-results` | **“Arrival strip”**: when `#q-results` is shown, fade station scene to ~8% under the results card; if verdict text matches improvement (`Improved on this test set`), nudge opacity +2% and shift `object-position` slightly (reward moment). Regressed verdict keeps station art muted. |

**Open spaces explicitly used:** L/R gutters (horizon + engine), bottom band (track + station), area above card headline (very faint horizon bleed only at `max-width` breakpoints), not inside `.q-card` fields.

## Job-phase coupling (optional but distinctive)

From [`quick.js`](src/model_training/web/quick.js) `watch()` / `status()` / `display()`, dispatch a tiny custom event (e.g. `mt-quick-phase`) on `document` with phases: `idle` | `planning` | `running` | `completed` | `error`.

[`railway.js`](src/model_training/web/railway.js) listens and sets `data-quick-phase` on `#railway-stage`:

- `running`: enable tunnel layer + advance cartoon engine along track (`transform: translateX(calc(var(--phase, 0.3) * 40vw))`) — bump `--phase` slightly on each poll tick (capped), not a real progress bar.
- `completed`: station layer on; engine idles at ~85% track.
- `error`: trigger buffer-shock animation once.

This keeps decor **correlated with training** without implying accurate job percent.

## Files to add/change

| Path | Change |
|------|--------|
| [`src/model_training/web/assets/railway/`](src/model_training/web/assets/railway/) | Add WebP (and PNG fallback) variants: max width ~1200px for landscapes, ~400px for face/icon; strip heavy metadata. Names: `engine-flat.webp`, `horizon.webp`, `tunnel.webp`, `face-shock.webp`, `station.webp`. |
| **New** [`src/model_training/web/railway.js`](src/model_training/web/railway.js) | Dwell timer, `#railway-toggle` lifecycle, stage DOM, localStorage, phase listener, reduced-motion guards. |
| [`src/model_training/web/app.js`](src/model_training/web/app.js) | `import { initRailwayEasterEgg } from "./railway.js"` when `mode === "quick"` (after `quick-mode` class). |
| [`src/model_training/web/quick.js`](src/model_training/web/quick.js) | Emit `mt-quick-phase` from `preview`, `launch`, `watch`, `display`, and error paths (~6 call sites). |
| [`src/model_training/web/styles.css`](src/model_training/web/styles.css) | Block under “Quick mode railway” (~80–120 lines): stage layers, masks, track SVG, tunnel arch, shock keyframes, `[data-railway="on"]` visibility, `#railway-toggle` reveal animation, hover ring on `#theme-toggle.railway-dwell`. |
| [`src/model_training/web/index.html`](src/model_training/web/index.html) | Optional empty `#railway-stage` for SSR clarity (or create entirely in JS). |

No backend changes; assets are already served from [`/assets`](src/model_training/api/app.py).

## Testing

- Extend or add [`tests/test_quick.py`](tests/test_quick.py) **only if** you add test hooks (e.g. `data-railway` in static HTML). Otherwise manual checklist:
  - Quick mode: hover theme 4s → railway button appears; click → gutters populate; reload persists.
  - Studio mode: no railway init.
  - Theme toggle still flips `data-theme` independently.
  - Form controls remain clickable; decor `pointer-events: none`.
  - Reduced motion: no drift animation.
- Optional Playwright snippet in [`codex/scripts/quick_browser.py`](codex/scripts/quick_browser.py): set `localStorage mt-railway=on` before snapshot for visual regression.

## Tastefulness guardrails

- Never place imagery inside inputs, buttons, or alerts (only beside/behind).
- Cap simultaneous visible layers at 2–3 (idle: horizon + engine; running: + tunnel; results: + station).
- No sound, no modal, no blocking confirm—pure opt-in chrome.
- If railway is off, zero network cost for decor images (lazy `loading="lazy"` or swap `background-image` only when toggled on).

```mermaid
flowchart LR
  subgraph idle [Idle_quick_mode]
    H[Horizon_halftone]
    E[Engine_on_track]
  end
  subgraph run [Job_running]
    T[Tunnel_on_q_progress]
    E2[Engine_advances]
  end
  subgraph done [Results]
    S[Station_strip]
  end
  idle --> run --> done
```