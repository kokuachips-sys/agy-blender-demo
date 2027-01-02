"""
import_blend_to_demo.py — Konverter universal file .blend buatan sendiri menjadi proyek demo
terpandu agy-blender-demo 100% portabel (berjalan penuh di background --background tanpa GUI!).

Versi 0.13.0 — Universal Cinematic Auto-Director & Cinema Grade Edition (v0.31.0):
  1. Auto-Pack Tekstur Eksternal & Localize Library: cegah model berubah pink magenta saat portabel.
  2. Preservasi Parent EMPTY & ARMATURE: bake transform Empty GLB/FBX & pertahankan pose karakter rigged.
  3. Single Joined Mesh Auto-Split / Face-by-Face Mesh Build: pecah bagian loose/material atau pakai DemoBuild.
  4. Auto-Center XY + Auto-Ground Z + Scale-Invariant Floor Filter + Auto Viewport Clip (mm s/d ratusan meter).
  5. Multi-Material & OBJECT-Link Slot Preservation (tanpa merusak poly.material_index) + Scale Negatif aman.
  6. Collection Instance Realization & Geometry Nodes Safety (termasuk unrealized Instance-on-Points).
  7. Netralisasi Keyframe Action, Locked Transforms, & Constraint Pengunci sambil menjaga pose saat ini.
  8. Safe Multi-Stage Edit Mode (1x–5x sesuai preset, <= 25k poly, kontur sweep_pts & seleksi terverifikasi).
  9. Mode Interior / Cutaway (--interior=1): sembunyikan plafon/atap saat showcase & pertahankan lampu ruangan.
 10. Auto-Director Sinematik Universal: Bab semantik otomatis, Exploded-View 3D slide per zona, Curve Tube
     growth, Hero Shell Mesh Build, Modifier Ramp live, Uji Gerak Mekanis aman (ping_pong), Material PBR
     bertahap 1–6 tahap dari inspeksi BSDF, Focus Zoom, & Studio Bertahap 4-Lampu (High/Ultra).

Pemakaian:
  blender --background --factory-startup --gpu-backend opengl --python import_blend_to_demo.py -- \
      <source.blend> <out_project_dir> [--title="Nama"] [--preset=ultra] [--order=smart] \
      [--anim=mixed] [--front=auto] [--auto-ground=1] [--auto-center=1] [--auto-split=1] [--interior=0]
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
    "medium": 34,
    "high": 62,
    "ultra": 96,
}

_PRESET_CINEMATIC_CAPS = {
    "low":    {"edits": 1, "ramps": 0, "mechs": 0, "focus": 0, "mesh_builds": 0, "mat_stages": 1, "staged_studio": False},
    "medium": {"edits": 2, "ramps": 1, "mechs": 1, "focus": 0, "mesh_builds": 0, "mat_stages": 3, "staged_studio": False},
    "high":   {"edits": 3, "ramps": 2, "mechs": 1, "focus": 1, "mesh_builds": 1, "mat_stages": 4, "staged_studio": True},
    "ultra":  {"edits": 5, "ramps": 3, "mechs": 2, "focus": 2, "mesh_builds": 2, "mat_stages": 6, "staged_studio": True},
}

# Kata kunci koleksi non-model (JANGAN blokir 'lighting' atau nama produk seperti 'Camera_Body' / 'Main_Stage'!)
_EXCLUDED_COL_TOKENS = (
    "studio", "collision", "collider", "backdrop", "cyclorama",
    "cutter", "boolean", "proxy", "helper", "rig_widget", "reference",
)
_EXCLUDED_COL_EXACT = {
    "camera", "cameras", "camera_rig", "cameras_lights", "stage", "studio_stage",
}

_EXCLUDED_OBJ_PREFIXES = (
    "UCX_", "UBX_", "USP_", "UCP_", "COLLIDER_", "COLLISION_",
    "CUTTER_", "BOOL_", "PROXY_", "WGT_", "REF_",
)

_EXCLUDED_OBJ_TOKENS = (
    "collision", "collider", "ground_plane", "studio_ground", "studio_floor",
    "lantai_studio", "backdrop", "cyclorama", "shadow_catcher", "floor_plane",
)

_EMISSIVE_NAME_TOKENS = ("rgb_", "led_", "_led", "_rgb", "neon", "glow", "emissive", "lamp", "light_strip")
_CEILING_NAME_TOKENS = ("ceiling", "plafon", "roof", "atap", "skylight_roof")
_FRONT_SEMANTIC_TOKENS = ("headlight", "grille", "front_bumper", "bumper_front", "windshield", "cabin", "depan", "front_", "_front", "face", "eyes")
_REAR_SEMANTIC_TOKENS = ("taillight", "rear_bumper", "bumper_rear", "tailgate", "spare_wheel", "exhaust", "muffler", "belakang", "rear_", "_rear", "back_")
_LOCKING_CONSTRAINT_TYPES = {
    "COPY_LOCATION", "COPY_ROTATION", "COPY_SCALE", "COPY_TRANSFORMS",
    "LIMIT_LOCATION", "FOLLOW_PATH", "CHILD_OF", "CLAMP_TO",
}
_HERO_EDIT_MAX_POLYS = 25000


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
        "front_axis": "AUTO",
        "auto_ground": True,
        "auto_center": True,
        "auto_split": True,
        "interior": False,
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
            if v in ("AUTO", "-Y", "+Y", "+X", "-X"):
                cfg["front_axis"] = v
        elif a.startswith("--auto-ground="):
            cfg["auto_ground"] = a.split("=", 1)[1].strip().lower() not in ("0", "false", "no")
        elif a.startswith("--auto-center="):
            cfg["auto_center"] = a.split("=", 1)[1].strip().lower() not in ("0", "false", "no")
        elif a.startswith("--auto-split="):
            cfg["auto_split"] = a.split("=", 1)[1].strip().lower() not in ("0", "false", "no")
        elif a.startswith("--interior="):
            cfg["interior"] = a.split("=", 1)[1].strip().lower() in ("1", "true", "yes")
        elif a.startswith("--lang="):
            v = a.split("=", 1)[1].strip().lower()
            if v in ("id", "en"):
                cfg["language"] = v

    if not cfg["title"]:
        stem = os.path.splitext(os.path.basename(cfg["source_blend"]))[0]
        cfg["title"] = stem.replace("_", " ").replace("-", " ").title()
    return cfg


def _is_excluded_collection(col_name):
    low = col_name.lower().strip()
    norm = re.sub(r"^\d+[\s._-]+", "", low)
    if norm in _EXCLUDED_COL_EXACT or low in _EXCLUDED_COL_EXACT:
        return True
    return any(tok in low for tok in _EXCLUDED_COL_TOKENS)


def _is_excluded_object_name(obj_name):
    up = obj_name.upper()
    low = obj_name.lower()
    if up.startswith(_EXCLUDED_OBJ_PREFIXES):
        return True
    if any(tok in low for tok in _EXCLUDED_OBJ_TOKENS):
        return True
    return False


def _color_is_nonblack(col_input):
    """True bila input warna shader terhubung ke tekstur/node atau memiliki nilai RGB > 0.02 (bukan hitam murni)."""
    if col_input is None:
        return False
    if getattr(col_input, "is_linked", False):
        return True
    try:
        c = col_input.default_value
        return max(float(c[0]), float(c[1]), float(c[2])) > 0.02
    except Exception:
        return False


def _material_is_emissive(mat):
    """Deteksi material emisi nyata (memeriksa Shader Group & memastikan Emission Color bukan hitam (0,0,0) khas .obj!)."""
    if mat is None:
        return False
    seen = set()

    def _walk(nt):
        if nt is None:
            return False
        ptr = nt.as_pointer()
        if ptr in seen:
            return False
        seen.add(ptr)
        for node in getattr(nt, "nodes", []):
            if node.type == "EMISSION":
                st = node.inputs.get("Strength")
                col = node.inputs.get("Color")
                if st is not None and (st.is_linked or float(st.default_value) > 0.5) and _color_is_nonblack(col):
                    return True
            elif node.type == "BSDF_PRINCIPLED":
                st = node.inputs.get("Emission Strength")
                col = node.inputs.get("Emission Color") or node.inputs.get("Emission")
                if st is not None and (st.is_linked or float(st.default_value) > 0.5) and _color_is_nonblack(col):
                    return True
            elif node.type == "GROUP" and getattr(node, "node_tree", None) is not None:
                if _walk(node.node_tree):
                    return True
        return False

    return _walk(getattr(mat, "node_tree", None))


def _has_token(text, tokens):
    """Cocokkan kata/fragmen token secara akurat tanpa salah tangkap substring pendek (mis. 'ban' != 'bantal', 'kap' != 'kapasitor')."""
    parts = [p for p in re.split(r"[^a-z0-9]+", str(text or "").lower()) if p]
    low = str(text or "").lower()
    for tok in tokens:
        t = tok.lower()
        if len(t) <= 3:
            if t in parts:
                return True
        else:
            if t in low:
                return True
    return False


def _classify_material_category(obj_name, mats, is_emissive):
    """Klasifikasikan kategori PBR objek dari inspeksi BSDF asli (Principled/Glass/Glossy/Metallic/Group) & semantik nama."""
    if is_emissive:
        return "emissive"
    low_all = (str(obj_name or "") + " " + " ".join(m.name for m in mats if m is not None)).lower()
    flags = {"glass": False, "metal": False, "coat_body": False, "matte_dark": False}

    def _inspect_tree(nt, seen):
        if nt is None:
            return
        ptr = nt.as_pointer()
        if ptr in seen:
            return
        seen.add(ptr)
        for node in getattr(nt, "nodes", []):
            nt_type = node.type
            if nt_type == "GROUP" and getattr(node, "node_tree", None) is not None:
                _inspect_tree(node.node_tree, seen)
                continue
            if nt_type in ("BSDF_GLASS", "BSDF_TRANSPARENT", "BSDF_REFRACTION"):
                flags["glass"] = True
                continue
            if nt_type in ("BSDF_METALLIC", "BSDF_GLOSSY"):
                flags["metal"] = True
                continue
            if nt_type != "BSDF_PRINCIPLED":
                continue
            try:
                tr_in = node.inputs.get("Transmission Weight") or node.inputs.get("Transmission")
                al_in = node.inputs.get("Alpha")
                mt_in = node.inputs.get("Metallic")
                rg_in = node.inputs.get("Roughness")
                ct_in = node.inputs.get("Coat Weight") or node.inputs.get("Clearcoat")
                bc_in = node.inputs.get("Base Color")
                if (tr_in is not None and float(tr_in.default_value) > 0.20) or (al_in is not None and not al_in.is_linked and float(al_in.default_value) < 0.92):
                    flags["glass"] = True
                if mt_in is not None and float(mt_in.default_value) >= 0.50:
                    flags["metal"] = True
                if ct_in is not None and float(ct_in.default_value) >= 0.30 and not flags["metal"]:
                    flags["coat_body"] = True
                if rg_in is not None and float(rg_in.default_value) >= 0.62 and not flags["metal"]:
                    if bc_in is not None and not bc_in.is_linked:
                        col = bc_in.default_value
                        lum = 0.2126 * float(col[0]) + 0.7152 * float(col[1]) + 0.0722 * float(col[2])
                        if lum <= 0.14:
                            flags["matte_dark"] = True
            except Exception:
                pass

    for m in mats:
        if m is None:
            continue
        if getattr(m, "surface_render_method", "") == "BLENDED":
            flags["glass"] = True
        _inspect_tree(getattr(m, "node_tree", None), set())

    if flags["glass"] or _has_token(low_all, ("glass", "kaca", "window", "jendela", "windshield", "lens", "lensa", "visor", "crystal", "acrylic")):
        return "glass"
    if _has_token(low_all, ("tire", "tyre", "ban", "rubber", "karet", "tread", "caster", "gasket")):
        return "rubber_dark"
    if flags["metal"] or _has_token(low_all, ("metal", "steel", "baja", "chrome", "krom", "alum", "brass", "copper", "iron", "besi", "alloy", "velg", "rim", "exhaust", "knalpot", "chassis", "sasis", "axle", "gardan", "spring", "shock", "bolt", "baut")):
        return "metal"
    if flags["coat_body"] or _has_token(low_all, ("body", "bodi", "paint", "cat", "cabin", "kabin", "hood", "kap", "door", "pintu", "roof", "atap", "seat", "jok", "dudukan", "sandaran", "backrest", "leather", "kulit", "fabric", "kain", "wood", "kayu", "wall", "dinding", "hull", "shell", "armor", "fender", "tabletop")):
        return "body"
    if flags["matte_dark"] or _has_token(low_all, ("bumper", "grille", "grill", "plastic", "plastik", "trim", "matte", "hitam", "dark")):
        return "rubber_dark"
    return "detail"


def _semantic_chapter_bucket(rec, all_min_z, all_z_span):
    """Kelompokkan objek ke bab perakitan logis (bawah -> roda -> bodi -> interior/kaca -> detail -> lampu) bila koleksi tunggal."""
    low = rec["name"].lower()
    if rec.get("is_emissive") or _has_token(low, ("headlight", "taillight", "fog", "lamp", "lampu", "led", "rgb", "neon", "beacon", "sein", "signal", "glow")):
        return 5
    if _has_token(low, ("wheel", "roda", "tire", "tyre", "ban", "rim", "velg", "hub", "brake", "rem", "caster", "track", "tread")):
        return 1
    if _has_token(low, ("chassis", "sasis", "frame", "rangka", "base", "alas", "kaki", "foot", "leg", "axle", "gardan", "suspens", "spring", "shock", "floor", "lantai", "foundation", "skid", "piston", "hydraul", "gas_lift")):
        return 0
    if _has_token(low, ("glass", "kaca", "window", "jendela", "windshield", "interior", "dash", "steer", "setir", "console", "pillow", "bantal", "cushion", "armrest", "sandaran_tangan", "bolster", "screen", "layar")):
        return 3
    if _has_token(low, ("grille", "grill", "mirror", "spion", "handle", "wiper", "rack", "ladder", "tangga", "snorkel", "antenna", "antena", "exhaust", "knalpot", "plate", "plat", "badge", "logo", "emblem", "trim", "bolt", "baut", "screw", "rivet", "hinge", "engsel", "pipe", "pipa", "cable", "kabel", "knob", "button", "switch", "spare", "strap")):
        return 4
    if _has_token(low, ("body", "bodi", "cabin", "kabin", "shell", "hull", "wall", "dinding", "hood", "kap", "fender", "door", "pintu", "roof", "atap", "pillar", "pilar", "bumper", "trunk", "tailgate", "panel", "torso", "chest", "head", "arm", "backrest", "sandaran", "seat", "dudukan", "jok", "tabletop", "meja")):
        return 2
    # Fallback berbasis elevasi Z relatif agar model tanpa nama semantik tetap mengalir rapi dari bawah ke atas
    rel_z = (rec["center"][2] - all_min_z) / max(1e-4, all_z_span)
    if rel_z < 0.28:
        return 0
    if rel_z < 0.72:
        return 2
    return 4


_SEMANTIC_CHAPTER_TITLES = {
    0: ("Dasar, Rangka & Sasis", "Base, Frame & Chassis"),
    1: ("Roda, Kaki & Penggerak", "Wheels, Casters & Drive"),
    2: ("Struktur & Bodi Utama", "Main Body & Structure"),
    3: ("Interior, Kaca & Ergonomi", "Interior, Glass & Cockpit"),
    4: ("Detail, Trim & Aksesori", "Details, Trim & Hardware"),
    5: ("Pencahayaan, Lampu & Emisi", "Lighting, Lamps & Emissives"),
}


def _build_material_groups(records, preset, max_stages=None):
    """Susun 1–6 tahap penerapan material PBR berdasarkan sifat shader BSDF asli, preset, & sakelar fitur Studio."""
    cap = int(max_stages) if max_stages is not None else _PRESET_CINEMATIC_CAPS.get(preset, _PRESET_CINEMATIC_CAPS["medium"])["mat_stages"]
    all_names = [r["name"] for r in records]
    if cap <= 1 or len(records) < 4:
        return [{
            "label_id": "Material Preview: terapkan seluruh material PBR asli",
            "label_en": "Material Preview: apply all original PBR materials",
            "names": all_names,
        }]

    by_cat = {k: [] for k in ("body", "metal", "rubber_dark", "glass", "detail", "emissive")}
    for r in records:
        cat = r.get("mat_cat", "detail")
        by_cat.setdefault(cat, []).append(r["name"])

    cat_meta = {
        "body": ("cat bodi utama & permukaan primer", "main body paint & primary surfaces"),
        "metal": ("material logam, sasis, krom & komponen mekanikal", "metal, chassis, chrome & mechanical parts"),
        "rubber_dark": ("material karet, ban & plastik matte bertekstur", "rubber, tires & textured matte plastics"),
        "glass": ("material kaca transparan, jendela & lensa", "transparent glass, windows & lenses"),
        "detail": ("material detail, trim & aksesoris pelengkap", "detail, trim & finishing accessories"),
        "emissive": ("material emisi lampu LED, layar & aksen cahaya", "glowing LED, screen & emissive accents"),
    }

    ordered_non_empty = [c for c in ("body", "metal", "rubber_dark", "glass", "detail", "emissive") if by_cat[c]]
    if len(ordered_non_empty) == 1:
        # Jika semua objek masuk 1 kategori (mis. semua plastik/metal), bagi rapi secara struktural bila >= 10 objek & preset high/ultra
        if cap >= 3 and len(all_names) >= 10:
            mid = len(all_names) // 2
            return [
                {"label_id": "Material Preview: terapkan material struktur utama", "label_en": "Material Preview: apply primary structural materials", "names": all_names[:mid]},
                {"label_id": "Terapkan material detail & komponen pelengkap", "label_en": "Apply detail & finishing component materials", "names": all_names[mid:]},
            ]
        return [{
            "label_id": "Material Preview: terapkan seluruh material PBR asli",
            "label_en": "Material Preview: apply all original PBR materials",
            "names": all_names,
        }]

    # Gabungkan kategori minor bila jumlah kategori non-kosong melebihi target preset
    groups_raw = [(c, list(by_cat[c])) for c in ordered_non_empty]
    while len(groups_raw) > cap:
        # Jaga agar 'emissive' & 'body' tidak hilang saat merging; gabung kategori terkecil ke tetangganya
        merge_candidates = [i for i, (c, _) in enumerate(groups_raw) if c != "emissive"]
        if len(merge_candidates) < 2:
            break
        smallest_i = min(merge_candidates[1:], key=lambda idx: len(groups_raw[idx][1]))
        prev_i = merge_candidates[merge_candidates.index(smallest_i) - 1]
        c_prev, n_prev = groups_raw[prev_i]
        _, n_cur = groups_raw[smallest_i]
        groups_raw[prev_i] = (c_prev, n_prev + n_cur)
        groups_raw.pop(smallest_i)

    result = []
    for gi, (cat, nms) in enumerate(groups_raw):
        lid, len_ = cat_meta.get(cat, ("material komponen", "component materials"))
        if gi == 0:
            label_id = f"Material Preview: terapkan {lid}"
            label_en = f"Material Preview: apply {len_}"
        elif cat == "emissive":
            label_id = f"Nyalakan {lid}"
            label_en = f"Activate {len_}"
        else:
            label_id = f"Terapkan {lid}"
            label_en = f"Apply {len_}"
        result.append({"label_id": label_id, "label_en": label_en, "names": nms})
    return result


def _compute_edit_hero_spec(obj, rec, idx_edit):
    """Susun metadata Edit Mode hero yang 100% aman (kontur sweep_pts + verifikasi seleksi non-kosong di mesh asli)."""
    c = Vector(rec["center"])
    s = Vector(rec["size"])
    hx, hy, hz = max(0.01, s.x * 0.42), max(0.01, s.y * 0.42), max(0.01, s.z * 0.35)
    sweep_pts = [
        [round(c.x - hx, 4), round(c.y - hy, 4), round(c.z + hz, 4)],
        [round(c.x + hx, 4), round(c.y - hy, 4), round(c.z + hz, 4)],
        [round(c.x + hx, 4), round(c.y + hy, 4), round(c.z, 4)],
        [round(c.x - hx, 4), round(c.y + hy, 4), round(c.z + hz, 4)],
    ]
    sel_mode = "EDGE" if (idx_edit % 2 == 0) else "FACE"
    select_z_min = None
    me = getattr(obj, "data", None)
    if obj is not None and obj.type == "MESH" and me is not None and len(me.vertices) >= 8:
        zs = [v.co.z for v in me.vertices]
        z_lo, z_hi = min(zs), max(zs)
        if z_hi - z_lo > 1e-4:
            z_cut = z_lo + (z_hi - z_lo) * 0.46
            if sel_mode == "EDGE" and len(me.edges) >= 6:
                hits = sum(
                    1 for e in me.edges
                    if me.vertices[e.vertices[0]].co.z >= z_cut and me.vertices[e.vertices[1]].co.z >= z_cut
                )
                if 2 <= hits < len(me.edges):
                    select_z_min = round(z_cut - 1e-5, 5)
            elif sel_mode == "FACE" and len(me.polygons) >= 4:
                hits = sum(1 for p in me.polygons if p.center.z >= z_cut)
                if 1 <= hits < len(me.polygons):
                    select_z_min = round(z_cut - 1e-5, 5)
    return {
        "name": rec["name"],
        "select_mode": sel_mode,
        "select_z_min": select_z_min,
        "sweep_pts": sweep_pts,
        "center": [round(c.x, 4), round(c.y, 4), round(c.z, 4)],
        "radius": round(max(0.02, s.length * 0.5), 4),
    }


def _detect_modifier_ramps(records, max_ramps):
    """Deteksi modifier aktif aman (Bevel/Solidify/Array/Screw) pada objek MESH non-rigged untuk animasi Modifier Ramp live."""
    if max_ramps <= 0:
        return []
    candidates = []
    for r in records:
        if r["type"] != "MESH" or r["is_rigged"] or r["has_geo_nodes"] or r["polys"] > _HERO_EDIT_MAX_POLYS:
            continue
        o = bpy.data.objects.get(r["name"])
        if o is None:
            continue
        for mod in o.modifiers:
            if not getattr(mod, "show_viewport", True):
                continue
            spec = None
            if mod.type == "BEVEL" and float(getattr(mod, "width", 0.0)) > 1e-4:
                v1 = float(mod.width)
                spec = (0, "Bevel", "width", round(v1 * 0.08, 6), round(v1, 6), False)
            elif mod.type == "SOLIDIFY" and abs(float(getattr(mod, "thickness", 0.0))) > 1e-4:
                v1 = float(mod.thickness)
                spec = (1, "Solidify", "thickness", round(v1 * 0.08, 6), round(v1, 6), False)
            elif mod.type == "ARRAY" and getattr(mod, "fit_type", "FIXED_COUNT") == "FIXED_COUNT" and int(getattr(mod, "count", 1)) >= 2:
                v1 = int(mod.count)
                spec = (2, "Array", "count", 1, v1, True)
            elif mod.type == "SCREW" and abs(float(getattr(mod, "angle", 0.0))) > 0.25:
                v1 = float(mod.angle)
                spec = (3, "Screw", "angle", round(v1 * 0.12, 5), round(v1, 5), False)
            if spec is not None:
                c = Vector(r["center"])
                s = Vector(r["size"])
                hx, hy = max(0.01, s.x * 0.4), max(0.01, s.y * 0.4)
                sweep = [
                    [round(c.x - hx, 4), round(c.y - hy, 4), round(c.z, 4)],
                    [round(c.x + hx, 4), round(c.y + hy, 4), round(c.z + s.z * 0.25, 4)],
                ]
                candidates.append((
                    spec[0],
                    -r["volume"],
                    {
                        "name": r["name"],
                        "mod_name": mod.name,
                        "label": spec[1],
                        "prop": spec[2],
                        "v0": spec[3],
                        "v1": spec[4],
                        "is_int": spec[5],
                        "sweep_pts": sweep,
                    },
                ))
                break  # maksimal 1 modifier per objek agar rapi
    candidates.sort(key=lambda item: (item[0], item[1]))
    return [item[2] for item in candidates[:max_ramps]]


def _detect_mechanical_tests(records, front_axis, max_tests):
    """Deteksi otomatis part mekanis yang aman diuji gerak ping-pong (roda/kipas berporos sentral, laci, atau engsel)."""
    if max_tests <= 0:
        return []
    tests = []
    rot_tokens = ("wheel", "roda", "tire", "tyre", "ban", "rim", "velg", "propeller", "rotor", "fan", "kipas", "gear", "turntable", "turret", "steering", "setir")
    rot_exclude = ("liner", "arch", "fender", "cover", "well", "guard", "spare", "mudflap", "spakbor", "kolong")
    drawer_tokens = ("drawer", "laci")
    hinge_tokens = ("door", "pintu", "hood", "kap", "tailgate", "backrest", "sandaran", "lid", "tutup")
    hinge_exclude = ("seal", "gasket", "celah", "gap", "frame", "bingkai", "handle", "gagang", "trim", "kaca", "glass", "window", "cover", "liner", "strap", "engsel", "hinge", "bolster", "sandaran_tangan")

    # 1. Cari kelompok part berputar yang origin-nya benar-benar di pusat poros (anti mengayun mengelilingi world 0,0,0!)
    rot_buckets = {}
    for r in records:
        if r["is_rigged"] or r["has_geo_nodes"]:
            continue
        low = r["name"].lower()
        if not _has_token(low, rot_tokens) or _has_token(low, rot_exclude):
            continue
        o = bpy.data.objects.get(r["name"])
        if o is None or o.parent is not None:
            continue
        cen = Vector(r["center"])
        diag = max(0.02, float(r["diag"]))
        piv_dist = (o.matrix_world.translation - cen).length
        if piv_dist > diag * 0.22:
            continue
        # Deteksi sumbu poros terpendek dari ukuran bounding box
        sx_o, sy_o, sz_o = r["size"]
        if sx_o <= sy_o * 0.80 and sx_o <= sz_o * 0.80:
            axis_tag, rot_deg = "X", [45.0, 0.0, 0.0]
        elif sy_o <= sx_o * 0.80 and sy_o <= sz_o * 0.80:
            axis_tag, rot_deg = "Y", [0.0, 45.0, 0.0]
        else:
            axis_tag, rot_deg = "Z", [0.0, 0.0, 50.0]
        kind = "wheel" if any(k in low for k in ("wheel", "roda", "tire", "tyre", "ban", "rim", "velg")) else ("steering" if any(k in low for k in ("steering", "setir")) else "rotor")
        rot_buckets.setdefault((kind, axis_tag), []).append((r, rot_deg))

    if rot_buckets:
        best_key = max(rot_buckets.keys(), key=lambda k: (len(rot_buckets[k]), sum(x[0]["volume"] for x in rot_buckets[k])))
        items = rot_buckets[best_key][:8]
        kind = best_key[0]
        rot_deg = items[0][1]
        names = [x[0]["name"] for x in items]
        avg_c = [round(sum(x[0]["center"][i] for x in items) / len(items), 4) for i in range(3)]
        if kind == "wheel":
            lid, len_ = "Uji gerak mekanis: putar rakitan roda & ban", "Mechanical test: rotate wheel & tire assembly"
        elif kind == "steering":
            lid, len_ = "Uji gerak mekanis: putar kemudi / setir", "Mechanical test: steer wheel rotation"
        else:
            lid, len_ = "Uji gerak mekanis: rotasi poros komponen", "Mechanical test: spin rotor/component axis"
        tests.append({
            "names": names,
            "rot_delta_deg": rot_deg,
            "loc_delta": [0.0, 0.0, 0.0],
            "center": avg_c,
            "label_id": lid,
            "label_en": len_,
        })

    if len(tests) >= max_tests:
        return tests[:max_tests]

    # 2. Cari laci geser (aman terlepas dari posisi origin!) atau engsel pintu/sandaran ber-origin tepi
    fwd_map = {"-Y": (0.0, -1.0, 0.0), "+Y": (0.0, 1.0, 0.0), "+X": (1.0, 0.0, 0.0), "-X": (-1.0, 0.0, 0.0)}
    fwd = Vector(fwd_map.get(front_axis, (0.0, -1.0, 0.0)))
    for r in records:
        if r["is_rigged"] or r["has_geo_nodes"]:
            continue
        low = r["name"].lower()
        o = bpy.data.objects.get(r["name"])
        if o is None or o.parent is not None:
            continue
        if _has_token(low, drawer_tokens):
            dist_slide = round(min(0.24, max(0.03, r["diag"] * 0.25)), 4)
            tests.append({
                "names": [r["name"]],
                "rot_delta_deg": [0.0, 0.0, 0.0],
                "loc_delta": [round(fwd.x * dist_slide, 4), round(fwd.y * dist_slide, 4), 0.0],
                "center": r["center"],
                "label_id": f"Uji gerak mekanis: buka-tutup {r['name'].replace('_', ' ')}",
                "label_en": f"Mechanical test: slide {r['name'].replace('_', ' ')}",
            })
            break
        if _has_token(low, hinge_tokens) and not _has_token(low, hinge_exclude):
            cen = Vector(r["center"])
            diag = max(0.02, float(r["diag"]))
            piv_dist = (o.matrix_world.translation - cen).length
            if diag * 0.08 <= piv_dist <= diag * 0.60:
                if _has_token(low, ("hood", "kap", "tailgate", "backrest", "sandaran", "lid", "tutup")):
                    rot_d = [0.0, 16.0, 0.0] if front_axis in ("+X", "-X") else [16.0, 0.0, 0.0]
                else:
                    rot_d = [0.0, 0.0, 22.0]
                tests.append({
                    "names": [r["name"]],
                    "rot_delta_deg": rot_d,
                    "loc_delta": [0.0, 0.0, 0.0],
                    "center": r["center"],
                    "label_id": f"Uji gerak mekanis: buka-tutup {r['name'].replace('_', ' ')}",
                    "label_en": f"Mechanical test: hinge preview on {r['name'].replace('_', ' ')}",
                })
                break

    return tests[:max_tests]


def _compute_obj_hints(records, cx, cy, cz, sx, sy, sz, radius, preset):
    """Hitung petunjuk animasi eksplosif 3D per objek (arah slide zona, kurva bevel endpoints, & hero shell Mesh Build)."""
    slide_d = max(0.015, min(1.35, radius * 0.28))
    cap_mb = _PRESET_CINEMATIC_CAPS.get(preset, _PRESET_CINEMATIC_CAPS["medium"])["mesh_builds"]
    safe_mb_names = set()
    for r in records:
        if r["type"] != "MESH" or r["is_rigged"] or r["has_geo_nodes"] or r["polys"] > 18000:
            continue
        o_chk = bpy.data.objects.get(r["name"])
        if o_chk is not None and any(m.type == "BUILD" for m in getattr(o_chk, "modifiers", [])):
            continue
        safe_mb_names.add(r["name"])

    mb_names = set()
    if cap_mb > 0 and len(records) >= 6:
        mb_pool = [
            r for r in records
            if r["name"] in safe_mb_names
            and not r["is_emissive"]
            and r["polys"] >= 40
        ]
        mb_pool.sort(key=lambda r: (-r["volume"], -r["polys"]))
        mb_names = {r["name"] for r in mb_pool[:cap_mb]}

    hints = {}
    for r in records:
        ox, oy, oz = r["center"]
        nx = (ox - cx) / max(1e-4, sx * 0.5)
        ny = (oy - cy) / max(1e-4, sy * 0.5)
        if abs(nx) >= 0.52 and abs(nx) >= abs(ny) * 1.10:
            slide = [round(math.copysign(slide_d, nx), 4), 0.0, round(slide_d * 0.12, 4)]
            slide_axis = "X"
        elif abs(ny) >= 0.58 and abs(ny) >= abs(nx) * 1.10:
            slide = [0.0, round(math.copysign(slide_d, ny), 4), round(slide_d * 0.12, 4)]
            slide_axis = "Y"
        else:
            slide = [0.0, 0.0, round(slide_d, 4)]
            slide_axis = "Z"

        h = {
            "slide": slide,
            "slide_axis": slide_axis,
            "center": [round(ox, 4), round(oy, 4), round(oz, 4)],
            "nx": round(nx, 3),
        }
        if r["name"] in safe_mb_names:
            h["mesh_build_safe"] = True
        if r["name"] in mb_names:
            h["mesh_build"] = True

        # Deteksi CURVE bertubuh (bevel_depth / bevel_object / extrude) yang mendukung animasi bevel_factor_end
        # (kecualikan kurva 2D filled karena Blender mengabaikan bevel_factor pada spline 2D berisi!)
        o = bpy.data.objects.get(r["name"])
        if o is not None and o.type == "CURVE" and not r["is_rigged"] and not r["has_geo_nodes"] and o.data is not None:
            is_2d_filled = (
                getattr(o.data, "dimensions", "3D") == "2D"
                and getattr(o.data, "fill_mode", "NONE") != "NONE"
            )
            has_thick = (
                float(getattr(o.data, "bevel_depth", 0.0) or 0.0) > 1e-5
                or getattr(o.data, "bevel_object", None) is not None
                or float(getattr(o.data, "extrude", 0.0) or 0.0) > 1e-5
            )
            if has_thick and not is_2d_filled and len(o.data.splines) > 0:
                sp0 = o.data.splines[0]
                mw = o.matrix_world
                if sp0.type == "BEZIER" and len(sp0.bezier_points) >= 2:
                    p0 = mw @ sp0.bezier_points[0].co
                    p1 = mw @ sp0.bezier_points[-1].co
                    h["curve_pts"] = [[round(p0.x, 4), round(p0.y, 4), round(p0.z, 4)], [round(p1.x, 4), round(p1.y, 4), round(p1.z, 4)]]
                elif len(sp0.points) >= 2:
                    p0 = mw @ Vector(sp0.points[0].co[:3])
                    p1 = mw @ Vector(sp0.points[-1].co[:3])
                    h["curve_pts"] = [[round(p0.x, 4), round(p0.y, 4), round(p0.z, 4)], [round(p1.x, 4), round(p1.y, 4), round(p1.z, 4)]]
        hints[r["name"]] = h
    return hints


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
    if any(k in low for k in ("chassis", "frame", "sasis", "base", "foundation", "undercarriage", "floor", "lantai")):
        return (0, min_z, low)
    if any(k in low for k in ("wheel", "tire", "roda", "axle", "suspens", "kaki")):
        return (1, min_z, low)
    if any(k in low for k in ("cabin", "body", "shell", "hull", "bodi", "wall", "dinding")):
        return (2, min_z, low)
    if any(k in low for k in ("steel", "truss", "gantry", "amp", "rack", "deck", "tower", "main", "furnit")):
        return (3, min_z, low)
    if any(k in low for k in ("sub", "speaker", "mid", "horn", "array", "interior", "seat", "window", "door", "pintu")):
        return (4, min_z, low)
    if any(k in low for k in ("roof", "atap", "ceiling", "plafon")):
        return (6, min_z, low)
    if any(k in low for k in ("logo", "deco", "badge", "emblem", "trim", "detail", "acces", "prop")):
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


def _inspect_loose_islands(mesh, limit=120):
    """Hitung jumlah bagian terpisah (loose islands) & cegah pemecahan palsu pada face datar unwelded (glTF/OBJ)."""
    nv = len(mesh.vertices)
    np_ = len(mesh.polygons)
    if nv == 0 or np_ == 0:
        return 0, False
    adj = [[] for _ in range(nv)]
    for e in mesh.edges:
        a, b = e.vertices[0], e.vertices[1]
        adj[a].append(b)
        adj[b].append(a)
    visited = bytearray(nv)
    sizes = []
    for i in range(nv):
        if visited[i]:
            continue
        if len(sizes) >= limit:
            return len(sizes) + 1, False
        stack = [i]
        visited[i] = 1
        cnt = 0
        while stack:
            cur = stack.pop()
            cnt += 1
            for nb in adj[cur]:
                if not visited[nb]:
                    visited[nb] = 1
                    stack.append(nb)
        sizes.append(cnt)
    islands = len(sizes)
    if islands < 2:
        return islands, False
    # Pastikan tiap pulau adalah part 3D nyata (bukan poligon datar unwelded 3-4 titik khas flat-shaded glTF!)
    med_verts = statistics.median(sizes)
    avg_polys = float(np_) / float(islands)
    is_real_parts = (med_verts > 4 and avg_polys >= 4.0)
    return islands, is_real_parts


def _pack_and_localize_assets():
    """Case 1: Localize external linked libraries & pack semua tekstur file yang ada agar tidak pink."""
    try:
        bpy.ops.object.make_local(type="ALL")
    except Exception:
        pass
    for block_col in (bpy.data.materials, bpy.data.images, bpy.data.meshes, bpy.data.node_groups, bpy.data.fonts):
        for blk in list(block_col):
            if getattr(blk, "library", None) is not None:
                try:
                    blk.make_local()
                except Exception:
                    pass

    packed_count = 0
    missing_textures = []
    for img in list(bpy.data.images):
        if img.source not in ("FILE", "SEQUENCE") or not img.filepath:
            continue
        if img.packed_file is not None:
            packed_count += 1
            continue
        abs_p = bpy.path.abspath(img.filepath)
        if os.path.isfile(abs_p):
            try:
                img.pack()
                packed_count += 1
            except Exception:
                pass
        else:
            missing_textures.append(os.path.basename(abs_p) or img.name)

    # Pack font eksternal (.ttf / .otf) pada objek FONT agar teks 3D 100% portabel di PC lain!
    for vfont in list(bpy.data.fonts):
        fp = getattr(vfont, "filepath", "")
        if not fp or fp == "<builtin>":
            continue
        if getattr(vfont, "packed_file", None) is not None:
            packed_count += 1
            continue
        abs_f = bpy.path.abspath(fp)
        if os.path.isfile(abs_f):
            try:
                vfont.pack()
                packed_count += 1
            except Exception:
                pass
    return packed_count, missing_textures


def _collect_model_missing_textures(model_objs):
    """Hitung tekstur eksternal yang benar-benar hilang pada material objek model (abaikan HDRI World lama/objek buangan)."""
    missing = []
    seen_names = set()
    seen_trees = set()

    def _walk_tree(tree):
        if tree is None:
            return
        ptr = tree.as_pointer()
        if ptr in seen_trees:
            return
        seen_trees.add(ptr)
        for nd in getattr(tree, "nodes", []):
            if nd.type in ("TEX_IMAGE", "TEX_ENVIRONMENT"):
                im = getattr(nd, "image", None)
                if im is None or im.source not in ("FILE", "SEQUENCE") or not im.filepath or im.packed_file is not None:
                    continue
                abs_p = bpy.path.abspath(im.filepath)
                if not os.path.isfile(abs_p):
                    lbl = os.path.basename(abs_p) or im.name
                    if lbl not in seen_names:
                        seen_names.add(lbl)
                        missing.append(lbl)
            elif nd.type == "GROUP" and getattr(nd, "node_tree", None) is not None:
                _walk_tree(nd.node_tree)

    for obj in model_objs:
        for slot in getattr(obj, "material_slots", []):
            mat = slot.material
            if mat is not None:
                _walk_tree(getattr(mat, "node_tree", None))
        data = getattr(obj, "data", None)
        if data is not None and hasattr(data, "materials"):
            for mat in data.materials:
                if mat is not None:
                    _walk_tree(getattr(mat, "node_tree", None))
    return missing


def _bake_metaballs_to_meshes(kept_objs):
    """Konversi keluarga META (Mball + Mball.001) menjadi MESH utuh sebelum pemfilteran agar anggota keluarga tidak hilang."""
    meta_objs = [o for o in kept_objs if o.name in bpy.data.objects and o.type == "META"]
    if not meta_objs:
        return kept_objs

    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    baked_map = {}
    for m_obj in meta_objs:
        try:
            ev = m_obj.evaluated_get(dg)
            me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
            if me is None or len(me.vertices) == 0 or len(me.polygons) == 0:
                if me is not None:
                    bpy.data.meshes.remove(me, do_unlink=True)
                continue
            baked = bpy.data.objects.new(m_obj.name + "__MetaBaked__", me)
            baked.matrix_world = m_obj.matrix_world.copy()
            core.set_smooth(baked)
            cols = list(m_obj.users_collection) or [bpy.context.scene.collection]
            for c in cols:
                if baked.name not in c.objects:
                    c.objects.link(baked)
            for idx_s, slot in enumerate(getattr(m_obj, "material_slots", [])):
                if idx_s < len(baked.material_slots) and slot.link == "OBJECT":
                    baked.material_slots[idx_s].link = "OBJECT"
                    baked.material_slots[idx_s].material = slot.material
            baked_map[m_obj.name] = (baked, m_obj.name)
        except Exception as exc:
            print(f"[IMPORT_BLEND] Note bake META ({m_obj.name}): {exc}", flush=True)

    non_meta_objs = [o for o in kept_objs if o.name in bpy.data.objects and o.type != "META"]

    # Hapus seluruh objek META asli hanya SETELAH semua mother selesai dievaluasi, lalu kembalikan nama aslinya
    for m_obj in meta_objs:
        if m_obj.name in bpy.data.objects:
            bpy.data.objects.remove(m_obj, do_unlink=True)
    baked_list = []
    for baked, orig_name in baked_map.values():
        baked.name = orig_name
        baked_list.append(baked)
    bpy.context.view_layer.update()

    return non_meta_objs + baked_list


def _realize_collection_instances(excluded_col_objs):
    """Case 6: Realisasikan Collection Instance (termasuk bersarang) sambil menjaga parent Empty agar shear tetap ter-bake."""
    total_realized = 0
    for _pass in range(4):
        instancers = [
            o for o in list(bpy.context.scene.objects)
            if o.type == "EMPTY"
            and o.instance_type == "COLLECTION"
            and o.instance_collection is not None
            and o.name not in excluded_col_objs
            and not _is_excluded_object_name(o.name)
            and not o.hide_viewport
            and not o.hide_render
        ]
        if not instancers:
            break
        before = set(bpy.context.scene.objects.keys())
        try:
            core.exit_edit_mode()
            bpy.ops.object.select_all(action="DESELECT")
            for o in instancers:
                o.select_set(True)
            bpy.context.view_layer.objects.active = instancers[0]
            # use_base_parent=True menjaga relasi parent ke Empty instancer agar komponen matrix shear
            # pada Collection Instance berskala non-seragam tetap utuh saat di-bake di _preserve_armatures_and_bake_parents!
            bpy.ops.object.duplicates_make_real(use_base_parent=True, use_hierarchy=True)
            for o in instancers:
                if o.name in bpy.data.objects:
                    o.instance_type = "NONE"
                    o.instance_collection = None
            bpy.context.view_layer.update()
            after = set(bpy.context.scene.objects.keys())
            added = max(0, len(after - before))
            total_realized += added
            if added == 0:
                break
        except Exception as exc:
            print(f"[IMPORT_BLEND] Note realize instances: {exc}", flush=True)
            break
    return total_realized


def _bake_residual_shear(obj, target_world_mat, is_rigged=False):
    """Pertahankan komponen matrix shear saat melepas parent berskala non-seragam atau delta transform.

    Mendukung MESH (termasuk shape keys), CURVE 3D (dan CURVE 2D shear planar XY), SURFACE (NURBS),
    serta FONT (dikonversi aman menjadi MESH ter-bake hanya bila benar-benar ter-shear).
    Mengembalikan tuple `(did_bake, final_obj)` — `final_obj` adalah objek hasil bila FONT dikonversi ke MESH.
    """
    if obj.parent is not None or obj.data is None or is_rigged:
        return False, obj
    if obj.type not in ("MESH", "CURVE", "SURFACE", "FONT"):
        return False, obj
    if any(m.type == "ARMATURE" for m in getattr(obj, "modifiers", [])):
        return False, obj
    trs_3 = obj.matrix_basis.to_3x3()
    tgt_3 = target_world_mat.to_3x3()
    if abs(trs_3.determinant()) < 1e-18:
        return False, obj
    try:
        res_3 = trs_3.inverted() @ tgt_3
    except ValueError:
        return False, obj
    err = max(
        abs(res_3[r][c] - (1.0 if r == c else 0.0))
        for r in range(3)
        for c in range(3)
    )
    if err <= 1e-4:
        return False, obj
    if obj.type == "CURVE" and getattr(obj.data, "dimensions", "3D") != "3D":
        # Hindari merusak kurva 2D bila shear melibatkan sumbu Z
        if max(abs(res_3[2][0]), abs(res_3[2][1]), abs(res_3[0][2]), abs(res_3[1][2])) > 1e-3:
            return False, obj

    res_4 = res_3.to_4x4()
    if obj.type == "FONT":
        # TextCurve.transform() di Blender mengabaikan kontur glyph — bake ke MESH presisi khusus saat ter-shear!
        try:
            bpy.context.view_layer.update()
            dg = bpy.context.evaluated_depsgraph_get()
            ev = obj.evaluated_get(dg)
            me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
            if me is None or len(me.polygons) == 0:
                if me is not None:
                    bpy.data.meshes.remove(me, do_unlink=True)
                return False, obj
            me.transform(res_4)
            me.update()
            orig_name = obj.name
            orig_cols = list(obj.users_collection) or [bpy.context.scene.collection]
            obj_slot_links = [(i, s.material) for i, s in enumerate(obj.material_slots) if s.link == "OBJECT"]
            baked = bpy.data.objects.new(orig_name + "__FontShearBaked__", me)
            baked.matrix_world = obj.matrix_world.copy()
            baked["_demo_baked_font"] = True
            for c in orig_cols:
                if baked.name not in c.objects:
                    c.objects.link(baked)
            for idx_s, mat in obj_slot_links:
                if idx_s < len(baked.material_slots):
                    baked.material_slots[idx_s].link = "OBJECT"
                    baked.material_slots[idx_s].material = mat
            bpy.data.objects.remove(obj, do_unlink=True)
            baked.name = orig_name
            bpy.context.view_layer.update()
            return True, baked
        except Exception as exc:
            print(f"[IMPORT_BLEND] Note shear bake FONT ({obj.name}): {exc}", flush=True)
            return False, obj

    if not hasattr(obj.data, "transform"):
        return False, obj
    if obj.data.users > 1:
        obj_slot_links = [(i, s.material) for i, s in enumerate(obj.material_slots) if s.link == "OBJECT"]
        obj.data = obj.data.copy()
        for idx, mat in obj_slot_links:
            if idx < len(obj.material_slots):
                obj.material_slots[idx].link = "OBJECT"
                obj.material_slots[idx].material = mat
    saved_curve_radii = None
    if obj.type == "CURVE" and hasattr(obj.data, "splines"):
        # Curve.transform() ikut menskalakan radius titik spline sehingga bevel_depth/ketebalan pipa ikut menyusut;
        # simpan & pulihkan radius asli agar ketebalan kurva tetap konsisten.
        saved_curve_radii = [
            ([bp.radius for bp in sp.bezier_points], [pt.radius for pt in sp.points])
            for sp in obj.data.splines
        ]
    if getattr(obj.data, "shape_keys", None):
        obj.data.transform(res_4, shape_keys=True)
    else:
        obj.data.transform(res_4)
    if saved_curve_radii is not None:
        for sp, (b_rads, p_rads) in zip(obj.data.splines, saved_curve_radii):
            for bp, rv in zip(sp.bezier_points, b_rads):
                bp.radius = rv
            for pt, rv in zip(sp.points, p_rads):
                pt.radius = rv
    if hasattr(obj.data, "update"):
        obj.data.update()
    return True, obj


def _preserve_armatures_and_bake_parents(kept_objs):
    """Case 2 & 7: Pertahankan Armature/pose, bake parent Empty GLB/FBX (+ shear), & netralkan Action/Constraint/Lock."""
    bpy.context.view_layer.update()
    kept_names = {o.name for o in kept_objs}

    # Kumpulkan Armature yang dipakai oleh objek model
    armature_objs = {}
    for o in kept_objs:
        if o.parent is not None and o.parent.type == "ARMATURE":
            armature_objs[o.parent.name] = o.parent
        for m in getattr(o, "modifiers", []):
            if m.type == "ARMATURE" and m.object is not None and m.object.type == "ARMATURE":
                armature_objs[m.object.name] = m.object

    # Bekukan pose Armature di frame saat ini & bake jika Armature punya parent Empty
    for arm in armature_objs.values():
        saved_pose = {}
        if arm.pose:
            for pb in arm.pose.bones:
                saved_pose[pb.name] = pb.matrix_basis.copy()
        mw_arm = arm.matrix_world.copy()
        if arm.animation_data is not None:
            arm.animation_data_clear()
        if arm.parent is not None and arm.parent.name not in kept_names and arm.parent.name not in armature_objs:
            arm.parent = None
            arm.matrix_world = mw_arm
        if arm.pose and saved_pose:
            for pb in arm.pose.bones:
                if pb.name in saved_pose:
                    pb.matrix_basis = saved_pose[pb.name]

    # Proses objek model dari induk ke anak agar matrix_world anak tetap konsisten
    baked_empty_parents = 0
    baked_mesh_parents = 0
    baked_shears = 0
    cleared_actions = 0
    cleared_constraints = 0
    sorted_objs = sorted(kept_objs, key=_ancestor_depth)
    world_mats = {o.name: o.matrix_world.copy() for o in sorted_objs}
    kept_idx_by_id = {id(o): idx for idx, o in enumerate(kept_objs)}

    for o in sorted_objs:
        o_id = id(o)
        o_name = o.name
        o.lock_location = (False, False, False)
        o.lock_rotation = (False, False, False)
        o.lock_scale = (False, False, False)
        if hasattr(o, "lock_rotation_w"):
            o.lock_rotation_w = False

        is_arm_child = (o.parent is not None and o.parent.name in armature_objs)
        if o.animation_data is not None:
            o.animation_data_clear()
            cleared_actions += 1

        for c in list(getattr(o, "constraints", [])):
            if c.type in _LOCKING_CONSTRAINT_TYPES:
                o.constraints.remove(c)
                cleared_constraints += 1

        has_delta = (
            Vector(o.delta_location).length > 1e-6
            or (Vector(o.delta_scale) - Vector((1.0, 1.0, 1.0))).length > 1e-6
            or Vector(o.delta_rotation_euler).length > 1e-6
            or abs(abs(o.delta_rotation_quaternion.w) - 1.0) > 1e-6
        )
        if has_delta and not is_arm_child:
            o.delta_location = (0.0, 0.0, 0.0)
            o.delta_scale = (1.0, 1.0, 1.0)
            o.delta_rotation_euler = (0.0, 0.0, 0.0)
            o.delta_rotation_quaternion = (1.0, 0.0, 0.0, 0.0)

        if o.parent is not None and not is_arm_child:
            # Bake matrix_world untuk semua parent non-Armature (Empty GLB/FBX maupun parent antar-MESH),
            # agar child tidak ikut menyusut/terbang saat induk muncul di bab terpisah atau urutan diubah via Edit Bab!
            was_model_parent = (o.parent.name in kept_names)
            o.parent = None
            o.matrix_world = world_mats[o_name]
            did_shear, new_o = _bake_residual_shear(o, world_mats[o_name], is_rigged=False)
            if did_shear:
                baked_shears += 1
            if id(new_o) != o_id and o_id in kept_idx_by_id:
                kept_objs[kept_idx_by_id[o_id]] = new_o
            if was_model_parent:
                baked_mesh_parents += 1
            else:
                baked_empty_parents += 1
        elif not is_arm_child and (has_delta or cleared_actions > 0 or cleared_constraints > 0):
            o.matrix_world = world_mats[o_name]
            did_shear, new_o = _bake_residual_shear(o, world_mats[o_name], is_rigged=False)
            if did_shear:
                baked_shears += 1
            if id(new_o) != o_id and o_id in kept_idx_by_id:
                kept_objs[kept_idx_by_id[o_id]] = new_o

    bpy.context.view_layer.update()
    return list(armature_objs.values()), {
        "baked_empty_parents": baked_empty_parents,
        "baked_mesh_parents": baked_mesh_parents,
        "baked_shears": baked_shears,
        "cleared_actions": cleared_actions,
        "cleared_constraints": cleared_constraints,
    }


def _collect_visible_view_layer_objects(ignore_name_filter=False):
    """Kumpulkan objek yang berada di koleksi aktif & tampak pada ViewLayer (abaikan koleksi exclude/hide/studio)."""
    visible = set()
    excluded_by_name = set()

    def _walk(lc, ancestor_blocked=False):
        col = lc.collection
        is_root = (col == bpy.context.scene.collection)
        blocked_name = (not ignore_name_filter) and (not is_root) and _is_excluded_collection(col.name)
        if blocked_name:
            for o in col.all_objects:
                excluded_by_name.add(o.name)
        blocked = ancestor_blocked or blocked_name or (not is_root and (lc.exclude or lc.hide_viewport or col.hide_viewport or col.hide_render))
        if not blocked:
            for o in col.objects:
                visible.add(o.name)
        for child in lc.children:
            _walk(child, blocked)

    _walk(bpy.context.view_layer.layer_collection, False)
    visible -= excluded_by_name
    return visible, excluded_by_name


def _collect_modifier_support_objects(kept_objs, arm_names):
    """Kumpulkan objek target modifier aktif (Boolean/Mirror/Array/Curve/Lattice/GN) agar bentuk geometri tetap 100% utuh."""
    kept_names = {o.name for o in kept_objs}
    visited = set(kept_names) | set(arm_names)
    support = {}
    queue = list(kept_objs)

    def _add_ref(ref):
        if isinstance(ref, bpy.types.Object) and ref.name not in visited:
            visited.add(ref.name)
            support[ref.name] = ref
            queue.append(ref)

    while queue:
        cur = queue.pop(0)
        # Pertahankan kurva profil bevel_object, taper_object (CURVE), & follow_curve (FONT) agar geometri tidak kolaps 0 poligon!
        cur_data = getattr(cur, "data", None)
        if cur_data is not None:
            for ref_attr in ("bevel_object", "taper_object", "follow_curve"):
                _add_ref(getattr(cur_data, ref_attr, None))
        for mod in getattr(cur, "modifiers", []):
            if not getattr(mod, "show_viewport", True) and not getattr(mod, "show_render", True):
                continue
            if mod.type == "ARMATURE":
                continue
            for prop in mod.bl_rna.properties:
                if prop.type != "POINTER":
                    continue
                ft = getattr(prop, "fixed_type", None)
                if ft is None:
                    continue
                if ft.identifier == "Object":
                    try:
                        _add_ref(getattr(mod, prop.identifier, None))
                    except Exception:
                        pass
                elif ft.identifier == "Collection":
                    try:
                        col_ref = getattr(mod, prop.identifier, None)
                    except Exception:
                        col_ref = None
                    if isinstance(col_ref, bpy.types.Collection):
                        for o_ref in col_ref.all_objects:
                            _add_ref(o_ref)
            if mod.type == "NODES":
                # Blender 4.x / 5.x: introspeksi resmi socket interface & node ObjectInfo/CollectionInfo (Blender 5.x melepas mod.keys())
                ng = getattr(mod, "node_group", None)
                if ng is not None:
                    iface = getattr(ng, "interface", None)
                    for item in getattr(iface, "items_tree", []):
                        if getattr(item, "item_type", "") == "SOCKET" and getattr(item, "in_out", "") == "INPUT":
                            st = str(getattr(item, "socket_type", ""))
                            ident = getattr(item, "identifier", None)
                            if ident and ("Object" in st or "Collection" in st):
                                try:
                                    val = mod[ident]
                                except Exception:
                                    val = None
                                if isinstance(val, bpy.types.Object):
                                    _add_ref(val)
                                elif isinstance(val, bpy.types.Collection):
                                    for o_ref in val.all_objects:
                                        _add_ref(o_ref)
                    for node in getattr(ng, "nodes", []):
                        if node.type == "OBJECT_INFO":
                            sock = node.inputs.get("Object")
                            if sock is not None and not sock.is_linked:
                                _add_ref(getattr(sock, "default_value", None))
                        elif node.type == "COLLECTION_INFO":
                            sock = node.inputs.get("Collection")
                            col_val = getattr(sock, "default_value", None) if (sock is not None and not sock.is_linked) else None
                            if isinstance(col_val, bpy.types.Collection):
                                for o_ref in col_val.all_objects:
                                    _add_ref(o_ref)
                try:
                    mod_keys = list(mod.keys())
                except Exception:
                    mod_keys = []
                for k in mod_keys:
                    try:
                        val = mod[k]
                    except Exception:
                        continue
                    if isinstance(val, bpy.types.Object):
                        _add_ref(val)
                    elif isinstance(val, bpy.types.Collection):
                        for o_ref in val.all_objects:
                            _add_ref(o_ref)
    return list(support.values())


def _try_auto_split_single_meshes(kept_objs, armature_names):
    """Case 3: Jika model cuma 1-3 objek utuh (joined mesh), pecah otomatis per loose part / material."""
    if len(kept_objs) > 3:
        return kept_objs, None

    split_mode = None
    updated = []
    for o in list(kept_objs):
        if o.type != "MESH" or o.data is None:
            updated.append(o)
            continue
        has_gn = any(m.type == "NODES" for m in o.modifiers)
        is_rigged = (o.parent is not None and o.parent.name in armature_names) or any(m.type == "ARMATURE" for m in o.modifiers)
        if has_gn or is_rigged or bool(o.get("_demo_baked_font")) or len(o.data.polygons) > 150000:
            updated.append(o)
            continue

        # Jangan pecah by MATERIAL bila mesh memiliki modifier sensitif sambungan (Subsurf/Solidify/Bevel/dll.)
        seam_sensitive_mods = {"SUBSURF", "MULTIRES", "SOLIDIFY", "BEVEL", "WELD", "SKIN", "REMESH", "DECIMATE"}
        has_seam_mod = any(
            m.type in seam_sensitive_mods and (getattr(m, "show_viewport", True) or getattr(m, "show_render", True))
            for m in o.modifiers
        )
        islands, real_loose_parts = _inspect_loose_islands(o.data, limit=97)
        used_mats = {p.material_index for p in o.data.polygons}
        sep_type = None
        if real_loose_parts and 2 <= islands <= 96:
            sep_type = "LOOSE"
        elif islands == 1 and 2 <= len(used_mats) <= 32 and not has_seam_mod:
            sep_type = "MATERIAL"

        if sep_type is None:
            updated.append(o)
            continue

        # Rekam slot material ber-link OBJECT sebelum copy datablock & separate() agar pecahan tidak kehilangan material!
        orig_obj_slots = [(i, s.material) for i, s in enumerate(o.material_slots) if s.link == "OBJECT"]

        # Jika mesh dipakai ulang (multi-user instance), gandakan datablock dulu agar tidak merusak instance lain!
        if o.data.users > 1:
            o.data = o.data.copy()
            for idx_s, mat in orig_obj_slots:
                if idx_s < len(o.material_slots):
                    o.material_slots[idx_s].link = "OBJECT"
                    o.material_slots[idx_s].material = mat

        before = set(bpy.context.scene.objects.keys())
        base_name = o.name
        try:
            core.select_only([o])
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.mesh.separate(type=sep_type)
            bpy.ops.object.mode_set(mode="OBJECT")
            bpy.context.view_layer.update()
            after = set(bpy.context.scene.objects.keys())
            new_objs = [bpy.data.objects[nm] for nm in sorted(after - before) if nm in bpy.data.objects]
            group = [o] + new_objs
            for gi, part in enumerate(group, start=1):
                if gi > 1 and part.name.startswith(base_name + "."):
                    part.name = f"{base_name}_Part_{gi:02d}"
                for idx_s, mat in orig_obj_slots:
                    if idx_s < len(part.material_slots):
                        part.material_slots[idx_s].link = "OBJECT"
                        part.material_slots[idx_s].material = mat
            updated.extend(group)
            split_mode = sep_type.lower()
        except Exception as exc:
            core.exit_edit_mode()
            print(f"[IMPORT_BLEND] Note auto-split ({base_name}): {exc}", flush=True)
            updated.append(o)

    return updated, split_mode


def _detect_front_axis(records, orig_cam_pos, cx, cy, sx, sy):
    """Case 10: Deteksi arah depan otomatis dari kamera asli .blend atau semantik nama objek."""
    if orig_cam_pos is not None:
        vx = float(orig_cam_pos.x - cx)
        vy = float(orig_cam_pos.y - cy)
        if math.hypot(vx, vy) > 1e-4:
            if sy > sx * 1.30 and abs(vy) > abs(vx) * 0.35:
                return ("-Y" if vy <= 0.0 else "+Y"), "camera"
            if sx > sy * 1.30 and abs(vx) > abs(vy) * 0.35:
                return ("+X" if vx >= 0.0 else "-X"), "camera"
            if abs(vy) >= abs(vx):
                return ("-Y" if vy <= 0.0 else "+Y"), "camera"
            return ("+X" if vx >= 0.0 else "-X"), "camera"

    # Priority 2: semantik objek depan vs belakang
    acc_x, acc_y, hits = 0.0, 0.0, 0
    for r in records:
        low = r["name"].lower()
        dx = r["center"][0] - cx
        dy = r["center"][1] - cy
        if any(tok in low for tok in _FRONT_SEMANTIC_TOKENS):
            acc_x += dx
            acc_y += dy
            hits += 1
        elif any(tok in low for tok in _REAR_SEMANTIC_TOKENS):
            acc_x -= dx
            acc_y -= dy
            hits += 1
    if hits > 0 and math.hypot(acc_x, acc_y) > 1e-3:
        if abs(acc_y) >= abs(acc_x):
            return ("-Y" if acc_y <= 0.0 else "+Y"), "semantic"
        return ("+X" if acc_x >= 0.0 else "-X"), "semantic"

    return "-Y", "default"


def _load_any_3d_source(src_path):
    """Muat file .blend, .glb, .gltf, .fbx, .obj, atau .stl memakai importer bawaan Blender (0 dependensi)."""
    ext = os.path.splitext(src_path)[1].lower()
    if ext == ".blend":
        bpy.ops.wm.open_mainfile(filepath=src_path)
        return "blend"

    bpy.ops.wm.read_factory_settings(use_empty=True)
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=src_path)
        return ext.lstrip(".")
    if ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=src_path)
        return "fbx"
    if ext == ".obj":
        if hasattr(bpy.ops.wm, "obj_import"):
            bpy.ops.wm.obj_import(filepath=src_path)
        else:
            bpy.ops.import_scene.obj(filepath=src_path)
        return "obj"
    if ext == ".stl":
        if hasattr(bpy.ops.wm, "stl_import"):
            bpy.ops.wm.stl_import(filepath=src_path)
        else:
            bpy.ops.import_mesh.stl(filepath=src_path)
        return "stl"
    raise SystemExit(f"[IMPORT_BLEND] FAILED — format tidak didukung ({ext}). Gunakan .blend, .glb, .gltf, .fbx, .obj, atau .stl.")


def _inspect_and_prepare_source_blend(cfg):
    source_format = _load_any_3d_source(cfg["source_blend"])
    core.exit_edit_mode()
    bpy.context.view_layer.update()

    # Multi-scene fallback: jika scene aktif kosong namun model 3D berada di scene lain, beralih otomatis
    best_sc, switched_sc = core.ensure_populated_scene()
    if switched_sc:
        print(f"[IMPORT_BLEND] Note — scene aktif kosong, beralih otomatis ke scene '{best_sc.name}'.", flush=True)

    # Tangkap posisi kamera asli sebelum perubahan apa pun (untuk Case 10 Auto Front-Axis)
    orig_cam_pos = None
    cam_src = bpy.context.scene.camera
    if cam_src is None:
        cams = [o for o in bpy.context.scene.objects if o.type == "CAMERA"]
        cam_src = cams[0] if cams else None
    if cam_src is not None:
        orig_cam_pos = cam_src.matrix_world.translation.copy()

    # Case 1: Localize library & pack semua tekstur eksternal agar tidak pink magenta!
    packed_textures, missing_textures = _pack_and_localize_assets()

    # Kumpulkan objek pada koleksi ViewLayer aktif (abaikan koleksi exclude/hide_viewport/hide_render/studio)
    visible_col_objs, _ = _collect_visible_view_layer_objects()
    excluded_col_objs = {o.name for o in bpy.context.scene.objects if o.name not in visible_col_objs}

    # Case 6: Realisasikan Collection Instances yang tampak
    realized_instances = _realize_collection_instances(excluded_col_objs)
    if realized_instances > 0:
        visible_col_objs, _ = _collect_visible_view_layer_objects()
        excluded_col_objs = {o.name for o in bpy.context.scene.objects if o.name not in visible_col_objs}

    # Kumpulkan objek kandidat 3D tampak (jika filter nama koleksi menyapu 100% objek, fallback longgarkan filter nama koleksi!)
    def _gather_candidates(excl_names):
        found, skipped = [], []
        for obj in list(bpy.context.scene.objects):
            if obj.type not in ("MESH", "CURVE", "SURFACE", "FONT", "META"):
                continue
            if obj.name in excl_names:
                skipped.append(f"col:{obj.name}")
                continue
            if _is_excluded_object_name(obj.name):
                skipped.append(f"name:{obj.name}")
                continue
            if obj.hide_viewport or obj.hide_render or obj.hide_get():
                skipped.append(f"hidden:{obj.name}")
                continue
            if getattr(obj, "display_type", "TEXTURED") in ("WIRE", "BOUNDS"):
                skipped.append(f"wire:{obj.name}")
                continue
            found.append(obj)
        return found, skipped

    kept_objs, skipped_reasons = _gather_candidates(excluded_col_objs)
    if not kept_objs:
        vis_relaxed, _ = _collect_visible_view_layer_objects(ignore_name_filter=True)
        excl_relaxed = {o.name for o in bpy.context.scene.objects if o.name not in vis_relaxed}
        kept_objs, skipped_reasons = _gather_candidates(excl_relaxed)
        if kept_objs:
            excluded_col_objs = excl_relaxed
            print("[IMPORT_BLEND] Note — melonggarkan filter nama koleksi karena seluruh objek model berada di koleksi tersebut.", flush=True)

    if not kept_objs:
        raise SystemExit("[IMPORT_BLEND] FAILED — tidak ditemukan objek 3D tampak (MESH/CURVE/SURFACE/FONT/META) di file ini.")

    # Case 2 & 7: Preservasi Armature, bake parent Empty/Mesh, & netralkan action/constraint/lock
    support_armatures, prep_stats = _preserve_armatures_and_bake_parents(kept_objs)
    arm_names = {a.name for a in support_armatures}

    # Bake keluarga Multi-Metaball (Mball + Mball.001) menjadi MESH utuh sebelum filter/split agar bentuk tetap 100% utuh
    kept_objs = _bake_metaballs_to_meshes(kept_objs)

    # Case 3: Auto-split jika model hanya 1-3 objek utuh (joined mesh)
    split_mode = None
    if cfg["auto_split"]:
        kept_objs, split_mode = _try_auto_split_single_meshes(kept_objs, arm_names)

    # Ukur bounding box, poligon terevaluasi (MESH/CURVE/SURFACE/FONT & Geometry Nodes termasuk unrealized instances!), & metadata
    depsgraph = bpy.context.evaluated_depsgraph_get()
    gn_inst_map = core.collect_gn_instance_stats(kept_objs, depsgraph)
    raw_records = []
    valid_kept_objs = []
    for obj in kept_objs:
        if obj.name not in bpy.data.objects:
            continue
        has_gn = any(m.type == "NODES" for m in getattr(obj, "modifiers", []))
        is_rigged = (obj.parent is not None and obj.parent.name in arm_names) or any(m.type == "ARMATURE" for m in getattr(obj, "modifiers", []))
        gi = gn_inst_map.get(obj.name)

        ev = obj.evaluated_get(depsgraph)
        me = None
        try:
            me = ev.to_mesh()
            nv = len(me.vertices) if me is not None else 0
            np_ = len(me.polygons) if me is not None else 0
        except Exception:
            nv, np_ = 0, 0
        finally:
            if me is not None:
                ev.to_mesh_clear()
        has_real_mesh = (nv > 0 and np_ > 0)
        if gi is not None and gi["polys"] > 0:
            nv += gi["verts"]
            np_ += gi["polys"]
        if nv == 0 or np_ == 0:
            skipped_reasons.append(f"empty_geom:{obj.name}")
            continue
        valid_kept_objs.append(obj)

        if gi is not None and gi["min"] is not None and gi["max"] is not None:
            if has_real_mesh:
                mn_b, mx_b, _, _ = _object_world_bbox(obj)
                mn = Vector((min(mn_b.x, gi["min"].x), min(mn_b.y, gi["min"].y), min(mn_b.z, gi["min"].z)))
                mx = Vector((max(mx_b.x, gi["max"].x), max(mx_b.y, gi["max"].y), max(mx_b.z, gi["max"].z)))
            else:
                mn = gi["min"].copy()
                mx = gi["max"].copy()
            cen = (mn + mx) * 0.5
            sz = mx - mn
        else:
            mn, mx, cen, sz = _object_world_bbox(obj)
        col_name = "Model"
        for c in obj.users_collection:
            if c != bpy.context.scene.collection and not _is_excluded_collection(c.name):
                col_name = c.name
                break

        mats = [s.material for s in getattr(obj, "material_slots", []) if s.material is not None]
        if not mats and getattr(obj, "data", None) is not None:
            mats = [m for m in getattr(obj.data, "materials", []) if m is not None]
        if not mats and gi is not None and gi.get("materials"):
            mats = list(gi["materials"])
        mat_names = [m.name for m in mats]
        low_nm = obj.name.lower()
        is_emissive = any(_material_is_emissive(m) for m in mats) or any(tok in low_nm for tok in _EMISSIVE_NAME_TOKENS)
        mat_cat = _classify_material_category(obj.name, mats, is_emissive)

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
            "mat_cat": mat_cat,
            "is_emissive": bool(is_emissive),
            "has_geo_nodes": bool(has_gn),
            "is_rigged": bool(is_rigged),
        })

    if not raw_records:
        raise SystemExit("[IMPORT_BLEND] FAILED — semua mesh yang ditemukan kosong (0 poligon).")

    # Case 4: Filter outlier lantai datar raksasa yang scale-invariant (aman untuk model mm hingga gedung!)
    records = raw_records
    if len(raw_records) >= 4:
        all_min_z_raw = min(r["min_z"] for r in raw_records)
        all_max_z_raw = max(r["max_z"] for r in raw_records)
        all_z_span = max(1e-4, all_max_z_raw - all_min_z_raw)
        xy_spans = sorted(r["xy_span"] for r in raw_records)
        med_xy = statistics.median(xy_spans)
        p85_xy = xy_spans[max(0, int(len(xy_spans) * 0.85) - 1)]
        filtered = []
        for r in raw_records:
            is_paper_flat = (r["size"][2] <= max(0.06, r["xy_span"] * 0.005) and r["size"][2] <= all_z_span * 0.035)
            is_at_bottom = (r["min_z"] <= all_min_z_raw + max(0.05, all_z_span * 0.04))
            is_giant_span = (r["xy_span"] > max(med_xy * 5.0, p85_xy * 2.3))
            if is_paper_flat and is_at_bottom and is_giant_span:
                skipped_reasons.append(f"flat_giant:{r['name']}")
            else:
                filtered.append(r)
        if filtered:
            records = filtered

    # Bounding box total sebelum shift
    all_min_x = min(r["center"][0] - r["size"][0] * 0.5 for r in records)
    all_max_x = max(r["center"][0] + r["size"][0] * 0.5 for r in records)
    all_min_y = min(r["center"][1] - r["size"][1] * 0.5 for r in records)
    all_max_y = max(r["center"][1] + r["size"][1] * 0.5 for r in records)
    all_min_z = min(r["min_z"] for r in records)
    all_max_z = max(r["max_z"] for r in records)

    orig_cx = (all_min_x + all_max_x) * 0.5
    orig_cy = (all_min_y + all_max_y) * 0.5
    sx = all_max_x - all_min_x
    sy = all_max_y - all_min_y
    sz = all_max_z - all_min_z
    radius = max(0.002, math.sqrt(sx * sx + sy * sy + sz * sz) * 0.5)

    # Case 10: Deteksi arah depan otomatis jika --front=auto
    if cfg["front_axis"] == "AUTO":
        front_axis, front_source = _detect_front_axis(records, orig_cam_pos, orig_cx, orig_cy, sx, sy)
    else:
        front_axis, front_source = cfg["front_axis"], "manual"

    # Case 9: Mode Interior — tangkap lampu di dalam ruangan & deteksi objek plafon/atap cutaway
    interior_mode = bool(cfg["interior"])
    interior_lights = []
    cutaway_names = []
    if interior_mode:
        pad = max(0.25, radius * 0.15)
        for o in bpy.context.scene.objects:
            if o.type == "LIGHT" and o.name not in excluded_col_objs and not o.hide_viewport and not o.hide_render:
                lp = o.matrix_world.translation
                if (all_min_x - pad <= lp.x <= all_max_x + pad
                        and all_min_y - pad <= lp.y <= all_max_y + pad
                        and all_min_z - pad <= lp.z <= all_max_z + pad):
                    interior_lights.append(o)
        for r in records:
            low = r["name"].lower()
            is_top_slab = (
                r["min_z"] >= all_max_z - max(0.25, sz * 0.16)
                and r["xy_span"] >= max(sx, sy) * 0.50
                and r["size"][2] <= max(0.35, sz * 0.22)
            )
            if is_top_slab or any(tok in low for tok in _CEILING_NAME_TOKENS):
                cutaway_names.append(r["name"])

    cutaway_set = set(cutaway_names)

    # Case 4: Auto-Center XY + Auto-Ground Z (di-bake langsung ke source_model.blend yang bersih!)
    shift_x = -orig_cx if cfg["auto_center"] else 0.0
    shift_y = -orig_cy if cfg["auto_center"] else 0.0
    shift_z = -all_min_z if cfg["auto_ground"] else 0.0

    rec_names = {r["name"] for r in records}
    kept_final_objs = [o for o in valid_kept_objs if o.name in rec_names]
    # Pertahankan seluruh target modifier aktif (Boolean cutter, Mirror/Array Empty, Curve guide, Lattice, GN)
    support_mod_objs = _collect_modifier_support_objects(kept_final_objs, arm_names)
    mod_support_names = {s.name for s in support_mod_objs}
    keep_all_names = rec_names | arm_names | mod_support_names | {l.name for l in interior_lights}

    # Bake parent eksternal, delta transform, lock & constraint pada objek support modifier agar ikut tergeser presisi
    for sup in sorted(support_mod_objs, key=_ancestor_depth):
        mw_s = sup.matrix_world.copy()
        sup.lock_location = (False, False, False)
        sup.lock_rotation = (False, False, False)
        sup.lock_scale = (False, False, False)
        if sup.animation_data is not None:
            sup.animation_data_clear()
        for c in list(getattr(sup, "constraints", [])):
            if c.type in _LOCKING_CONSTRAINT_TYPES:
                sup.constraints.remove(c)
        sup_has_delta = (
            Vector(sup.delta_location).length > 1e-6
            or (Vector(sup.delta_scale) - Vector((1.0, 1.0, 1.0))).length > 1e-6
            or Vector(sup.delta_rotation_euler).length > 1e-6
            or abs(abs(sup.delta_rotation_quaternion.w) - 1.0) > 1e-6
        )
        if sup_has_delta:
            sup.delta_location = (0.0, 0.0, 0.0)
            sup.delta_scale = (1.0, 1.0, 1.0)
            sup.delta_rotation_euler = (0.0, 0.0, 0.0)
            sup.delta_rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        if sup.parent is not None and sup.parent.name not in keep_all_names:
            sup.parent = None
            sup.matrix_world = mw_s
            _, sup = _bake_residual_shear(sup, mw_s, is_rigged=False)
        elif sup_has_delta and sup.parent is None:
            sup.matrix_world = mw_s
            _, sup = _bake_residual_shear(sup, mw_s, is_rigged=False)
        sup["_demo_mod_support"] = True
        sup.hide_viewport = True
        sup.hide_render = True

    # Bake matrix_world & lepas parent/constraint/delta pada lampu interior agar tidak jatuh ke koordinat lokal
    for lt in sorted(interior_lights, key=_ancestor_depth):
        mw_l = lt.matrix_world.copy()
        lt.lock_location = (False, False, False)
        lt.lock_rotation = (False, False, False)
        lt.lock_scale = (False, False, False)
        if lt.animation_data is not None:
            lt.animation_data_clear()
        for c in list(getattr(lt, "constraints", [])):
            if c.type in _LOCKING_CONSTRAINT_TYPES:
                lt.constraints.remove(c)
        lt_has_delta = (
            Vector(lt.delta_location).length > 1e-6
            or (Vector(lt.delta_scale) - Vector((1.0, 1.0, 1.0))).length > 1e-6
            or Vector(lt.delta_rotation_euler).length > 1e-6
            or abs(abs(lt.delta_rotation_quaternion.w) - 1.0) > 1e-6
        )
        if lt_has_delta:
            lt.delta_location = (0.0, 0.0, 0.0)
            lt.delta_scale = (1.0, 1.0, 1.0)
            lt.delta_rotation_euler = (0.0, 0.0, 0.0)
            lt.delta_rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        if lt.parent is not None:
            lt.parent = None
            lt.matrix_world = mw_l
        elif lt_has_delta:
            lt.matrix_world = mw_l

    if abs(shift_x) > 1e-6 or abs(shift_y) > 1e-6 or abs(shift_z) > 1e-6:
        shift_vec = Vector((shift_x, shift_y, shift_z))
        for nm in keep_all_names:
            o = bpy.data.objects.get(nm)
            if o is None:
                continue
            if o.parent is None or o.parent.name not in keep_all_names:
                o.location += shift_vec
        bpy.context.view_layer.update()

    for r in records:
        r["min_z"] = round(r["min_z"] + shift_z, 5)
        r["max_z"] = round(r["max_z"] + shift_z, 5)
        r["center"] = [
            round(r["center"][0] + shift_x, 5),
            round(r["center"][1] + shift_y, 5),
            round(r["center"][2] + shift_z, 5),
        ]
        r["size"] = [round(x, 5) for x in r["size"]]

    cx = orig_cx + shift_x
    cy = orig_cy + shift_y
    cz = ((all_min_z + all_max_z) * 0.5) + shift_z

    # Pastikan tiap objek model punya minimal 1 material default (tetap hormati slot OBJECT maupun DATA)
    default_mat = matlib.make_plastic("Mat_Import_Default", color=(0.74, 0.76, 0.80, 1.0), roughness=0.42)
    for r in records:
        o = bpy.data.objects.get(r["name"])
        if o is None:
            continue
        if not any(s.material is not None for s in getattr(o, "material_slots", [])):
            if getattr(o, "data", None) is not None and hasattr(o.data, "materials"):
                if len(o.data.materials) == 0:
                    o.data.materials.append(default_mat)
                else:
                    o.material_slots[0].material = default_mat

    # Hapus scene cadangan tak terpakai, objek pengganggu, & data orphan agar source_model.blend ramping & bersih!
    active_sc = bpy.context.scene
    for other_sc in list(bpy.data.scenes):
        if other_sc != active_sc:
            try:
                bpy.data.scenes.remove(other_sc, do_unlink=True)
            except Exception:
                pass
    for o in list(bpy.data.objects):
        if o.name not in keep_all_names:
            try:
                bpy.data.objects.remove(o, do_unlink=True)
            except Exception:
                pass
    try:
        bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    except TypeError:
        try:
            bpy.data.orphans_purge(do_recursive=True)
        except Exception:
            pass
    except Exception:
        pass
    bpy.context.view_layer.update()

    # Hitung ulang tekstur hilang khusus milik objek model yang dipertahankan (abaikan HDRI World lama/objek buangan!)
    missing_textures = _collect_model_missing_textures(kept_final_objs)

    # Simpan source_model.blend yang sudah bersih, ter-pack teksturnya, ter-ground & terpusat (atomic!)
    out_dir = cfg["out_dir"]
    os.makedirs(out_dir, exist_ok=True)
    dst_blend = os.path.join(out_dir, "source_model.blend")
    tmp_blend = os.path.join(out_dir, ".source_model.tmp.blend")
    bpy.ops.wm.save_as_mainfile(filepath=tmp_blend)
    os.replace(tmp_blend, dst_blend)

    print(
        f"[IMPORT_BLEND] Kept {len(records)} objects (filtered={len(skipped_reasons)}, "
        f"packed_tex={packed_textures}, missing_tex={len(missing_textures)}, "
        f"instances={realized_instances}, armatures={len(support_armatures)}, mod_support={len(support_mod_objs)}, "
        f"shears={prep_stats.get('baked_shears', 0)}, "
        f"split={split_mode or 'none'}, front={front_axis}[{front_source}], interior={interior_mode})",
        flush=True,
    )

    # Susun Bab, Material PBR Bertahap, Edit Mode Multi-Hero, Modifier Ramp, Uji Mekanis, & Studio Bertahap
    unique_cols = []
    for r in records:
        if r["collection"] not in unique_cols:
            unique_cols.append(r["collection"])

    order = cfg["order"]
    preset = cfg["preset"]
    # Hormati seluruh sakelar fitur di agy-blender-demo.settings.json (Blender Demo Studio)
    plugin_feats = (core.load_plugin_settings() or {}).get("features") or {}
    feat_edit = bool(plugin_feats.get("edit_mode", True))
    feat_wire = bool(plugin_feats.get("wireframe_inspect", True))
    feat_mech = bool(plugin_feats.get("mechanical_test", True))
    feat_staged_mat = bool(plugin_feats.get("staged_materials", True))
    feat_staged_studio = bool(plugin_feats.get("staged_studio_lights", True))
    feat_click_each = bool(plugin_feats.get("click_each_ripples", True))

    caps = dict(_PRESET_CINEMATIC_CAPS.get(preset, _PRESET_CINEMATIC_CAPS["medium"]))
    if not feat_edit:
        caps["edits"] = 0
    if not feat_mech:
        caps["mechs"] = 0
    if not feat_staged_mat:
        caps["mat_stages"] = 1
    if not feat_staged_studio:
        caps["staged_studio"] = False

    use_collection_chapters = (order == "collection") or (order == "smart" and len(unique_cols) >= 2)
    include_wire = (preset in ("high", "ultra")) and feat_wire
    staged_studio = bool(caps["staged_studio"]) and len(records) >= 4
    emissive_count = sum(1 for r in records if r["is_emissive"])

    # Case 8: Pool hero_mesh struktural aman (non-emissive, non-GN, bukan bidang tipis, & <= 25.000 poligon anti-freeze!)
    min_h_hero = max(0.005, sz * 0.02)
    safe_mesh_recs = [
        r for r in records
        if r["type"] == "MESH"
        and not r["is_emissive"]
        and not r["has_geo_nodes"]
        and r["name"] not in cutaway_set
        and r["size"][2] > min_h_hero
        and r["polys"] <= _HERO_EDIT_MAX_POLYS
    ]
    non_rig_safe = [r for r in safe_mesh_recs if not r["is_rigged"]]
    pool_hero = non_rig_safe or safe_mesh_recs
    if not pool_hero:
        pool_hero = [r for r in records if r["type"] == "MESH" and not r["has_geo_nodes"] and r["polys"] <= _HERO_EDIT_MAX_POLYS]
    pool_hero_by_name = {r["name"]: r for r in pool_hero}

    # Hitung material groups, modifier ramps, mechanical tests, & obj hints SEBELUM membudget langkah bab
    material_groups = _build_material_groups(records, preset, max_stages=caps["mat_stages"])
    modifier_ramps = _detect_modifier_ramps(records, caps["ramps"])
    mechanical_tests = _detect_mechanical_tests(records, front_axis, caps["mechs"])
    obj_hints = _compute_obj_hints(records, cx, cy, cz, sx, sy, sz, radius, preset)

    # Case 3: Jika tetap 1-3 objek utuh (sculpt / single-skin character), pakai face-by-face Mesh Build!
    single_mesh_build = (len(records) <= 3 and any(r["type"] == "MESH" and not r["has_geo_nodes"] for r in records))

    est_edits = min(caps["edits"], len(pool_hero))
    est_focus = caps["focus"] if len(records) >= 12 else 0
    target_total = PRESET_TARGET_STEPS.get(preset, 34)
    fixed_steps = (
        2
        + est_edits
        + len(modifier_ramps)
        + len(mechanical_tests)
        + est_focus
        + (1 if include_wire else 0)
        + len(material_groups)
        + (5 if staged_studio else 1)
        + 1
    )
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

        if len(ordered_cols) > max_build_steps:
            max_build_steps = len(ordered_cols)

        rem_steps = max_build_steps
        rem_objs = len(records)
        for ci, cname in enumerate(ordered_cols):
            items = by_col[cname]
            items.sort(key=lambda r: (r["depth"], 1 if r["name"] in cutaway_set else 0, 1 if r["is_emissive"] else 0, round(r["min_z"], 2), r["name"]))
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
    elif order == "smart" and len(records) >= 12 and preset in ("medium", "high", "ultra"):
        # Auto-Director Semantik: bagi koleksi tunggal (mis. Model_Utama) menjadi bab perakitan logis seperti demo kustom!
        all_min_z_sh = min(r["min_z"] for r in records)
        all_max_z_sh = max(r["max_z"] for r in records)
        z_span_sh = max(1e-4, all_max_z_sh - all_min_z_sh)
        by_bkt = {}
        for r in records:
            bk = _semantic_chapter_bucket(r, all_min_z_sh, z_span_sh)
            by_bkt.setdefault(bk, []).append(r)
        ordered_bkts = sorted(by_bkt.keys())
        if len(ordered_bkts) > max_build_steps:
            max_build_steps = len(ordered_bkts)
        rem_steps = max_build_steps
        rem_objs = len(records)
        is_en_cfg = (cfg["language"] == "en")
        for bi, bk in enumerate(ordered_bkts):
            items = by_bkt[bk]
            items.sort(key=lambda r: (r["depth"], 1 if r["name"] in cutaway_set else 0, round(r["min_z"], 2), r["name"]))
            bkts_left = len(ordered_bkts) - bi - 1
            if bkts_left == 0:
                alloc = max(1, rem_steps)
            else:
                prop = int(round(rem_steps * (len(items) / max(1, rem_objs))))
                alloc = max(1, min(len(items), prop, rem_steps - bkts_left))
            rem_steps -= alloc
            rem_objs -= len(items)
            chunks = _chunk_list(items, alloc)
            t_id, t_en = _SEMANTIC_CHAPTER_TITLES.get(bk, ("Konstruksi", "Construction"))
            chapters.append({
                "title": t_en if is_en_cfg else t_id,
                "groups": [[it["name"] for it in ch] for ch in chunks],
            })
    else:
        if order == "size_desc":
            records.sort(key=lambda r: (r["depth"], 1 if r["name"] in cutaway_set else 0, 1 if r["is_emissive"] else 0, -r["diag"], r["min_z"], r["name"]))
        else:
            records.sort(key=lambda r: (r["depth"], 1 if r["name"] in cutaway_set else 0, 1 if r["is_emissive"] else 0, round(r["min_z"], 2), r["center"][2], r["name"]))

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

    # Pilih Multi-Stage Edit Heroes (1–5 sesuai preset) tersebar di lintas bab agar tutorial terasa hidup!
    edit_heroes = []
    chosen_edit_names = set()
    max_edits = caps["edits"]
    if pool_hero and max_edits > 0:
        # Pass 1: pilih 1 hero terbesar dari masing-masing bab terlebih dahulu
        for ch in chapters:
            if len(edit_heroes) >= max_edits:
                break
            ch_cands = [
                pool_hero_by_name[nm]
                for grp in ch["groups"]
                for nm in grp
                if nm in pool_hero_by_name and nm not in chosen_edit_names
            ]
            if ch_cands:
                best = max(ch_cands, key=lambda r: (r["volume"], r["polys"]))
                chosen_edit_names.add(best["name"])
                edit_heroes.append(_compute_edit_hero_spec(bpy.data.objects.get(best["name"]), best, len(edit_heroes)))
        # Pass 2: bila bab lebih sedikit dari kuota preset, lengkapi dari hero terbesar tersisa
        if len(edit_heroes) < max_edits:
            rem_cands = sorted(
                [r for r in pool_hero if r["name"] not in chosen_edit_names],
                key=lambda r: (-r["volume"], -r["polys"]),
            )
            for best in rem_cands:
                if len(edit_heroes) >= max_edits:
                    break
                chosen_edit_names.add(best["name"])
                edit_heroes.append(_compute_edit_hero_spec(bpy.data.objects.get(best["name"]), best, len(edit_heroes)))

    hero_mesh = edit_heroes[0]["name"] if edit_heroes else None

    # Pilih hingga 1–2 Focus Zoom sinematik pada bab pertengahan/akhir (High/Ultra)
    focus_steps = []
    if est_focus > 0 and len(chapters) >= 2:
        focus_ch_indices = []
        if len(chapters) >= 4 and est_focus >= 2:
            focus_ch_indices = [len(chapters) // 2, len(chapters) - 1]
        else:
            focus_ch_indices = [len(chapters) - 1]
        for fci in focus_ch_indices[:est_focus]:
            ch = chapters[fci]
            all_ch_names = [nm for grp in ch["groups"] for nm in grp]
            if not all_ch_names:
                continue
            trigger_obj = ch["groups"][-1][-1]
            focus_steps.append({
                "trigger_obj": trigger_obj,
                "target_names": all_ch_names[:16],
                "title": ch["title"],
                "label_id": f"Fokus detail: tinjau rakitan {ch['title']}",
                "label_en": f"Detail focus: inspect {ch['title']} assembly",
            })

    # Render contact_sheet.png 4 sudut bersih
    os.makedirs(os.path.join(out_dir, "renders"), exist_ok=True)
    for arm in support_armatures:
        arm.hide_viewport = True
        arm.hide_render = True
    if interior_mode:
        for nm in cutaway_names:
            o = bpy.data.objects.get(nm)
            if o is not None:
                o.hide_viewport = True
                o.hide_render = True

    preview_col = core.ensure_collection("__ImportPreview__")
    for r in records:
        o = bpy.data.objects.get(r["name"])
        if o is not None and o.name not in preview_col.objects:
            preview_col.objects.link(o)

    studio_tmp = core.ensure_collection("__ImportStudio__")
    has_rich_emissive = emissive_count >= 5
    eff_mood = core.resolve_studio_mood(has_rich_emissive=has_rich_emissive)
    floor_col = (0.068, 0.075, 0.092, 1.0) if eff_mood == "moody" else ((0.085, 0.115, 0.165, 1.0) if eff_mood == "blueprint" else (0.28, 0.30, 0.34, 1.0))
    floor_rough = 0.41 if eff_mood == "moody" else (0.48 if eff_mood == "blueprint" else 0.62)
    floor_mat = matlib.make_studio_floor("Mat_Lantai_Studio", color=floor_col, roughness=floor_rough, overwrite=True)
    floor_obj, _, studio_b = core.setup_auto_studio(preview_col, studio_tmp, mat_floor=floor_mat, front_axis=front_axis, mood=eff_mood)
    if interior_mode and floor_obj is not None:
        base_fz = 0.0 if abs(studio_b["min"].z) <= 0.02 else float(studio_b["min"].z)
        floor_obj.location.z = base_fz - 0.025  # hindari z-fighting dengan lantai ruangan interior

    sheet_path = os.path.join(out_dir, "renders", "contact_sheet.png")
    core.render_4angle_contact_sheet(
        preview_col,
        sheet_path,
        front_axis=front_axis,
        margin=1.16 if interior_mode else 1.24,
    )

    build_steps = sum(len(ch["groups"]) for ch in chapters)
    studio_steps = 5 if staged_studio else 1
    total_steps = (
        2
        + build_steps
        + len(edit_heroes)
        + len(modifier_ramps)
        + len(mechanical_tests)
        + len(focus_steps)
        + (1 if include_wire else 0)
        + len(material_groups)
        + studio_steps
        + 1
    )

    plan = {
        "schema_version": 4,
        "source_format": source_format,
        "title": cfg["title"],
        "preset": preset,
        "order": order,
        "anim": cfg["anim"],
        "front_axis": front_axis,
        "front_axis_source": front_source,
        "language": cfg["language"],
        "auto_ground": cfg["auto_ground"],
        "auto_center": cfg["auto_center"],
        "interior_mode": interior_mode,
        "single_mesh_build": single_mesh_build,
        "staged_studio": staged_studio,
        "click_each_ripples": feat_click_each,
        "auto_split_mode": split_mode,
        "has_rich_emissive": has_rich_emissive,
        "bounds": {
            "center": [round(cx, 5), round(cy, 5), round(cz, 5)],
            "size": [round(sx, 5), round(sy, 5), round(sz, 5)],
            "radius": round(radius, 5),
        },
        "object_names": [r["name"] for r in records],
        "support_armatures": [a.name for a in support_armatures],
        "support_modifiers": [s.name for s in support_mod_objs],
        "interior_lights": [l.name for l in interior_lights],
        "cutaway_objects": cutaway_names,
        "hero_mesh": hero_mesh,
        "edit_heroes": edit_heroes,
        "modifier_ramps": modifier_ramps,
        "mechanical_tests": mechanical_tests,
        "focus_steps": focus_steps,
        "obj_hints": obj_hints,
        "include_wireframe": include_wire,
        "material_groups": material_groups,
        "chapters": chapters,
        "object_count": len(records),
        "filtered_helpers_count": len(skipped_reasons),
        "packed_textures_count": packed_textures,
        "missing_textures": missing_textures,
        "realized_instances_count": realized_instances,
        "prep_stats": prep_stats,
        "total_steps": total_steps,
    }
    return plan


def _generate_demo_script(plan):
    total_steps = int(plan["total_steps"])
    title_lit = json.dumps(plan.get("title", "Demo Model .blend"), ensure_ascii=False)
    header = (
        f'"""\n'
        f'model_demo.py — Demo modeling 3D terpandu otomatis dari model 3D pengguna (agy-blender-demo v{core.CORE_VERSION}).\n'
        f'100% portabel: memuat geometri, tekstur packed, Armature/pose, UV, modifier & material asli (DATA/OBJECT).\n'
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


