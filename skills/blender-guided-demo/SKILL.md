---
name: blender-guided-demo
description: >-
  Build portable, record-ready, inside-Blender 3D modeling guided demos on
  Windows with zero add-ons/MCP/pip dependencies: accurate DPI-aware automated
  mouse movement synced to 3D projections and Blender UI buttons, animated
  step-by-step geometry construction (Low/Medium/High/Ultra detail presets from
  12 to 120+ steps), real Edit Mode steps, procedural PBR material library,
  in-viewport HUD + Screencast Keys & Mouse widget, portable .bat launcher,
  plugin settings integration, and headless-first visual verification. Use
  whenever the user asks to create a Blender 3D model demo, tutorial animation,
  guided build, or wants to watch/record the mouse and modeling process inside
  Blender.
---

# Blender Guided Demo (Plugin & Engine v0.31.0)

Create a self-contained, single-folder, Windows-portable Blender guided modeling
demo — from quick 12-step props to Ultra-Detail 80–120+ step multi-chapter
builds — using the reusable engine bundled in **`agy-blender-demo`** (zero
Blender add-ons, zero MCP, zero `pip install`, and no separate Windows Python
required to run).

## Skill Assets

- Core engine (`v0.31.0`): [blender_demo_core.py](./scripts/blender_demo_core.py)
- PBR material library (`v0.5.1`): [blender_demo_materials.py](./scripts/blender_demo_materials.py)
- Portable launcher: [Jalankan Demo.bat](./scripts/Jalankan%20Demo.bat)
- Headless QA & subtitle runner: [run_headless_check.py](./scripts/run_headless_check.py)
- Headless universal 3D (`.blend`/`.glb`/`.gltf`/`.fbx`/`.obj`/`.stl`) → demo converter: [import_blend_to_demo.py](./scripts/import_blend_to_demo.py)
- Headless glTF 2.0 (.glb) exporter: [export_glb.py](./scripts/export_glb.py)
- Headless Cycles HQ hero renderer: [render_hq.py](./scripts/render_hq.py)
- Headless 4-angle contact sheet thumbnail renderer: [render_sheet.py](./scripts/render_sheet.py)
- Headless 360° Turntable & Cinematic Product Reel MP4 video renderer (H.264 built-in): [render_turntable.py](./scripts/render_turntable.py)
- Geometry starter: [model_geometry_template.py](./templates/model_geometry_template.py)
- Demo starter: [model_demo_template.py](./templates/model_demo_template.py)
- UI calibration override example: [ui_calibration.example.json](./templates/ui_calibration.example.json)
- Blender 5.x, UI calibration & plugin notes: [blender5-notes.md](./references/blender5-notes.md)

## Plugin Settings (`agy-blender-demo.settings.json`)

Before authoring a demo, inspect `%USERPROFILE%\.gemini\config\agy-blender-demo.settings.json`
(managed via the **Blender Demo Studio** panel or `Buka Pengaturan.bat`):

| Preset | Target Steps | Objects | Chapters | Edit Mode | Materials | Studio | Est. Duration |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`low`** | 12–20 | 15–35 | 2–3 | 1× | 1 stage | 1 step | ~45–60s |
| **`medium`** | 25–45 | 35–60 | 3–5 | 2× | 2–3 stages | 1 step | ~1.5–2.5 min |
| **`high`** | 50–75 | 60–85 | 5–6 | 3–4× | 4 stages | Staged | ~3–4 min |
| **`ultra`** | 80–120+ | 80–140 | 6–8 | 4–6× | 5–6 stages | 4-step staged | ~4.5–7 min |

At runtime inside Blender, `blender_demo_core.py` (`v0.31.0`) automatically reads
`speed`, `language` (`id` / `en`), `cinema_style` (`auto` / `clean` / `moody` / `blueprint`), and `features` (`curved_cyclorama`, `living_camera`, `chapter_cards`, `part_callouts`, `show_hud`, `show_screencast`, etc.) from
`agy-blender-demo.settings.json`, plus 3-tier UI calibration (`DEFAULT` ← global PC `~/.gemini/config/agy-blender-demo.ui_calibration.json` ← project-local `ui_calibration.json`), and supports `--export-srt` to output YouTube `.srt` subtitles & chapter timestamps!

