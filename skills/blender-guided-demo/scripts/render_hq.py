"""
render_hq.py — Renderer Hero Still Cycles HQ (Auto-GPU/CPU + OpenImageDenoise + Adaptive Sampling + AgX) headless.
Berjalan 100% di background (--background), nol jendela GUI & nol gerak mouse.

Pemakaian:
  blender --background --factory-startup --python render_hq.py -- <input.blend> <output.png> [--samples=48] [--res=1920x1080] [--device=auto]
"""
import json
import math
import os
import re
import sys

import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import blender_demo_core as core
import blender_demo_materials as matlib


def _parse_args():
    if "--" not in sys.argv:
        raise SystemExit("Usage: blender --background --python render_hq.py -- <input.blend> <output.png> [--samples=48] [--res=1920x1080] [--device=auto]")
    args = sys.argv[sys.argv.index("--") + 1:]
    if len(args) < 2:
        raise SystemExit("Need <input.blend> and <output.png> arguments.")
    blend_path = os.path.abspath(args[0])
    out_png = os.path.abspath(args[1])
    samples = 48
    res_x, res_y = 1920, 1080
    device_pref = "auto"
    for a in args[2:]:
        if a.startswith("--samples="):
            try:
                samples = max(8, min(512, int(a.split("=", 1)[1])))
            except ValueError:
                pass
        elif a.startswith("--res="):
            try:
                w, h = a.split("=", 1)[1].lower().split("x", 1)
                res_x = max(320, min(3840, int(w)))
                res_y = max(240, min(2160, int(h)))
            except ValueError:
                pass
        elif a.startswith("--device="):
            v = a.split("=", 1)[1].strip().lower()
            if v in ("auto", "cpu", "gpu"):
                device_pref = v
    return blend_path, out_png, samples, res_x, res_y, device_pref


def _select_cycles_device(scene, device_pref):
    """Deteksi GPU compute modern (OPTIX/CUDA/HIP/ONEAPI/METAL) secara aman, fallback otomatis ke CPU bila tidak didukung."""
    if device_pref == "cpu":
        scene.cycles.device = "CPU"
        return "CPU"

    try:
        addon = bpy.context.preferences.addons.get("cycles")
        if addon is None:
            scene.cycles.device = "CPU"
            return "CPU"
        cp = addon.preferences
        for backend in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"):
            try:
                cp.compute_device_type = backend
                if hasattr(cp, "refresh_devices"):
                    cp.refresh_devices()
                elif hasattr(cp, "get_devices"):
                    cp.get_devices()
                gpu_devs = [d for d in cp.devices if getattr(d, "type", "") == backend]
                if gpu_devs:
                    for d in cp.devices:
                        d.use = (getattr(d, "type", "") == backend)
                    scene.cycles.device = "GPU"
                    return f"GPU({backend})"
            except Exception:
                continue
    except Exception:
        pass

    scene.cycles.device = "CPU"
    return "CPU"


def _configure_cycles(scene, samples, device_pref):
    try:
        scene.render.engine = "CYCLES"
    except Exception:
        scene.render.engine = "BLENDER_EEVEE"
        return "BLENDER_EEVEE", "GPU"

    cy = scene.cycles
    dev_label = _select_cycles_device(scene, device_pref)
    cy.samples = int(samples)
    if hasattr(cy, "use_adaptive_sampling"):
        cy.use_adaptive_sampling = True
        cy.adaptive_threshold = 0.025
    if hasattr(cy, "use_denoising"):
        cy.use_denoising = True
    if hasattr(cy, "denoiser"):
        try:
            cy.denoiser = "OPENIMAGEDENOISE"
        except Exception:
            pass
    if hasattr(cy, "max_bounces"):
        cy.max_bounces = 8
        cy.diffuse_bounces = 4
        cy.glossy_bounces = 4
        cy.transmission_bounces = 6
        cy.transparent_max_bounces = 8

    # AgX color management jika tersedia di Blender 4.x / 5.x
    try:
        vt_items = [it.identifier for it in scene.view_settings.bl_rna.properties["view_transform"].enum_items]
        if "AgX" in vt_items:
            scene.view_settings.view_transform = "AgX"
    except Exception:
        pass
    return "CYCLES", dev_label


def _infer_front_axis(blend_path):
    p_dir = os.path.dirname(blend_path)
    plan_path = os.path.join(p_dir, "import_plan.json")
    if os.path.isfile(plan_path):
        try:
            with open(plan_path, "r", encoding="utf-8") as fh:
                v = str(json.load(fh).get("front_axis", "")).strip().upper()
            if v in ("-Y", "+Y", "+X", "-X"):
                return v
        except Exception:
            pass
    demo_py = os.path.join(p_dir, "model_demo.py")
    if os.path.isfile(demo_py):
        try:
            txt = open(demo_py, "r", encoding="utf-8").read(8192)
            m = re.search(r'front_axis\s*=\s*["\']([+-][XY])["\']', txt)
            if m:
                return m.group(1).upper()
        except Exception:
            pass
    return "-Y"


