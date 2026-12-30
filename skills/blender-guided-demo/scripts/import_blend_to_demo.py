"""
import_blend_to_demo.py — Konverter otomatis file .blend buatan sendiri menjadi proyek demo terpandu
agy-blender-demo 100% portabel (berjalan penuh di background --background tanpa GUI!).

Fitur:
  - Menganalisis objek, koleksi, hierarki parent-child, material, dan bounding box dari .blend sumber.
  - Menyalin file .blend sumber sebagai source_model.blend agar proyek tetap 100% portabel & non-destruktif.
  - Menyusun urutan rakit cerdas: bottom_up (Z), collection (Outliner), atau size_desc (besar -> detail).
  - Menyesuaikan jumlah langkah otomatis sesuai preset (low / medium / high / ultra).
  - Mempertahankan 100% geometri, UV, modifier, dan material asli lewat bpy.data.libraries.load() +
    menambahkan langkah Edit Mode nyata, Wireframe Inspect, cat PBR bertahap, Auto-Studio 3-lampu, & Orbit 360°.
  - Otomatis merender renders/contact_sheet.png 4 sudut untuk Galeri Demo Studio.

Pemakaian:
  blender --background --factory-startup --gpu-backend opengl --python import_blend_to_demo.py -- \
      <source.blend> <out_project_dir> [--title="Nama"] [--preset=medium] [--order=bottom_up] \
      [--anim=mixed] [--front=-Y] [--auto-ground=1]
"""
import json
import math
import os
import shutil
import sys

import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import blender_demo_core as core
import blender_demo_materials as matlib


PRESET_TARGET_STEPS = {
    "low": 14,
    "medium": 28,
    "high": 52,
    "ultra": 85,
}


def _parse_args():
    if "--" not in sys.argv:
        raise SystemExit("Missing '--' arguments for import_blend_to_demo.py")
    args = sys.argv[sys.argv.index("--") + 1:]
    if len(args) < 2:
        raise SystemExit("Usage: ... -- <source.blend> <out_project_dir> [options]")

    cfg = {
        "source_blend": os.path.abspath(args[0]),
        "out_dir": os.path.abspath(args[1]),
        "title": "",
        "preset": "medium",
        "order": "bottom_up",
        "anim": "mixed",
        "front_axis": "-Y",
        "auto_ground": True,
        "language": "id",
    }
    for a in args[2:]:
        if a.startswith("--title="):
            cfg["title"] = a.split("=", 1)[1].strip()
        elif a.startswith("--preset="):
            v = a.split("=", 1)[1].strip().lower()
            if v in PRESET_TARGET_STEPS:
                cfg["preset"] = v
        elif a.startswith("--order="):
            v = a.split("=", 1)[1].strip().lower()
            if v in ("bottom_up", "collection", "size_desc"):
                cfg["order"] = v
        elif a.startswith("--anim="):
            v = a.split("=", 1)[1].strip().lower()
            if v in ("mixed", "scale", "slide"):
                cfg["anim"] = v
        elif a.startswith("--front="):
            v = a.split("=", 1)[1].strip().upper()
            if v in ("-Y", "+Y", "+X", "-X"):
                cfg["front_axis"] = v
        elif a.startswith("--auto-ground="):
            cfg["auto_ground"] = a.split("=", 1)[1].strip().lower() not in ("0", "false", "no")
        elif a.startswith("--lang="):
            v = a.split("=", 1)[1].strip().lower()
            if v in ("id", "en"):
                cfg["language"] = v

    if not cfg["title"]:
        stem = os.path.splitext(os.path.basename(cfg["source_blend"]))[0]
        cfg["title"] = stem.replace("_", " ").replace("-", " ").title()
    return cfg


