# Blender Guided Demo Studio (`agy-blender-demo`) Rules

Whenever the user asks to create, upgrade, inspect, or run a guided 3D modeling demo inside Blender:

1. **Read Active Plugin Settings First**:
   - Check `%USERPROFILE%\.gemini\config\agy-blender-demo.settings.json` (if present) before designing `model_geometry.py` and `model_demo.py`.
   - If the file does not exist yet, fall back cleanly to `Ultra` preset defaults (`speed: 1.45`, `gpu_backend: "opengl"`, `headless_first: true`, `output_dir: %USERPROFILE%\blender-demo`).

2. **Honor the Selected `detail_preset`** (unless the user explicitly overrides it in their prompt):
   - **`low`**: 12–20 steps (~45–60s), 15–35 logical objects, 1 Edit Mode step, 1-pass materials, 1-step studio.
   - **`medium`**: 25–45 steps (~1.5–2.5 min), 35–60 logical objects, 2 Edit Mode steps, 2–3 material stages, 1-step studio.
   - **`high`**: 50–75 steps (~3–4 min), 60–85 logical objects, 3–4 Edit Mode steps, wireframe inspect, 4 material stages, staged studio lights.
   - **`ultra`**: 80–120+ steps (~4.5–7 min), 80–140 granular logical objects, 4–6 Edit Mode steps, face-by-face mesh build, wireframe inspect, mechanical transform preview, 5–6 staged PBR material passes, 4-step staged studio lighting, and per-part `click_each=True` click ripples.

3. **Honor Environment & Feature Switches**:
   - Save new demos under `<output_dir>\<slug>\` (default `%USERPROFILE%\blender-demo\<slug>\`) unless the user names a different path.
   - Match HUD, step titles, and collection names to `language` (`id` = Bahasa Indonesia, `en` = English) unless the user asks otherwise.
   - Respect `gpu_backend` (`opengl` passes `--gpu-backend opengl`; `vulkan` omits it), `blender_exe` (if configured), `cinema_style` (`auto` / `clean` / `moody` / `blueprint`), and every boolean flag under `features` (`edit_mode`, `wireframe_inspect`, `mechanical_test`, `staged_materials`, `staged_studio_lights`, `click_each_ripples`, `curved_cyclorama`, `living_camera`, `chapter_cards`, `part_callouts`, `show_hud`, `show_screencast`).
   - **Headless-First Safety (`headless_first: true`)**: Never open a Blender GUI window or move the user's OS mouse cursor during build or testing without explicit user permission. Always verify silently first via `py_compile`, headless `model_geometry.py`, visual inspection of `contact_sheet.png`, and `run_headless_check.py`.

4. **Always Keep Output Folders 100% Portable**:
   - Copy `blender_demo_core.py`, `blender_demo_materials.py`, and `Jalankan Demo.bat` from this plugin's `skills/blender-guided-demo/scripts/` into every generated demo folder so the folder runs standalone on any Windows PC even without this plugin installed.
