"""
render_hq.py — Renderer Hero Still Cycles HQ (Auto-GPU/CPU + OpenImageDenoise + Adaptive Sampling + AgX) headless.
Berjalan 100% di background (--background), nol jendela GUI & nol gerak mouse.

Pemakaian:
  blender --background --factory-startup --python render_hq.py -- <input.blend> <output.png> [--samples=48] [--res=1920x1080] [--device=auto]
"""
import os
import sys

import bpy
from mathutils import Vector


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


def _ensure_camera_clip(cam):
    """Pastikan clip_start/clip_end kamera sesuai ukuran model tampak agar bebas clipping di skala ekstrem."""
    model_col = bpy.data.collections.get("Model_Utama")
    pool = list(model_col.all_objects) if model_col is not None else list(bpy.context.scene.objects)
    pts = []
    for o in pool:
        if o.type in ("MESH", "CURVE", "SURFACE", "FONT") and not o.hide_render and not o.hide_viewport and o.bound_box:
            mw = o.matrix_world
            for c in o.bound_box:
                pts.append(mw @ Vector(c))
    if not pts or cam.data is None:
        return
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    r = max(0.01, (mx - mn).length * 0.5)
    cam.data.clip_start = max(0.0005, min(0.05, r * 0.002))
    cam.data.clip_end = max(1000.0, r * 80.0)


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
        if obj.name.startswith("Cutter_") or bool(obj.get("_demo_cutaway")):
            obj.hide_render = True
            obj.hide_viewport = True

    if sc.camera is None:
        cam = bpy.data.objects.get("Kamera_Utama") or next((o for o in bpy.data.objects if o.type == "CAMERA"), None)
        if cam is None:
            raise SystemExit("[HQ_RENDER] FAILED — tidak ditemukan kamera di scene .blend.")
        sc.camera = cam
    _ensure_camera_clip(sc.camera)

    engine_used, dev_label = _configure_cycles(sc, samples, device_pref)
    sc.render.resolution_x = res_x
    sc.render.resolution_y = res_y
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"

    parent = os.path.dirname(out_png)
    if parent:
        os.makedirs(parent, exist_ok=True)
    sc.render.filepath = out_png
    bpy.ops.render.render(write_still=True)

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
