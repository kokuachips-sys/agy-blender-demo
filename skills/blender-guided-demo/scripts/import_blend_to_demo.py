"""
import_blend_to_demo.py — Konverter cerdas file .blend buatan sendiri menjadi proyek demo terpandu
agy-blender-demo 100% portabel (berjalan penuh di background --background tanpa GUI!).

Versi 0.9.1 — Smart Game-Ready & Studio Asset Filter:
  - Otomatis menyaring lantai studio (Studio_Ground_Plane 80m, backdrop, cyclorama), kamera/lampu
    studio, serta collision hull game-engine (UCX_*, UBX_*, USP_*, UCP_*, COL_*, *Collision*,
    objek hide_render=True atau display_type WIRE/BOUNDS) agar framing selalu besar & akurat!
  - Deteksi outlier lantai datar geometris (dim.z < 0.05 & span > 3.5x median model).
  - Urutan rakit "smart" (default): otomatis menghormati koleksi Outliner terstruktur (sasis/roda ->
    bodi/kabin -> struktur utama -> detail atas -> lampu RGB/LED & logo terakhir agar tidak melayang!).
  - Framing hero ketat (margin=1.22), transisi kamera sinematik antar-bab, pemilihan hero_mesh
    struktural untuk Edit Mode, pemulihan material asli bertahap (hingga 3 tahap: Bodi -> Hardware ->
    Emisi RGB/Kaca), serta pencahayaan studio adaptif bila model punya banyak material emisi RGB.

Pemakaian:
  blender --background --factory-startup --gpu-backend opengl --python import_blend_to_demo.py -- \
      <source.blend> <out_project_dir> [--title="Nama"] [--preset=ultra] [--order=smart] \
      [--anim=mixed] [--front=-Y] [--auto-ground=1]
"""
import json
import math
import os
import re
import shutil
import statistics
import sys

import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import blender_demo_core as core
import blender_demo_materials as matlib


PRESET_TARGET_STEPS = {
    "low": 16,
    "medium": 32,
    "high": 58,
    "ultra": 88,
}

# Kata kunci koleksi non-model (hati-hati: JANGAN masukkan 'lighting' karena bisa berisi RGB_LIGHTING fisik!)
_EXCLUDED_COL_TOKENS = (
    "studio", "camera", "collision", "collider", "backdrop", "cyclorama",
    "stage", "cutter", "boolean", "proxy", "helper", "rig_widget", "reference",
)

_EXCLUDED_OBJ_PREFIXES = (
    "UCX_", "UBX_", "USP_", "UCP_", "COL_", "COLLIDER_", "COLLISION_",
    "CUTTER_", "BOOL_", "PROXY_", "WGT_", "REF_",
)

_EXCLUDED_OBJ_TOKENS = (
    "collision", "collider", "ground_plane", "studio_ground", "studio_floor",
    "lantai_studio", "backdrop", "cyclorama", "shadow_catcher", "floor_plane",
)

_EMISSIVE_NAME_TOKENS = ("rgb_", "led_", "_led", "_rgb", "neon", "glow", "emissive", "lamp", "light_strip")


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
        "order": "smart",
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
            if v in ("smart", "bottom_up", "collection", "size_desc"):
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


def _is_excluded_collection(col_name):
    low = col_name.lower()
    return any(tok in low for tok in _EXCLUDED_COL_TOKENS)


def _is_excluded_object_name(obj_name):
    up = obj_name.upper()
    low = obj_name.lower()
    if up.startswith(_EXCLUDED_OBJ_PREFIXES):
        return True
    if any(tok in low for tok in _EXCLUDED_OBJ_TOKENS):
        return True
    return False


def _material_is_emissive(mat):
    if mat is None:
        return False
    nt = getattr(mat, "node_tree", None)
    if nt is None:
        return False
    for node in nt.nodes:
        if node.type == "EMISSION":
            st = node.inputs.get("Strength")
            if st is not None and float(st.default_value) > 0.5:
                return True
        elif node.type == "BSDF_PRINCIPLED":
            st = node.inputs.get("Emission Strength")
            if st is not None and (st.is_linked or float(st.default_value) > 0.5):
                return True
    return False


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


