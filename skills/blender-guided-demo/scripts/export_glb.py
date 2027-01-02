"""
export_glb.py — Exporter glTF 2.0 (.glb) headless yang bersih untuk proyek agy-blender-demo (v0.11.0).
Otomatis menyaring koleksi Studio (lantai/lampu/kamera) serta objek helper Cutter_* tersembunyi,
memulihkan sementara objek Interior Cutaway (_demo_cutaway) agar model ruangan tetap utuh,
mendukung MESH/CURVE/SURFACE/FONT/ARMATURE/EMPTY, menerapkan modifier, dan mengekspor .glb Y-up
siap pakai untuk Three.js, Bevy/Rust, Unity, atau Godot.

Pemakaian:
  blender --background --factory-startup --python export_glb.py -- <input.blend> <output.glb>
"""
import json
import os
import sys

import bmesh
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

    # Baca cutaway_objects dari import_plan.json (bila ada) agar plafon/atap tetap utuh meski mengekspor source_model.blend
    plan_cutaway_names = set()
    plan_path = os.path.join(os.path.dirname(blend_path), "import_plan.json")
    if os.path.isfile(plan_path):
        try:
            with open(plan_path, "r", encoding="utf-8-sig") as fh:
                plan_data = json.load(fh)
            plan_cutaway_names = {str(n) for n in (plan_data.get("cutaway_objects") or []) if isinstance(n, str)}
        except Exception:
            pass

    # Pulihkan sementara objek plafon/atap Interior Cutaway agar file .glb lengkap 100%
    restored_cutaway = 0
    for obj in pool:
        if (bool(obj.get("_demo_cutaway")) or obj.name in plan_cutaway_names) and (obj.hide_viewport or obj.hide_render):
            obj.hide_viewport = False
            obj.hide_render = False
            restored_cutaway += 1

    # Kumpulkan Armature yang dirujuk oleh modifier/parent mesh tampak agar skinning & pose tetap utuh
    referenced_armatures = set()
    for obj in pool:
        if obj.name in studio_names or obj.name.startswith("Lantai_Studio") or obj.name.startswith("Cutter_") or obj.hide_viewport or obj.hide_render:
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
        if obj.name in studio_names or obj.name.startswith("Lantai_Studio"):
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
    will_export_apply = (not has_armature and not has_shape_keys)

    # Jika export_apply=False (scene campuran rig/shape-key + objek rigid) atau ada Geometry Nodes (NODES),
    # bake modifier in-memory khusus untuk MESH tanpa Armature modifier / Shape Key agar Mirror/Array/Bevel/Boolean/GN tidak hilang!
    baked_rigid_count = 0
    to_bake = []
    for o in selected_objs:
        if o.type != "MESH" or o.data is None:
            continue
        has_arm_mod = any(m.type == "ARMATURE" for m in getattr(o, "modifiers", []))
        has_o_sk = (
            getattr(o.data, "shape_keys", None) is not None
            and len(o.data.shape_keys.key_blocks) > 1
        )
        if has_arm_mod or has_o_sk:
            continue
        active_mods = [
            m for m in getattr(o, "modifiers", [])
            if getattr(m, "show_viewport", True) or getattr(m, "show_render", True)
        ]
        if not active_mods:
            continue
        has_gn = any(m.type == "NODES" for m in active_mods)
        if (not will_export_apply) or has_gn:
            to_bake.append(o)

    def _realize_gn_instances_to_mesh(target_obj, dg, base_me=None):
        """Realisasikan Geometry Nodes Instance-on-Points (termasuk Join Geometry mesh+instances) menjadi 1 Mesh lokal lengkap dengan material.

        Seluruh mutasi bpy.data (new/remove mesh) dijalankan SETELAH loop dg.object_instances selesai agar iterator depsgraph C++ 100% aman!
        """
        combined_mats = []
        mat_idx_map = {}

        def _register_mats(mat_list):
            remap = {}
            for si, m in enumerate(mat_list):
                if m is None:
                    continue
                # WAJIB pakai datablock asli di bpy.data.materials (bukan COW evaluated copy dari depsgraph!)
                m_orig = getattr(m, "original", None) or m
                m_main = bpy.data.materials.get(m_orig.name) or m_orig
                key = m_main.as_pointer()
                if key not in mat_idx_map:
                    mat_idx_map[key] = len(combined_mats)
                    combined_mats.append(m_main)
                remap[si] = mat_idx_map[key]
            return remap

        parts = []
        if base_me is not None and len(base_me.polygons) > 0:
            base_slots = [s.material for s in getattr(target_obj, "material_slots", []) if s.link == "OBJECT"]
            src_base_mats = [
                (target_obj.material_slots[i].material if (i < len(target_obj.material_slots) and target_obj.material_slots[i].link == "OBJECT") else m)
                for i, m in enumerate(getattr(base_me, "materials", []))
            ] if base_slots else list(getattr(base_me, "materials", []))
            base_remap = _register_mats(src_base_mats)
            bm_base = bmesh.new()
            bm_base.from_mesh(base_me)
            if base_remap:
                for f in bm_base.faces:
                    if f.material_index in base_remap:
                        f.material_index = base_remap[f.material_index]
            parts.append(bm_base)

        mw_inv = target_obj.matrix_world.inverted_safe()
        inst_found = 0
        for inst in dg.object_instances:
            if not inst.is_instance or inst.parent is None:
                continue
            if getattr(inst.parent, "name", "") != target_obj.name:
                continue
            io = inst.object
            if io is None or io.type not in ("MESH", "CURVE", "SURFACE", "FONT", "META"):
                continue
            me_tmp = None
            try:
                if io.type == "MESH" and io.data is not None:
                    src_me = io.data
                else:
                    me_tmp = io.to_mesh()
                    src_me = me_tmp
                if src_me is None or len(src_me.polygons) == 0:
                    continue
                slot_mats = [s.material for s in getattr(io, "material_slots", [])]
                data_mats = list(getattr(src_me, "materials", []))
                src_mats = slot_mats if any(m is not None for m in slot_mats) else data_mats
                local_remap = _register_mats(src_mats)

                bm_part = bmesh.new()
                bm_part.from_mesh(src_me)
                rel_mat = mw_inv @ inst.matrix_world
                bmesh.ops.transform(bm_part, matrix=rel_mat, verts=bm_part.verts)
                if rel_mat.determinant() < 0.0:
                    bmesh.ops.reverse_faces(bm_part, faces=bm_part.faces)
                if local_remap:
                    for f in bm_part.faces:
                        if f.material_index in local_remap:
                            f.material_index = local_remap[f.material_index]
                parts.append(bm_part)
                inst_found += 1
            except Exception:
                pass
            finally:
                if me_tmp is not None:
                    io.to_mesh_clear()

        if inst_found == 0 or not parts:
            for p_bm in parts:
                p_bm.free()
            return None

        bm = bmesh.new()
        me_part = bpy.data.meshes.new("__GN_PartTmp__")
        try:
            for m in combined_mats:
                me_part.materials.append(m)
            for p_bm in parts:
                try:
                    p_bm.to_mesh(me_part)
                    bm.from_mesh(me_part)
                finally:
                    p_bm.free()
        finally:
            bpy.data.meshes.remove(me_part, do_unlink=True)

        if len(bm.faces) == 0:
            bm.free()
            return None
        out_me = bpy.data.meshes.new(target_obj.name + "_GNBaked")
        for m in combined_mats:
            out_me.materials.append(m)
        bm.to_mesh(out_me)
        bm.free()
        out_me.update()
        return out_me

    if to_bake:
        bpy.context.view_layer.update()
        depsgraph = bpy.context.evaluated_depsgraph_get()
        baked_snapshots = []
        for o in to_bake:
            try:
                obj_slot_links = [(i, s.material) for i, s in enumerate(o.material_slots) if s.link == "OBJECT"]
                ev = o.evaluated_get(depsgraph)
                me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=depsgraph)
                has_gn_mod = any(m.type == "NODES" for m in getattr(o, "modifiers", []))
                if has_gn_mod:
                    gn_me = _realize_gn_instances_to_mesh(o, depsgraph, base_me=me)
                    if gn_me is not None:
                        if me is not None:
                            bpy.data.meshes.remove(me, do_unlink=True)
                        # Material sudah disematkan akurat ke gn_me; jangan timpa slot 0 jika GN multi-material
                        baked_snapshots.append((o, gn_me, []))
                        continue
                if me is not None and len(me.polygons) > 0:
                    baked_snapshots.append((o, me, obj_slot_links))
                elif me is not None:
                    bpy.data.meshes.remove(me, do_unlink=True)
            except Exception:
                pass
        for o, me, obj_slot_links in baked_snapshots:
            try:
                o.modifiers.clear()
                o.data = me
                for idx_s, mat in obj_slot_links:
                    if idx_s < len(o.material_slots):
                        o.material_slots[idx_s].link = "OBJECT"
                        o.material_slots[idx_s].material = mat
                baked_rigid_count += 1
            except Exception:
                pass
        bpy.context.view_layer.update()

    # Gunakan parameter aman lintas Blender 4.x / 5.x:
    # - Jangan apply modifier global bila rig / Shape Keys aktif (rigid & GN sudah dibake per objek di atas!)
    # - export_rest_position_armature=False agar karakter berpose statis mempertahankan posenya (tidak kembali T-pose!)
    op_props = set(bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
    kwargs = {
        "filepath": out_glb,
        "export_format": "GLB",
        "use_selection": True,
        "export_yup": True,
        "export_apply": will_export_apply,
        "export_skins": has_armature,
        "export_rest_position_armature": False,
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
        f"cutaway_restored={restored_cutaway} | rigged={has_armature} | morphs={has_shape_keys} | baked_mods={baked_rigid_count}",
        flush=True,
    )


if __name__ == "__main__":
    main()