def _object_world_bbox(obj):
    if not hasattr(obj, "bound_box") or not obj.bound_box:
        loc = obj.matrix_world.translation.copy()
        return loc, loc, loc, Vector((0.0, 0.0, 0.0))
    mw = obj.matrix_world
    pts = [mw @ Vector(c) for c in obj.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx, (mn + mx) * 0.5, (mx - mn)


def _ancestor_depth(obj):
    d = 0
    cur = obj.parent
    seen = set()
    while cur is not None and cur.name not in seen:
        seen.add(cur.name)
        d += 1
        cur = cur.parent
    return d


def _chunk_list(items, max_groups):
    n = len(items)
    if n <= max_groups or max_groups <= 1:
        return [[it] for it in items] if max_groups > 1 else [list(items)]
    groups = []
    for g in range(max_groups):
        i0 = int(round(g * n / max_groups))
        i1 = int(round((g + 1) * n / max_groups))
        if i1 > i0:
            groups.append(items[i0:i1])
    return groups


def _inspect_source_blend(cfg):
    bpy.ops.wm.open_mainfile(filepath=cfg["source_blend"])
    bpy.context.view_layer.update()

    studio_col = bpy.data.collections.get("Studio")
    studio_names = {o.name for o in studio_col.all_objects} if studio_col is not None else set()

    depsgraph = bpy.context.evaluated_depsgraph_get()
    records = []
    for obj in bpy.context.scene.objects:
        if obj.name in studio_names:
            continue
        if obj.type not in ("MESH", "CURVE", "SURFACE", "FONT"):
            continue
        if obj.name.startswith("Cutter_") or obj.name == "Lantai_Studio":
            continue
        if obj.hide_viewport and obj.hide_render:
            continue

        # Abaikan mesh kosong 0-vertex / 0-polygon
        if obj.type == "MESH":
            ev = obj.evaluated_get(depsgraph)
            me = None
            try:
                me = ev.to_mesh()
                nv, np_ = len(me.vertices), len(me.polygons)
            finally:
                if me is not None:
                    ev.to_mesh_clear()
            if nv == 0 or np_ == 0:
                continue
        else:
            nv, np_ = 16, 16

        mn, mx, cen, sz = _object_world_bbox(obj)
        col_name = "Model"
        for c in obj.users_collection:
            if c != bpy.context.scene.collection and c.name != "Studio":
                col_name = c.name
                break

        mat_names = [m.name for m in getattr(obj.data, "materials", []) if m is not None]
        records.append({
            "name": obj.name,
            "type": obj.type,
            "collection": col_name,
            "parent": obj.parent.name if obj.parent else None,
            "depth": _ancestor_depth(obj),
            "min_z": round(float(mn.z), 5),
            "max_z": round(float(mx.z), 5),
            "center": [round(float(cen.x), 5), round(float(cen.y), 5), round(float(cen.z), 5)],
            "size": [round(float(sz.x), 5), round(float(sz.y), 5), round(float(sz.z), 5)],
            "volume": round(float(max(1e-6, sz.length)), 5),
            "polys": int(np_),
            "materials": mat_names,
        })

    if not records:
        raise SystemExit("[IMPORT_BLEND] FAILED — tidak ditemukan objek 3D tampak (MESH/CURVE) di file .blend ini.")

    # Hitung bounding box total & offset auto-grounding
    all_min_x = min(r["center"][0] - r["size"][0] * 0.5 for r in records)
    all_max_x = max(r["center"][0] + r["size"][0] * 0.5 for r in records)
    all_min_y = min(r["center"][1] - r["size"][1] * 0.5 for r in records)
    all_max_y = max(r["center"][1] + r["size"][1] * 0.5 for r in records)
    all_min_z = min(r["min_z"] for r in records)
    all_max_z = max(r["max_z"] for r in records)

    ground_dz = -all_min_z if cfg["auto_ground"] else 0.0
    for r in records:
        r["min_z"] = round(r["min_z"] + ground_dz, 5)
        r["max_z"] = round(r["max_z"] + ground_dz, 5)
        r["center"][2] = round(r["center"][2] + ground_dz, 5)

    cx = (all_min_x + all_max_x) * 0.5
    cy = (all_min_y + all_max_y) * 0.5
    cz = ((all_min_z + all_max_z) * 0.5) + ground_dz
    sx = all_max_x - all_min_x
    sy = all_max_y - all_min_y
    sz = all_max_z - all_min_z
    radius = max(0.25, math.sqrt(sx * sx + sy * sy + sz * sz) * 0.5)

    # Susun urutan rakit sesuai pilihan pengguna (tetap pastikan parent muncul sebelum child bila mungkin)
    order = cfg["order"]
    if order == "collection":
        records.sort(key=lambda r: (r["collection"].lower(), r["depth"], r["min_z"], -r["volume"], r["name"]))
    elif order == "size_desc":
        records.sort(key=lambda r: (r["depth"], -r["volume"], r["min_z"], r["name"]))
    else:  # bottom_up
        records.sort(key=lambda r: (r["depth"], round(r["min_z"], 3), r["center"][2], r["name"]))

    # Tentukan jumlah langkah bangun sesuai preset (sisakan 6-7 langkah untuk intro, edit mode, wireframe, material, studio, orbit)
    preset = cfg["preset"]
    include_wire = preset in ("high", "ultra")
    target_total = PRESET_TARGET_STEPS.get(preset, 28)
    fixed_steps = 2 + 1 + (1 if include_wire else 0) + 1 + 1 + 1  # intro(2) + edit(1) + wire(0/1) + mat(1) + studio(1) + orbit(1)
    max_build_steps = max(1, min(len(records), target_total - fixed_steps))

    # Bangun kelompok Bab + langkah
    chapters = []
    if order == "collection":
        by_col = {}
        col_order = []
        for r in records:
            if r["collection"] not in by_col:
                by_col[r["collection"]] = []
                col_order.append(r["collection"])
            by_col[r["collection"]].append(r)
        # Alokasikan budget langkah proporsional per koleksi
        rem_steps = max_build_steps
        for ci, cname in enumerate(col_order):
            items = by_col[cname]
            if ci == len(col_order) - 1:
                alloc = max(1, rem_steps)
            else:
                alloc = max(1, min(len(items), int(round(max_build_steps * (len(items) / len(records))))))
                rem_steps = max(1, rem_steps - alloc)
            chunks = _chunk_list(items, alloc)
            chapters.append({"title": cname, "groups": [[it["name"] for it in ch] for ch in chunks]})
    else:
        chunks = _chunk_list(records, max_build_steps)
        n_ch = len(chunks)
        if n_ch <= 4:
            chapters.append({"title": "Konstruksi Utama" if cfg["language"] == "id" else "Main Construction", "groups": [[it["name"] for it in ch] for ch in chunks]})
        else:
            b1 = max(1, n_ch // 3)
            b2 = max(b1 + 1, (2 * n_ch) // 3)
            if cfg["language"] == "en":
                labels = ("Base & Structure", "Main Body & Assemblies", "Upper Parts & Details")
            else:
                labels = ("Bagian Dasar & Rangka", "Struktur & Rakitan Utama", "Bagian Atas & Detail")
            slices = [chunks[:b1], chunks[b1:b2], chunks[b2:]]
            for lbl, sl in zip(labels, slices):
                if sl:
                    chapters.append({"title": lbl, "groups": [[it["name"] for it in ch] for ch in sl]})

    # Pilih objek MESH terbesar sebagai target Edit Mode showcase
    mesh_recs = [r for r in records if r["type"] == "MESH"]
    hero_mesh = max(mesh_recs, key=lambda r: (r["volume"], r["polys"]))["name"] if mesh_recs else None

    # Render contact_sheet.png 4 sudut langsung dari scene sumber yang sudah di-ground!
    out_dir = cfg["out_dir"]
    os.makedirs(os.path.join(out_dir, "renders"), exist_ok=True)
    if abs(ground_dz) > 1e-6:
        rec_names = {r["name"] for r in records}
        for obj in bpy.context.scene.objects:
            if obj.name in rec_names and (obj.parent is None or obj.parent.name not in rec_names):
                obj.location.z += ground_dz
        bpy.context.view_layer.update()

    # Pastikan objek tanpa material punya material default agar render & audit bersih
    default_mat = matlib.make_plastic("Mat_Import_Default", color=(0.74, 0.76, 0.80, 1.0), roughness=0.42)
    valid_objs = [bpy.data.objects[r["name"]] for r in records if r["name"] in bpy.data.objects]
    for o in valid_objs:
        if hasattr(o.data, "materials") and len(o.data.materials) == 0:
            o.data.materials.append(default_mat)

    preview_col = core.ensure_collection("__ImportPreview__")
    for o in valid_objs:
        if o.name not in preview_col.objects:
            preview_col.objects.link(o)
    studio_tmp = core.ensure_collection("Studio")
    floor_mat = matlib.make_studio_floor("Mat_Lantai_Studio")
    core.setup_auto_studio(preview_col, studio_tmp, mat_floor=floor_mat, front_axis=cfg["front_axis"])
    sheet_path = os.path.join(out_dir, "renders", "contact_sheet.png")
    core.render_4angle_contact_sheet(preview_col, sheet_path, front_axis=cfg["front_axis"])

    plan = {
        "title": cfg["title"],
        "preset": preset,
        "order": order,
        "anim": cfg["anim"],
        "front_axis": cfg["front_axis"],
        "language": cfg["language"],
        "auto_ground": cfg["auto_ground"],
        "ground_dz": round(float(ground_dz), 5),
        "bounds": {
            "center": [round(cx, 4), round(cy, 4), round(cz, 4)],
            "size": [round(sx, 4), round(sy, 4), round(sz, 4)],
            "radius": round(radius, 4),
        },
        "object_names": [r["name"] for r in records],
        "hero_mesh": hero_mesh,
        "include_wireframe": include_wire,
        "chapters": chapters,
        "object_count": len(records),
    }
    return plan


def _generate_demo_script(plan):
    build_steps = sum(len(ch["groups"]) for ch in plan["chapters"])
    total_steps = 2 + build_steps + (1 if plan.get("hero_mesh") else 0) + (1 if plan.get("include_wireframe") else 0) + 3
    title_lit = json.dumps(plan.get("title", "Demo Model .blend"), ensure_ascii=False)
    header = (
        f'"""\n'
        f'model_demo.py — Demo modeling 3D terpandu otomatis dari file .blend pengguna (agy-blender-demo v0.9.0).\n'
        f'100% portabel: memuat seluruh geometri, UV, modifier & material asli dari source_model.blend.\n'
        f'"""\n'
        f'demo_title = {title_lit}\n'
        f'total_steps = {total_steps}\n'
    )
    return header + '''import json
import os
import sys

import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import blender_demo_core as core
import blender_demo_materials as matlib


with open(os.path.join(SCRIPT_DIR, "import_plan.json"), "r", encoding="utf-8") as _fh:
    PLAN = json.load(_fh)


class ImportedBlendDemoDirector(core.DemoDirector):
    def __init__(self):
        super().__init__(
            title=PLAN.get("title", demo_title),
            total_steps=total_steps,
            script_dir=SCRIPT_DIR,
            default_speed=1.45,
            front_axis=PLAN.get("front_axis", "-Y"),
            language=PLAN.get("language"),
        )
        self.col = core.ensure_collection("Model_Utama")
        self.studio_col = core.ensure_collection("Studio")
        self.objs = {}
        self.saved_mats = {}
        self.clay_mat = None
        self.default_mat = None
        self.floor_mat = None

    def _load_source_objects(self):
        src_blend = os.path.join(SCRIPT_DIR, "source_model.blend")
        wanted = set(PLAN["object_names"])
        with bpy.data.libraries.load(src_blend, link=False) as (data_from, data_to):
            data_to.objects = [nm for nm in data_from.objects if nm in wanted]

        loaded = []
        for obj in data_to.objects:
            if obj is None:
                continue
            core.link_to_col(obj, self.col)
            obj.hide_viewport = True
            obj.hide_render = True
            self.objs[obj.name] = obj
            loaded.append(obj)

        # Auto-ground hanya root objects agar hierarki parent-child tidak bergeser ganda
        dz = float(PLAN.get("ground_dz", 0.0))
        if abs(dz) > 1e-6:
            loaded_names = set(self.objs.keys())
            for obj in loaded:
                if obj.parent is None or obj.parent.name not in loaded_names:
                    obj.location.z += dz

        self.clay_mat = matlib.make_plastic("__Demo_Clay__", color=(0.70, 0.72, 0.76, 1.0), roughness=0.55)
        self.default_mat = matlib.make_plastic("Mat_Import_Default", color=(0.74, 0.76, 0.80, 1.0), roughness=0.42)
        self.floor_mat = matlib.make_studio_floor("Mat_Lantai_Studio")

        # Simpan material asli tiap mesh/curve lalu pasang clay sementara untuk fase konstruksi
        seen_data = set()
        for obj in loaded:
            data = getattr(obj, "data", None)
            if data is None or not hasattr(data, "materials"):
                continue
            ptr = data.as_pointer()
            if ptr in seen_data:
                continue
            seen_data.add(ptr)
            orig = [m for m in data.materials]
            if not any(m is not None for m in orig):
                orig = [self.default_mat]
            self.saved_mats[ptr] = (data, orig)
            data.materials.clear()
            data.materials.append(self.clay_mat)

    def _restore_original_materials(self):
        for data, orig in self.saved_mats.values():
            data.materials.clear()
            for m in orig:
                data.materials.append(m if m is not None else self.default_mat)

    def build_timeline(self):
        core.set_viewport_shading("SOLID")
        b = PLAN["bounds"]
        center = tuple(b["center"])
        radius = max(0.35, float(b["radius"]))
        hero_dist = core.recommended_orbit_distance(radius, margin=1.55)
        front_yaw = core.front_yaw_deg(self.front_axis, 36.0)
        is_en = (self.lang == "en")

        self.add_countdown(seconds=3, target=center, yaw=front_yaw, pitch=66.0, dist=hero_dist)

        total_chapters = len(PLAN["chapters"]) + 1  # +1 bab akhir Material & Studio
        self.add_chapter(1, total_chapters, PLAN["chapters"][0]["title"] if PLAN["chapters"] else ("Build" if is_en else "Konstruksi"))
        self.add_intro_clear_scene(step1=1, step2=2, next_orbit=(center, front_yaw, 66.0, hero_dist))

        # Muat objek .blend sumber setelah kubus default dihapus
        self.add_phase(0.05, self._load_source_objects, scale_by_speed=False)

        step = 3
        anim_mode = PLAN.get("anim", "mixed")
        slide_h = max(0.12, min(0.85, radius * 0.35))
        use_click_each = PLAN.get("preset") in ("high", "ultra")

        for ch_idx, ch in enumerate(PLAN["chapters"], start=1):
            if ch_idx > 1:
                self.add_chapter(ch_idx, total_chapters, ch["title"])
            for g_idx, names in enumerate(ch["groups"]):
                def _get_group(nms=names):
                    return [self.objs[n] for n in nms if n in self.objs]

                if len(names) == 1:
                    pretty = names[0].replace("_", " ")
                    desc = (f"Build component: {pretty}" if is_en else f"Pasang komponen: {pretty}")
                else:
                    lead = names[0].replace("_", " ")
                    desc = (
                        f"Assemble {len(names)} parts ({lead}, ...)"
                        if is_en
                        else f"Rakit {len(names)} komponen ({lead}, dll.)"
                    )

                pick = anim_mode
                if pick == "mixed":
                    pick = "slide" if ((step + g_idx) % 2 == 0) else "scale"

                if pick == "slide":
                    self.add_slide_assembly_phase(
                        _get_group,
                        step,
                        desc,
                        shortcut="G+Z → Snap",
                        slide_offset=(0.0, 0.0, slide_h),
                        keys=("G", "Z"),
                        stagger=0.14 if len(names) > 1 else 0.0,
                        click_each=use_click_each and len(names) > 1,
                        dur=1.65,
                    )
                else:
                    self.add_scale_reveal_phase(
                        _get_group,
                        step,
                        desc,
                        shortcut="Shift+A → Scale",
                        keys=("Shift", "A"),
                        scale_from_center=True,
                        stagger=0.14 if len(names) > 1 else 0.0,
                        click_each=use_click_each and len(names) > 1,
                        dur=1.65,
                    )
                step += 1

        # Bab akhir: Inspeksi, Material Asli & Studio Showcase
        self.add_chapter(total_chapters, total_chapters, "Materials & Studio" if is_en else "Material & Studio")

        hero_name = PLAN.get("hero_mesh")
        if hero_name:
            self.add_edit_mode_phase(
                lambda: self.objs.get(hero_name),
                step,
                f"Edit Mode: inspect topology of {hero_name.replace('_', ' ')}" if is_en else f"Edit Mode: periksa kontur & topologi {hero_name.replace('_', ' ')}",
                select_mode="EDGE",
                selector_fn=None,
                dur=2.0,
                shortcut="Tab → Edit Mode",
                keys=("Tab", "2"),
                clean_modifiers=True,
                exit_after=True,
            )
            step += 1

        if PLAN.get("include_wireframe"):
            self.add_wireframe_inspect_phase(
                step,
                "Wireframe inspect across all imported components" if is_en else "Inspeksi Wireframe seluruh komponen model",
                dur=1.9,
                return_shading="SOLID",
            )
            step += 1

        # Material Preview + pulihkan seluruh material asli dari .blend sumber
        def _mat_step_start():
            core.exit_edit_mode()
            self.begin_step(
                step_mat,
                "Material Preview: apply original PBR materials" if is_en else "Material Preview: terapkan seluruh material asli",
                "Z → Material Preview",
                keys=("Z",),
                mouse_btn="LMB",
                target_badge="↗ Material Preview",
            )
            self.hud.clear_ring()
            first_obj = next(iter(self.objs.values()), None)
            if first_obj is not None:
                core.select_only([first_obj])
            core.set_properties_tab("MATERIAL")
            self.mouse_start = core.get_cursor_pos()

        mat_state = {"done": False}
        step_mat = step

        def _mat_step_tick(t):
            self.move_mouse_toward(self.shading_btn("MATERIAL"), min(1.0, t * 1.25))
            if t >= 0.70 and not mat_state["done"]:
                core.set_viewport_shading("MATERIAL")
                self._restore_original_materials()
                self.hud.target_badge = "✓ Material Preview"
                mat_state["done"] = True

        self.add_phase(2.3, _mat_step_start, _mat_step_tick)
        step += 1

        self.add_rendered_studio_phase(
            step,
            "Auto-Studio: 3-point lighting & Rendered mode" if is_en else "Pasang Auto-Studio 3 lampu & aktifkan mode Rendered",
            self.col,
            self.studio_col,
            lambda: self.floor_mat,
            dur=2.3,
        )
        step += 1

        self.add_orbit_phase(
            step,
            f"360° Showcase: {PLAN.get('title', '3D Model')}" if is_en else f"Showcase 360°: {PLAN.get('title', 'Model 3D')}",
            target=center,
            yaw0=front_yaw,
            yaw1=front_yaw + 360.0,
            pitch0=66.0,
            pitch1=66.0,
            dist0=hero_dist,
            dist1=hero_dist,
            dur=4.8,
            shortcut="Showcase 360°",
        )

        slug = os.path.basename(os.path.normpath(SCRIPT_DIR))
        self.add_save_and_finish(
            blend_filename=f"{slug}_hasil.blend",
            target=center,
            yaw=front_yaw,
            pitch=66.0,
            dist=hero_dist,
            hold_s=2.4,
            restore_subsurf_col=self.col,
        )


if __name__ == "__main__":
    core.schedule_demo(ImportedBlendDemoDirector)
'''


def main():
    cfg = _parse_args()
    if not os.path.isfile(cfg["source_blend"]):
        raise SystemExit(f"[IMPORT_BLEND] FAILED — file .blend tidak ditemukan: {cfg['source_blend']}")

    os.makedirs(cfg["out_dir"], exist_ok=True)
    plan = _inspect_source_blend(cfg)

    # Salin .blend sumber + runtime portabel agar folder 100% mandiri di PC lain
    shutil.copy2(cfg["source_blend"], os.path.join(cfg["out_dir"], "source_model.blend"))
    for rf in ("blender_demo_core.py", "blender_demo_materials.py", "Jalankan Demo.bat"):
        src_rf = os.path.join(SCRIPT_DIR, rf)
        if os.path.isfile(src_rf):
            shutil.copy2(src_rf, os.path.join(cfg["out_dir"], rf))

    with open(os.path.join(cfg["out_dir"], "import_plan.json"), "w", encoding="utf-8") as fh:
        json.dump(plan, fh, indent=2, ensure_ascii=False)

    with open(os.path.join(cfg["out_dir"], "model_demo.py"), "w", encoding="utf-8") as fh:
        fh.write(_generate_demo_script(plan))

    build_steps = sum(len(ch["groups"]) for ch in plan["chapters"])
    total_steps = 2 + build_steps + (1 if plan["hero_mesh"] else 0) + (1 if plan["include_wireframe"] else 0) + 3
    print(
        f"[IMPORT_BLEND] OK | dir={cfg['out_dir']} | objs={plan['object_count']} | "
        f"steps={total_steps} | chapters={len(plan['chapters']) + 1}",
        flush=True,
    )


if __name__ == "__main__":
    main()