def _ensure_camera_clip_and_floor(cam, res_x, res_y):
    """Pastikan clip kamera, framing 9:16 portrait (anti-terpotong), & cyclorama Lantai_Studio selaras ukuran model."""
    model_col = bpy.data.collections.get("Model_Utama")
    pool = list(model_col.all_objects) if model_col is not None else list(bpy.context.scene.objects)
    pts = []
    for o in pool:
        if o.type in ("MESH", "CURVE", "SURFACE", "FONT") and not o.hide_render and not o.hide_viewport and o.bound_box:
            if o.name.startswith("Lantai_Studio") or o.name.startswith("Cutter_") or bool(o.get("_demo_mod_support")):
                continue
            mw = o.matrix_world
            for c in o.bound_box:
                pts.append(mw @ Vector(c))
    if not pts or cam.data is None:
        return
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    center = (mn + mx) * 0.5
    size = mx - mn
    r = max(0.01, size.length * 0.5)
    cam.data.clip_start = max(0.0005, min(0.05, r * 0.002))
    cam.data.clip_end = max(1500.0, r * 320.0)

    # Kompensasi FOV horizontal pada resolusi portrait (mis. 9:16 Shorts/Reels) agar kiri-kanan model tidak terpotong
    if res_y > res_x:
        lens_mm = float(getattr(cam.data, "lens", 50.0) or 50.0)
        sensor_w = float(getattr(cam.data, "sensor_width", 36.0) or 36.0)
        tan_v = (sensor_w * 0.5) / max(1.0, lens_mm)
        tan_h = tan_v * (float(res_x) / max(1.0, float(res_y)))
        hx, hy, hz = size.x * 0.5, size.y * 0.5, size.z * 0.5
        r_xy = math.hypot(hx, hy)
        need_dist = max(0.30, (r_xy * 1.24) / max(1e-4, tan_h), (hz * 1.28) / max(1e-4, tan_v))
        vec = cam.location - center
        if vec.length < 1e-4:
            vec = Vector((0.62, -0.70, 0.36))
        if vec.length < need_dist:
            cam.location = center + vec.normalized() * need_dist
            cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()

    floor_obj = bpy.data.objects.get("Lantai_Studio")
    if floor_obj is not None and floor_obj.type == "MESH":
        bpy.context.view_layer.update()
        cur_w = max(0.01, float(floor_obj.dimensions.x), float(floor_obj.dimensions.y))
        want_w = max(240.0, r * 220.0)
        if cur_w < want_w:
            mult = want_w / cur_w
            floor_obj.scale.x *= mult
            floor_obj.scale.y *= mult
        floor_obj.location.x = center.x
        floor_obj.location.y = center.y


def main():
    blend_path, out_png, samples, res_x, res_y, device_pref = _parse_args()
    if not os.path.isfile(blend_path):
        raise SystemExit(f"[HQ_RENDER] FAILED — file .blend tidak ditemukan: {blend_path}")

    bpy.ops.wm.open_mainfile(filepath=blend_path)
    sc = bpy.context.scene

    # Pastikan semua lampu AREA tidak tampil sebagai kotak putih di kamera Cycles & hormati cutaway/cutter
    for obj in bpy.data.objects:
        if obj.type == "LIGHT":
            try:
                obj.visible_camera = False
            except Exception:
                pass
        if obj.name.startswith("Cutter_") or bool(obj.get("_demo_cutaway")) or bool(obj.get("_demo_mod_support")):
            obj.hide_render = True
            obj.hide_viewport = True

    model_col = bpy.data.collections.get("Model_Utama")
    targets = model_col if model_col is not None else [
        o for o in sc.objects
        if o.type in ("MESH", "CURVE", "SURFACE", "FONT")
        and not o.hide_render
        and not o.hide_viewport
        and not o.name.startswith("Lantai_Studio")
    ]
    front_axis = _infer_front_axis(blend_path)
    has_active_light = any(o.type == "LIGHT" and not o.hide_render and not o.hide_viewport for o in sc.objects)

    if sc.camera is None:
        cam = bpy.data.objects.get("Kamera_Utama") or next((o for o in bpy.data.objects if o.type == "CAMERA"), None)
        if cam is None:
            studio_col = core.ensure_collection("Studio")
            floor_mat = matlib.make_studio_floor("Mat_Lantai_Studio")
            _, cam, _ = core.setup_auto_studio(targets, studio_col, mat_floor=floor_mat, front_axis=front_axis)
            has_active_light = True
        if cam is None:
            raise SystemExit("[HQ_RENDER] FAILED — tidak ditemukan kamera maupun objek untuk setup studio otomatis.")
        sc.camera = cam

    if not has_active_light:
        studio_col = core.ensure_collection("Studio")
        floor_mat = matlib.make_studio_floor("Mat_Lantai_Studio")
        for stg in ("floor", "key", "fill", "rim"):
            core.setup_studio_stage(targets, studio_col, stage=stg, mat_floor=floor_mat if stg == "floor" else None, front_axis=front_axis)

    _ensure_camera_clip_and_floor(sc.camera, res_x, res_y)
    core.sanitize_render_scene(sc, sc.camera)

    engine_used, dev_label = _configure_cycles(sc, samples, device_pref)
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"

    parent = os.path.dirname(out_png)
    if parent:
        os.makedirs(parent, exist_ok=True)
    sc.render.filepath = out_png
    try:
        bpy.ops.render.render(write_still=True)
    except Exception as exc:
        if engine_used == "CYCLES" and dev_label.startswith("GPU"):
            print(f"[HQ_RENDER] WARN — Cycles {dev_label} gagal ({exc}), beralih otomatis ke CPU...", flush=True)
            sc.cycles.device = "CPU"
            dev_label = "CPU(fallback)"
            bpy.ops.render.render(write_still=True)
        else:
            raise

    if not os.path.isfile(out_png):
        raise SystemExit(f"[HQ_RENDER] FAILED — file hasil tidak terbentuk: {out_png}")

    size_bytes = os.path.getsize(out_png)
    print(
        f"[HQ_RENDER] OK | path={out_png} | bytes={size_bytes} | samples={samples} | "
        f"res={res_x}x{res_y} | engine={engine_used} | device={dev_label}",
        flush=True,
    )


if __name__ == "__main__":
    main()
