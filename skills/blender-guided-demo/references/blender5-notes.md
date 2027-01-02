# Blender 5.x, UI Calibration, Complex Models & Plugin Notes

## 1. Blender 5.x Compatibility Gotchas
- **Render engine enum:** Use `BLENDER_EEVEE` (not `BLENDER_EEVEE_NEXT`).
- **Boolean solver enum in Blender 5.3:** Valid identifiers are `['FLOAT', 'EXACT', 'MANIFOLD']` (`FAST` was renamed to `FLOAT`). `add_boolean_cut_phase` validates against `bl_rna` automatically.
- **Edit Mode context mode string:** `bpy.ops.object.mode_set(mode="EDIT")` enters Edit Mode, while `bpy.context.mode` reports `"EDIT_MESH"` (not `"EDIT"`).
- **Avoid `gpu.state.line_width_set()` deprecation warnings:** Draw thicker rings using 2 concentric `LINE_STRIP` calls offset by `1.5px`.
- **Avoid `Material.use_nodes` deprecation warnings:** Always use `ensure_nodes(datablock)`.
- **Thin glass vs solid glass in Blender 5.x EEVEE:** Combining `surface_render_method = "DITHERED"` + `Transmission = 0.94` + `Alpha < 1.0` on thin windows/lenses creates noisy blotches. `matlib.make_glass(..., mode="thin")` (default in `v0.4.0`) uses glossy `BLENDED` glass for crystal-clear interiors; pass `mode="solid"` for thick solid refractive glass (`Alpha = 1.0`).
- **Model front axis (`front_axis`):** Automotive/CAD models often face `+Y` instead of `-Y`. Pass `front_axis="+Y"` to `DemoDirector`, `setup_auto_studio()`, and `render_4angle_contact_sheet()` so Key lights and front 3/4 cameras always align with the true front of the model.
- **PID-exact Win32 window targeting (`v0.5.1+`):** `find_blender_hwnd()` matches `os.getpid()` + `GHOST_WindowClass`, preventing folders/browsers whose titles contain `"Blender"` from ever hijacking focus or screen coordinates.
- **HiDPI 1440p/4K HUD scaling & zero cursor teleport (`v0.5.1+`):** HUD bar, Screencast widget, fonts, and callout margins scale proportionally with `get_ui_scale()`; `move_cursor_smooth()` enforces a velocity cap + exponential ease-out during staggered assemblies, and Edit Mode / Modifier sweeps glide cleanly into multi-point 3D polylines.
- **Plugin Settings Sync (`v0.6.1`):** `blender_demo_core.py` reads `%USERPROFILE%\.gemini\config\agy-blender-demo.settings.json` for default `speed`, `show_hud`, and `show_screencast` when available, while CLI `--speed` always overrides it and missing settings fall back cleanly for 100% portability.
- **Strict headless QA (`run_headless_check.py`):** Verifies exact step sequence (`1..total_steps`, no duplicates/skips), catches Edit Mode selectors matching `0` elements, flags hidden non-cutter objects, and checks geometry/grounding/normals.
- **Clean `RENDERED` viewport showcase:** Disable overlays (`show_extras`, `show_relationship_lines`, `show_floor`, `show_axis_x`, `show_axis_y`, `show_cursor` = `False`) and set `light_obj.visible_camera = False` on every `AREA` light.
- **Native Blender 5.x H.264 MP4 video (`v0.11.0+`):** Set `scene.render.image_settings.media_type = "VIDEO"` (when available on Blender 5.x) before `file_format = "FFMPEG"`, `ffmpeg.format = "MPEG4"`, `ffmpeg.codec = "H264"`, and `use_file_extension = False` for exact output path. On portrait `9:16` resolutions (`res_y > res_x`), `sensor_fit="AUTO"` binds `sensor_width` to vertical FOV.
- **Universal `.blend` Importer (`v0.10.0+`):** Auto-packs external images, localizes linked libraries, bakes `EMPTY` parents (FBX/GLB), preserves `ARMATURE` poses, auto-splits single joined meshes, centers XY & grounds Z, uses in-place `slot.link="OBJECT"` clay swaps (preserving multi-material `poly.material_index`), caps Edit Mode at `≤ 25,000` polys, supports Interior Cutaway (`_demo_cutaway`), and detects `front_axis` automatically (`--front=auto`).
- **Cycles Auto-GPU/CPU (`render_hq.py`, `v0.11.0+`):** `--device=auto` probes `OPTIX`/`CUDA`/`HIP`/`ONEAPI`/`METAL` safely via `refresh_devices()` and automatically falls back to `CPU` on legacy GPUs (e.g., GT 710) with zero crashes.
- **Live Broadcast Timer HUD (`v0.12.0`):** Displays real-time `MM:SS / MM:SS` elapsed & dynamically adjusted total duration beside the shortcut pill; pressing `ESC` immediately clears target rings and ripples cleanly.
- **Dynamic OCIO Color Management Enums in Blender 5.3 (`v0.31.0`):** `scene.view_settings.bl_rna.properties["view_transform"].enum_items` and `bl_rna.properties["look"].enum_items` only return `['NONE']` because OCIO view transforms and looks are dynamic enums. Always assign `vs.view_transform = "AgX"` and `vs.look = "AgX - Medium High Contrast"` / `"AgX - High Contrast"` directly inside `try / except`, and preserve safe AgX looks in `sanitize_render_scene()`.
- **Cinema Grade Studio & Reel (`v0.31.0`):** `_create_curved_cyclorama_mesh()` builds a 360° seamless infinity dish (zero horizon seam, zero 360° camera occlusion); `resolve_studio_mood()` + `apply_studio_mood()` support `clean`, `moody`, and `blueprint` moods; `render_turntable.py --mode=cinematic` adds a 4-beat `BEZIER` seamless loop + `TRACK_TO` pivot + `58mm` lens + `f/4.5` DOF (applied after `sanitize_render_scene()`).

