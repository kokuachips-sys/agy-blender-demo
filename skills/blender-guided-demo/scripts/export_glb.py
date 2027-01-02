"""
export_glb.py — Exporter glTF 2.0 (.glb) headless yang bersih untuk proyek agy-blender-demo (v0.11.0).
Otomatis menyaring koleksi Studio (lantai/lampu/kamera) serta objek helper Cutter_* tersembunyi,
memulihkan sementara objek Interior Cutaway (_demo_cutaway) agar model ruangan tetap utuh,
mendukung MESH/CURVE/SURFACE/FONT/ARMATURE/EMPTY, menerapkan modifier, dan mengekspor .glb Y-up
siap pakai untuk Three.js, Bevy/Rust, Unity, atau Godot.

Pemakaian:
  blender --background --factory-startup --python export_glb.py -- <input.blend> <output.glb>
"""
import os
import sys

import bpy

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import blender_demo_core as core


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
    core.exit_edit_mode()
    core.ensure_populated_scene()

    # Pilih objek model nyata saja (prioritaskan koleksi Model_Utama; singkirkan Studio, Light, Camera, Cutter_*)
    studio_col = bpy.data.collections.get("Studio")
    studio_names = {o.name for o in studio_col.all_objects} if studio_col is not None else set()
    model_col = bpy.data.collections.get("Model_Utama")
    pool = list(model_col.all_objects) if model_col is not None else list(bpy.context.scene.objects)

    # Pulihkan sementara objek plafon/atap Interior Cutaway agar file .glb lengkap 100%
    restored_cutaway = 0
    for obj in pool:
        if bool(obj.get("_demo_cutaway")) and (obj.hide_viewport or obj.hide_render):
            obj.hide_viewport = False
            obj.hide_render = False
            restored_cutaway += 1

    # Kumpulkan Armature yang dirujuk oleh modifier/parent mesh tampak agar skinning & pose tetap utuh
    referenced_armatures = set()
    for obj in pool:
        if obj.name in studio_names or obj.name.startswith("Cutter_") or obj.hide_viewport or obj.hide_render:
            continue
        if obj.parent is not None and obj.parent.type == "ARMATURE":
            referenced_armatures.add(obj.parent.name)
        for mod in getattr(obj, "modifiers", []):
            if mod.type == "ARMATURE" and mod.object is not None and mod.object.type == "ARMATURE":
                referenced_armatures.add(mod.object.name)

    bpy.ops.object.select_all(action="DESELECT")
    selected_count = 0
    selected_names = set()
    selected_objs = []
    meta_objs = []
    has_armature = False
    for obj in pool:
        if obj.name in studio_names:
            continue
        if obj.name.startswith("Cutter_") or bool(obj.get("_demo_mod_support")):
            continue
        if obj.type == "ARMATURE":
            continue
        if obj.type not in ("MESH", "CURVE", "SURFACE", "FONT", "META", "EMPTY"):
            continue
        if obj.hide_viewport or obj.hide_render:
            continue
        if obj.type == "META":
            meta_objs.append(obj)
            continue
        try:
            obj.select_set(True)
            selected_count += 1
            selected_names.add(obj.name)
            selected_objs.append(obj)
        except RuntimeError:
            pass

    # Blender glTF exporter mengabaikan objek META secara diam-diam — konversi in-memory ke MESH agar ikut terekspor!
    if meta_objs:
        bpy.context.view_layer.update()
        depsgraph = bpy.context.evaluated_depsgraph_get()
        for m_obj in meta_objs:
            try:
                ev = m_obj.evaluated_get(depsgraph)
                me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=depsgraph)
                if me is None or len(me.polygons) == 0:
                    if me is not None:
                        bpy.data.meshes.remove(me, do_unlink=True)
                    continue
                conv = bpy.data.objects.new(m_obj.name + "_ExportMesh", me)
                conv.matrix_world = m_obj.matrix_world.copy()
                bpy.context.scene.collection.objects.link(conv)
                conv.select_set(True)
                selected_count += 1
                selected_names.add(conv.name)
                selected_objs.append(conv)
            except Exception:
                pass

    # Pastikan semua Armature yang dirujuk mesh terekspor meski berada di luar koleksi Model_Utama (mis. scene root / Rig)
    for arm_name in sorted(referenced_armatures):
        arm = bpy.data.objects.get(arm_name)
        if arm is None or arm.type != "ARMATURE" or arm.name in selected_names:
            continue
        arm.hide_viewport = False
        arm.hide_render = False
        if arm.name not in bpy.context.view_layer.objects:
            try:
                bpy.context.scene.collection.objects.link(arm)
            except RuntimeError:
                pass
        try:
            arm.select_set(True)
            selected_count += 1
            selected_names.add(arm.name)
            has_armature = True
        except RuntimeError:
            pass

    if selected_count == 0:
        raise SystemExit("[GLB_EXPORT] FAILED — tidak ada objek model yang bisa diekspor.")

    parent = os.path.dirname(out_glb)
    if parent:
        os.makedirs(parent, exist_ok=True)

    has_shape_keys = any(
        o.type == "MESH"
        and o.data is not None
        and getattr(o.data, "shape_keys", None) is not None
        and len(o.data.shape_keys.key_blocks) > 1
        for o in selected_objs
    )

    # Gunakan parameter aman lintas Blender 4.x / 5.x (jangan apply modifier bila rig atau Shape Keys aktif agar morph/skin utuh!)
    op_props = set(bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
    kwargs = {
        "filepath": out_glb,
        "export_format": "GLB",
        "use_selection": True,
        "export_yup": True,
        "export_apply": (not has_armature and not has_shape_keys),
        "export_skins": has_armature,
        "export_morph": True,
        "export_materials": "EXPORT",
        "export_cameras": False,
        "export_lights": False,
    }
    safe_kwargs = {k: v for k, v in kwargs.items() if k in op_props}
    bpy.ops.export_scene.gltf(**safe_kwargs)

    if not os.path.isfile(out_glb):
        raise SystemExit(f"[GLB_EXPORT] FAILED — file keluaran tidak terbentuk: {out_glb}")

    size_bytes = os.path.getsize(out_glb)
    print(
        f"[GLB_EXPORT] OK | path={out_glb} | bytes={size_bytes} | objs={selected_count} | "
        f"cutaway_restored={restored_cutaway} | rigged={has_armature} | morphs={has_shape_keys}",
        flush=True,
    )


if __name__ == "__main__":
    main()
