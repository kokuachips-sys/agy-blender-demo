"""
render_hq.py — Renderer Hero Still Cycles HQ (OpenImageDenoise + Adaptive Sampling + AgX) headless.
Berjalan 100% di background (--background), nol jendela GUI & nol gerak mouse.

Pemakaian:
  blender --background --factory-startup --python render_hq.py -- <input.blend> <output.png> [--samples=48] [--res=1920x1080]
"""
import os
import sys

import bpy


def _parse_args():
    if "--" not in sys.argv:
        raise SystemExit("Usage: blender --background --python render_hq.py -- <input.blend> <output.png> [--samples=48] [--res=1920x1080]")
    args = sys.argv[sys.argv.index("--") + 1:]
    if len(args) < 2:
        raise SystemExit("Need <input.blend> and <output.png> arguments.")
    blend_path = os.path.abspath(args[0])
    out_png = os.path.abspath(args[1])
    samples = 48
    res_x, res_y = 1920, 1080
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
    return blend_path, out_png, samples, res_x, res_y


def _configure_cycles(scene, samples):
    try:
        scene.render.engine = "CYCLES"
    except Exception:
        scene.render.engine = "BLENDER_EEVEE"
        return "BLENDER_EEVEE"

    cy = scene.cycles
    cy.device = "CPU"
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
    return "CYCLES"


def main():
    blend_path, out_png, samples, res_x, res_y = _parse_args()
    if not os.path.isfile(blend_path):
        raise SystemExit(f"[HQ_RENDER] FAILED — file .blend tidak ditemukan: {blend_path}")

    bpy.ops.wm.open_mainfile(filepath=blend_path)
    sc = bpy.context.scene

    # Pastikan semua lampu AREA tidak tampil sebagai kotak putih di kamera Cycles
    for obj in bpy.data.objects:
        if obj.type == "LIGHT":
            try:
                obj.visible_camera = False
            except Exception:
                pass
        if obj.name.startswith("Cutter_"):
            obj.hide_render = True
            obj.hide_viewport = True

    if sc.camera is None:
        cam = bpy.data.objects.get("Kamera_Utama") or next((o for o in bpy.data.objects if o.type == "CAMERA"), None)
        if cam is None:
            raise SystemExit("[HQ_RENDER] FAILED — tidak ditemukan kamera di scene .blend.")
        sc.camera = cam

    engine_used = _configure_cycles(sc, samples)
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
        f"res={res_x}x{res_y} | engine={engine_used}",
        flush=True,
    )


if __name__ == "__main__":
    main()
