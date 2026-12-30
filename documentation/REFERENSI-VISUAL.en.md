# Visual References and Page Design

Source: the external reference pack (`Creative_Studio_Reference_Pack.zip`, archived under `documentation\\references\\`—five SVG mockups plus a visual guide) compared with the actual implementation (`ui\\src\\*`, tokens in `scripts\\gen_ui_css.py`, audit results dated 2026-12-28). Mockups illustrate composition concepts; they are not pixel-perfect specifications. Every feature claim below is verified against code, not inferred from a mockup.

Related documents (not duplicated here):
- Design principles, tokens, shell, i18n, and audit criteria → §8 of `ARSITEKTUR-DAN-OPERASI.md`.
- Feature status by area and gaps → §3 of `Master-Audit-dan-Roadmap.md`.
- API and data contracts → `API-DAN-KONTRAK-DATA.md`.

---

## 1. Visual direction: mockup vs. implementation

| Aspect | Reference mockup | Actual (`gen_ui_css.py`) | Decision |
|---|---|---|---|
| Dark base | Cool blue-neutral dark (`#0B1016`–`#171F29`) | Neutral dark (`--bg:#0A0B0C`, `--panel:#121416`, `--panel-2:#1B1E21`) | **Keep actual.** A parallel light theme (`html.light`) also exists and is absent from the mockup. |
| Accent | Teal/cyan (`#37C6B0`→`#5CA9E8` gradient) | Lime (`--accent:#D1FE17`, `--accent-2:#E0FF5C`, dark accent text `#0C0E08`) | **Keep actual.** Lime is the studio identity; the mockup accent only reinforces the principle “use one action color sparingly.” |
| Accent gradient | Linear gradient on bars/panels | Flat color tokens; no decorative gradient | **Actual is cleaner**, consistent with the mockup principle to avoid excessive gradients. |
| Status colors | Not standardized | `--ok:#3ECF8E`, `--warn:#E8B339`, `--err:#F47C7C` (also defined for light theme) | Actual implementation already has complete status semantics. |
| Sidebar | 76 px icon rail, 5 items | Navigation rail with 5 tabs and i18n labels | Equivalent; mockup confirms the five-page pattern. |
| Typography | Arial, clear label/heading hierarchy | System font plus `.label`/`.img-screen-title` classes; audit checks clipping and ellipsis | Actual passed the 60-state audit at the dated snapshot. |

Interaction principles from the reference pack that are **already reflected** in the implementation (audit evidence): job/error status remains visible (job panel and badges); delete/overwrite requires confirmation (approval + `REASON_OVERWRITE`); editing is non-destructive (source files are not overwritten; outputs go to `output\\`); every screen has an empty state (included in the 60-state audit); responsive behavior was checked at 390×844 (drawer/tabs rather than three cramped columns).

Principles **not yet present** in the implementation (candidates, not promises):
- Separate audio and subtitle tracks in the Video timeline (currently: clip timeline and presets; audio/subtitle are part of FFmpeg processing).
- A layer-property inspector in Motion (currently: brief form and project gallery, not a layer editor).
- A “Model Catalog” card with per-model verification status in System → **implemented on 2026-12-28**: the System “Model Catalog” card displays per-file installation status (filesystem check) and SHA256 from `logs\\model-downloads.json`; model list comes from `core\\download_models.py` (see §2.5).

---

## 2. Page-by-page references

Format: information hierarchy → main components → states → interactions → responsive behavior → differences from mockup.

### 2.1 Home (Dashboard)

- **Actual:** orchestrator panel (prompt bar → plan → intent badge → approve/reject buttons), project panel, lightweight machine status. Sources: `ui\\src\\screens\\home.html` and `ext\\home.js`.
- **Mockup:** summary metrics (active projects, running jobs, assets, exports), recent projects, progress-based job queue, quick actions, and AI mode chip.
- **Difference:** the mockup has aggregate-stat cards and a progress-based job queue. Aggregate metrics were **implemented on 2026-12-28** (four cards: active projects, running jobs, media assets, completed exports—calculated client-side from already-loaded data, without a new endpoint). A progress-based job queue is still absent. The mockup’s AI mode chip corresponds more closely to the actual mode card on the System screen, not Home.
- **Note:** the mockup’s “Assets 128” assumes a global asset library; current count is derived from `videos` (local media library). Audit gap #18 (cross-type asset library) remains open in Stage 5.

### 2.2 Image Studio