## 2. GPU / Vulkan Popup Fallback
- Older GPUs (e.g., NVIDIA GeForce GT 710) lack `VK_KHR_dynamic_rendering` and trigger a Vulkan popup on Blender 5.3 unless launched with `--gpu-backend opengl`.
- `Jalankan Demo.bat` defaults to `--gpu-backend opengl` for universal portability. Pass `vulkan` as the first argument on modern GPUs if desired, and any extra CLI args (`--speed=1.6`, etc.) are forwarded automatically after `--`.

## 3. Exact Verified UI Calibration (Blender 5.3, `ui_scale=1.0`, 1920x1080 Maximized)
- 3D object targets use `location_3d_to_region_2d` — **exact at any resolution or DPI**.
- Header Viewport Shading centers (`VIEW_3D` `HEADER`, offsets from right edge, scaled by `get_ui_scale()` — pixel-verified dead-center; avoids 4K HiDPI double-scaling):
  - `WIREFRAME`: `96`, `SOLID`: `76`, `MATERIAL`: `58`, `RENDERED`: `38`
- Properties `NAVIGATION_BAR` tab centers (from top of `NAVIGATION_BAR`, 28px row pitch, scaled by `get_ui_scale()` — pixel-verified dead-center for active `MESH`; automatically shifts `-28px` for `DATA`/`MATERIAL` when active object is `CURVE`):
  - `TOOL`: `22`, `RENDER`: `58`, `OUTPUT`: `86`, `VIEW_LAYER`: `114`, `SCENE`: `142`
  - `WORLD`: `198`, `COLLECTION`: `234`
  - `OBJECT`: `270`, `MODIFIER`: `298`, `PARTICLE`: `326`, `PHYSICS`: `354`, `CONSTRAINT`: `382`, `DATA`: `410`, `MATERIAL`: `438`
- **Custom PC / theme override:** Copy `templates/ui_calibration.example.json` as `ui_calibration.json` next to `model_demo.py` to override offsets without editing Python.
- **Crosshair visual check (only with user permission):**
  `Jalankan Demo.bat calibrate` (or `blender.exe --factory-startup --gpu-backend opengl --python model_demo.py -- --calibrate=cal.png --auto-quit`)

## 4. Tips for Low / Medium / High / Ultra Presets
- **`low` (12–20 steps):** Ideal for quick props, simple chairs/tables, or fast ~1 minute clips.
- **`medium` (25–45 steps):** Ideal for furniture, electronics, or everyday products (~1.5–2.5 min).
- **`high` (50–75 steps):** Ideal for detailed machinery, stylized architecture, or hero props (~3–4 min).
- **`ultra` (80–120+ steps):** Ideal for full automotive vehicles, mecha, and YouTube showcases (~4.5–7 min): decompose sub-assemblies into `80–140` individual Blender objects, enable `click_each=True`, include 4–6 Edit Mode contour steps, `add_mesh_build_phase`, 5–6 staged PBR passes, and 4-step studio lighting via `add_studio_stage_phase`.
- Always use `core.instance_object` for repeated hardware and `core.set_subsurf_preview_mode(col, preview=True)` during animation to maintain silky FPS.

## 5. Live Recording Controls & Honesty Rule
- **`SPACE`**: Pause / Resume (timers compensate automatically; foreground window only).
- **`→` (Right Arrow)**: Skip / fast-finish current phase (foreground window only).
- **`↑` / `↓` (Up / Down Arrow)**: Adjust live playback speed (`0.5×` – `3.0×`, foreground window only).
- **`ESC`**: Emergency stop anytime (works globally; restores Edit Mode, Subsurf levels, and cleans temporary `DemoBuild` modifiers).
- **Honesty:** Mouse movement is genuine Win32 `SetCursorPos`; keyboard badges & LMB/MMB/RMB highlights are visual overlays synced to `bpy` steps (not global `SendInput`).

## 6. Persistent Settings Storage
- User settings live at `%USERPROFILE%\.gemini\config\agy-blender-demo.settings.json`, completely separate from the plugin code folder (`~/.gemini/config/plugins/agy-blender-demo/`).
- Updating or reinstalling the plugin from GitHub never overwrites the user's chosen preset, speed, GPU backend, or output directory.
