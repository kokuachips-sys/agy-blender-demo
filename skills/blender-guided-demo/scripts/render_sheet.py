"""
render_sheet.py — Re-render cepat contact_sheet.png 4 sudut langsung dari file .blend proyek (headless).
Berguna setelah Anda mengedit warna/material/lampu di *_hasil.blend dan ingin memperbarui thumbnail di Galeri Studio.

Pemakaian:
  blender --background --factory-startup --gpu-backend opengl --python render_sheet.py -- <input.blend> <output.png> [--front=-Y]
"""
import json
import os
import sys

import bpy

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import blender_demo_core as core
import blender_demo_materials as matlib


def _parse_args():
    if "--" not in sys.argv:
        raise SystemExit("Usage: blender --background --python render_sheet.py -- <input.blend> <output.png> [--front=-Y]")
    args = sys.argv[sys.argv.index("--") + 1:]
    if len(args) < 2:
        raise SystemExit("Need <input.blend> and <output.png> arguments.")
    blend_path = os.path.abspath(args[0])
    out_png = os.path.abspath(args[1])
    front_axis = None
    for a in args[2:]:
        if a.startswith("--front="):
            v = a.split("=", 1)[1].strip().upper()
            if v in ("-Y", "+Y", "+X", "-X"):
                front_axis = v
    return blend_path, out_png, front_axis


def _infer_meta(blend_path, explicit_front):
    p_dir = os.path.dirname(blend_path)
    front = explicit_front
    interior = None
    cutaway_names = set()
    plan_path = os.path.join(p_dir, "import_plan.json")
    if os.path.isfile(plan_path):
        try:
            with open(plan_path, "r", encoding="utf-8-sig") as fh:
                plan = json.load(fh)
            if not front and plan.get("front_axis") in ("-Y", "+Y", "+X", "-X"):
                front = plan["front_axis"]
            interior = bool(plan.get("interior_mode"))
            cutaway_names = {str(n) for n in (plan.get("cutaway_objects") or []) if isinstance(n, str)}
        except Exception:
            pass
    if not front:
        # Coba baca front_axis dari model_demo.py bila ada
        demo_py = os.path.join(p_dir, "model_demo.py")
        if os.path.isfile(demo_py):
            try:
                txt = open(demo_py, "r", encoding="utf-8").read(8192)
                import re
                m = re.search(r'front_axis\s*=\s*["\']([+-][XY])["\']', txt)
                if m:
                    front = m.group(1).upper()
            except Exception:
                pass
    return front or "-Y", interior, cutaway_names


def main():
    blend_path, out_png, explicit_front = _parse_args()
    if not os.path.isfile(blend_path):
        raise SystemExit(f"[SHEET_RENDER] FAILED — file .blend tidak ditemukan: {blend_path}")

    front_axis, plan_interior, cutaway_names = _infer_meta(blend_path, explicit_front)
    interior_mode = bool(plan_interior)
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    core.exit_edit_mode()
    sc, _ = core.ensure_populated_scene()

    for obj in bpy.data.objects:
        if obj.type == "LIGHT":
            try:
                obj.visible_camera = False
            except Exception:
                pass
        if obj.name.startswith("Cutter_") or bool(obj.get("_demo_mod_support")):
            obj.hide_render = True
            obj.hide_viewport = True
        elif plan_interior is False and (bool(obj.get("_demo_cutaway")) or obj.name in cutaway_names):
            obj.hide_render = False
            obj.hide_viewport = False
        elif (plan_interior is True and (bool(obj.get("_demo_cutaway")) or obj.name in cutaway_names)) or (plan_interior is None and bool(obj.get("_demo_cutaway"))):
            obj.hide_render = True
            obj.hide_viewport = True

    model_col = bpy.data.collections.get("Model_Utama")
    targets = model_col if model_col is not None else [
        o for o in sc.objects
        if o.type in ("MESH", "CURVE", "SURFACE", "FONT", "META")
        and not o.hide_render
        and not o.hide_viewport
        and not o.name.startswith("Lantai_Studio")
    ]

    has_active_light = any(
        o.type == "LIGHT"
        and not o.hide_render
        and not o.hide_viewport
        and float(getattr(getattr(o, "data", None), "energy", 0.0) or 0.0) > 0.01
        for o in sc.objects
    )
    if sc.camera is None or not has_active_light:
        studio_col = core.ensure_collection("Studio")
        floor_mat = matlib.make_studio_floor("Mat_Lantai_Studio")
        if sc.camera is None:
            core.setup_auto_studio(targets, studio_col, mat_floor=floor_mat, front_axis=front_axis)
        else:
            for stg in ("floor", "key", "fill", "rim"):
                core.setup_studio_stage(targets, studio_col, stage=stg, mat_floor=floor_mat if stg == "floor" else None, front_axis=front_axis)

    # Pastikan clip kamera & cyclorama Lantai_Studio selaras dengan ukuran model
    b = core.compute_bounds(targets, include_hidden=False)
    r = max(0.002, float(b["radius"]))
    if sc.camera is not None and sc.camera.data is not None:
        sc.camera.data.clip_start = max(0.0002, min(0.05, r * 0.002))
        sc.camera.data.clip_end = max(1000.0, r * 140.0)
    floor_obj = bpy.data.objects.get("Lantai_Studio")
    if floor_obj is not None and floor_obj.type == "MESH":
        bpy.context.view_layer.update()
        cur_w = max(0.01, float(floor_obj.dimensions.x), float(floor_obj.dimensions.y))
        want_w = max(24.0, r * 60.0)
        if cur_w < want_w:
            mult = want_w / cur_w
            floor_obj.scale.x *= mult
            floor_obj.scale.y *= mult
        floor_obj.location.x = b["center"].x
        floor_obj.location.y = b["center"].y
        min_z = float(b["min"].z)
        want_fz = (0.0 if abs(min_z) <= 0.02 else min_z) - (0.025 if interior_mode else 0.0)
        if abs(floor_obj.location.z - want_fz) > 0.05 or floor_obj.location.z > min_z + 0.01:
            floor_obj.location.z = want_fz

    core.sanitize_render_scene(sc, sc.camera)
    parent = os.path.dirname(out_png)
    if parent:
        os.makedirs(parent, exist_ok=True)
    margin = 1.16 if interior_mode else 1.28
    core.render_4angle_contact_sheet(targets, out_png, front_axis=front_axis, margin=margin)

    if not os.path.isfile(out_png):
        raise SystemExit(f"[SHEET_RENDER] FAILED — file contact sheet tidak terbentuk: {out_png}")

    size_bytes = os.path.getsize(out_png)
    print(f"[SHEET_RENDER] OK | path={out_png} | bytes={size_bytes} | front={front_axis}", flush=True)


if __name__ == "__main__":
    main()