- **Actual:** choose a test/uploaded photo → AI edit mode (ComfyUI/Qwen-Image-Edit) or local adjustments (7 sliders + geometry) → job → result and thumbnail. Includes preview and source/result comparison.
- **Mockup:** three columns—prompt and controls (left), canvas (center), asset inspector and version history (right). “Generate” (text-to-image) is separate from “Edit image.”
- **Difference:** (a) the mockup presents text-to-image as the primary action; the actual app supports editing only (text-to-image is audit gap #4, Stage 8); (b) per-asset inspector and version history are absent—history is at job/project level; (c) the actual layout already follows the guide’s suggested “controls → canvas → result” pattern.

### 2.3 Video Studio

- **Actual** (the richest screen, and the largest of the five HTML screens): video project selection and CRUD; media library with filters (all/project/results) and search; preview with source/result toggle, seek, and fullscreen; interactive clip timeline (ordering, per-clip transitions, timeline seeking); per-project export presets; clip inspector; nine editing operations; moment compilation.
- **Mockup:** media bin → 16:9 preview → three-track timeline (video/audio/subtitle) → AI tools panel (smart highlights, auto storytelling, auto cut, auto subtitles, audio cleanup, auto reframe).
- **Difference:** (a) separate audio/subtitle tracks are absent; (b) some mockup “AI tools” exist as operation registry and auto-compile, but “Auto subtitles” and “Auto storytelling” do not yet (gaps #6 and #23); (c) the actual timeline exceeds the mockup in some areas (per-clip transitions and presets; commits `f9938bf`/`08c2d61`).

### 2.4 Motion Graphics

- **Actual:** two views (project gallery / create new); five-step wizard (brief → story → compose/scaffold → render → result); four registered templates (title/quote/promo/social); per-project asset upload; compose copies instructions to an external agent (`mvComposeHint`).
- **Mockup:** scene/layer workspace with stage preview, keyframe timeline, and layer-property inspector (position, scale, opacity, duration, easing).
- **Difference:** the mockup depicts an in-app layer/keyframe editor; the actual app scaffolds HyperFrames projects and renders them. Detailed editing happens in the generated project code. This is an existing design decision (the development plan defers arbitrary catalog blocks beyond the four templates), not necessarily a defect.
- **Do not copy blindly from the mockup:** a layer panel and keyframe inspector should not be forced into the product while scaffold-and-render meets the use case.

### 2.5 System

- **Actual:** AI mode card (GET/POST `/api/mode`, ID+EN, honest status text for each mode), Resource Manager status (status/pause/resume/recover), runtime health, model downloads (SHA256), benchmarks, and logs.
- **Mockup:** AI controllers and routing, resource monitor (VRAM/RAM/CPU), model catalog with “Status: verify,” jobs and diagnostics (including “Waiting for approval”).
- **Difference:** (a) per-model “Model Catalog” status → **implemented on 2026-12-28**: the System “Model Catalog” card (see §1 and `GET /api/models`); (b) “waiting for approval” queue status is not yet on System (approvals are visible on Home only); (c) actual resource monitoring uses `/api/status` and self-test, consistent with the mockup principle “observe first; never interrupt” (the Resource Manager does not interfere with an active Qwen4 session).

---

## 3. Design decisions (reference pack + audit)

1. **Actual tokens and themes take precedence over the mockup palette.** Lime plus parallel dark/light themes passed the dated audit; there is no reason to migrate colors.
2. **Keep five pages.** The mockup confirms the existing five-tab structure; no additional page is required by the reference.
3. **Keep the two controller paths plus adaptive routing** (Qwen4/Strata; OpenCode Free; Adaptive as an automatic choice)—consistent with §6 of the architecture document and roadmap Stages 1–3. The mockup illustrates a target, not current implementation (`free` is still a stub in the cited snapshot).
4. **A mockup is not evidence of a feature.** Labels and figures in the SVGs (for example, an “Adaptive Mode” active badge or “128 assets”) are concepts; actual status is recorded in §3 of `Master-Audit-dan-Roadmap.md`.
5. **Low-to-medium UI priorities:** aggregate job/asset cards on Home, model-status card on System, and approval badge on System. The first two are described as additive and do not require a new API contract; the approval badge remains a candidate.

## 4. User decisions (2026-12-28)

- **Home aggregates: IMPLEMENTED** — summary cards (active projects, running jobs, assets, exports) on Home, added using existing endpoint data.
- **Model Catalog card on System: IMPLEMENTED NOW** — per-model status (installed/not installed + hash) from `/api/models` and `logs\\model-downloads.json`.
- **Separate audio/subtitle tracks in Video timeline: AFTER STAGES 6–7** (pending Whisper/Supertonic).
- **Mockup pack: ARCHIVED** permanently under `documentation\\references\\` (five SVGs, guide, and original prompt).

## 5. File summary

- Created: `documentation\\REFERENSI-VISUAL.md` (this document), `documentation\\API-DAN-KONTRAK-DATA.md`, and the archived mockup pack under `documentation\\references\\`.
- Updated: `documentation\\README.md` (index).
- Not changed: source code, UI, configuration, or runtime. No heavy tests were run; Qwen4 was not interrupted.