## Workflow

1. **Read settings & create a standalone output folder** under `<output_dir>\<slug>\` (default `%USERPROFILE%\blender-demo\<slug>\`, unless the user specifies another directory).
2. **Copy reusable runtime files into that folder** so the demo folder stays 100% portable when copied to another PC:
   - `scripts/blender_demo_core.py` → `<out>/blender_demo_core.py`
   - `scripts/blender_demo_materials.py` → `<out>/blender_demo_materials.py`
   - `scripts/Jalankan Demo.bat` → `<out>/Jalankan Demo.bat`
3. **Author `<out>/model_geometry.py`** (based on `templates/model_geometry_template.py`):
   - Real-world scale: `1 unit = 1m`, grounded cleanly at `z = 0.0`.
   - Use **single-source-of-truth constants and frame/surface helper functions** so every joint, brace, foot, bolt, and detail aligns with zero gaps or clipping.
   - Match object granularity to `detail_preset`: decompose assemblies into individual logical Blender objects (`80–140` objects for `ultra`, `15–35` for `low`).
   - Use `blender_demo_materials` (`v0.5.1`) presets (`make_wood`, `make_metal` including `brushed_aluminum` & `brushed_steel`, `make_carbon_fiber`, `make_car_paint` with clearcoat + `orange_peel` + `metallic_flakes`, `make_glass` with `mode="thin"` BLENDED for clean EEVEE windows/lenses vs `mode="solid"` raytrace, `make_emission`, `make_rubber`, `make_plastic` with optional `grain`, `make_fabric`, `make_leather`, `make_concrete`, `make_ceramic`) — all Object-space mapped with `tex_scale` support.
   - For repeated parts (bolts, rivets, spokes, legs, casters, wheels), use `core.instance_object(...)` to keep memory low and viewport FPS silky smooth.
   - Assign materials via `core.assign_material([...], mat)` (supports nested lists & instanced meshes idempotently).
   - Keep objects organized in collections (`Model_Utama`, `Studio`) with clear names matching `settings.language` (`id` or `en`).
   - Pass `front_axis` (`"-Y"` default, or `"+Y"` for automotive/CAD) consistently to `core.setup_auto_studio(col, studio_col, mat_floor=..., front_axis=...)` and `core.render_4angle_contact_sheet(col, out_path, front_axis=...)`.
   - For dimensionally accurate models, call `core.validate_dimensions(specs, out_json_path=...)` to verify millimeter tolerances automatically.
   - Keep the headless CLI block (`__main__`) running `core.audit_scene_geometry(col)` + `core.render_4angle_contact_sheet(col, out_path, front_axis=...)` (+ `core.render_detail_shot(...)` for intricate areas) using `BLENDER_EEVEE`.
4. **Author `<out>/model_demo.py`** (based on `templates/model_demo_template.py`):
   - Import and subclass `core.DemoDirector` from `blender_demo_core` (pass `front_axis="+Y"` if the model faces `+Y`).
   - Do **not** rewrite HUD drawing, Screencast Keys, click ripples, PID-exact Win32 cursor projection, timer loop, or `SPACE`/`RIGHT`/`UP`/`DOWN`/`ESC` controls unless fixing a genuine core bug.
   - Start cleanly with `self.add_countdown(...)` + `self.add_intro_clear_scene(step1=1, step2=2, next_orbit=...)`.
   - Follow active preset & `features` toggles:
     - Organize steps into Chapters via `self.add_chapter(idx, total, title)`.
     - Use **`self.add_camera_glide(...)`** (shortest-arc yaw!) and **`self.add_focus_phase(...)`** for clean camera flow.
     - Mix construction presets:
       - `add_scale_reveal_phase` (`scale_from_center=True`, `click_each=True` when `click_each_ripples` is on)
       - `add_slide_assembly_phase` (exploded-view slide-in, Parent-Child safe, `click_each=True`)
       - `add_mesh_build_phase` (face-by-face mesh construction via auto-cleaned `DemoBuild` modifier)
       - `add_tube_phase` / `add_tubes_phase` (single or paired `CURVE` / `MESH` builds)
       - `add_modifier_ramp_phase` (`Array`, `Screw`, `Solidify`, `Bevel`, `Subsurf`, `Mirror`, multi-waypoint 3D contour sweeps)
       - `add_boolean_cut_phase` (single or multiple cutters with sequential click ripples)
       - `add_edit_mode_phase` (when `features.edit_mode` is true: bright orange highlights, 3D contour `sweep_pts`, `clean_modifiers=True`, automatic zero-match validation)
       - `add_object_transform_phase` (when `features.mechanical_test` is true: smooth steering/door/mechanism preview with `ping_pong=True`)
       - `add_wireframe_inspect_phase` (when `features.wireframe_inspect` is true: brief topology showcase with skip-safe shading restore)
       - `add_ui_action_phase` (precision cursor clicks on Shading or Properties tabs with confirmation badge)
       - Multi-stage `add_material_apply_phase` (when `features.staged_materials` is true: auto-selects target object into Properties panel; `switch_to_material_preview=True` on pass 1, `False` on subsequent groups)
       - `add_studio_stage_phase` (when `features.staged_studio_lights` is true: `floor` → `key` → `fill` → `rim`)
     - Call `core.set_subsurf_preview_mode(self.col, preview=True)` during heavy animation and restore before `RENDERED` / auto-save.
   - Finish cleanly using `add_material_apply_phase(...)`, `add_studio_stage_phase(...)` / `add_rendered_studio_phase(...)`, `add_orbit_phase(...)` 360° showcase, and `add_save_and_finish(...)`.
5. **Verification Policy — Headless-First (Respect User's Workspace):**
   - **Never launch a Blender GUI window or move the OS mouse without the user's explicit permission** (unless the user explicitly asked for a live run).
   - **Step A — Automatic Silent Checks (ALWAYS run in background):**
     1. Syntax check: `python -m py_compile model_geometry.py model_demo.py blender_demo_core.py blender_demo_materials.py`.
     2. Headless geometry audit + 4-angle contact sheet (+ detail close-ups):
        `blender.exe --background --factory-startup --gpu-backend opengl --python model_geometry.py -- contact_sheet.png`
        - Confirm `[AUDIT] PASS` and visually inspect rendered sheets.
     3. **Mandatory headless full timeline dry-run** using bundled `scripts/run_headless_check.py`:
        `blender.exe --background --factory-startup --gpu-backend opengl --python <skill>/scripts/run_headless_check.py -- <out>`
        - Confirms exact step sequence `1..total_steps`, zero empty Edit Mode selections, `[AUDIT] PASS`, and `[CHECK] ALL_PASSED!`.
   - **Step B — Live GUI Smoke & Visual Check (ASK PERMISSION FIRST, unless user requested it):**
     - `blender.exe --factory-startup --gpu-backend opengl --python model_demo.py -- --speed=3.5 --auto-quit --shot=cek_demo.png` (or `--no-move-mouse`).
   - **Step C — UI Crosshair Calibration (ONLY when approved, on new PCs/DPI/Blender versions):**
     - `Jalankan Demo.bat calibrate` (copy `templates/ui_calibration.example.json` to `<out>/ui_calibration.json` to override offsets).
   - **Step D — Cleanup:** Delete temporary `cek_*.png` / `cal*.png` / `__pycache__` verification artifacts.
6. **Brief the user clearly:**
   - List created files with clickable `file:///` links.
   - Summarize preset used, `[AUDIT]` report, visual inspection, and `run_headless_check.py` result.
   - Explain controls: double-click `Jalankan Demo.bat`, **`SPACE`** = Pause/Resume, **`→`** = Skip step, **`↑` / `↓`** = Live speed adjustment, **`ESC`** = Emergency stop.
   - Be honest: mouse movement is real Win32 `SetCursorPos`, while `KEYS / MOUSE` highlights are **visual overlays synced to `bpy` actions** (not global `SendInput`).