def _clean_col_title(name):
    cleaned = re.sub(r"^\d+[\s._-]+", "", str(name or "")).replace("_", " ").strip()
    return cleaned.title() if cleaned.isupper() else (cleaned or "Model")


def _collection_priority(col_name, min_z):
    """Urutkan koleksi secara logis: Sasis & Roda -> Bodi/Kabin -> Rangka/Struktur -> Atas/Detail -> RGB/Logo."""
    low = col_name.lower()
    if any(k in low for k in ("chassis", "frame", "sasis", "base", "foundation", "undercarriage")):
        return (0, min_z, low)
    if any(k in low for k in ("wheel", "tire", "roda", "axle", "suspens", "kaki")):
        return (1, min_z, low)
    if any(k in low for k in ("cabin", "body", "shell", "hull", "bodi", "wall", "floor")):
        return (2, min_z, low)
    if any(k in low for k in ("steel", "truss", "gantry", "amp", "rack", "deck", "tower", "main")):
        return (3, min_z, low)
    if any(k in low for k in ("sub", "speaker", "mid", "horn", "array", "roof", "interior", "seat", "window")):
        return (4, min_z, low)
    if any(k in low for k in ("logo", "deco", "badge", "emblem", "trim", "detail", "acces")):
        return (6, min_z, low)
    if any(k in low for k in ("rgb", "led", "neon", "light", "glow", "emiss")):
        return (7, min_z, low)
    return (5, min_z, low)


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

    # Kumpulkan semua objek yang berada di koleksi studio/kamera/collision/helper
    excluded_col_objs = set()
    for c in bpy.data.collections:
        if _is_excluded_collection(c.name) or c.hide_render:
            for o in c.all_objects:
                excluded_col_objs.add(o.name)

    depsgraph = bpy.context.evaluated_depsgraph_get()
    raw_records = []
    skipped_reasons = []

    for obj in bpy.context.scene.objects:
        if obj.type not in ("MESH", "CURVE", "SURFACE", "FONT"):
            continue
        if obj.name in excluded_col_objs:
            skipped_reasons.append(f"col:{obj.name}")
            continue
        if _is_excluded_object_name(obj.name):
            skipped_reasons.append(f"name:{obj.name}")
            continue
        if obj.hide_viewport or obj.hide_render:
            skipped_reasons.append(f"hidden:{obj.name}")
            continue
        if getattr(obj, "display_type", "TEXTURED") in ("WIRE", "BOUNDS"):
            skipped_reasons.append(f"wire:{obj.name}")
            continue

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
            if c != bpy.context.scene.collection and not _is_excluded_collection(c.name):
                col_name = c.name
                break

        mats = [m for m in getattr(obj.data, "materials", []) if m is not None]
        mat_names = [m.name for m in mats]
        low_nm = obj.name.lower()
        is_emissive = any(_material_is_emissive(m) for m in mats) or any(tok in low_nm for tok in _EMISSIVE_NAME_TOKENS)

        raw_records.append({
            "name": obj.name,
            "type": obj.type,
            "collection": col_name,
            "parent": obj.parent.name if obj.parent else None,
            "depth": _ancestor_depth(obj),
            "min_z": float(mn.z),
            "max_z": float(mx.z),
            "center": [float(cen.x), float(cen.y), float(cen.z)],
            "size": [float(sz.x), float(sz.y), float(sz.z)],
            "xy_span": float(max(sz.x, sz.y)),
            "volume": float(max(1e-6, sz.x * sz.y * sz.z + sz.length * 0.01)),
            "diag": float(sz.length),
            "polys": int(np_),
            "materials": mat_names,
            "is_emissive": bool(is_emissive),
        })

    if not raw_records:
        raise SystemExit("[IMPORT_BLEND] FAILED — tidak ditemukan objek 3D tampak (MESH/CURVE) di file .blend ini.")

    # Filter outlier lantai datar raksasa (misal plane 40m-100m yang lupa dinamai Ground/Studio)
    records = raw_records
    if len(raw_records) >= 4:
        med_xy = statistics.median(r["xy_span"] for r in raw_records)
        filtered = []
        for r in raw_records:
            is_flat_giant = (r["size"][2] < 0.06 and r["xy_span"] > max(18.0, med_xy * 6.0))
            if is_flat_giant:
                skipped_reasons.append(f"flat_giant:{r['name']}")
            else:
                filtered.append(r)
        if filtered:
            records = filtered

    print(f"[IMPORT_BLEND] Kept {len(records)} model objects (filtered out {len(skipped_reasons)} studio/collision/hidden helpers)", flush=True)

    # Hitung bounding box total model nyata & offset auto-grounding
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
        r["center"] = [round(r["center"][0], 5), round(r["center"][1], 5), round(r["center"][2] + ground_dz, 5)]
        r["size"] = [round(x, 5) for x in r["size"]]

    cx = (all_min_x + all_max_x) * 0.5
    cy = (all_min_y + all_max_y) * 0.5
    cz = ((all_min_z + all_max_z) * 0.5) + ground_dz
    sx = all_max_x - all_min_x
    sy = all_max_y - all_min_y
    sz = all_max_z - all_min_z
    radius = max(0.25, math.sqrt(sx * sx + sy * sy + sz * sz) * 0.5)

    # Tentukan strategi bab & urutan langkah
    unique_cols = []
    for r in records:
        if r["collection"] not in unique_cols:
            unique_cols.append(r["collection"])

    order = cfg["order"]
    use_collection_chapters = (order == "collection") or (order == "smart" and len(unique_cols) >= 2)

    preset = cfg["preset"]
    include_wire = preset in ("high", "ultra")
    emissive_count = sum(1 for r in records if r["is_emissive"])
    # Tahap material bertahap (1 untuk low, 2-3 untuk medium/high/ultra bila ada banyak objek/emisi)
    mat_stages = 1
    if preset in ("high", "ultra") and len(records) >= 12:
        mat_stages = 3 if emissive_count >= 3 else 2
    elif preset == "medium" and emissive_count >= 3:
        mat_stages = 2

    target_total = PRESET_TARGET_STEPS.get(preset, 32)
    fixed_steps = 2 + 1 + (1 if include_wire else 0) + mat_stages + 1 + 1
    max_build_steps = max(1, min(len(records), target_total - fixed_steps))

    chapters = []
    if use_collection_chapters:
        by_col = {}
        for r in records:
            by_col.setdefault(r["collection"], []).append(r)
        if order == "smart":
            ordered_cols = sorted(
                by_col.keys(),
                key=lambda cn: _collection_priority(cn, min(it["min_z"] for it in by_col[cn])),
            )
        else:
            ordered_cols = sorted(by_col.keys(), key=lambda cn: cn.lower())

        # Gabungkan koleksi jika jumlah koleksi > max_build_steps agar setiap bab >= 1 langkah
        if len(ordered_cols) > max_build_steps:
            max_build_steps = len(ordered_cols)

        rem_steps = max_build_steps
        rem_objs = len(records)
        for ci, cname in enumerate(ordered_cols):
            items = by_col[cname]
            items.sort(key=lambda r: (r["depth"], 1 if r["is_emissive"] else 0, round(r["min_z"], 2), r["name"]))
            cols_left = len(ordered_cols) - ci - 1
            if cols_left == 0:
                alloc = max(1, rem_steps)
            else:
                prop = int(round(rem_steps * (len(items) / max(1, rem_objs))))
                alloc = max(1, min(len(items), prop, rem_steps - cols_left))
            rem_steps -= alloc
            rem_objs -= len(items)
            chunks = _chunk_list(items, alloc)
            chapters.append({
                "title": _clean_col_title(cname),
                "groups": [[it["name"] for it in ch] for ch in chunks],
            })
    else:
        if order == "size_desc":
            records.sort(key=lambda r: (r["depth"], 1 if r["is_emissive"] else 0, -r["diag"], r["min_z"], r["name"]))
        else:  # bottom_up atau smart 1-koleksi: pisahkan part fisik dulu lalu emissive/RGB di akhir!
            records.sort(key=lambda r: (r["depth"], 1 if r["is_emissive"] else 0, round(r["min_z"], 2), r["center"][2], r["name"]))

        chunks = _chunk_list(records, max_build_steps)
        n_ch = len(chunks)
        if n_ch <= 4:
            chapters.append({
                "title": "Main Construction" if cfg["language"] == "en" else "Konstruksi Utama",
                "groups": [[it["name"] for it in ch] for ch in chunks],
            })
        else:
            b1 = max(1, n_ch // 3)
            b2 = max(b1 + 1, (2 * n_ch) // 3)
            labels = (
                ("Base & Structure", "Main Body & Assemblies", "Details & Lighting")
                if cfg["language"] == "en"
                else ("Bagian Dasar & Rangka", "Struktur & Rakitan Utama", "Detail & Aksen")
            )
            for lbl, sl in zip(labels, [chunks[:b1], chunks[b1:b2], chunks[b2:]]):
                if sl:
                    chapters.append({"title": lbl, "groups": [[it["name"] for it in ch] for ch in sl]})

    # Pilih hero_mesh struktural non-emissive (jangan pernah pilih plane datar atau strip tipis!)
    mesh_recs = [r for r in records if r["type"] == "MESH" and not r["is_emissive"] and r["size"][2] > 0.05]
    if not mesh_recs:
        mesh_recs = [r for r in records if r["type"] == "MESH"]
    hero_mesh = max(mesh_recs, key=lambda r: (r["volume"], r["polys"]))["name"] if mesh_recs else None

    # Kelompokkan objek untuk material reveal bertahap (non-emissive besar -> non-emissive detail -> emissive RGB/LED)
    emissive_names = [r["name"] for r in records if r["is_emissive"]]
    solid_names = [r["name"] for r in records if not r["is_emissive"]]
    material_groups = []
    if mat_stages == 3 and solid_names and emissive_names:
        mid = max(1, len(solid_names) // 2)
        material_groups = [
            {"label_id": "Material Preview: cat bodi utama, sasis & struktur", "label_en": "Material Preview: main body, chassis & structure", "names": solid_names[:mid]},
            {"label_id": "Terapkan material detail, speaker, kaca & trim", "label_en": "Apply detail, hardware, glass & trim materials", "names": solid_names[mid:]},
            {"label_id": "Nyalakan material emisi lampu LED & aksen RGB", "label_en": "Activate glowing LED & RGB emissive accents", "names": emissive_names},
        ]
    elif mat_stages == 2 and solid_names and emissive_names:
        material_groups = [
            {"label_id": "Material Preview: terapkan material bodi & struktur utama", "label_en": "Material Preview: apply main body & structural materials", "names": solid_names},
            {"label_id": "Nyalakan seluruh material emisi lampu LED & RGB", "label_en": "Activate glowing LED & RGB emissive materials", "names": emissive_names},
        ]
    elif mat_stages == 2 and len(solid_names) >= 2:
        mid = max(1, len(solid_names) // 2)
        material_groups = [
            {"label_id": "Material Preview: terapkan material bagian utama", "label_en": "Material Preview: apply primary materials", "names": solid_names[:mid]},
            {"label_id": "Terapkan material detail & aksesoris pelengkap", "label_en": "Apply detail & finishing materials", "names": solid_names[mid:]},
        ]
    else:
        material_groups = [
            {"label_id": "Material Preview: terapkan seluruh material PBR asli", "label_en": "Material Preview: apply all original PBR materials", "names": [r["name"] for r in records]},
        ]

    # Render contact_sheet.png 4 sudut bersih — HANYA objek model nyata (sembunyikan ground/collision sumber!)
    out_dir = cfg["out_dir"]
    os.makedirs(os.path.join(out_dir, "renders"), exist_ok=True)
    rec_names = {r["name"] for r in records}
    for obj in bpy.context.scene.objects:
        if obj.name not in rec_names and obj.type not in ("CAMERA",):
            obj.hide_viewport = True
            obj.hide_render = True

    if abs(ground_dz) > 1e-6:
        for obj in bpy.context.scene.objects:
            if obj.name in rec_names and (obj.parent is None or obj.parent.name not in rec_names):
                obj.location.z += ground_dz
        bpy.context.view_layer.update()

    default_mat = matlib.make_plastic("Mat_Import_Default", color=(0.74, 0.76, 0.80, 1.0), roughness=0.42)
    valid_objs = [bpy.data.objects[r["name"]] for r in records if r["name"] in bpy.data.objects]
    for o in valid_objs:
        if hasattr(o.data, "materials") and len(o.data.materials) == 0:
            o.data.materials.append(default_mat)

    preview_col = core.ensure_collection("__ImportPreview__")
    for o in valid_objs:
        if o.name not in preview_col.objects:
            preview_col.objects.link(o)

    studio_tmp = core.ensure_collection("__ImportStudio__")
    has_rich_emissive = emissive_count >= 5
    floor_col = (0.14, 0.155, 0.185, 1.0) if has_rich_emissive else (0.28, 0.30, 0.34, 1.0)
    floor_mat = matlib.make_studio_floor("Mat_Lantai_Studio", color=floor_col, roughness=0.52 if has_rich_emissive else 0.64, overwrite=True)
    core.setup_auto_studio(preview_col, studio_tmp, mat_floor=floor_mat, front_axis=cfg["front_axis"])
    if has_rich_emissive and bpy.context.scene.world:
        nt = core.ensure_nodes(bpy.context.scene.world)
        bg = nt.nodes.get("Background")
        if bg:
            bg.inputs["Color"].default_value = (0.09, 0.10, 0.13, 1.0)
            bg.inputs["Strength"].default_value = 0.60

    sheet_path = os.path.join(out_dir, "renders", "contact_sheet.png")
    core.render_4angle_contact_sheet(preview_col, sheet_path, front_axis=cfg["front_axis"], margin=1.24)

    build_steps = sum(len(ch["groups"]) for ch in chapters)
    total_steps = 2 + build_steps + (1 if hero_mesh else 0) + (1 if include_wire else 0) + len(material_groups) + 2

    plan = {
        "title": cfg["title"],
        "preset": preset,
        "order": order,
        "anim": cfg["anim"],
        "front_axis": cfg["front_axis"],
        "language": cfg["language"],
        "auto_ground": cfg["auto_ground"],
        "ground_dz": round(float(ground_dz), 5),
        "has_rich_emissive": has_rich_emissive,
        "bounds": {
            "center": [round(cx, 4), round(cy, 4), round(cz, 4)],
            "size": [round(sx, 4), round(sy, 4), round(sz, 4)],
            "radius": round(radius, 4),
        },
        "object_names": [r["name"] for r in records],
        "hero_mesh": hero_mesh,
        "include_wireframe": include_wire,
        "material_groups": material_groups,
        "chapters": chapters,
        "object_count": len(records),
        "filtered_helpers_count": len(skipped_reasons),
        "total_steps": total_steps,
    }
    return plan


def _generate_demo_script(plan):
    total_steps = int(plan["total_steps"])
    title_lit = json.dumps(plan.get("title", "Demo Model .blend"), ensure_ascii=False)
    header = (
        f'"""\n'
        f'model_demo.py — Demo modeling 3D terpandu otomatis dari file .blend pengguna (agy-blender-demo v0.9.1).\n'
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

        dz = float(PLAN.get("ground_dz", 0.0))
        if abs(dz) > 1e-6:
            loaded_names = set(self.objs.keys())
            for obj in loaded:
                if obj.parent is None or obj.parent.name not in loaded_names:
                    obj.location.z += dz

        self.clay_mat = matlib.make_plastic("__Demo_Clay__", color=(0.70, 0.72, 0.76, 1.0), roughness=0.55)
        self.default_mat = matlib.make_plastic("Mat_Import_Default", color=(0.74, 0.76, 0.80, 1.0), roughness=0.42)
        has_em = bool(PLAN.get("has_rich_emissive"))
        self.floor_mat = matlib.make_studio_floor(
            "Mat_Lantai_Studio",
            color=(0.14, 0.155, 0.185, 1.0) if has_em else (0.28, 0.30, 0.34, 1.0),
            roughness=0.52 if has_em else 0.64,
        )

        # Simpan material asli per objek/data lalu ganti sementara dengan clay untuk fase konstruksi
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

    def _restore_materials_for(self, names):
        done_ptrs = set()
        for nm in names:
            obj = self.objs.get(nm)
            if obj is None:
                continue
            data = getattr(obj, "data", None)
            if data is None:
                continue
            ptr = data.as_pointer()
            if ptr in done_ptrs or ptr not in self.saved_mats:
                continue
            done_ptrs.add(ptr)
            d_ref, orig = self.saved_mats[ptr]
            d_ref.materials.clear()
            for m in orig:
                d_ref.materials.append(m if m is not None else self.default_mat)

    def _restore_all_remaining_materials(self):
        for data, orig in self.saved_mats.values():
            if len(data.materials) == 1 and data.materials[0] == self.clay_mat:
                data.materials.clear()
                for m in orig:
                    data.materials.append(m if m is not None else self.default_mat)

    def build_timeline(self):
        core.set_viewport_shading("SOLID")
        b = PLAN["bounds"]
        center = tuple(b["center"])
        radius = max(0.35, float(b["radius"]))
        hero_dist = core.recommended_orbit_distance(radius, margin=1.22)
        front_yaw = core.front_yaw_deg(self.front_axis, 36.0)
        is_en = (self.lang == "en")

        self.add_countdown(seconds=3, target=center, yaw=front_yaw, pitch=68.0, dist=hero_dist)

        total_chapters = len(PLAN["chapters"]) + 1
        self.add_chapter(1, total_chapters, PLAN["chapters"][0]["title"] if PLAN["chapters"] else ("Build" if is_en else "Konstruksi"))
        self.add_intro_clear_scene(step1=1, step2=2, next_orbit=(center, front_yaw, 68.0, hero_dist))

        self.add_phase(0.05, self._load_source_objects, scale_by_speed=False)

        step = 3
        anim_mode = PLAN.get("anim", "mixed")
        slide_h = max(0.12, min(1.4, radius * 0.28))
        use_click_each = PLAN.get("preset") in ("high", "ultra")
        n_chaps = max(1, len(PLAN["chapters"]))

        for ch_idx, ch in enumerate(PLAN["chapters"], start=1):
            if ch_idx > 1:
                self.add_chapter(ch_idx, total_chapters, ch["title"])
                # Geser sudut kamera halus tiap ganti bab agar semua sisi model terlihat jelas!
                ch_yaw = front_yaw + ((ch_idx - 1) / n_chaps) * 145.0
                ch_pitch = 70.0 if ch_idx <= 2 else 66.0
                self.add_camera_glide(target=center, yaw=ch_yaw, pitch=ch_pitch, dist=hero_dist * 0.96, dur=0.95)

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
                        dur=1.55,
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
                        dur=1.55,
                    )
                step += 1

        # Kembali ke sudut Hero 3/4 untuk Bab Akhir: Inspeksi, Material Asli & Studio Showcase
        self.add_chapter(total_chapters, total_chapters, "Materials & Studio" if is_en else "Material & Studio")
        self.add_camera_glide(target=center, yaw=front_yaw, pitch=68.0, dist=hero_dist, dur=1.0)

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

        # Pemulihan Material Asli Bertahap (Bodi -> Detail -> Emisi RGB/LED)
        mat_groups = PLAN.get("material_groups") or [
            {"label_id": "Material Preview: terapkan seluruh material PBR asli", "label_en": "Material Preview: apply all original PBR materials", "names": PLAN["object_names"]}
        ]
        for mi, mg in enumerate(mat_groups):
            is_first = (mi == 0)
            is_last = (mi == len(mat_groups) - 1)
            step_m = step
            m_names = list(mg["names"])
            m_desc = mg["label_en"] if is_en else mg["label_id"]
            m_state = {"done": False}

            def _m_start(s_idx=step_m, desc_txt=m_desc, first_pass=is_first, nms=m_names):
                core.exit_edit_mode()
                self.begin_step(
                    s_idx,
                    desc_txt,
                    "Z → Material Preview" if first_pass else "PBR Material Pass",
                    keys=("Z",) if first_pass else (),
                    mouse_btn="LMB",
                    target_badge="↗ Material Preview" if first_pass else "→ Material Tab",
                )
                self.hud.clear_ring()
                for nm in nms:
                    o = self.objs.get(nm)
                    if o is not None:
                        core.select_only([o])
                        break
                core.set_properties_tab("MATERIAL")
                self.mouse_start = core.get_cursor_pos()

            def _m_tick(t, first_pass=is_first, last_pass=is_last, nms=m_names, st=m_state):
                btn = self.shading_btn("MATERIAL") if first_pass else self.props_tab_btn("MATERIAL")
                self.move_mouse_toward(btn, min(1.0, t * 1.25))
                if t >= 0.70 and not st["done"]:
                    if first_pass:
                        core.set_viewport_shading("MATERIAL")
                    self._restore_materials_for(nms)
                    if last_pass:
                        self._restore_all_remaining_materials()
                    st["done"] = True
                    self.hud.target_badge = "✓ Material Preview" if first_pass else core._tr(self.lang, "mat_applied")

            self.add_phase(2.1 if is_first else 1.85, _m_start, _m_tick)
            step += 1

        # Auto-Studio + Rendered (dengarkan suasana agak gelap bila model penuh lampu RGB/emisi!)
        self.add_rendered_studio_phase(
            step,
            "Auto-Studio: 3-point lighting & Rendered mode" if is_en else "Pasang Auto-Studio 3 lampu & aktifkan mode Rendered",
            self.col,
            self.studio_col,
            lambda: self.floor_mat,
            dur=2.3,
        )
        if PLAN.get("has_rich_emissive"):
            def _tune_rgb_world():
                w = bpy.context.scene.world
                if w:
                    nt = core.ensure_nodes(w)
                    bg = nt.nodes.get("Background")
                    if bg:
                        bg.inputs["Color"].default_value = (0.09, 0.10, 0.13, 1.0)
                        bg.inputs["Strength"].default_value = 0.60
            self.add_phase(0.05, _tune_rgb_world, scale_by_speed=False)
        step += 1

        self.add_orbit_phase(
            step,
            f"360° Showcase: {PLAN.get('title', '3D Model')}" if is_en else f"Showcase 360°: {PLAN.get('title', 'Model 3D')}",
            target=center,
            yaw0=front_yaw,
            yaw1=front_yaw + 360.0,
            pitch0=68.0,
            pitch1=68.0,
            dist0=hero_dist,
            dist1=hero_dist,
            dur=5.0,
            shortcut="Showcase 360°",
        )

        slug = os.path.basename(os.path.normpath(SCRIPT_DIR))
        self.add_save_and_finish(
            blend_filename=f"{slug}_hasil.blend",
            target=center,
            yaw=front_yaw,
            pitch=68.0,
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

    # Salin .blend sumber hanya jika belum menunjuk file yang sama (aman saat re-import overwrite!)
    dst_blend = os.path.join(cfg["out_dir"], "source_model.blend")
    if os.path.normcase(os.path.abspath(cfg["source_blend"])) != os.path.normcase(os.path.abspath(dst_blend)):
        shutil.copy2(cfg["source_blend"], dst_blend)
    for rf in ("blender_demo_core.py", "blender_demo_materials.py", "Jalankan Demo.bat"):
        src_rf = os.path.join(SCRIPT_DIR, rf)
        if os.path.isfile(src_rf):
            shutil.copy2(src_rf, os.path.join(cfg["out_dir"], rf))

    with open(os.path.join(cfg["out_dir"], "import_plan.json"), "w", encoding="utf-8") as fh:
        json.dump(plan, fh, indent=2, ensure_ascii=False)

    with open(os.path.join(cfg["out_dir"], "model_demo.py"), "w", encoding="utf-8") as fh:
        fh.write(_generate_demo_script(plan))

    print(
        f"[IMPORT_BLEND] OK | dir={cfg['out_dir']} | objs={plan['object_count']} | "
        f"filtered={plan['filtered_helpers_count']} | steps={plan['total_steps']} | "
        f"chapters={len(plan['chapters']) + 1}",
        flush=True,
    )


if __name__ == "__main__":
    main()