with open(os.path.join(SCRIPT_DIR, "import_plan.json"), "r", encoding="utf-8-sig") as _fh:
    PLAN = json.load(_fh)
total_steps = int(PLAN.get("total_steps", total_steps))
demo_title = str(PLAN.get("title", demo_title))


class ImportedBlendDemoDirector(core.DemoDirector):
    def __init__(self):
        super().__init__(
            title=PLAN.get("title", demo_title),
            total_steps=total_steps,
            script_dir=SCRIPT_DIR,
            default_speed=1.45,
            front_axis=PLAN.get("front_axis", "-Y"),
            language=(None if core.load_plugin_settings().get("language") else PLAN.get("language")),
        )
        self.col = core.ensure_collection("Model_Utama")
        self.studio_col = core.ensure_collection("Studio")
        self.objs = {}
        self.armatures = []
        self.interior_lights = []
        self.saved_slots = {}
        self.clay_mat = None
        self.default_mat = None
        self.floor_mat = None

    def _load_source_objects(self):
        src_blend = os.path.join(SCRIPT_DIR, "source_model.blend")
        wanted_models = set(PLAN["object_names"])
        wanted_arms = set(PLAN.get("support_armatures", []))
        wanted_mods = set(PLAN.get("support_modifiers", []))
        wanted_lights = set(PLAN.get("interior_lights", []))
        wanted_all = wanted_models | wanted_arms | wanted_mods | wanted_lights

        with bpy.data.libraries.load(src_blend, link=False) as (data_from, data_to):
            data_to.objects = [nm for nm in data_from.objects if nm in wanted_all]

        loaded_models = []
        for obj in data_to.objects:
            if obj is None:
                continue
            if obj.name in wanted_models:
                core.link_to_col(obj, self.col)
                obj.hide_viewport = True
                obj.hide_render = True
                self.objs[obj.name] = obj
                loaded_models.append(obj)
            elif obj.name in wanted_arms:
                core.link_to_col(obj, self.col)
                obj.hide_viewport = True
                obj.hide_render = True
                self.armatures.append(obj)
            elif obj.name in wanted_mods:
                # JANGAN unlink dari koleksi referensi modifier (Boolean operand_type='COLLECTION' / GN Collection Info)!
                if obj.name not in self.studio_col.objects:
                    self.studio_col.objects.link(obj)
                obj["_demo_mod_support"] = True
                obj.hide_viewport = True
                obj.hide_render = True
            elif obj.name in wanted_lights:
                core.link_to_col(obj, self.studio_col)
                obj.hide_viewport = True
                obj.hide_render = True
                self.interior_lights.append(obj)

        # Tandai objek cutaway (plafon/atap interior) hanya bila mode interior aktif agar toggle Edit Bab dihormati
        if PLAN.get("interior_mode"):
            for nm in PLAN.get("cutaway_objects", []):
                o = self.objs.get(nm)
                if o is not None:
                    o["_demo_cutaway"] = True

        self.clay_mat = matlib.make_plastic("__Demo_Clay__", color=(0.70, 0.72, 0.76, 1.0), roughness=0.55)
        self.default_mat = matlib.make_plastic("Mat_Import_Default", color=(0.74, 0.76, 0.80, 1.0), roughness=0.42)
        self.studio_mood = core.resolve_studio_mood(self.cinema_style, has_rich_emissive=bool(PLAN.get("has_rich_emissive")))
        fl_col = (0.068, 0.075, 0.092, 1.0) if self.studio_mood == "moody" else ((0.085, 0.115, 0.165, 1.0) if self.studio_mood == "blueprint" else (0.28, 0.30, 0.34, 1.0))
        fl_rough = 0.41 if self.studio_mood == "moody" else (0.48 if self.studio_mood == "blueprint" else 0.62)
        self.floor_mat = matlib.make_studio_floor("Mat_Lantai_Studio", color=fl_col, roughness=fl_rough)

        # Simpan slot material per objek (mendukung multi-material & OBJECT/DATA link tanpa merusak material_index!)
        for obj in loaded_models:
            if not hasattr(obj, "material_slots"):
                continue
            if len(obj.material_slots) == 0 and getattr(obj, "data", None) is not None and hasattr(obj.data, "materials"):
                obj.data.materials.append(self.default_mat)
            snap = []
            for idx_s, slot in enumerate(obj.material_slots):
                orig_link = slot.link
                orig_mat = slot.material if slot.material is not None else self.default_mat
                snap.append((idx_s, orig_link, orig_mat))
                slot.link = "OBJECT"
                slot.material = self.clay_mat
            self.saved_slots[obj.name] = snap

        # Turunkan sementara Subsurf viewport untuk kelancaran GPU saat animasi perakitan
        core.set_subsurf_preview_mode(self.col, preview=True, preview_levels=1)

        # Inisialisasi target modifier_ramps ke v0 sejak awal agar komponen tidak melompat mundur (v1 -> v0 -> v1)
        for mr in (PLAN.get("modifier_ramps") or []):
            o_mr = self.objs.get(mr.get("name"))
            if o_mr is None:
                continue
            mod_mr = o_mr.modifiers.get(mr.get("mod_name", ""))
            if mod_mr is not None and hasattr(mod_mr, mr.get("prop", "")):
                try:
                    v0_init = int(round(mr["v0"])) if mr.get("is_int") else float(mr["v0"])
                    setattr(mod_mr, mr["prop"], v0_init)
                except Exception:
                    pass

    def _restore_materials_for(self, names):
        for nm in names:
            obj = self.objs.get(nm)
            snap = self.saved_slots.get(nm)
            if obj is None or not snap:
                continue
            for idx_s, orig_link, orig_mat in snap:
                if idx_s < len(obj.material_slots):
                    slot = obj.material_slots[idx_s]
                    slot.link = orig_link
                    slot.material = orig_mat

    def _restore_all_remaining_materials(self):
        self._restore_materials_for(list(self.saved_slots.keys()))

    def build_timeline(self):
        core.set_viewport_shading("SOLID")
        b = PLAN["bounds"]
        center = tuple(b["center"])
        radius = max(0.002, float(b["radius"]))
        core.configure_viewport_clip(radius)

        interior_mode = bool(PLAN.get("interior_mode"))
        hero_pitch = 56.0 if interior_mode else 68.0
        hero_dist = core.recommended_orbit_distance(radius, margin=1.15 if interior_mode else 1.22)
        front_yaw = core.front_yaw_deg(self.front_axis, 36.0)
        is_en = (self.lang == "en")

        self.add_countdown(seconds=3, target=center, yaw=front_yaw, pitch=hero_pitch, dist=hero_dist)

        total_chapters = len(PLAN["chapters"]) + 1
        self.add_chapter(1, total_chapters, PLAN["chapters"][0]["title"] if PLAN["chapters"] else ("Build" if is_en else "Konstruksi"))
        self.add_intro_clear_scene(step1=1, step2=2, next_orbit=(center, front_yaw, hero_pitch, hero_dist))

        self.add_phase(0.05, self._load_source_objects, scale_by_speed=False)

        step = 3
        anim_mode = PLAN.get("anim", "mixed")
        slide_h = max(0.015, min(1.35, radius * 0.28))
        _live_feats = (core.load_plugin_settings() or {}).get("features") or {}
        _allow_click_each = bool(_live_feats.get("click_each_ripples", PLAN.get("click_each_ripples", True)))
        use_click_each = _allow_click_each and (PLAN.get("preset") in ("high", "ultra"))
        use_mesh_build = bool(PLAN.get("single_mesh_build"))
        obj_hints = PLAN.get("obj_hints") or {}
        n_chaps = max(1, len(PLAN["chapters"]))

        # Siapkan antrean aksi sinematik kontekstual (aman walau urutan bab diubah via Edit Bab!)
        pending_ramps = list(PLAN.get("modifier_ramps") or [])
        if isinstance(PLAN.get("edit_heroes"), list):
            pending_edits = list(PLAN["edit_heroes"])
        elif PLAN.get("hero_mesh"):
            pending_edits = [{"name": PLAN["hero_mesh"], "select_mode": "EDGE", "select_z_min": None, "sweep_pts": None}]
        else:
            pending_edits = []
        pending_focus = list(PLAN.get("focus_steps") or [])

        def _emit_modifier_ramp(mr, s_idx):
            nm = mr["name"]
            pretty = nm.replace("_", " ")
            lbl = mr.get("label", "Modifier")
            desc_r = (
                f"{lbl} modifier: refine {pretty}"
                if is_en
                else f"Modifier {lbl}: haluskan kontur {pretty}"
            )
            self.add_modifier_ramp_phase(
                lambda n=nm: self.objs.get(n),
                mr["mod_name"],
                mr["prop"],
                mr["v0"],
                mr["v1"],
                s_idx,
                desc_r,
                shortcut=f"Modifier → {lbl}",
                dur=1.85,
                keys=("Ctrl", "B") if lbl == "Bevel" else ("Ctrl", "M"),
                is_int=bool(mr.get("is_int")),
                sweep_pts=mr.get("sweep_pts"),
                focus_props_tab="MODIFIER",
            )

        def _emit_edit_hero(eh, s_idx):
            nm = eh["name"]
            pretty = nm.replace("_", " ")
            smode = str(eh.get("select_mode", "EDGE")).upper()
            z_min = eh.get("select_z_min")
            sel_fn = None
            if z_min is not None:
                if smode == "FACE":
                    sel_fn = (lambda f, zc=float(z_min): f.calc_center_median().z >= zc)
                else:
                    sel_fn = (lambda e, _v, zc=float(z_min): e.verts[0].co.z >= zc and e.verts[1].co.z >= zc)
            # Dekatkan kamera ke objek hero secara sinematik sebelum masuk Edit Mode!
            if eh.get("center") and eh.get("radius"):
                h_dist = max(hero_dist * 0.42, min(hero_dist * 0.92, core.recommended_orbit_distance(float(eh["radius"]), margin=1.55)))
                self.add_camera_glide(target=tuple(eh["center"]), pitch=hero_pitch, dist=h_dist, dur=0.72)
            self.add_edit_mode_phase(
                lambda n=nm: self.objs.get(n),
                s_idx,
                f"Edit Mode: inspect contours of {pretty}" if is_en else f"Edit Mode: periksa kontur & topologi {pretty}",
                select_mode=smode,
                selector_fn=sel_fn,
                sweep_pts=eh.get("sweep_pts"),
                dur=1.95,
                shortcut="Tab → Edit Mode",
                keys=("Tab", "3" if smode == "FACE" else "2"),
                clean_modifiers=True,
                exit_after=True,
            )

        def _emit_focus_step(fc, s_idx):
            t_names = list(fc.get("target_names") or [])
            desc_f = fc.get("label_en") if is_en else fc.get("label_id")
            self.add_focus_phase(
                s_idx,
                desc_f or (f"Detail focus: {fc.get('title', 'assembly')}" if is_en else f"Fokus detail: {fc.get('title', 'rakitan')}"),
                lambda nms=t_names: [self.objs[n] for n in nms if n in self.objs],
                pitch=max(52.0, hero_pitch - 6.0),
                margin=1.45,
                dur=1.55,
            )

        # Pola sudut kamera dinamis antar bab agar presentasi 3D terasa sinematik seperti demo kustom
        yaw_offsets = [0.0, 48.0, -42.0, 118.0, 175.0, -110.0, 28.0]

        for ch_idx, ch in enumerate(PLAN["chapters"], start=1):
            if ch_idx > 1:
                self.add_chapter(ch_idx, total_chapters, ch["title"])
                ch_objs = [nm for grp in ch["groups"] for nm in grp]
                ch_pts = [obj_hints[nm]["center"] for nm in ch_objs if nm in obj_hints and obj_hints[nm].get("center")]
                if ch_pts:
                    ch_tgt = (
                        center[0] * 0.45 + (sum(p[0] for p in ch_pts) / len(ch_pts)) * 0.55,
                        center[1] * 0.45 + (sum(p[1] for p in ch_pts) / len(ch_pts)) * 0.55,
                        center[2] * 0.45 + (sum(p[2] for p in ch_pts) / len(ch_pts)) * 0.55,
                    )
                else:
                    ch_tgt = center
                y_off = yaw_offsets[(ch_idx - 1) % len(yaw_offsets)]
                ch_yaw = front_yaw + y_off
                ch_pitch = (54.0 if interior_mode else 71.0) if (ch_idx % 2 == 0) else (58.0 if interior_mode else 64.0)
                self.add_camera_glide(target=ch_tgt, yaw=ch_yaw, pitch=ch_pitch, dist=hero_dist * 0.94, dur=0.90)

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

                all_curve_tubes = bool(names) and all(obj_hints.get(n, {}).get("curve_pts") for n in names)
                is_hero_mb = (
                    (not use_mesh_build)
                    and anim_mode == "mixed"
                    and len(names) <= 2
                    and any(obj_hints.get(n, {}).get("mesh_build") for n in names)
                    and all(obj_hints.get(n, {}).get("mesh_build_safe", False) for n in names)
                )

                if use_mesh_build or is_hero_mb:
                    self.add_mesh_build_phase(
                        _get_group,
                        step,
                        desc,
                        shortcut="Mesh Build → Face-by-Face",
                        dur=2.2 if is_hero_mb else 2.5,
                    )
                elif all_curve_tubes and anim_mode != "scale":
                    if len(names) == 1:
                        cpts = obj_hints[names[0]]["curve_pts"]
                        self.add_tube_phase(
                            lambda n=names[0]: self.objs.get(n),
                            step,
                            desc,
                            "Curve → Bevel",
                            tuple(cpts[0]),
                            tuple(cpts[1]),
                            dur=1.65,
                            keys=("Shift", "A"),
                        )
                    else:
                        self.add_tubes_phase(
                            lambda nms=names: [
                                (self.objs[n], obj_hints[n]["curve_pts"][0], obj_hints[n]["curve_pts"][1])
                                for n in nms if n in self.objs
                            ],
                            step,
                            desc,
                            shortcut="Curve → Bevel",
                            stagger=0.22,
                            dur=2.0,
                        )
                else:
                    pick = anim_mode
                    if pick == "mixed":
                        pick = "slide" if ((step + g_idx) % 2 == 0) else "scale"
                    if pick == "slide":
                        # True Symmetrical Exploded-View 3D: part kiri masuk dari -X & kanan masuk dari +X bersamaan!
                        nxs = [obj_hints[n].get("nx", 0.0) for n in names if n in obj_hints]
                        is_sym_lr = (len(nxs) >= 2 and min(nxs) < -0.35 and max(nxs) > 0.35)
                        per_offs = {n: tuple(obj_hints[n]["slide"]) for n in names if n in obj_hints and obj_hints[n].get("slide")}
                        lead_h = obj_hints.get(names[0], {})
                        s_off = tuple(lead_h["slide"]) if lead_h.get("slide") else (0.0, 0.0, slide_h)
                        s_axis = "X" if is_sym_lr else str(lead_h.get("slide_axis", "Z"))
                        sc_lbl = "G+X ↔ Sym-Explode" if is_sym_lr else f"G+{s_axis} → Snap"
                        self.add_slide_assembly_phase(
                            _get_group,
                            step,
                            desc,
                            shortcut=sc_lbl,
                            slide_offset=s_off,
                            keys=("G", s_axis),
                            stagger=0.14 if len(names) > 1 else 0.0,
                            click_each=use_click_each and len(names) > 1,
                            dur=1.50,
                            per_obj_offsets=per_offs if per_offs else None,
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
                            dur=1.50,
                        )
                step += 1

                # Picu Modifier Ramp, Edit Mode hero, & Focus Zoom tepat setelah komponen terkait baru saja dirakit!
                name_set = set(names)
                if pending_ramps:
                    rem_r = []
                    for mr in pending_ramps:
                        if mr["name"] in name_set:
                            _emit_modifier_ramp(mr, step)
                            step += 1
                        else:
                            rem_r.append(mr)
                    pending_ramps = rem_r
                if pending_edits:
                    rem_e = []
                    for eh in pending_edits:
                        if eh["name"] in name_set:
                            _emit_edit_hero(eh, step)
                            step += 1
                        else:
                            rem_e.append(eh)
                    pending_edits = rem_e
                if pending_focus:
                    rem_f = []
                    for fc in pending_focus:
                        if fc.get("trigger_obj") in name_set:
                            _emit_focus_step(fc, step)
                            step += 1
                        else:
                            rem_f.append(fc)
                    pending_focus = rem_f

        # Sapu bersih sisa aksi kontekstual (menjamin jumlah langkah selalu tepat 1..total_steps walau plan diedit manual!)
        for mr in pending_ramps:
            _emit_modifier_ramp(mr, step)
            step += 1
        for eh in pending_edits:
            _emit_edit_hero(eh, step)
            step += 1
        for fc in pending_focus:
            _emit_focus_step(fc, step)
            step += 1

        # Uji Gerak Mekanis Aman (ping_pong=True -> selalu kembali ke posisi/rotasi asli persis 0.0000m!)
        for mt in (PLAN.get("mechanical_tests") or []):
            m_names = list(mt.get("names") or [])
            if mt.get("center"):
                self.add_camera_glide(target=tuple(mt["center"]), yaw=front_yaw, pitch=hero_pitch, dist=hero_dist * 0.88, dur=0.75)
            self.add_object_transform_phase(
                lambda nms=m_names: [self.objs[n] for n in nms if n in self.objs],
                step,
                mt.get("label_en") if is_en else mt.get("label_id"),
                rot_delta_deg=tuple(mt.get("rot_delta_deg") or (0.0, 0.0, 0.0)),
                loc_delta=tuple(mt.get("loc_delta") or (0.0, 0.0, 0.0)),
                ping_pong=True,
                dur=2.0,
                shortcut="R → Uji Gerak" if not is_en else "R → Motion Test",
                keys=("R",),
                space="WORLD",
            )
            step += 1

        # Bab Akhir: Inspeksi Wireframe, Material PBR Bertahap (1-6 tahap) & Studio Showcase
        self.add_chapter(total_chapters, total_chapters, "Materials & Studio" if is_en else "Material & Studio")
        self.add_camera_glide(target=center, yaw=front_yaw, pitch=hero_pitch, dist=hero_dist, dur=1.0)

        if PLAN.get("include_wireframe"):
            self.add_wireframe_inspect_phase(
                step,
                "Wireframe inspect across all imported components" if is_en else "Inspeksi Wireframe seluruh komponen model",
                dur=1.9,
                return_shading="SOLID",
            )
            step += 1

        # Pemulihan Material Asli Bertahap (hingga 5-6 tahap di Ultra!)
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

            self.add_phase(2.0 if is_first else 1.75, _m_start, _m_tick)
            step += 1

        # Pulihkan Subsurf penuh sebelum Studio Showcase
        self.add_phase(0.05, lambda: core.set_subsurf_preview_mode(self.col, preview=False), scale_by_speed=False)

        def _post_studio_tune():
            eff_m = getattr(self, "studio_mood", None) or core.resolve_studio_mood(self.cinema_style, has_rich_emissive=bool(PLAN.get("has_rich_emissive")))
            core.apply_studio_mood(bpy.context.scene, mood=eff_m, floor_obj=bpy.data.objects.get("Lantai_Studio"))
            if PLAN.get("interior_mode"):
                # Nyalakan lampu interior asli, turunkan Lantai_Studio sedikit, & buka cutaway plafon agar isi ruangan jelas!
                for lt in self.interior_lights:
                    lt.hide_viewport = False
                    lt.hide_render = False
                for nm in PLAN.get("cutaway_objects", []):
                    o = self.objs.get(nm)
                    if o is not None:
                        o.hide_viewport = True
                        o.hide_render = True
                fl = bpy.data.objects.get("Lantai_Studio")
                if fl is not None:
                    fl_b = core.compute_bounds(self.col, include_hidden=False)
                    base_fz = 0.0 if abs(fl_b["min"].z) <= 0.02 else float(fl_b["min"].z)
                    fl.location.z = base_fz - 0.025

        # Studio 4-Langkah Bertahap (High/Ultra: Cyclorama -> Dimmer Key -> Fill -> Rim -> Rendered) atau 1-Tahap (Low/Medium)
        eff_mood_plan = core.resolve_studio_mood(self.cinema_style, has_rich_emissive=bool(PLAN.get("has_rich_emissive")))
        if PLAN.get("staged_studio"):
            stage_specs = [
                ("floor", "Pasang Infinity Cyclorama 360° Studio" if not is_en else "Add 360° Infinity Cyclorama Studio", "Shift+A → Cyclorama"),
                ("key", "Nyalakan Lampu Key utama (Dimmer Fade-In)" if not is_en else "Fade-in Studio Key Light", "Shift+A → Key Light"),
                ("fill", "Nyalakan Lampu Fill pelembut bayangan" if not is_en else "Fade-in Studio Fill Light", "Shift+A → Fill Light"),
                ("rim", "Nyalakan Lampu Rim aksen siluet" if not is_en else "Fade-in Studio Rim Light", "Shift+A → Rim Light"),
            ]
            for stg_key, stg_desc, stg_sc in stage_specs:
                self.add_studio_stage_phase(
                    step,
                    stg_desc,
                    self.col,
                    self.studio_col,
                    stage=stg_key,
                    mat_floor_fn=(lambda: self.floor_mat) if stg_key == "floor" else None,
                    dur=1.45,
                    shortcut=stg_sc,
                    mood=eff_mood_plan,
                )
                if stg_key == "floor" and (PLAN.get("interior_mode") or eff_mood_plan != "clean"):
                    self.add_phase(0.02, _post_studio_tune, scale_by_speed=False)
                step += 1

        self.add_rendered_studio_phase(
            step,
            "Auto-Studio: lighting & Rendered mode" if is_en else "Aktifkan kamera hero & mode Rendered Studio",
            self.col,
            self.studio_col,
            lambda: self.floor_mat,
            dur=2.2,
            mood=eff_mood_plan,
        )

        self.add_phase(0.05, _post_studio_tune, scale_by_speed=False)
        step += 1

        # Final Beauty Close-Up Montage (High/Ultra + Living Camera): 2 shot close-up dramatis sebelum 360° Hero Crane Orbit!
        if self.living_camera and PLAN.get("preset") in ("high", "ultra"):
            b_dist1 = hero_dist * (0.80 if interior_mode else 0.64)
            b_dist2 = hero_dist * (0.84 if interior_mode else 0.72)
            b_pitch1 = min(82.0, hero_pitch + (3.0 if interior_mode else 9.0))
            b_pitch2 = min(80.0, hero_pitch + (2.0 if interior_mode else 5.0))
            self.add_camera_glide(target=center, yaw=front_yaw - 14.0, pitch=b_pitch1, dist=b_dist1, dur=1.40)
            self.add_camera_glide(target=center, yaw=front_yaw + 68.0, pitch=b_pitch2, dist=b_dist2, dur=1.45)
            self.add_camera_glide(target=center, yaw=front_yaw, pitch=hero_pitch, dist=hero_dist, dur=0.85)

        self.add_orbit_phase(
            step,
            f"360° Hero Crane Showcase: {PLAN.get('title', '3D Model')}" if is_en else f"Showcase 360° Hero Crane: {PLAN.get('title', 'Model 3D')}",
            target=center,
            yaw0=front_yaw,
            yaw1=front_yaw + 360.0,
            pitch0=hero_pitch,
            pitch1=hero_pitch,
            dist0=hero_dist,
            dist1=hero_dist,
            dur=5.2,
            shortcut="Showcase 360° Crane",
            crane_pitch_wave=(0.0 if interior_mode else (10.0 if self.living_camera else 0.0)),
            dolly_zoom_ratio=(0.93 if self.living_camera else 1.0),
        )

        slug = os.path.basename(os.path.normpath(SCRIPT_DIR))
        self.add_save_and_finish(
            blend_filename=f"{slug}_hasil.blend",
            target=center,
            yaw=front_yaw,
            pitch=hero_pitch,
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

    plan = _inspect_and_prepare_source_blend(cfg)
    os.makedirs(cfg["out_dir"], exist_ok=True)

    for rf in ("blender_demo_core.py", "blender_demo_materials.py", "Jalankan Demo.bat"):
        src_rf = os.path.join(SCRIPT_DIR, rf)
        if os.path.isfile(src_rf):
            shutil.copy2(src_rf, os.path.join(cfg["out_dir"], rf))

    with open(os.path.join(cfg["out_dir"], "import_plan.json"), "w", encoding="utf-8") as fh:
        json.dump(plan, fh, indent=2, ensure_ascii=False)

    with open(os.path.join(cfg["out_dir"], "model_demo.py"), "w", encoding="utf-8") as fh:
        fh.write(_generate_demo_script(plan))

    print(
        f"[IMPORT_BLEND] OK | dir={cfg['out_dir']} | fmt={plan.get('source_format', 'blend')} | objs={plan['object_count']} | "
        f"filtered={plan['filtered_helpers_count']} | front={plan['front_axis']}({plan['front_axis_source']}) | "
        f"packed_tex={plan['packed_textures_count']} | missing_tex={len(plan.get('missing_textures', []))} | steps={plan['total_steps']} | "
        f"chapters={len(plan['chapters']) + 1}",
        flush=True,
    )


if __name__ == "__main__":
    main()
