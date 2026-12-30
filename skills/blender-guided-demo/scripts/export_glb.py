"""
export_glb.py — Exporter glTF 2.0 (.glb) headless yang bersih untuk proyek agy-blender-demo.
Otomatis menyaring koleksi Studio (lantai/lampu/kamera) serta objek helper Cutter_* tersembunyi,
menerapkan modifier, dan mengekspor .glb Y-up siap pakai untuk Three.js, Bevy/Rust, Unity, atau Godot.

Pemakaian:
  blender --background --factory-startup --python export_glb.py -- <input.blend> <output.glb>
"""
import os
import sys

import bpy


def _parse_args():
    if "--" not in sys.argv:
        raise SystemExit("Usage: blender --background --python export_glb.py -- <input.blend> <output.glb>")
    args = sys.argv[sys.argv.index("--") + 1:]
    if len(args) < 2:
        raise SystemExit("Need <input.blend> and <output.glb> arguments.")
    return os.path.abspath(args[0]), os.path.abspath(args[1])


def main():
    blend_path, out_glb = _parse_args()
    if not os.path.isfile(blend_path):
        raise SystemExit(f"[GLB_EXPORT] FAILED — file .blend tidak ditemukan: {blend_path}")

    bpy.ops.wm.open_mainfile(filepath=blend_path)
    if bpy.context.mode != "OBJECT":
        try:
            bpy.ops.object.mode_set(mode="OBJECT")
        except Exception:
            pass

    # Pilih objek model nyata saja (prioritaskan koleksi Model_Utama; singkirkan Studio, Light, Camera, Cutter_*)
    studio_col = bpy.data.collections.get("Studio")
    studio_names = {o.name for o in studio_col.all_objects} if studio_col is not None else set()
    model_col = bpy.data.collections.get("Model_Utama")
    pool = list(model_col.all_objects) if model_col is not None else list(bpy.context.scene.objects)

    bpy.ops.object.select_all(action="DESELECT")
    selected_count = 0
    for obj in pool:
        if obj.name in studio_names:
            continue
        if obj.type not in ("MESH", "CURVE", "EMPTY"):
            continue
        if obj.name.startswith("Cutter_"):
            continue
        if obj.hide_viewport or obj.hide_render:
            continue
        try:
            obj.select_set(True)
            selected_count += 1
        except RuntimeError:
            pass

    if selected_count == 0:
        raise SystemExit("[GLB_EXPORT] FAILED — tidak ada objek model yang bisa diekspor.")

    parent = os.path.dirname(out_glb)
    if parent:
        os.makedirs(parent, exist_ok=True)

    # Gunakan parameter aman lintas Blender 4.x / 5.x
    op_props = set(bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
    kwargs = {
        "filepath": out_glb,
        "export_format": "GLB",
        "use_selection": True,
        "export_yup": True,
        "export_apply": True,
        "export_cameras": False,
        "export_lights": False,
    }
    safe_kwargs = {k: v for k, v in kwargs.items() if k in op_props}
    bpy.ops.export_scene.gltf(**safe_kwargs)

    if not os.path.isfile(out_glb):
        raise SystemExit(f"[GLB_EXPORT] FAILED — file keluaran tidak terbentuk: {out_glb}")

    size_bytes = os.path.getsize(out_glb)
    print(f"[GLB_EXPORT] OK | path={out_glb} | bytes={size_bytes} | objs={selected_count}", flush=True)


if __name__ == "__main__":
    main()
