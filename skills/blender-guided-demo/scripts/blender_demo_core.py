"""
blender_demo_core.py — Engine reusable demo pemodelan 3D terpandu INSIDE BLENDER (Windows).
Versi: 0.31.0 — Cinema Grade Edition (360° Curved Infinity Cyclorama, Studio Moods & AgX Looks, Dimmer Fade-In,
               Living Camera Micro-Drift & Hero Crane Orbit, True Symmetrical Exploded-View, Chapter Title Cards,
               & 3D Part Callouts):
  - PID-exact Win32 HWND matching (anti salah tangkap jendela Explorer/Browser yang berjudul "Blender").
  - Per-Monitor DPI v2 + multi-monitor safe ClientToScreen + skala HUD proporsional 1080p/1440p/4K HiDPI.
  - Dukungan orientasi model multi-arah (front_axis: "-Y", "+Y", "+X", "-X") di Auto-Studio, Contact Sheet, & Director.
  - Kalibrasi tombol UI (ui_calibration.json + --calibrate crosshair) terverifikasi pixel-akurat (MESH & CURVE).
  - Auto-framing bounding box + transisi kamera busur terpendek (add_camera_glide & add_focus_phase).
  - Kursor anti-teleport (velocity-capped ease-out + smooth entry sweep polyline 3D) & hierarki Parent-Child.
  - Preset Ultra-Detail lengkap: add_intro_clear_scene, Scale (click_each), Slide Assembly (click_each),
    Mesh Build face-by-face (add_mesh_build_phase), Tube tunggal/jamak, Modifier Ramp, Boolean Cut multi-cutter,
    Edit Mode (validasi 0-match), Object Transform, Wireframe Inspect, UI Action Click, Studio Stage bertahap
    (Lantai -> Lampu Key -> Fill -> Rim), Material Apply (auto-select objek ke Properties), & Rendered Studio.
  - Sistem Bab (Chapter) + HUD anti-overflow + toast + SPACE/RIGHT/UP/DOWN/ESC + audit urutan langkah ketat.
  - Audit geometri headless lengkap + core.validate_dimensions() JSON + Contact Sheet 4 sudut + Close-up Detail Shot.
"""
import ctypes
from ctypes import wintypes
import json
import math
import os
import sys
import time

import bpy
import bmesh
import blf
import gpu
from gpu_extras.batch import batch_for_shader
from bpy_extras.view3d_utils import location_3d_to_region_2d
from mathutils import Vector, Euler, Matrix

try:
    import numpy as _np
except Exception:
    _np = None

CORE_VERSION = "0.31.0"

_I18N = {
    "id": {
        "preparing": "Menyiapkan Demo...",
        "default_desc": "Demo Terpandu — Blender",
        "default_shortcut": "SPACE Pause | ESC Stop",
        "paused_badge": "PAUSED — SPACE Lanjut",
        "chapter_fmt": "Bab {idx}/{total}: {title}  •  ",
        "step_fmt": "Langkah {idx}/{total}",
        "countdown_lbl": "Siap merekam...",
        "countdown_desc": "{title} dimulai dalam {s} dtk (SPACE=Pause, →=Skip, ESC=Stop)",
        "intro1_desc": "Pilih kubus default di tengah viewport",
        "intro1_sc": "Klik Kiri Kubus",
        "intro2_desc": "Hapus kubus default agar ruang kerja bersih",
        "intro2_sc": "X → Delete",
        "done_lbl": "Selesai {total}/{total}!",
        "done_desc": "{title} selesai & disimpan! Silakan hentikan rekaman (OBS / Win+G).",
        "stopped_lbl": "Dihentikan (ESC)",
        "stopped_desc": "Demo dihentikan oleh pengguna. Model sementara tetap ada di Blender.",
        "speed_toast": "Kecepatan: {eff:.2f}x",
        "mat_applied": "✓ Material Diterapkan",
    },
    "en": {
        "preparing": "Preparing Demo...",
        "default_desc": "Guided Modeling Demo — Blender",
        "default_shortcut": "SPACE Pause | ESC Stop",
        "paused_badge": "PAUSED — SPACE Resume",
        "chapter_fmt": "Chapter {idx}/{total}: {title}  •  ",
        "step_fmt": "Step {idx}/{total}",
        "countdown_lbl": "Ready to record...",
        "countdown_desc": "{title} starts in {s}s (SPACE=Pause, →=Skip, ESC=Stop)",
        "intro1_desc": "Select the default cube at viewport center",
        "intro1_sc": "LMB Select Cube",
        "intro2_desc": "Delete default cube for a clean workspace",
        "intro2_sc": "X → Delete",
        "done_lbl": "Done {total}/{total}!",
        "done_desc": "{title} completed & saved! You may stop recording (OBS / Win+G).",
        "stopped_lbl": "Stopped (ESC)",
        "stopped_desc": "Demo stopped by user. Current model remains in Blender.",
        "speed_toast": "Speed: {eff:.2f}x",
        "mat_applied": "✓ Materials Applied",
    },
}


def _tr(lang, key, **kwargs):
    bucket = _I18N.get(str(lang or "id").lower(), _I18N["id"])
    text = bucket.get(key, _I18N["id"].get(key, key))
    return text.format(**kwargs) if kwargs else text

user32 = ctypes.windll.user32


def _enable_dpi_awareness():
    """Aktifkan Per-Monitor DPI Aware v2 (Win10/11) dengan fallback aman ke SetProcessDPIAware."""
    try:
        # DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = (HANDLE)-4
        user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        return
    except Exception:
        pass
    try:
        user32.SetProcessDPIAware()
    except Exception:
        pass


_enable_dpi_awareness()

VK_ESCAPE = 0x1B
VK_SPACE = 0x20
VK_UP = 0x26
VK_RIGHT = 0x27
VK_DOWN = 0x28
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004


# Default UI offsets (measured & crosshair-verified at ui_scale=1.0 on Blender 5.3 1920x1080 maximized).
# Override per PC/theme/version via optional ui_calibration.json in the demo folder.
DEFAULT_UI_CALIBRATION = {
    "shading_offsets_from_right": {
        "WIREFRAME": 96,
        "SOLID": 76,
        "MATERIAL": 58,
        "RENDERED": 38,
    },
    # Exact centers from top edge of PROPERTIES NAVIGATION_BAR (28px row pitch) for active Mesh object
    "props_tab_x": 16,
    "props_tabs_from_top": {
        "TOOL": 22,
        "RENDER": 58,
        "OUTPUT": 86,
        "VIEW_LAYER": 114,
        "SCENE": 142,
        "WORLD": 198,
        "COLLECTION": 234,
        "OBJECT": 270,
        "MODIFIER": 298,
        "PARTICLE": 326,
        "PHYSICS": 354,
        "CONSTRAINT": 382,
        "DATA": 410,
        "MATERIAL": 438,
    },
    "props_world_from_top": 198,
}


def get_plugin_settings_path():
    """Lokasi standar file pengaturan global plugin agy-blender-demo (terpisah agar aman saat update)."""
    return os.path.join(os.path.expanduser("~"), ".gemini", "config", "agy-blender-demo.settings.json")


def get_global_calibration_path():
    """Lokasi standar kalibrasi tombol UI global untuk PC ini (berlaku untuk semua proyek demo)."""
    return os.path.join(os.path.expanduser("~"), ".gemini", "config", "agy-blender-demo.ui_calibration.json")


def load_plugin_settings():
    """Baca pengaturan plugin agy-blender-demo jika tersedia (tetap 100% portabel bila file tidak ada)."""
    path = get_plugin_settings_path()
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8-sig") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


# ---------------------------------------------------------------------------
# CLI options (after "--")
# ---------------------------------------------------------------------------
def parse_cli_options(default_speed=1.35):
    opts = {
        "speed": float(default_speed),
        "speed_explicit": False,
        "lang": None,
        "export_srt": False,
        "no_save": False,
        "auto_quit": False,
        "shot": None,
        "no_move_mouse": False,
        "calibrate": None,
    }
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1:]
        i = 0
        while i < len(args):
            a = args[i]
            nxt = args[i + 1] if (i + 1) < len(args) else None
            if a.startswith("--speed="):
                try:
                    opts["speed"] = max(0.3, float(a.split("=", 1)[1]))
                    opts["speed_explicit"] = True
                except ValueError:
                    print("[WARN] Nilai --speed tidak valid, memakai default:", opts["speed"], flush=True)
            elif a == "--speed" and nxt is not None:
                try:
                    opts["speed"] = max(0.3, float(nxt))
                    opts["speed_explicit"] = True
                except ValueError:
                    print("[WARN] Nilai --speed tidak valid, memakai default:", opts["speed"], flush=True)
                i += 1
            elif a.startswith("--lang="):
                val = a.split("=", 1)[1].strip().lower()
                if val in ("id", "en"):
                    opts["lang"] = val
            elif a == "--lang" and nxt is not None:
                val = str(nxt).strip().lower()
                if val in ("id", "en"):
                    opts["lang"] = val
                i += 1
            elif a == "--export-srt":
                opts["export_srt"] = True
            elif a == "--no-save":
                opts["no_save"] = True
            elif a == "--auto-quit":
                opts["auto_quit"] = True
            elif a.startswith("--shot="):
                opts["shot"] = a.split("=", 1)[1]
            elif a == "--shot" and nxt is not None:
                opts["shot"] = nxt
                i += 1
            elif a == "--no-move-mouse":
                opts["no_move_mouse"] = True
            elif a.startswith("--calibrate="):
                opts["calibrate"] = a.split("=", 1)[1]
            elif a == "--calibrate" and nxt is not None:
                opts["calibrate"] = nxt
                i += 1
            i += 1
    return opts


def get_ui_scale():
    """Skala UI efektif Blender (bebas double-scaling HiDPI 4K dan akurat di GUI maupun headless)."""
    try:
        prefs = bpy.context.preferences
        sys_p = prefs.system
        view_p = prefs.view
        # Di mode GUI, system.ui_scale sudah mencakup (dpi/72) * view.ui_scale * pixel_size!
        sys_ui = float(getattr(sys_p, "ui_scale", 0.0))
        if sys_ui > 0.05:
            return max(0.5, sys_ui)
        # Di mode headless (--background), system.ui_scale == 0.0 -> hitung manual
        dpi = float(getattr(sys_p, "dpi", 72.0)) or 72.0
        v_scale = float(getattr(view_p, "ui_scale", 1.0)) or 1.0
        px = float(getattr(sys_p, "pixel_size", 1.0)) or 1.0
        return max(0.5, (dpi / 72.0) * v_scale * px)
    except Exception:
        return 1.0


def _merge_calibration_file(cal, path, label="override"):
    if not path or not os.path.isfile(path):
        return False
    try:
        with open(path, "r", encoding="utf-8-sig") as fh:
            user_cal = json.load(fh)
        if not isinstance(user_cal, dict):
            return False
        for k, v in user_cal.items():
            if isinstance(v, dict) and isinstance(cal.get(k), dict):
                cal[k].update(v)
            else:
                cal[k] = v
        print(f"[UI] Loaded {label} calibration:", path, flush=True)
        return True
    except Exception as exc:
        print(f"[WARN] Failed to load {label} calibration ({path}):", exc, flush=True)
        return False


def load_ui_calibration(script_dir=None):
    """3-tier UI calibration merge: DEFAULT <- global PC calibration <- project-local ui_calibration.json."""
    cal = json.loads(json.dumps(DEFAULT_UI_CALIBRATION))
    _merge_calibration_file(cal, get_global_calibration_path(), label="global")
    if script_dir:
        _merge_calibration_file(cal, os.path.join(script_dir, "ui_calibration.json"), label="project")
    return cal


def _fmt_srt_time(seconds):
    ms_total = max(0, int(round(float(seconds) * 1000.0)))
    hrs, rem = divmod(ms_total, 3600000)
    mins, rem = divmod(rem, 60000)
    secs, ms = divmod(rem, 1000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def _fmt_yt_time(seconds):
    sec_total = max(0, int(round(float(seconds))))
    hrs, rem = divmod(sec_total, 3600)
    mins, secs = divmod(rem, 60)
    if hrs > 0:
        return f"{hrs:d}:{mins:02d}:{secs:02d}"
    return f"{mins:02d}:{secs:02d}"


# ---------------------------------------------------------------------------
# Safe Blender 5.x / 6.0 scene, instancing & performance helpers
# ---------------------------------------------------------------------------
def ensure_nodes(datablock):
    """Ambil/aktifkan node_tree tanpa memicu deprecation warning Material.use_nodes."""
    nt = getattr(datablock, "node_tree", None)
    if nt is None and hasattr(datablock, "use_nodes"):
        try:
            datablock.use_nodes = True
            nt = datablock.node_tree
        except Exception:
            pass
    return nt


def find_node_by_type(nt, name, node_type):
    """Cari shader node berdasarkan nama standar dengan fallback tipe node (aman untuk .blend non-Inggris)."""
    if nt is None:
        return None
    node = nt.nodes.get(name)
    if node is not None:
        return node
    for n in nt.nodes:
        if n.type == node_type:
            return n
    return None


def ensure_collection(name="Model_Utama"):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def link_to_col(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def set_smooth(obj):
    mesh = obj.data
    if hasattr(mesh, "polygons"):
        for p in mesh.polygons:
            p.use_smooth = True


def assign_material(targets, mat, replace=False):
    """Terapkan material secara idempoten (aman untuk objek instanced berbagi mesh data)."""
    for o in _iter_target_objects(targets):
        if o.name not in bpy.data.objects or not hasattr(o.data, "materials"):
            continue
        if replace:
            o.data.materials.clear()
        if mat.name not in [m.name for m in o.data.materials if m is not None]:
            o.data.materials.append(mat)


def instance_object(src_obj, name, location=(0.0, 0.0, 0.0), rotation_euler=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0), col=None):
    """Buat instance ringan berbagi data mesh/curve yang sama (optimal untuk banyak baut/jeruji/part berulang)."""
    inst = bpy.data.objects.new(name, src_obj.data)
    inst.location = Vector(location)
    inst.rotation_euler = Euler(rotation_euler, "XYZ")
    inst.scale = Vector(scale)
    target_col = col or (src_obj.users_collection[0] if src_obj.users_collection else bpy.context.scene.collection)
    target_col.objects.link(inst)
    return inst


def _iter_target_objects(targets):
    if callable(targets):
        targets = targets()
    if targets is None:
        return []
    if isinstance(targets, bpy.types.Collection):
        return list(targets.all_objects)
    if isinstance(targets, bpy.types.Object):
        return [targets]
    out = []
    for item in targets:
        if callable(item):
            out.extend(_iter_target_objects(item()))
        elif isinstance(item, bpy.types.Collection):
            out.extend(item.all_objects)
        elif isinstance(item, bpy.types.Object):
            out.append(item)
        elif isinstance(item, (list, tuple, set)):
            out.extend(_iter_target_objects(item))
    return out


_SAVED_SUBSURF_LEVELS = {}


def set_subsurf_preview_mode(targets, preview=True, preview_levels=1):
    """Turunkan sementara level viewport Subsurf saat animasi agar halus di GPU lama, lalu pulihkan saat Rendered."""
    global _SAVED_SUBSURF_LEVELS
    for obj in _iter_target_objects(targets):
        if obj.name not in bpy.data.objects:
            continue
        for mod in obj.modifiers:
            if mod.type == "SUBSURF":
                key = (obj.name, mod.name)
                if preview:
                    if key not in _SAVED_SUBSURF_LEVELS:
                        _SAVED_SUBSURF_LEVELS[key] = mod.levels
                    mod.levels = min(mod.levels, int(preview_levels))
                else:
                    if key in _SAVED_SUBSURF_LEVELS:
                        mod.levels = _SAVED_SUBSURF_LEVELS.pop(key)


def restore_all_subsurf_levels():
    """Pulihkan semua modifier Subsurf yang sempat diturunkan (dipanggil otomatis saat stop/ESC)."""
    global _SAVED_SUBSURF_LEVELS
    for (obj_name, mod_name), orig_lvl in list(_SAVED_SUBSURF_LEVELS.items()):
        obj = bpy.data.objects.get(obj_name)
        if obj:
            mod = obj.modifiers.get(mod_name)
            if mod:
                mod.levels = orig_lvl
    _SAVED_SUBSURF_LEVELS.clear()


def cleanup_temp_demo_modifiers():
    """Bersihkan modifier sementara DemoBuild bila demo dihentikan mendadak di tengah jalan (ESC)."""
    cleaned = False
    for obj in bpy.data.objects:
        mod = obj.modifiers.get("DemoBuild")
        if mod is not None:
            obj.modifiers.remove(mod)
            cleaned = True
    if cleaned:
        try:
            bpy.context.scene.frame_set(1)
        except Exception:
            pass


def _has_gn_modifier(obj):
    return any(m.type == "NODES" for m in getattr(obj, "modifiers", []))


def collect_gn_instance_stats(objs, depsgraph=None):
    """Kumpulkan jumlah vert/poly, bounding box dunia, & material dari Geometry Nodes Instance-on-Points (tanpa Realize Instances).

    Biaya nol (return {} langsung) bila tidak ada objek dengan modifier NODES.
    Seluruh data diekstrak langsung di dalam loop depsgraph.object_instances (aman dari pointer sementara Blender).
    """
    gn_names = {
        o.name for o in objs
        if o is not None and o.name in bpy.data.objects and _has_gn_modifier(o)
    }
    if not gn_names:
        return {}
    dg = depsgraph or bpy.context.evaluated_depsgraph_get()
    proto_cache = {}
    stats = {}
    for inst in dg.object_instances:
        if not inst.is_instance or inst.parent is None:
            continue
        p_name = getattr(inst.parent, "name", "")
        if p_name not in gn_names:
            continue
        io = inst.object
        if io is None or io.type not in ("MESH", "CURVE", "SURFACE", "FONT", "META"):
            continue
        d_ptr = io.data.as_pointer() if getattr(io, "data", None) is not None else 0
        cached = proto_cache.get(d_ptr) if d_ptr else None
        if cached is None:
            nv_i, np_i, mats_i = 0, 0, []
            if io.type == "MESH" and io.data is not None:
                nv_i = len(io.data.vertices)
                np_i = len(io.data.polygons)
                mats_i = [m for m in getattr(io.data, "materials", []) if m is not None]
            else:
                me_tmp = None
                try:
                    me_tmp = io.to_mesh()
                    if me_tmp is not None:
                        nv_i = len(me_tmp.vertices)
                        np_i = len(me_tmp.polygons)
                        mats_i = [m for m in getattr(me_tmp, "materials", []) if m is not None]
                except Exception:
                    pass
                finally:
                    if me_tmp is not None:
                        io.to_mesh_clear()
            bb_i = [Vector(c) for c in io.bound_box] if getattr(io, "bound_box", None) else []
            cached = (nv_i, np_i, mats_i, bb_i)
            if d_ptr:
                proto_cache[d_ptr] = cached
        nv_i, np_i, mats_i, bb_i = cached
        slot_mats = [s.material for s in getattr(io, "material_slots", []) if s.material is not None]
        eff_mats = slot_mats or mats_i
        if np_i == 0 and not bb_i:
            continue
        rec = stats.get(p_name)
        if rec is None:
            rec = {"count": 0, "verts": 0, "polys": 0, "min": None, "max": None, "materials": []}
            stats[p_name] = rec
        rec["count"] += 1
        rec["verts"] += nv_i
        rec["polys"] += np_i
        for m in eff_mats:
            m_orig = getattr(m, "original", None) or m
            m_main = bpy.data.materials.get(m_orig.name) or m_orig
            if m_main not in rec["materials"]:
                rec["materials"].append(m_main)
        if bb_i:
            mw = inst.matrix_world
            for c in bb_i:
                pw = mw @ c
                if rec["min"] is None:
                    rec["min"] = pw.copy()
                    rec["max"] = pw.copy()
                else:
                    rec["min"].x = min(rec["min"].x, pw.x)
                    rec["min"].y = min(rec["min"].y, pw.y)
                    rec["min"].z = min(rec["min"].z, pw.z)
                    rec["max"].x = max(rec["max"].x, pw.x)
                    rec["max"].y = max(rec["max"].y, pw.y)
                    rec["max"].z = max(rec["max"].z, pw.z)
    return stats


def _object_parent_space(obj):
    """Kembalikan matriks ruang induk eksak lintas semua parent_type (OBJECT, BONE, VERTEX, VERTEX_3, ARMATURE, dll.)."""
    if obj.parent is None:
        return None
    mb = obj.matrix_basis
    if abs(mb.determinant()) > 1e-12:
        try:
            return obj.matrix_world @ mb.inverted()
        except ValueError:
            pass
    return obj.parent.matrix_world @ obj.matrix_parent_inverse


def compute_bounds(targets, include_hidden=False):
    """Hitung world-space bounding box dari Collection / Object / list / callable (termasuk Geometry Nodes unrealized instances)."""
    objs = _iter_target_objects(targets)
    bpy.context.view_layer.update()
    valid_objs = [
        o for o in objs
        if o.name in bpy.data.objects
        and o.type in ("MESH", "CURVE", "SURFACE", "FONT", "META")
        and (include_hidden or not o.hide_viewport)
    ]
    pts = []
    need_gn_objs = []
    for o in valid_objs:
        has_gn = _has_gn_modifier(o)
        if hasattr(o, "bound_box") and o.bound_box:
            bb0 = Vector(o.bound_box[0])
            bb6 = Vector(o.bound_box[6])
            if (bb6 - bb0).length > 1e-7 or not has_gn:
                mw = o.matrix_world
                for corner in o.bound_box:
                    pts.append(mw @ Vector(corner))
        if has_gn:
            need_gn_objs.append(o)

    if need_gn_objs:
        # Untuk objek GN tersembunyi ketika include_hidden=True, tampilkan sementara agar depsgraph memancarkan instances-nya
        unhid = []
        if include_hidden:
            for o in need_gn_objs:
                if o.hide_viewport:
                    o.hide_viewport = False
                    unhid.append(o)
            if unhid:
                bpy.context.view_layer.update()
        try:
            gn_stats = collect_gn_instance_stats(need_gn_objs)
            for o in need_gn_objs:
                gi = gn_stats.get(o.name)
                if gi is not None and gi["min"] is not None and gi["max"] is not None:
                    pts.append(gi["min"].copy())
                    pts.append(gi["max"].copy())
                elif hasattr(o, "bound_box") and o.bound_box:
                    mw = o.matrix_world
                    for corner in o.bound_box:
                        pts.append(mw @ Vector(corner))
        finally:
            if unhid:
                for o in unhid:
                    o.hide_viewport = True
                bpy.context.view_layer.update()

    if not pts:
        zero = Vector((0.0, 0.0, 0.0))
        return {"min": zero, "max": zero, "center": zero, "size": zero, "radius": 0.5}
    min_v = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    max_v = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    center = (min_v + max_v) * 0.5
    size = max_v - min_v
    radius = max(0.002, size.length * 0.5)
    return {"min": min_v, "max": max_v, "center": center, "size": size, "radius": radius}


def recommended_orbit_distance(radius, margin=1.55, fov_deg=44.0):
    half_fov = math.radians(max(12.0, fov_deg * 0.5))
    return max(0.03, (radius * margin) / math.tan(half_fov))


def recommended_camera_distance(bounds, res=(1920, 1080), view_dir=(0.62, -0.70, 0.36), margin=1.28, lens_mm=50.0, sensor_w=36.0):
    """Hitung jarak kamera eksak dari proyeksi AABB terhadap FOV horizontal & vertikal (aman utk gedung tinggi & cincin 2 cm)."""
    rw = max(1.0, float(res[0]))
    rh = max(1.0, float(res[1]))
    if rh > rw:
        tan_v = (float(sensor_w) * 0.5) / max(1.0, float(lens_mm))
        tan_h = tan_v * (rw / rh)
    else:
        tan_h = (float(sensor_w) * 0.5) / max(1.0, float(lens_mm))
        tan_v = tan_h * (rh / rw)

    vdir = Vector(view_dir)
    if vdir.length < 1e-6:
        vdir = Vector((0.62, -0.70, 0.36))
    vdir.normalize()
    world_up = Vector((0.0, 0.0, 1.0))
    if abs(vdir.dot(world_up)) > 0.995:
        world_up = Vector((0.0, 1.0, 0.0))
    cam_right = world_up.cross(vdir).normalized()
    cam_up = vdir.cross(cam_right).normalized()

    sz = bounds["size"]
    hx, hy, hz = sz.x * 0.5, sz.y * 0.5, sz.z * 0.5
    max_r = abs(cam_right.x) * hx + abs(cam_right.y) * hy + abs(cam_right.z) * hz
    max_u = abs(cam_up.x) * hx + abs(cam_up.y) * hy + abs(cam_up.z) * hz
    max_d = abs(vdir.x) * hx + abs(vdir.y) * hy + abs(vdir.z) * hz

    dist_h = (max_r * float(margin)) / max(1e-4, tan_h) + max_d
    dist_v = (max_u * float(margin)) / max(1e-4, tan_v) + max_d
    return max(0.03, dist_h, dist_v)


_FRONT_AXIS_YAW_DEG = {
    "-Y": 0.0,
    "+Y": 180.0,
    "+X": 90.0,
    "-X": 270.0,
}


def front_axis_yaw_deg(front_axis="-Y"):
    """Sudut yaw dasar (derajat) agar kamera memandang tepat ke depan model sesuai front_axis."""
    return _FRONT_AXIS_YAW_DEG.get(str(front_axis).strip().upper(), 0.0)


def front_yaw_deg(front_axis="-Y", offset_deg=36.0):
    """Sudut yaw Depan 3/4 siap pakai untuk set_view_orbit() (contoh: '-Y' -> 36°, '+Y' -> 144°)."""
    key = str(front_axis).strip().upper()
    if key == "+Y":
        return (180.0 - float(offset_deg)) % 360.0
    return (front_axis_yaw_deg(key) + float(offset_deg)) % 360.0


def _rotate_vec_for_front_axis(vec, front_axis="-Y"):
    """Putar vektor arah lokal (konvensi baku depan = -Y) agar selaras dengan front_axis model."""
    yaw = math.radians(front_axis_yaw_deg(front_axis))
    if abs(yaw) < 1e-6:
        return Vector(vec)
    return Euler((0.0, 0.0, yaw), "XYZ").to_matrix() @ Vector(vec)


def shortest_yaw_target(y0, y1):
    """Hitung sudut yaw tujuan terdekat dari y0 ke y1 (mencegah kamera berputar balik >180°)."""
    delta = (float(y1) - float(y0) + 180.0) % 360.0 - 180.0
    return float(y0) + delta


def ensure_populated_scene():
    """Jika scene aktif kosong namun objek 3D tampak berada di scene lain, beralih otomatis ke scene terpadat."""
    def _count_scene_3d(sc):
        cnt = 0
        for o in sc.objects:
            if o.hide_viewport or o.hide_render:
                continue
            if o.type in ("MESH", "CURVE", "SURFACE", "FONT", "META") or (
                o.type == "EMPTY" and o.instance_type == "COLLECTION" and o.instance_collection is not None
            ):
                cnt += 1
        return cnt

    sc = bpy.context.scene
    if _count_scene_3d(sc) == 0 and len(bpy.data.scenes) > 1:
        best_sc = max(bpy.data.scenes, key=_count_scene_3d)
        if _count_scene_3d(best_sc) > 0:
            win = bpy.context.window or (bpy.context.window_manager.windows[0] if bpy.context.window_manager.windows else None)
            if win is not None:
                win.scene = best_sc
                bpy.context.view_layer.update()
                return best_sc, True
    return sc, False


# ---------------------------------------------------------------------------
# Edit Mode helpers (bright orange highlights, auto-restore modifiers)
# ---------------------------------------------------------------------------
_HIDDEN_EDIT_MODS = []


def select_only(objs):
    exit_edit_mode()
    bpy.ops.object.select_all(action="DESELECT")
    valid = [
        o for o in objs
        if o and o.name in bpy.data.objects and not o.hide_viewport and not o.hide_get()
    ]
    for o in valid:
        try:
            o.select_set(True)
        except RuntimeError:
            pass
    if valid:
        bpy.context.view_layer.objects.active = valid[0]


def enter_edit_mode(obj, select_mode="EDGE", select_all=False, clean_modifiers=True):
    """Masuk Edit Mode sungguhan. Otomatis tampilkan objek & sembunyikan sementara Solidify/Bevel agar edge oranye tajam."""
    global _HIDDEN_EDIT_MODS
    if not obj or obj.name not in bpy.data.objects or obj.type != "MESH":
        return False
    obj.hide_viewport = False
    obj.hide_render = False
    select_only([obj])
    if clean_modifiers:
        for mod in obj.modifiers:
            if mod.show_in_editmode:
                _HIDDEN_EDIT_MODS.append((obj.name, mod.name))
                mod.show_in_editmode = False
    bpy.ops.object.mode_set(mode="EDIT")
    mode_map = {
        "VERT": (True, False, False),
        "EDGE": (False, True, False),
        "FACE": (False, False, True),
    }
    bpy.context.tool_settings.mesh_select_mode = mode_map.get(select_mode.upper(), (False, True, False))
    bpy.ops.mesh.select_all(action="SELECT" if select_all else "DESELECT")
    return True


def select_edges_where(obj, predicate):
    if bpy.context.mode != "EDIT_MESH" or obj.type != "MESH":
        return 0
    bm = bmesh.from_edit_mesh(obj.data)
    bm.edges.ensure_lookup_table()
    count = 0
    for e in bm.edges:
        hit = bool(predicate(e, bm.verts))
        e.select_set(hit)
        if hit:
            count += 1
    bm.select_flush_mode()
    bmesh.update_edit_mesh(obj.data, loop_triangles=True, destructive=False)
    obj.update_tag()
    return count


def select_verts_where(obj, predicate):
    if bpy.context.mode != "EDIT_MESH" or obj.type != "MESH":
        return 0
    bm = bmesh.from_edit_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    count = 0
    for v in bm.verts:
        hit = bool(predicate(v))
        v.select_set(hit)
        if hit:
            count += 1
    bm.select_flush_mode()
    bmesh.update_edit_mesh(obj.data, loop_triangles=True, destructive=False)
    obj.update_tag()
    return count


def select_faces_where(obj, predicate):
    if bpy.context.mode != "EDIT_MESH" or obj.type != "MESH":
        return 0
    bm = bmesh.from_edit_mesh(obj.data)
    bm.faces.ensure_lookup_table()
    count = 0
    for f in bm.faces:
        hit = bool(predicate(f))
        f.select_set(hit)
        if hit:
            count += 1
    bm.select_flush_mode()
    bmesh.update_edit_mesh(obj.data, loop_triangles=True, destructive=False)
    obj.update_tag()
    return count


def exit_edit_mode():
    global _HIDDEN_EDIT_MODS
    if bpy.context.mode != "OBJECT":
        try:
            bpy.ops.object.mode_set(mode="OBJECT")
        except Exception:
            pass
    if _HIDDEN_EDIT_MODS:
        for obj_name, mod_name in _HIDDEN_EDIT_MODS:
            obj = bpy.data.objects.get(obj_name)
            if obj:
                mod = obj.modifiers.get(mod_name)
                if mod:
                    mod.show_in_editmode = True
        _HIDDEN_EDIT_MODS = []


# ---------------------------------------------------------------------------
# Auto-Studio, Hardened Headless Geometry Audit & 4-Angle Contact Sheet
# ---------------------------------------------------------------------------
def _create_curved_cyclorama_mesh(name, flat_r, wall_h, rad_segs=48, arc_segs=10):
    """Bangun 360° seamless infinity dish cyclorama (lantai datar + dinding lengkung halus, nol garis horizon & nol halangan kamera)."""
    bm = bmesh.new()
    # Profile rings from center (r=0, z=0) -> flat floor edge (r=flat_r, z=0) -> smooth quarter-circle cove up to wall_h
    profile = [(flat_r * 0.45, 0.0), (flat_r, 0.0)]
    for k in range(1, arc_segs + 1):
        ang = (math.pi * 0.5) * (k / float(arc_segs))
        r_k = flat_r + wall_h * math.sin(ang)
        z_k = wall_h * (1.0 - math.cos(ang))
        profile.append((r_k, z_k))
    # Tambah bibir atas vertikal tipis agar sudut kamera rendah tidak pernah melihat tepi atas mangkuk
    profile.append((flat_r + wall_h, wall_h * 1.45))

    center_v = bm.verts.new((0.0, 0.0, 0.0))
    rings = []
    for r_val, z_val in profile:
        ring = []
        for s in range(rad_segs):
            a = math.tau * (s / float(rad_segs))
            ring.append(bm.verts.new((r_val * math.cos(a), r_val * math.sin(a), z_val)))
        rings.append(ring)

    # Center fan (CCW viewed from +Z so normal points +Z!)
    r0 = rings[0]
    for s in range(rad_segs):
        bm.faces.new((center_v, r0[s], r0[(s + 1) % rad_segs]))
    # Quad strips along profile (normal points UP & INWARD!)
    for ri in range(len(rings) - 1):
        ra = rings[ri]
        rb = rings[ri + 1]
        for s in range(rad_segs):
            sn = (s + 1) % rad_segs
            bm.faces.new((ra[s], rb[s], rb[sn], ra[sn]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # Pastikan normal menghadap ke dalam & ke atas (+Z pada lantai tengah)
    if bm.faces:
        bm.faces.ensure_lookup_table()
        if bm.faces[0].normal.z < 0.0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    return mesh


def resolve_studio_mood(cinema_style=None, has_rich_emissive=False):
    """Tentukan mood studio efektif ('clean', 'moody', 'blueprint') dari cinema_style & sifat emisi model."""
    st = str(cinema_style or (load_plugin_settings() or {}).get("cinema_style") or "auto").strip().lower()
    if st in ("clean", "moody", "blueprint"):
        return st
    return "moody" if has_rich_emissive else "clean"


def apply_studio_mood(scene=None, mood="clean", floor_obj=None):
    """Terapkan warna World, AgX Contrast Look, & opsi material lantai sesuai mood sinematik."""
    sc = scene or bpy.context.scene
    m = str(mood or "clean").strip().lower()
    world_cfg = {
        "clean": ((0.19, 0.21, 0.24, 1.0), 0.85, "AgX - Medium High Contrast"),
        "moody": ((0.045, 0.052, 0.070, 1.0), 0.55, "AgX - High Contrast"),
        "blueprint": ((0.060, 0.092, 0.145, 1.0), 0.72, "AgX - Medium High Contrast"),
    }
    w_col, w_str, want_look = world_cfg.get(m, world_cfg["clean"])

    world = sc.world
    if world is None:
        world = bpy.data.worlds.new("World")
        sc.world = world
    nt = ensure_nodes(world)
    if nt is not None:
        bg = find_node_by_type(nt, "Background", "BACKGROUND")
        out_w = find_node_by_type(nt, "World Output", "OUTPUT_WORLD")
        if bg is None:
            bg = nt.nodes.new("ShaderNodeBackground")
        if out_w is None:
            out_w = nt.nodes.new("ShaderNodeOutputWorld")
        if not out_w.inputs["Surface"].is_linked:
            nt.links.new(bg.outputs["Background"], out_w.inputs["Surface"])
        bg.inputs["Color"].default_value = w_col
        bg.inputs["Strength"].default_value = w_str

    if hasattr(sc, "view_settings"):
        vs = sc.view_settings
        agx_ok = False
        try:
            vs.view_transform = "AgX"
            agx_ok = True
        except Exception:
            pass
        if agx_ok and hasattr(vs, "look"):
            for lk in (want_look, "AgX - Medium High Contrast"):
                try:
                    vs.look = lk
                    break
                except Exception:
                    pass

    if floor_obj is not None and getattr(floor_obj, "data", None) is not None and floor_obj.data.materials:
        fmat = floor_obj.data.materials[0]
        if fmat is not None:
            fnt = ensure_nodes(fmat)
            fbsdf = find_node_by_type(fnt, "Principled BSDF", "BSDF_PRINCIPLED")
            if fbsdf is not None:
                if m == "moody":
                    fbsdf.inputs["Base Color"].default_value = (0.068, 0.075, 0.092, 1.0)
                    fbsdf.inputs["Roughness"].default_value = 0.41
                elif m == "blueprint":
                    fbsdf.inputs["Base Color"].default_value = (0.085, 0.115, 0.165, 1.0)
                    fbsdf.inputs["Roughness"].default_value = 0.48
                elif m == "clean" and fmat.name.startswith("Mat_Lantai_Studio"):
                    fbsdf.inputs["Base Color"].default_value = (0.28, 0.30, 0.34, 1.0)
                    fbsdf.inputs["Roughness"].default_value = 0.64
    return m


def setup_studio_stage(col_model, col_studio, stage="all", mat_floor=None, front_axis="-Y", curved=None, mood=None, upgrade_curved=False):
    """Pasang studio secara bertahap ('floor', 'key', 'fill', 'rim', 'camera') atau sekaligus ('all').

    Mendukung 360° Seamless Curved Infinity Cyclorama & mood sinematik ('clean' / 'moody' / 'blueprint').
    """
    b = compute_bounds(col_model, include_hidden=False)
    if b["size"].length < 1e-6:
        b = compute_bounds(col_model, include_hidden=True)
    center = b["center"]
    r = max(0.005, b["radius"])
    st = str(stage).lower()
    created = []
    feats = (load_plugin_settings() or {}).get("features") or {}
    use_curved = bool(feats.get("curved_cyclorama", True)) if curved is None else bool(curved)
    eff_mood = resolve_studio_mood(mood)

    if st in ("all", "floor"):
        floor_name = "Lantai_Studio"
        flat_r = max(9.0, r * 10.0)
        wall_h = max(8.0, flat_r * 0.85)
        want_size = max(24.0, (flat_r + wall_h) * 2.0)
        floor_obj = bpy.data.objects.get(floor_name)
        if floor_obj is not None and upgrade_curved and use_curved and floor_obj.type == "MESH" and floor_obj.data is not None and len(floor_obj.data.polygons) <= 8:
            old_mats = list(floor_obj.data.materials)
            new_me = _create_curved_cyclorama_mesh(floor_name, flat_r=flat_r, wall_h=wall_h)
            for m_old in old_mats:
                if m_old is not None:
                    new_me.materials.append(m_old)
            floor_obj.data = new_me
            floor_obj.scale = (1.0, 1.0, 1.0)
        if floor_obj is None:
            if use_curved:
                mesh = _create_curved_cyclorama_mesh(floor_name, flat_r=flat_r, wall_h=wall_h)
            else:
                bm = bmesh.new()
                bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=want_size)
                mesh = bpy.data.meshes.new(floor_name + "_Mesh")
                bm.to_mesh(mesh)
                bm.free()
            floor_obj = bpy.data.objects.new(floor_name, mesh)
            link_to_col(floor_obj, col_studio)
        elif floor_obj.type == "MESH":
            bpy.context.view_layer.update()
            cur_w = max(0.01, float(floor_obj.dimensions.x), float(floor_obj.dimensions.y))
            if cur_w < want_size * 0.9:
                mult = want_size / cur_w
                floor_obj.scale.x *= mult
                floor_obj.scale.y *= mult
                if len(floor_obj.data.polygons) > 8:
                    floor_obj.scale.z *= mult
        floor_z = 0.0 if abs(b["min"].z) <= 0.02 else float(b["min"].z)
        floor_obj.location = (center.x, center.y, floor_z)
        if mat_floor is not None:
            assign_material([floor_obj], mat_floor, replace=True)
        apply_studio_mood(bpy.context.scene, mood=eff_mood, floor_obj=floor_obj)
        created.append(floor_obj)

    def _area(name, rel_pos, base_energy, size_mult, color):
        old = bpy.data.objects.get(name)
        if old:
            bpy.data.objects.remove(old, do_unlink=True)
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = base_energy * (r * r * 2.2)
        ld.size = r * size_mult
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        rot_pos = _rotate_vec_for_front_axis(rel_pos, front_axis)
        lo.location = center + rot_pos * r
        lo.visible_camera = False
        lo.rotation_euler = (center - lo.location).to_track_quat("-Z", "Y").to_euler()
        link_to_col(lo, col_studio)
        return lo

    key_mult = 1.18 if eff_mood == "moody" else 1.0
    fill_mult = 0.72 if eff_mood == "moody" else 1.0
    rim_mult = 1.38 if eff_mood in ("moody", "blueprint") else 1.0
    rim_col = (0.55, 0.88, 1.0) if eff_mood == "blueprint" else ((0.76, 0.90, 1.0) if eff_mood == "moody" else (0.95, 0.98, 1.0))

    if st in ("all", "key"):
        created.append(_area("Lampu_Key", (2.6, -2.8, 2.8), 145.0 * key_mult, 2.1, (1.0, 0.96, 0.91)))
    if st in ("all", "fill"):
        created.append(_area("Lampu_Fill", (-3.0, -1.7, 1.8), 58.0 * fill_mult, 2.6, (0.86, 0.92, 1.0)))
    if st in ("all", "rim"):
        created.append(_area("Lampu_Rim", (-0.8, 3.2, 2.5), 95.0 * rim_mult, 1.9, rim_col))

    if st in ("all", "camera"):
        cam_name = "Kamera_Utama"
        cam_obj = bpy.data.objects.get(cam_name)
        if cam_obj is None:
            cam_data = bpy.data.cameras.new(cam_name)
            cam_data.lens = 50.0
            cam_obj = bpy.data.objects.new(cam_name, cam_data)
            link_to_col(cam_obj, col_studio)
        cam_dir = _rotate_vec_for_front_axis((0.62, -0.70, 0.36), front_axis).normalized()
        dist = recommended_camera_distance(
            b,
            res=(bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y),
            view_dir=cam_dir,
            margin=1.28,
            lens_mm=float(getattr(cam_obj.data, "lens", 50.0) or 50.0),
            sensor_w=float(getattr(cam_obj.data, "sensor_width", 36.0) or 36.0),
        )
        cam_obj.data.clip_start = max(0.0002, min(0.05, dist * 0.002))
        cam_obj.data.clip_end = max(1000.0, dist * 25.0)
        cam_obj.location = center + cam_dir * dist
        cam_obj.rotation_euler = (center - cam_obj.location).to_track_quat("-Z", "Y").to_euler()
        bpy.context.scene.camera = cam_obj
        created.append(cam_obj)

    return created, b


def setup_auto_studio(col_model, col_studio, mat_floor=None, front_axis="-Y", curved=None, mood=None):
    """Skalakan cyclorama 360°, 3 lampu AREA (visible_camera=False) sesuai front_axis & mood, dan kamera hero otomatis (idempoten)."""
    created, b = setup_studio_stage(col_model, col_studio, stage="all", mat_floor=mat_floor, front_axis=front_axis, curved=curved, mood=mood)
    floor_obj = bpy.data.objects.get("Lantai_Studio")
    cam_obj = bpy.data.objects.get("Kamera_Utama")
    return floor_obj, cam_obj, b


def audit_scene_geometry(targets, ground_tol=0.005, max_poly_warn=120000):
    """Audit matematika lengkap di mode headless (cutter-safe, cek NaN/Inf, grounding, material, normal, bevel scale)."""
    # Abaikan objek helper/cutter tersembunyi (hide_render & hide_viewport)
    objs = [
        o for o in _iter_target_objects(targets)
        if o.name in bpy.data.objects
        and o.type in ("MESH", "CURVE", "SURFACE", "FONT", "META")
        and not (o.hide_render and o.hide_viewport)
    ]
    bounds = compute_bounds(objs, include_hidden=False)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    gn_inst_map = collect_gn_instance_stats(objs, depsgraph)

    total_verts = 0
    total_polys = 0
    unique_data = set()
    empty_objs = []
    no_material = []
    inverted_normals = []
    nan_objs = []
    bad_scale_objs = []
    bevel_nonuniform = []
    duplicate_pairs = []
    sig_map = {}

    for o in objs:
        unique_data.add(o.data.as_pointer())
        gi = gn_inst_map.get(o.name)
        ocen, osiz = None, None
        if gi is not None and gi["min"] is not None and gi["max"] is not None:
            ocen = (gi["min"] + gi["max"]) * 0.5
            osiz = gi["max"] - gi["min"]
        elif hasattr(o, "bound_box") and o.bound_box:
            mw = o.matrix_world
            c_pts = [mw @ Vector(corner) for corner in o.bound_box]
            omin = Vector((min(p.x for p in c_pts), min(p.y for p in c_pts), min(p.z for p in c_pts)))
            omax = Vector((max(p.x for p in c_pts), max(p.y for p in c_pts), max(p.z for p in c_pts)))
            ocen = (omin + omax) * 0.5
            osiz = omax - omin
        has_slot_mat = any(s.material is not None for s in getattr(o, "material_slots", []))
        has_gn_mat = bool(gi and gi.get("materials"))
        if not has_slot_mat and not has_gn_mat:
            no_material.append(o.name)
        sx, sy, sz = abs(o.scale.x), abs(o.scale.y), abs(o.scale.z)
        if min(sx, sy, sz) < 1e-5 or any(s < 0 for s in o.scale):
            bad_scale_objs.append(o.name)
        elif any(m.type == "BEVEL" for m in o.modifiers):
            if max(sx, sy, sz) / max(1e-6, min(sx, sy, sz)) > 1.25:
                bevel_nonuniform.append(o.name)

        ev = o.evaluated_get(depsgraph)
        me = None
        try:
            me = ev.to_mesh()
            nv = len(me.vertices) if me is not None else 0
            np_ = len(me.polygons) if me is not None else 0
            gn_verts = gi["verts"] if (gi is not None and gi["polys"] > 0) else 0
            gn_polys = gi["polys"] if (gi is not None and gi["polys"] > 0) else 0
            total_verts += nv + gn_verts
            total_polys += np_ + gn_polys
            if (nv == 0 or np_ == 0) and gn_polys == 0:
                empty_objs.append(o.name)
            elif nv > 0 and np_ > 0:
                # Cek duplikat tumpang-tindih dengan sidik kovariansi silang ternormalisasi (anti false-positive X-brace +45° vs -45° di segala skala!)
                if ocen is not None and osiz is not None and osiz.length > 1e-4:
                    mw = o.matrix_world
                    inv_sx = 1.0 / max(1e-6, osiz.x)
                    inv_sy = 1.0 / max(1e-6, osiz.y)
                    inv_sz = 1.0 / max(1e-6, osiz.z)
                    step_v = max(1, nv // 256)
                    s_xy = 0.0
                    s_xz = 0.0
                    s_yz = 0.0
                    cnt_v = 0
                    for vi in range(0, nv, step_v):
                        pw = mw @ me.vertices[vi].co
                        nx = (pw.x - ocen.x) * inv_sx
                        ny = (pw.y - ocen.y) * inv_sy
                        nz = (pw.z - ocen.z) * inv_sz
                        s_xy += nx * ny
                        s_xz += nx * nz
                        s_yz += ny * nz
                        cnt_v += 1
                    inv_c = 1.0 / max(1, cnt_v)
                    sig = (
                        round(ocen.x, 3), round(ocen.y, 3), round(ocen.z, 3),
                        round(osiz.x, 3), round(osiz.y, 3), round(osiz.z, 3),
                        nv, np_,
                        round(s_xy * inv_c, 3), round(s_xz * inv_c, 3), round(s_yz * inv_c, 3),
                    )
                    if sig in sig_map:
                        duplicate_pairs.append(f"{sig_map[sig]} == {o.name}")
                    else:
                        sig_map[sig] = o.name
                if any(not (math.isfinite(v.co.x) and math.isfinite(v.co.y) and math.isfinite(v.co.z)) for v in me.vertices):
                    nan_objs.append(o.name)
                elif 4 <= np_ <= 20000:
                    bm = bmesh.new()
                    bm.from_mesh(me)
                    if len(bm.edges) > 0 and all(e.is_manifold for e in bm.edges):
                        vol = bm.calc_volume(signed=True)
                        if vol < -1e-7:
                            inverted_normals.append(o.name)
                    bm.free()
        finally:
            if me is not None:
                ev.to_mesh_clear()

    min_z = bounds["min"].z
    grounded_ok = abs(min_z) <= ground_tol
    warnings = []
    if not objs:
        warnings.append("Tidak ada objek tampak untuk diaudit.")
    if not grounded_ok:
        warnings.append(f"Grounding meleset: min_z={min_z:.4f}m (target 0.000 ± {ground_tol}m)")
    if nan_objs:
        warnings.append(f"Koordinat NaN/Inf ({len(nan_objs)}): {nan_objs[:6]}")
    if empty_objs:
        warnings.append(f"Mesh kosong ({len(empty_objs)}): {empty_objs[:6]}")
    if bad_scale_objs:
        warnings.append(f"Scale nol/negatif ({len(bad_scale_objs)}): {bad_scale_objs[:6]}")
    if no_material:
        warnings.append(f"Tanpa material ({len(no_material)}): {no_material[:6]}")
    if inverted_normals:
        warnings.append(f"Normal terbalik ({len(inverted_normals)}): {inverted_normals[:6]}")
    if bevel_nonuniform:
        warnings.append(f"Scale non-uniform pada Bevel ({len(bevel_nonuniform)}): {bevel_nonuniform[:6]}")
    if duplicate_pairs:
        warnings.append(f"Objek duplikat bertumpuk persis ({len(duplicate_pairs)}): {duplicate_pairs[:6]}")
    if total_polys > max_poly_warn:
        warnings.append(f"Poligon cukup berat: {total_polys:,} faces (> {max_poly_warn:,})")

    report = {
        "passed": len(warnings) == 0,
        "object_count": len(objs),
        "unique_meshes": len(unique_data),
        "total_verts": total_verts,
        "total_polys": total_polys,
        "min_z": min_z,
        "size": (round(bounds["size"].x, 4), round(bounds["size"].y, 4), round(bounds["size"].z, 4)),
        "warnings": warnings,
    }
    status = "PASS" if report["passed"] else "WARN"
    print(
        f"[AUDIT] {status} | objs={report['object_count']} (unique={report['unique_meshes']}) "
        f"verts={total_verts:,} polys={total_polys:,} min_z={min_z:.4f}m size={report['size']}",
        flush=True,
    )
    for w in warnings:
        print(f"[AUDIT]   ! {w}", flush=True)
    return report


def validate_dimensions(specs, out_json_path=None, meta=None):
    """Validasi daftar dimensi terukur terhadap target & toleransi (meter) lalu simpan laporan JSON opsional.
    specs: dict[name] -> {"measured": float, "target": float, "tol": float}
    """
    checks = {}
    all_pass = True
    for k, rec in specs.items():
        meas = float(rec["measured"])
        tgt = float(rec["target"])
        tol = float(rec.get("tol", 0.005))
        err = abs(meas - tgt)
        ok = err <= tol
        if not ok:
            all_pass = False
        checks[k] = {
            "measured": round(meas, 4),
            "target": round(tgt, 4),
            "tol": tol,
            "error_mm": round(err * 1000.0, 2),
            "pass": ok,
        }
    summary = {"all_dimensions_pass": all_pass, "dimensions": checks}
    if meta:
        summary.update(meta)
    parts_txt = " ".join(f"{k}={v['measured']}m" for k, v in list(checks.items())[:6])
    print(f"[DIM_CHECK] {'PASS' if all_pass else 'WARN'} | {parts_txt}", flush=True)
    for k, v in checks.items():
        if not v["pass"]:
            print(f"[DIM_CHECK]   ! {k}: measured={v['measured']} target={v['target']} (err={v['error_mm']}mm)", flush=True)
    if out_json_path:
        parent = os.path.dirname(out_json_path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(out_json_path, "w", encoding="utf-8") as fh:
            json.dump(summary, fh, indent=2)
        print("[DIM_CHECK] Report saved:", out_json_path, flush=True)
    return summary


def sanitize_render_scene(scene=None, cam=None, preserve_color_mgmt=False):
    """Normalkan pengaturan render, kamera, color management, & world volume scene pihak ketiga agar bebas hitam/buram/crash."""
    sc = scene or bpy.context.scene
    rd = sc.render
    rd.use_border = False
    rd.use_crop_to_border = False
    rd.pixel_aspect_x = 1.0
    rd.pixel_aspect_y = 1.0
    rd.use_sequencer = False
    rd.use_compositing = False
    if hasattr(rd, "use_overwrite"):
        rd.use_overwrite = True
    if hasattr(rd, "use_placeholder"):
        rd.use_placeholder = False
    if hasattr(rd, "use_multiview"):
        rd.use_multiview = False
    if hasattr(rd, "film_transparent"):
        rd.film_transparent = False
    if hasattr(rd, "use_simplify"):
        rd.use_simplify = False

    # Bersihkan View Layer material/world override agar .blend clay-override tidak menimpa seluruh material asli
    for vl in getattr(sc, "view_layers", []):
        try:
            if getattr(vl, "material_override", None) is not None:
                vl.material_override = None
        except Exception:
            pass
        try:
            if getattr(vl, "world_override", None) is not None:
                vl.world_override = None
        except Exception:
            pass

    # Pastikan output gambar siap untuk PNG (Blender 5.x menolak file_format='PNG' bila media_type=='VIDEO'!) & tidak terjebak BW
    ims = getattr(rd, "image_settings", None)
    if ims is not None:
        if hasattr(ims, "media_type"):
            try:
                ims.media_type = "IMAGE"
            except Exception:
                pass
        if getattr(ims, "color_mode", "RGB") == "BW":
            try:
                ims.color_mode = "RGB"
            except Exception:
                pass

    # Normalkan Color Management ekstrem (exposure=-6, gamma=3, Raw/False Color) agar tidak hitam pekat
    # Tetap pertahankan AgX cinema contrast look yang aman dari apply_studio_mood()!
    if not preserve_color_mgmt and hasattr(sc, "view_settings"):
        vs = sc.view_settings
        try:
            vs.exposure = 0.0
            vs.gamma = 1.0
            cur_vt = str(getattr(vs, "view_transform", ""))
            if cur_vt not in ("AgX", "Filmic", "Khronos PBR Neutral", "Standard"):
                for pref in ("AgX", "Filmic", "Standard"):
                    try:
                        vs.view_transform = pref
                        cur_vt = pref
                        break
                    except Exception:
                        pass
            if hasattr(vs, "look"):
                safe_agx_looks = {
                    "None",
                    "AgX - Base Contrast",
                    "AgX - Medium Contrast",
                    "AgX - Medium High Contrast",
                    "AgX - High Contrast",
                }
                cur_look = str(getattr(vs, "look", "None"))
                if not (cur_vt == "AgX" and cur_look in safe_agx_looks):
                    vs.look = "None"
        except Exception:
            pass

    # Pastikan selalu ada World studio netral bila .blend pihak ketiga tidak punya World (cegah latar hitam pekat!)
    world = getattr(sc, "world", None)
    if world is None:
        try:
            world = bpy.data.worlds.new("__Studio_Fallback_World__")
            sc.world = world
            if hasattr(world, "color"):
                world.color = (0.19, 0.21, 0.24)
            nt_w = ensure_nodes(world)
            if nt_w is not None:
                bg_w = find_node_by_type(nt_w, "Background", "BACKGROUND")
                out_fb = find_node_by_type(nt_w, "World Output", "OUTPUT_WORLD")
                if bg_w is None:
                    bg_w = nt_w.nodes.new("ShaderNodeBackground")
                if out_fb is None:
                    out_fb = nt_w.nodes.new("ShaderNodeOutputWorld")
                if not out_fb.inputs["Surface"].is_linked:
                    nt_w.links.new(bg_w.outputs["Background"], out_fb.inputs["Surface"])
                bg_w.inputs["Color"].default_value = (0.19, 0.21, 0.24, 1.0)
                bg_w.inputs["Strength"].default_value = 0.85
        except Exception:
            world = None
    # Lepas World Volume (kabut gelap) & perbaiki World unlinked atau HDRI hilang (anti latar hitam/ungu magenta!)
    def _tree_has_missing_image(tree, seen=None):
        if tree is None:
            return False
        if seen is None:
            seen = set()
        ptr = tree.as_pointer()
        if ptr in seen:
            return False
        seen.add(ptr)
        for nd in getattr(tree, "nodes", []):
            if nd.type in ("TEX_ENVIRONMENT", "TEX_IMAGE"):
                im = getattr(nd, "image", None)
                if im is not None and im.source in ("FILE", "SEQUENCE") and im.packed_file is None:
                    fp = getattr(im, "filepath", "")
                    if not fp or not os.path.isfile(bpy.path.abspath(fp)):
                        return True
            elif nd.type == "GROUP" and getattr(nd, "node_tree", None) is not None:
                if _tree_has_missing_image(nd.node_tree, seen):
                    return True
        return False

    if world is not None:
        nt = ensure_nodes(world)
        if nt is not None:
            out_w = find_node_by_type(nt, "World Output", "OUTPUT_WORLD")
            if out_w is None:
                out_w = nt.nodes.new("ShaderNodeOutputWorld")
            vol_in = out_w.inputs.get("Volume")
            if vol_in is not None and vol_in.is_linked:
                for lk in list(vol_in.links):
                    nt.links.remove(lk)
            surf_in = out_w.inputs.get("Surface")
            is_pitch_black = False
            if surf_in is not None and surf_in.is_linked:
                src_nd = surf_in.links[0].from_node
                if src_nd is not None and src_nd.type == "BACKGROUND":
                    col_in = src_nd.inputs.get("Color")
                    str_in = src_nd.inputs.get("Strength")
                    col_unlinked = (col_in is not None and not col_in.is_linked)
                    str_unlinked = (str_in is not None and not str_in.is_linked)
                    if (str_unlinked and float(str_in.default_value) <= 0.02) or (col_unlinked and max(col_in.default_value[:3]) <= 0.01):
                        is_pitch_black = True
            need_neutral_bg = (surf_in is not None and not surf_in.is_linked) or is_pitch_black or _tree_has_missing_image(nt)
            if need_neutral_bg and surf_in is not None:
                try:
                    for lk in list(surf_in.links):
                        nt.links.remove(lk)
                    bg_fb = nt.nodes.new("ShaderNodeBackground")
                    bg_fb.inputs["Color"].default_value = (0.19, 0.21, 0.24, 1.0)
                    bg_fb.inputs["Strength"].default_value = 0.85
                    nt.links.new(bg_fb.outputs["Background"], surf_in)
                except Exception:
                    pass

    # Normalkan kamera: lepas parent rig/constraint/action/delta/ORTHO/lens shift/DOF (tetap hormati __Turntable_Pivot__)
    c = cam or sc.camera
    if c is not None:
        try:
            if c.animation_data is not None:
                c.animation_data_clear()
            for con in list(getattr(c, "constraints", [])):
                c.constraints.remove(con)
            if c.parent is not None and c.parent.name != "__Turntable_Pivot__":
                mw = c.matrix_world.copy()
                c.parent = None
                c.matrix_world = mw
            has_delta = (
                Vector(c.delta_location).length > 1e-6
                or (Vector(c.delta_scale) - Vector((1.0, 1.0, 1.0))).length > 1e-6
                or Vector(c.delta_rotation_euler).length > 1e-6
                or abs(abs(c.delta_rotation_quaternion.w) - 1.0) > 1e-6
            )
            if has_delta:
                mw = c.matrix_world.copy()
                c.delta_location = (0.0, 0.0, 0.0)
                c.delta_scale = (1.0, 1.0, 1.0)
                c.delta_rotation_euler = (0.0, 0.0, 0.0)
                c.delta_rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
                c.matrix_world = mw
            if c.rotation_mode != "XYZ":
                mw_rot = c.matrix_world.copy()
                c.rotation_mode = "XYZ"
                c.matrix_world = mw_rot
            c.scale = (1.0, 1.0, 1.0)
        except Exception:
            pass
        if getattr(c, "data", None) is not None:
            try:
                c.data.type = "PERSP"
                c.data.shift_x = 0.0
                c.data.shift_y = 0.0
                c.data.sensor_fit = "AUTO"
                if hasattr(c.data, "dof"):
                    c.data.dof.use_dof = False
            except Exception:
                pass


def render_4angle_contact_sheet(targets, out_path, tile_size=(640, 480), engine="BLENDER_EEVEE", front_axis="-Y", margin=1.45):
    """Render 4 sudut (Depan 3/4, Belakang 3/4, Samping, Atas 3/4) sesuai front_axis menjadi 1 grid 2x2 tanpa PIL."""
    sc = bpy.context.scene
    cam = sc.camera
    if cam is None:
        raise RuntimeError("Tidak ada scene.camera — panggil setup_auto_studio() terlebih dahulu.")

    sanitize_render_scene(sc, cam)
    orig_loc = cam.location.copy()
    orig_rot = cam.rotation_euler.copy()
    orig_clip_s = float(getattr(cam.data, "clip_start", 0.1)) if cam.data is not None else 0.1
    orig_clip_e = float(getattr(cam.data, "clip_end", 1000.0)) if cam.data is not None else 1000.0
    orig_engine = sc.render.engine
    orig_rx, orig_ry, orig_pct = sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage

    b = compute_bounds(targets, include_hidden=False)
    if b["size"].length < 1e-6:
        b = compute_bounds(targets, include_hidden=True)
    center = b["center"]
    lens_mm = float(getattr(cam.data, "lens", 50.0) or 50.0)
    sensor_w = float(getattr(cam.data, "sensor_width", 36.0) or 36.0)

    raw_views = [
        ("front34", (-0.65, -0.72, 0.28) if str(front_axis).upper() == "+Y" else (0.62, -0.70, 0.36), 1.00),
        ("back34", (0.65, 0.72, 0.28) if str(front_axis).upper() == "+Y" else (-0.62, 0.70, 0.36), 1.00),
        ("side", (1.00, 0.00, 0.10), 1.04),
        ("top34", (-0.48, -0.56, 0.68) if str(front_axis).upper() == "+Y" else (0.42, -0.58, 0.72), 1.06),
    ]
    views = [(tag, _rotate_vec_for_front_axis(vec, front_axis).normalized(), dm) for tag, vec, dm in raw_views]

    sc.render.engine = engine
    sc.render.resolution_x = tile_size[0]
    sc.render.resolution_y = tile_size[1]
    sc.render.resolution_percentage = 100
    if hasattr(sc.render.image_settings, "media_type"):
        sc.render.image_settings.media_type = "IMAGE"
    sc.render.image_settings.file_format = "PNG"

    base = os.path.splitext(out_path)[0]
    tile_paths = []
    try:
        for tag, vec, dmult in views:
            d_view = recommended_camera_distance(b, res=tile_size, view_dir=vec, margin=margin, lens_mm=lens_mm, sensor_w=sensor_w) * dmult
            cam.data.clip_start = max(0.0002, min(0.05, d_view * 0.002))
            cam.data.clip_end = max(1000.0, d_view * 25.0)
            cam.location = center + vec * d_view
            cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
            tp = f"{base}__tile_{tag}.png"
            sc.render.filepath = tp
            bpy.ops.render.render(write_still=True)
            tile_paths.append(tp)

        tw, th = tile_size
        gw, gh = tw * 2, th * 2
        grid_img = bpy.data.images.new("__ContactSheet__", width=gw, height=gh, alpha=False)

        if _np is not None:
            canvas = _np.zeros((gh, gw, 4), dtype=_np.float32)
            canvas[:, :, 3] = 1.0
            slots = [(th, 0), (th, tw), (0, 0), (0, tw)]
            for tp, (y0, x0) in zip(tile_paths, slots):
                im = bpy.data.images.load(tp)
                buf = _np.empty(tw * th * 4, dtype=_np.float32)
                im.pixels.foreach_get(buf)
                canvas[y0:y0 + th, x0:x0 + tw, :] = buf.reshape((th, tw, 4))
                bpy.data.images.remove(im)
            canvas[th - 1:th + 1, :, :3] = 0.14
            canvas[:, tw - 1:tw + 1, :3] = 0.14
            grid_img.pixels.foreach_set(canvas.ravel())
        else:
            out_px = [0.0, 0.0, 0.0, 1.0] * (gw * gh)
            slots = [(th, 0), (th, tw), (0, 0), (0, tw)]
            for tp, (y0, x0) in zip(tile_paths, slots):
                im = bpy.data.images.load(tp)
                src = list(im.pixels)
                for row in range(th):
                    src_i = row * tw * 4
                    dst_i = ((y0 + row) * gw + x0) * 4
                    out_px[dst_i:dst_i + tw * 4] = src[src_i:src_i + tw * 4]
                bpy.data.images.remove(im)
            grid_img.pixels.foreach_set(out_px)

        grid_img.filepath_raw = out_path
        grid_img.file_format = "PNG"
        grid_img.save()
        bpy.data.images.remove(grid_img)
    finally:
        cam.location = orig_loc
        cam.rotation_euler = orig_rot
        if cam.data is not None:
            cam.data.clip_start = orig_clip_s
            cam.data.clip_end = orig_clip_e
        sc.render.engine = orig_engine
        sc.render.resolution_x = orig_rx
        sc.render.resolution_y = orig_ry
        sc.render.resolution_percentage = orig_pct
        for tp in tile_paths:
            try:
                os.remove(tp)
            except OSError:
                pass
    print("[CONTACT_SHEET] Saved:", out_path, flush=True)
    return out_path


def render_detail_shot(targets, out_path, view_dir=(0.62, -0.70, 0.36), margin=1.40, res=(800, 600), engine="BLENDER_EEVEE"):
    """Render close-up headless untuk memeriksa sub-rakitan kecil pada model kompleks (pulihkan kamera otomatis)."""
    sc = bpy.context.scene
    cam = sc.camera
    if cam is None:
        raise RuntimeError("Tidak ada scene.camera — panggil setup_auto_studio() terlebih dahulu.")
    sanitize_render_scene(sc, cam)
    orig_loc = cam.location.copy()
    orig_rot = cam.rotation_euler.copy()
    orig_clip_s = float(getattr(cam.data, "clip_start", 0.1)) if cam.data is not None else 0.1
    orig_clip_e = float(getattr(cam.data, "clip_end", 1000.0)) if cam.data is not None else 1000.0
    orig_engine = sc.render.engine
    orig_rx, orig_ry, orig_pct = sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage
    try:
        b = compute_bounds(targets, include_hidden=False)
        if b["size"].length < 1e-6:
            b = compute_bounds(targets, include_hidden=True)
        center = b["center"]
        vdir = Vector(view_dir).normalized()
        dist = recommended_camera_distance(
            b,
            res=res,
            view_dir=vdir,
            margin=margin,
            lens_mm=float(getattr(cam.data, "lens", 50.0) or 50.0),
            sensor_w=float(getattr(cam.data, "sensor_width", 36.0) or 36.0),
        )
        cam.data.clip_start = max(0.0002, min(0.05, dist * 0.002))
        cam.data.clip_end = max(1000.0, dist * 25.0)
        cam.location = center + vdir * dist
        cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.engine = engine
        sc.render.resolution_x = res[0]
        sc.render.resolution_y = res[1]
        sc.render.resolution_percentage = 100
        if hasattr(sc.render.image_settings, "media_type"):
            sc.render.image_settings.media_type = "IMAGE"
        sc.render.image_settings.file_format = "PNG"
        sc.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
    finally:
        cam.location = orig_loc
        cam.rotation_euler = orig_rot
        if cam.data is not None:
            cam.data.clip_start = orig_clip_s
            cam.data.clip_end = orig_clip_e
        sc.render.engine = orig_engine
        sc.render.resolution_x = orig_rx
        sc.render.resolution_y = orig_ry
        sc.render.resolution_percentage = orig_pct
    print("[DETAIL_SHOT] Saved:", out_path, flush=True)
    return out_path


# ---------------------------------------------------------------------------
# Easing helpers
# ---------------------------------------------------------------------------
def ease_in_out(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def ease_out_back(t):
    t = max(0.0, min(1.0, t))
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)


def ease_out_cubic(t):
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def stagger_t(t, index, count, stagger=0.0):
    """Hitung progress lokal item ke-`index` dari `count` item dengan efek berurutan (stagger)."""
    if count <= 1 or stagger <= 0.0:
        return max(0.0, min(1.0, t))
    span = max(0.15, 1.0 - min(0.75, stagger * (count - 1)))
    step = (1.0 - span) / max(1, count - 1)
    start = index * step
    return max(0.0, min(1.0, (t - start) / span))


def _sample_polyline(pts, t):
    """Interpolasi titik 3D mulus sepanjang polyline 2, 3, atau lebih waypoint (untuk sweep kontur Edit Mode/Bevel)."""
    if not pts:
        return Vector((0.0, 0.0, 0.0))
    if len(pts) == 1:
        return Vector(pts[0])
    t = max(0.0, min(1.0, float(t)))
    vecs = [Vector(p) for p in pts]
    seg_lens = [(vecs[i + 1] - vecs[i]).length for i in range(len(vecs) - 1)]
    total = sum(seg_lens)
    if total < 1e-6:
        return vecs[0]
    target_d = t * total
    acc = 0.0
    for i, ln in enumerate(seg_lens):
        if acc + ln >= target_d or i == len(seg_lens) - 1:
            local_t = (target_d - acc) / max(1e-6, ln)
            return vecs[i].lerp(vecs[i + 1], max(0.0, min(1.0, local_t)))
        acc += ln
    return vecs[-1]


# ---------------------------------------------------------------------------
# Win32 cursor, multi-monitor client origin & playback key helpers
# ---------------------------------------------------------------------------
_BLENDER_HWND = None


def get_screen_size():
    return user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)


def get_cursor_pos():
    pt = wintypes.POINT()
    user32.GetCursorPos(ctypes.byref(pt))
    return pt.x, pt.y


def set_cursor_pos(x, y):
    user32.SetCursorPos(int(round(x)), int(round(y)))


def key_down(vk):
    return bool(user32.GetAsyncKeyState(vk) & 0x8000)


def esc_pressed():
    return key_down(VK_ESCAPE)


def find_blender_hwnd():
    """Cari HWND utama milik proses Blender ini sendiri (PID-exact + GHOST_WindowClass, anti salah jendela!)."""
    global _BLENDER_HWND
    if _BLENDER_HWND and user32.IsWindow(_BLENDER_HWND) and user32.IsWindowVisible(_BLENDER_HWND):
        return _BLENDER_HWND
    my_pid = os.getpid()
    exact_ghost = []
    exact_pid = []
    fallback_title = []
    WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def cb(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True
        pid = wintypes.DWORD(0)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        cls_buf = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(hwnd, cls_buf, 64)
        if pid.value == my_pid:
            if cls_buf.value == "GHOST_WindowClass":
                exact_ghost.append(hwnd)
            else:
                exact_pid.append(hwnd)
            return True
        if cls_buf.value == "GHOST_WindowClass":
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                if "Blender" in buf.value:
                    fallback_title.append(hwnd)
        return True

    user32.EnumWindows(WNDENUMPROC(cb), 0)
    picked = exact_ghost or exact_pid or fallback_title
    if picked:
        _BLENDER_HWND = picked[0]
    return _BLENDER_HWND


def get_blender_client_origin():
    """Ambil titik kiri-atas area client jendela Blender pada layar virtual (multi-monitor & taskbar safe)."""
    hwnd = _BLENDER_HWND or find_blender_hwnd()
    if not hwnd:
        return None
    pt = wintypes.POINT(0, 0)
    rect = wintypes.RECT()
    if user32.ClientToScreen(hwnd, ctypes.byref(pt)) and user32.GetClientRect(hwnd, ctypes.byref(rect)):
        cw = rect.right - rect.left
        ch = rect.bottom - rect.top
        if cw > 100 and ch > 100:
            return pt.x, pt.y, cw, ch
    return None


def is_blender_foreground():
    hwnd = _BLENDER_HWND or find_blender_hwnd()
    if not hwnd:
        return True
    return user32.GetForegroundWindow() == hwnd


def maximize_blender_window():
    hwnd = find_blender_hwnd()
    if hwnd:
        user32.ShowWindow(hwnd, 3)  # SW_MAXIMIZE
        user32.SetForegroundWindow(hwnd)
        return True
    return False


def dismiss_splash(move_mouse=True):
    """Tutup splash screen Blender dengan klik kiri di margin kosong kiri-atas viewport (tanpa ESC)."""
    if not move_mouse:
        return
    win, _, region, _ = find_view3d_context()
    if win and region and region.width > 200 and region.height > 200:
        sx, sy = region_to_screen(win, region, 85, region.height - 140)
    else:
        sx, sy = 140, 180
    set_cursor_pos(sx, sy)
    user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
    time.sleep(0.03)
    user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)


# ---------------------------------------------------------------------------
# Exact Blender 3D / UI -> Windows Screen coordinate mapping (Multi-monitor safe!)
# ---------------------------------------------------------------------------
def find_view3d_context():
    wm = bpy.context.window_manager
    if not wm.windows:
        return None, None, None, None
    win = wm.windows[0]
    for area in win.screen.areas:
        if area.type == "VIEW_3D":
            win_region = None
            hdr_region = None
            for r in area.regions:
                if r.type == "WINDOW":
                    win_region = r
                elif r.type == "HEADER":
                    hdr_region = r
            return win, area, win_region, hdr_region
    return win, None, None, None


def find_properties_area():
    wm = bpy.context.window_manager
    if not wm.windows:
        return None, None, None
    win = wm.windows[0]
    for area in win.screen.areas:
        if area.type == "PROPERTIES":
            nav = None
            for r in area.regions:
                if r.type == "NAVIGATION_BAR":
                    nav = r
                    break
            return win, area, nav
    return win, None, None


def region_to_screen(win, region, rx, ry):
    """Konversi koordinat region Blender (bottom-up) ke pixel layar Windows (top-down, multi-monitor safe)."""
    client = get_blender_client_origin()
    if client is not None and win.height > 0:
        cx, cy, _, ch = client
        # ClientToScreen(0,0) = top-left of client area; Blender y=0 is bottom of client area
        sx = cx + region.x + rx
        sy = cy + (ch - (region.y + ry))
        return int(round(sx)), int(round(sy))
    _, sh = get_screen_size()
    sx = win.x + region.x + rx
    sy = sh - (win.y + region.y + ry)
    return int(round(sx)), int(round(sy))


def project_3d_to_region(pt3d):
    win, area, region, _ = find_view3d_context()
    if not (win and area and region):
        return None, None, None
    rv3d = area.spaces[0].region_3d
    pos2d = location_3d_to_region_2d(region, rv3d, Vector(pt3d))
    if pos2d is None:
        return None, None, None
    return win, region, (pos2d.x, pos2d.y)


def project_3d_to_screen(pt3d):
    win, region, p2d = project_3d_to_region(pt3d)
    if p2d is None:
        return None
    return region_to_screen(win, region, p2d[0], p2d[1])


def get_shading_button_screen(mode="MATERIAL", calibration=None):
    win, _, _, hdr = find_view3d_context()
    if not (win and hdr):
        return None
    cal = calibration or DEFAULT_UI_CALIBRATION
    scale = get_ui_scale()
    offsets = cal["shading_offsets_from_right"]
    rx = hdr.width - offsets.get(mode.upper(), 58) * scale
    ry = hdr.height * 0.5
    return region_to_screen(win, hdr, rx, ry)


def get_props_tab_screen(tab_name="MATERIAL", calibration=None):
    win, area, nav = find_properties_area()
    if not (win and area):
        return None
    cal = calibration or DEFAULT_UI_CALIBRATION
    scale = get_ui_scale()
    target_region = nav if nav else area
    rx = (nav.width * 0.5) if nav else (cal.get("props_tab_x", 16) * scale)
    t_key = tab_name.upper()
    base_from_top = cal["props_tabs_from_top"].get(t_key, 438)
    # Curve, Surface, & Font tidak memiliki tab PARTICLE -> tab PHYSICS/CONSTRAINT/DATA/MATERIAL naik 1 baris (28px)
    active = getattr(bpy.context.view_layer.objects, "active", None) if hasattr(bpy.context, "view_layer") else None
    if active is not None and active.type in ("CURVE", "SURFACE", "FONT") and t_key in ("PHYSICS", "CONSTRAINT", "DATA", "MATERIAL"):
        base_from_top -= 28
    from_top = base_from_top * scale
    ry = target_region.height - from_top
    return region_to_screen(win, target_region, rx, max(16, ry))


def get_props_material_tab_screen(calibration=None):
    return get_props_tab_screen("MATERIAL", calibration=calibration)


def get_view3d_center_screen():
    win, _, region, _ = find_view3d_context()
    if not (win and region):
        return 960, 500
    return region_to_screen(win, region, region.width * 0.5, region.height * 0.5)


def collect_ui_targets(calibration=None):
    return {
        "WIREFRAME": get_shading_button_screen("WIREFRAME", calibration),
        "SOLID": get_shading_button_screen("SOLID", calibration),
        "MATERIAL": get_shading_button_screen("MATERIAL", calibration),
        "RENDERED": get_shading_button_screen("RENDERED", calibration),
        "PROPS_WORLD": get_props_tab_screen("WORLD", calibration),
        "PROPS_OBJECT": get_props_tab_screen("OBJECT", calibration),
        "PROPS_MODIFIER": get_props_tab_screen("MODIFIER", calibration),
        "PROPS_MATERIAL": get_props_tab_screen("MATERIAL", calibration),
        "VIEW3D_CENTER": get_view3d_center_screen(),
    }


def save_calibration_screenshot(out_path, calibration=None):
    win, _, _, _ = find_view3d_context()
    if not win:
        return None
    base, ext = os.path.splitext(out_path)
    raw_path = f"{base}__raw{ext or '.png'}"
    bpy.ops.screen.screenshot(filepath=raw_path)
    targets = collect_ui_targets(calibration)
    print(f"[CALIBRATE] ui_scale={get_ui_scale():.2f} targets={targets}", flush=True)

    client = get_blender_client_origin()
    if client is not None:
        win_left, win_top, _, _ = client
    else:
        _, sh = get_screen_size()
        win_left = win.x
        win_top = sh - (win.y + win.height)

    img = bpy.data.images.load(raw_path)
    palette = {
        "WIREFRAME": (0.22, 0.74, 0.97, 1.0),
        "SOLID": (0.35, 0.95, 0.55, 1.0),
        "MATERIAL": (0.99, 0.78, 0.22, 1.0),
        "RENDERED": (1.0, 0.30, 0.30, 1.0),
        "PROPS_WORLD": (0.80, 0.55, 1.0, 1.0),
        "PROPS_OBJECT": (0.99, 0.60, 0.20, 1.0),
        "PROPS_MODIFIER": (0.22, 0.85, 0.90, 1.0),
        "PROPS_MATERIAL": (1.0, 0.35, 0.70, 1.0),
        "VIEW3D_CENTER": (1.0, 1.0, 1.0, 1.0),
    }
    w, h = img.size[0], img.size[1]
    if _np is not None:
        buf = _np.empty(w * h * 4, dtype=_np.float32)
        img.pixels.foreach_get(buf)
        px_arr = buf.reshape((h, w, 4))
        for name, pt in targets.items():
            if not pt:
                continue
            sx, sy = pt
            px_c = int(round(sx - win_left))
            py_c = (h - 1) - int(round(sy - win_top))
            col = _np.array(palette.get(name, (1.0, 1.0, 0.0, 1.0)), dtype=_np.float32)
            x0, x1 = max(0, px_c - 9), min(w, px_c + 10)
            y0, y1 = max(0, py_c - 9), min(h, py_c + 10)
            if 0 <= py_c < h and x0 < x1:
                px_arr[py_c, x0:x1, :] = col
            if 0 <= px_c < w and y0 < y1:
                px_arr[y0:y1, px_c, :] = col
            for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                px, py = px_c + dx, py_c + dy
                if 0 <= px < w and 0 <= py < h:
                    px_arr[py, px, :] = (0.0, 0.0, 0.0, 1.0)
        img.pixels.foreach_set(buf)
    else:
        pixels = list(img.pixels)
        for name, pt in targets.items():
            if not pt:
                continue
            sx, sy = pt
            px_c = int(round(sx - win_left))
            py_c = (h - 1) - int(round(sy - win_top))
            r, g, b, a = palette.get(name, (1.0, 1.0, 0.0, 1.0))
            for d in range(-9, 10):
                for px, py in ((px_c + d, py_c), (px_c, py_c + d)):
                    if 0 <= px < w and 0 <= py < h:
                        idx = (py * w + px) * 4
                        pixels[idx:idx + 4] = [r, g, b, a]
            for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                px, py = px_c + dx, py_c + dy
                if 0 <= px < w and 0 <= py < h:
                    idx = (py * w + px) * 4
                    pixels[idx:idx + 4] = [0.0, 0.0, 0.0, 1.0]
        img.pixels.foreach_set(pixels)
    img.filepath_raw = out_path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    try:
        os.remove(raw_path)
    except OSError:
        pass
    print("[CALIBRATE] Saved:", out_path, flush=True)
    return out_path


# ---------------------------------------------------------------------------
# Camera / Viewport helpers
# ---------------------------------------------------------------------------
def configure_viewport_clip(radius):
    """Sesuaikan clip_start & clip_end viewport 3D agar model super kecil (mm) maupun raksasa (CAD/kota) tidak terpotong."""
    _, area, _, _ = find_view3d_context()
    if not area:
        return
    r = max(0.005, float(radius))
    sp = area.spaces[0]
    sp.clip_start = max(0.0005, min(0.05, r * 0.002))
    sp.clip_end = max(1000.0, r * 80.0)


def set_view_orbit(target, yaw_deg, pitch_deg, dist):
    _, area, _, _ = find_view3d_context()
    if not area:
        return
    sp = area.spaces[0]
    rv3d = sp.region_3d
    rv3d.view_perspective = "PERSP"
    rv3d.view_location = Vector(target)
    rv3d.view_distance = dist
    e = Euler((math.radians(pitch_deg), 0.0, math.radians(yaw_deg)), "XYZ")
    rv3d.view_rotation = e.to_quaternion()
    # Pastikan jarak ekstrem (perhiasan mm hingga gedung ratusan meter) bebas clipping di viewport
    min_clip_end = max(1000.0, float(dist) * 25.0)
    if sp.clip_end < min_clip_end:
        sp.clip_end = min_clip_end
    max_clip_start = max(0.0005, min(0.05, float(dist) * 0.004))
    if sp.clip_start > max_clip_start:
        sp.clip_start = max_clip_start


def set_viewport_shading(mode):
    _, area, _, _ = find_view3d_context()
    if not area:
        return
    sp = area.spaces[0]
    sp.shading.type = mode
    if mode == "RENDERED":
        sp.shading.use_scene_lights_render = True
        sp.shading.use_scene_world_render = True
        sp.overlay.show_extras = False
        sp.overlay.show_relationship_lines = False
        sp.overlay.show_floor = False
        sp.overlay.show_axis_x = False
        sp.overlay.show_axis_y = False
        sp.overlay.show_cursor = False
    elif mode == "MATERIAL":
        sp.shading.use_scene_lights = False
        sp.shading.use_scene_world = False
        sp.overlay.show_extras = True
        sp.overlay.show_floor = True
    else:
        sp.overlay.show_extras = True
        sp.overlay.show_floor = True


def set_properties_tab(tab_name="MATERIAL"):
    _, area, _ = find_properties_area()
    if area and hasattr(area.spaces[0], "context"):
        try:
            area.spaces[0].context = tab_name
        except Exception:
            pass


def redraw_all():
    wm = bpy.context.window_manager
    if wm and wm.windows:
        for area in wm.windows[0].screen.areas:
            if area.type in ("VIEW_3D", "PROPERTIES", "OUTLINER"):
                area.tag_redraw()


# ---------------------------------------------------------------------------
# In-Viewport GPU/BLF HUD + Anti-Overflow + Screencast Keys & Mouse
# ---------------------------------------------------------------------------
def _fit_text_ellipsis(font_id, text, max_w):
    if max_w <= 20:
        return ""
    w, _ = blf.dimensions(font_id, text)
    if w <= max_w:
        return text
    lo, hi = 0, len(text)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if blf.dimensions(font_id, text[:mid] + "…")[0] <= max_w:
            lo = mid
        else:
            hi = mid - 1
    return (text[:lo] + "…") if lo > 0 else ""


class ViewportHUD:
    def __init__(self, lang="id"):
        self.lang = str(lang or "id").lower()
        self.step_label = _tr(self.lang, "preparing")
        self.chapter_prefix = ""
        self.desc = _tr(self.lang, "default_desc")
        self.shortcut = _tr(self.lang, "default_shortcut")
        self.progress = 0.0
        self.paused = False
        self.keys = []
        self.mouse_btn = None
        self.ring_pos = None
        self.ring_alpha = 0.0
        self.target_badge = ""
        self.toast_text = ""
        self.toast_until = 0.0
        self.time_label = ""
        self.ripples = []
        self.chapter_card = None
        self.callout = None
        self.show_hud = True
        self.show_screencast = True
        self.show_chapter_cards = True
        self.show_part_callouts = True
        self._handler = None
        self._shader = None

    def _get_shader(self):
        if self._shader is None:
            self._shader = gpu.shader.from_builtin("UNIFORM_COLOR")
        return self._shader

    def install(self):
        if self._handler is None:
            self._handler = bpy.types.SpaceView3D.draw_handler_add(
                self._draw, (), "WINDOW", "POST_PIXEL"
            )

    def remove(self):
        if self._handler is not None:
            try:
                bpy.types.SpaceView3D.draw_handler_remove(self._handler, "WINDOW")
            except Exception:
                pass
            self._handler = None

    def set_chapter(self, idx, total, title):
        self.chapter_prefix = _tr(self.lang, "chapter_fmt", idx=idx, total=total, title=title) if title else ""

    def clear_chapter(self):
        self.chapter_prefix = ""

    def set(self, step_label, desc, shortcut="", progress=0.0, keys=None, mouse_btn=None, target_badge=""):
        self.step_label = step_label
        self.desc = desc
        self.shortcut = shortcut or "ESC = Stop"
        self.progress = max(0.0, min(1.0, progress))
        if keys is not None:
            self.keys = list(keys)
        if mouse_btn is not None or keys is not None:
            self.mouse_btn = mouse_btn
        self.target_badge = target_badge

    def set_ring_3d(self, pt3d, alpha=0.85):
        _, _, p2d = project_3d_to_region(pt3d)
        if p2d is not None:
            self.ring_pos = p2d
            self.ring_alpha = alpha
        else:
            self.ring_pos = None

    def clear_ring(self):
        self.ring_pos = None
        self.ring_alpha = 0.0

    def pulse_click_3d(self, pt3d, duration=0.55):
        _, _, p2d = project_3d_to_region(pt3d)
        if p2d is not None:
            self.ripples.append((p2d[0], p2d[1], time.time(), duration))

    def show_toast(self, text, duration=1.4):
        self.toast_text = str(text)
        self.toast_until = time.time() + max(0.3, float(duration))

    def show_chapter_card(self, idx, total, title, duration=1.70):
        """Tampilkan kartu judul bab sinematik (slide-in & fade-out halus) saat berpindah bab."""
        if not self.show_chapter_cards or not title:
            return
        self.chapter_card = (int(idx), int(total), str(title).strip(), time.time(), max(0.6, float(duration)))

    def set_callout_3d(self, pt3d, text, subtext="", duration=1.75):
        """Tempelkan pin label teknis 3D mengambang dengan leader line mengikuti posisi objek di viewport."""
        if not self.show_part_callouts or not text:
            return
        self.callout = (Vector(pt3d), str(text).strip()[:42], str(subtext or "").strip()[:30], time.time(), max(0.5, float(duration)))

    def clear_callout(self):
        self.callout = None

    def _draw_line(self, pts, color):
        sh = self._get_shader()
        batch = batch_for_shader(sh, "LINE_STRIP", {"pos": pts})
        sh.bind()
        sh.uniform_float("color", color)
        batch.draw(sh)

    def _draw_rect(self, x, y, w, h, color):
        sh = self._get_shader()
        verts = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
        tris = [(0, 1, 2), (0, 2, 3)]
        batch = batch_for_shader(sh, "TRIS", {"pos": verts}, indices=tris)
        sh.bind()
        sh.uniform_float("color", color)
        batch.draw(sh)

    def _draw_rect_outline(self, x, y, w, h, color):
        sh = self._get_shader()
        pts = [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]
        batch = batch_for_shader(sh, "LINE_STRIP", {"pos": pts})
        sh.bind()
        sh.uniform_float("color", color)
        batch.draw(sh)

    def _draw_ring(self, cx, cy, r, color, segments=32):
        sh = self._get_shader()
        for dr in (0.0, 1.5):
            pts = [
                (cx + math.cos(2 * math.pi * i / segments) * (r + dr),
                 cy + math.sin(2 * math.pi * i / segments) * (r + dr))
                for i in range(segments + 1)
            ]
            batch = batch_for_shader(sh, "LINE_STRIP", {"pos": pts})
            sh.bind()
            sh.uniform_float("color", color)
            batch.draw(sh)

    def _measure_screencast_width(self, font_id, ui_s=1.0):
        blf.size(font_id, int(round(13 * ui_s)))
        key_widths = [max(int(round(28 * ui_s)), blf.dimensions(font_id, str(k))[0] + int(round(18 * ui_s))) for k in self.keys]
        keys_total_w = sum(key_widths) + max(0, len(key_widths) - 1) * int(round(6 * ui_s))
        content_w = int(round(54 * ui_s)) + (int(round(10 * ui_s)) + keys_total_w if self.keys else int(round(46 * ui_s)))
        return max(int(round(132 * ui_s)), int(round(28 * ui_s)) + content_w), key_widths

    def _draw_screencast_widget(self, wx, wy, font_id, ui_s=1.0):
        widget_w, key_widths = self._measure_screencast_width(font_id, ui_s=ui_s)
        mouse_area_w = int(round(54 * ui_s))
        pad_x = int(round(14 * ui_s))
        widget_h = int(round(84 * ui_s))

        self._draw_rect(wx, wy, widget_w, widget_h, (0.06, 0.075, 0.10, 0.90))
        self._draw_rect_outline(wx, wy, widget_w, widget_h, (0.28, 0.36, 0.48, 0.55))
        self._draw_rect(wx, wy + widget_h - int(round(2 * ui_s)), widget_w, int(round(2 * ui_s)), (0.98, 0.75, 0.14, 0.55))

        blf.size(font_id, int(round(11 * ui_s)))
        blf.color(font_id, 0.62, 0.70, 0.80, 0.95)
        blf.position(font_id, wx + pad_x, wy + widget_h - int(round(19 * ui_s)), 0)
        blf.draw(font_id, "KEYS / MOUSE")

        mx = wx + pad_x + int(round(4 * ui_s))
        my = wy + int(round(13 * ui_s))
        mw, mh = int(round(34 * ui_s)), int(round(46 * ui_s))
        btn_h = int(round(20 * ui_s))
        l_col = (0.22, 0.74, 0.97, 0.95) if self.mouse_btn == "LMB" else (0.16, 0.21, 0.29, 0.95)
        m_col = (0.99, 0.78, 0.22, 0.95) if self.mouse_btn == "MMB" else (0.16, 0.21, 0.29, 0.95)
        r_col = (0.22, 0.74, 0.97, 0.95) if self.mouse_btn == "RMB" else (0.16, 0.21, 0.29, 0.95)

        b_side = int(round(13 * ui_s))
        b_mid = int(round(6 * ui_s))
        gap = max(1, int(round(1 * ui_s)))
        self._draw_rect(mx, my, mw, mh - btn_h - int(round(2 * ui_s)), (0.12, 0.16, 0.22, 0.95))
        self._draw_rect(mx, my + mh - btn_h, b_side, btn_h, l_col)
        self._draw_rect(mx + b_side + gap, my + mh - btn_h, b_mid, btn_h, m_col)
        self._draw_rect(mx + b_side + b_mid + gap * 2, my + mh - btn_h, mw - (b_side + b_mid + gap * 2), btn_h, r_col)
        self._draw_rect_outline(mx, my, mw, mh, (0.48, 0.56, 0.68, 0.75))

        if not self.keys:
            blf.size(font_id, int(round(12 * ui_s)))
            lbl = self.mouse_btn if self.mouse_btn else "Move"
            blf.color(font_id, 0.85, 0.90, 0.96, 0.95)
            blf.position(font_id, mx + mw + int(round(10 * ui_s)), my + int(round(16 * ui_s)), 0)
            blf.draw(font_id, lbl)
            return widget_w

        kx = wx + pad_x + mouse_area_w + int(round(6 * ui_s))
        ky = wy + int(round(20 * ui_s))
        kh = int(round(32 * ui_s))
        blf.size(font_id, int(round(13 * ui_s)))
        for k, kw in zip(self.keys, key_widths):
            self._draw_rect(kx, ky, kw, kh, (0.14, 0.19, 0.27, 0.98))
            self._draw_rect(kx, ky, kw, int(round(3 * ui_s)), (0.22, 0.74, 0.97, 0.95))
            self._draw_rect_outline(kx, ky, kw, kh, (0.35, 0.45, 0.58, 0.85))
            tw, th = blf.dimensions(font_id, str(k))
            blf.color(font_id, 0.98, 0.99, 1.0, 1.0)
            blf.position(font_id, kx + (kw - tw) * 0.5, ky + (kh - th) * 0.5 + 1, 0)
            blf.draw(font_id, str(k))
            kx += kw + int(round(6 * ui_s))
        return widget_w

    def _draw(self):
        region = bpy.context.region
        if not region:
            return
        now_t = time.time()
        has_toast = bool(self.toast_text and now_t < self.toast_until)
        has_ring = bool(self.ring_pos is not None and self.ring_alpha > 0.01)
        has_card = bool(self.show_chapter_cards and self.chapter_card is not None and (now_t - self.chapter_card[3]) < self.chapter_card[4])
        has_callout = bool(self.show_part_callouts and self.callout is not None and (now_t - self.callout[3]) < self.callout[4])
        if not self.show_hud and not self.show_screencast and not has_toast and not has_ring and not self.ripples and not has_card and not has_callout:
            return
        rw, rh = region.width, region.height
        ui_s = max(1.0, min(2.0, get_ui_scale()))
        bar_w = min(int(round(800 * ui_s)), max(int(round(440 * ui_s)), rw - int(round(160 * ui_s))))
        bar_h = int(round(84 * ui_s))
        bx = (rw - bar_w) * 0.5
        by = int(round(26 * ui_s))
        font_id = 0

        gpu.state.blend_set("ALPHA")

        # 1. Bar HUD utama (skala proporsional 1080p/1440p/4K HiDPI)
        if self.show_hud:
            self._draw_rect(bx, by, bar_w, bar_h, (0.06, 0.075, 0.10, 0.90))
            self._draw_rect_outline(bx, by, bar_w, bar_h, (0.28, 0.36, 0.48, 0.55))
            accent = (0.99, 0.75, 0.14, 0.75) if self.paused else (0.22, 0.74, 0.97, 0.45)
            self._draw_rect(bx, by + bar_h - int(round(2 * ui_s)), bar_w, int(round(2 * ui_s)), accent)

            prog_h = int(round(5 * ui_s))
            self._draw_rect(bx, by, bar_w, prog_h, (0.12, 0.16, 0.22, 0.95))
            if self.progress > 0:
                pcol = (0.99, 0.75, 0.14, 1.0) if self.paused else (0.22, 0.74, 0.97, 1.0)
                self._draw_rect(bx, by, bar_w * self.progress, prog_h, pcol)

            badge_text = _tr(self.lang, "paused_badge") if self.paused else self.shortcut
            blf.size(font_id, int(round(14 * ui_s)))
            sw_txt, _ = blf.dimensions(font_id, badge_text)
            pill_pad = int(round(22 * ui_s))
            pill_w = min(bar_w * 0.45, sw_txt + pill_pad)
            badge_fit = _fit_text_ellipsis(font_id, badge_text, pill_w - pill_pad)
            pill_h = int(round(26 * ui_s))
            px = bx + bar_w - pill_w - int(round(16 * ui_s))
            py = by + bar_h - pill_h - int(round(10 * ui_s))
            self._draw_rect(px, py, pill_w, pill_h, (0.18, 0.14, 0.08, 0.98) if self.paused else (0.14, 0.19, 0.27, 0.98))
            self._draw_rect(px, py, pill_w, int(round(2 * ui_s)), (0.98, 0.75, 0.14, 0.95))

            # Pill timer durasi live (00:42 / 01:52) di sebelah kiri pill shortcut agar kreator OBS/Shorts pas durasi
            left_limit = px
            if self.time_label and bar_w >= int(round(520 * ui_s)):
                blf.size(font_id, int(round(12 * ui_s)))
                tt_w, _ = blf.dimensions(font_id, self.time_label)
                t_pad = int(round(16 * ui_s))
                t_box_w = tt_w + t_pad
                t_x = px - t_box_w - int(round(8 * ui_s))
                if t_x > bx + int(round(200 * ui_s)):
                    self._draw_rect(t_x, py, t_box_w, pill_h, (0.10, 0.14, 0.20, 0.96))
                    self._draw_rect_outline(t_x, py, t_box_w, pill_h, (0.28, 0.36, 0.48, 0.55))
                    blf.color(font_id, 0.78, 0.86, 0.94, 0.96)
                    blf.position(font_id, t_x + int(round(8 * ui_s)), py + int(round(7 * ui_s)), 0)
                    blf.draw(font_id, self.time_label)
                    left_limit = t_x

            # Anti-collision header kiri vs pill timer/kanan
            blf.size(font_id, int(round(14 * ui_s)))
            avail_left = max(80, (left_limit - int(round(14 * ui_s))) - (bx + int(round(18 * ui_s))))
            header_fit = _fit_text_ellipsis(font_id, f"{self.chapter_prefix}{self.step_label}", avail_left)
            blf.color(font_id, 0.49, 0.83, 0.99, 1.0)
            blf.position(font_id, bx + int(round(18 * ui_s)), by + bar_h - int(round(28 * ui_s)), 0)
            blf.draw(font_id, header_fit)

            blf.size(font_id, int(round(14 * ui_s)))
            blf.color(font_id, 0.99, 0.78, 0.22, 1.0)
            blf.position(font_id, px + int(round(11 * ui_s)), py + int(round(7 * ui_s)), 0)
            blf.draw(font_id, badge_fit)

            # Anti-overflow deskripsi utama (auto-shrink font 18 -> 16 -> 15 -> 14 * ui_s lalu elipsis)
            max_desc_w = bar_w - int(round(36 * ui_s))
            chosen_sz = int(round(14 * ui_s))
            for sz in (18, 16, 15, 14):
                sc_sz = int(round(sz * ui_s))
                blf.size(font_id, sc_sz)
                if blf.dimensions(font_id, self.desc)[0] <= max_desc_w:
                    chosen_sz = sc_sz
                    break
            blf.size(font_id, chosen_sz)
            desc_fit = _fit_text_ellipsis(font_id, self.desc, max_desc_w)
            blf.color(font_id, 0.97, 0.98, 0.99, 1.0)
            blf.position(font_id, bx + int(round(18 * ui_s)), by + int(round(20 * ui_s)), 0)
            blf.draw(font_id, desc_fit)

        # 2. Widget Screencast Keys & Mouse (ukur lebar eksak — tetap tampil walau show_hud=False!)
        if self.show_screencast:
            tools_w = 0
            area = getattr(bpy.context, "area", None)
            if area:
                for r in area.regions:
                    if r.type == "TOOLS":
                        tools_w = max(tools_w, int(r.width))
            exact_w, _ = self._measure_screencast_width(font_id, ui_s=ui_s)
            wx = tools_w + int(round(18 * ui_s))
            wy = by if ((not self.show_hud) or bx >= (wx + exact_w + int(round(18 * ui_s)))) else (by + bar_h + int(round(12 * ui_s)))
            self._draw_screencast_widget(wx, wy, font_id, ui_s=ui_s)

        # 3. Callout badge opsional di kanan-atas viewport (HiDPI 4K safe — bebas dari Options & gizmo XYZ!)
        if self.show_hud and self.target_badge:
            blf.size(font_id, int(round(13 * ui_s)))
            tw, _ = blf.dimensions(font_id, self.target_badge)
            bw, bh = tw + int(round(22 * ui_s)), int(round(26 * ui_s))
            tx, ty = rw - bw - int(round(102 * ui_s)), rh - bh - int(round(56 * ui_s))
            is_done_badge = self.target_badge.startswith("✓")
            self._draw_rect(tx, ty, bw, bh, (0.06, 0.095, 0.12, 0.94) if is_done_badge else (0.06, 0.075, 0.10, 0.92))
            self._draw_rect_outline(tx, ty, bw, bh, (0.22, 0.74, 0.97, 0.75) if is_done_badge else (0.28, 0.36, 0.48, 0.55))
            self._draw_rect(tx, ty + bh - int(round(2 * ui_s)), bw, int(round(2 * ui_s)), (0.22, 0.88, 0.65, 0.95) if is_done_badge else (0.98, 0.75, 0.14, 0.95))
            blf.color(font_id, *( (0.45, 0.95, 0.75, 1.0) if is_done_badge else (0.99, 0.85, 0.35, 1.0) ))
            blf.position(font_id, tx + int(round(11 * ui_s)), ty + int(round(7 * ui_s)), 0)
            blf.draw(font_id, self.target_badge)

        # 3b. Toast notifikasi sementara (tengah-atas viewport, tidak menimpa target_badge!)
        if has_toast:
            blf.size(font_id, int(round(14 * ui_s)))
            tw, _ = blf.dimensions(font_id, self.toast_text)
            bw, bh = tw + int(round(26 * ui_s)), int(round(28 * ui_s))
            tx, ty = (rw - bw) * 0.5, rh - bh - int(round(52 * ui_s))
            self._draw_rect(tx, ty, bw, bh, (0.06, 0.075, 0.10, 0.92))
            self._draw_rect_outline(tx, ty, bw, bh, (0.22, 0.74, 0.97, 0.70))
            blf.color(font_id, 0.49, 0.86, 1.0, 1.0)
            blf.position(font_id, tx + int(round(13 * ui_s)), ty + int(round(8 * ui_s)), 0)
            blf.draw(font_id, self.toast_text)

        # 4. Cincin sorot target 3D ganda
        if has_ring:
            self._draw_ring(self.ring_pos[0], self.ring_pos[1], 18, (0.22, 0.74, 0.97, self.ring_alpha))
            self._draw_ring(self.ring_pos[0], self.ring_pos[1], 7, (0.99, 0.78, 0.22, self.ring_alpha))

        # 5. Click ripple pulse animation
        now = time.time()
        alive = []
        for rx, ry, t0, dur in self.ripples:
            p = (now - t0) / max(0.05, dur)
            if p < 1.0:
                alpha = (1.0 - p) * 0.9
                self._draw_ring(rx, ry, 10 + 34 * p, (0.22, 0.74, 0.97, alpha))
                self._draw_ring(rx, ry, 5 + 14 * p, (0.99, 0.78, 0.22, alpha * 0.8))
                alive.append((rx, ry, t0, dur))
        self.ripples = alive

        # 6. Cinematic Chapter Title Card (upper-center motion banner dengan garis aksen animasi)
        if has_card:
            c_idx, c_tot, c_title, c_t0, c_dur = self.chapter_card
            el = now_t - c_t0
            fade_in = min(1.0, el / 0.24)
            fade_out = min(1.0, max(0.0, (c_dur - el) / 0.36))
            ca = ease_out_cubic(fade_in) * fade_out
            slide_dx = (1.0 - ease_out_cubic(fade_in)) * int(round(24 * ui_s))
            chap_tag = (f"CHAPTER {c_idx:02d} / {c_tot:02d}" if self.lang == "en" else f"BAB {c_idx:02d} / {c_tot:02d}")
            blf.size(font_id, int(round(12 * ui_s)))
            tw_tag, _ = blf.dimensions(font_id, chap_tag)
            blf.size(font_id, int(round(20 * ui_s)))
            max_cw = min(int(round(560 * ui_s)), max(int(round(260 * ui_s)), rw - int(round(220 * ui_s))))
            title_fit = _fit_text_ellipsis(font_id, c_title, max_cw - int(round(44 * ui_s)))
            tw_tit, _ = blf.dimensions(font_id, title_fit)
            cw = max(int(round(220 * ui_s)), min(max_cw, max(tw_tag, tw_tit) + int(round(48 * ui_s))))
            ch_h = int(round(62 * ui_s))
            cx_card = (rw - cw) * 0.5 + slide_dx
            cy_card = rh - ch_h - int(round(44 * ui_s))
            if has_toast:
                cy_card -= int(round(38 * ui_s))
            self._draw_rect(cx_card, cy_card, cw, ch_h, (0.045, 0.060, 0.090, 0.88 * ca))
            self._draw_rect_outline(cx_card, cy_card, cw, ch_h, (0.28, 0.52, 0.78, 0.65 * ca))
            bar_prog = min(1.0, el / max(0.35, c_dur * 0.65))
            self._draw_rect(cx_card, cy_card, cw * ease_out_cubic(bar_prog), int(round(3 * ui_s)), (0.22, 0.78, 0.99, 0.95 * ca))
            blf.size(font_id, int(round(11 * ui_s)))
            blf.color(font_id, 0.49, 0.85, 1.0, 0.98 * ca)
            blf.position(font_id, cx_card + int(round(20 * ui_s)), cy_card + ch_h - int(round(22 * ui_s)), 0)
            blf.draw(font_id, chap_tag)
            blf.size(font_id, int(round(19 * ui_s)))
            blf.color(font_id, 0.98, 0.99, 1.0, 1.0 * ca)
            blf.position(font_id, cx_card + int(round(20 * ui_s)), cy_card + int(round(13 * ui_s)), 0)
            blf.draw(font_id, title_fit)

        # 7. Floating 3D Part Callout Pin (leader line + pill menempel presisi pada objek 3D)
        if has_callout:
            co_pt, co_txt, co_sub, co_t0, co_dur = self.callout
            el_c = now_t - co_t0
            co_a = min(1.0, el_c / 0.18) * min(1.0, max(0.0, (co_dur - el_c) / 0.28))
            _, _, p2d_c = project_3d_to_region(co_pt)
            if p2d_c is not None and co_a > 0.02:
                px_c, py_c = p2d_c[0], p2d_c[1]
                if 20 < px_c < rw - 20 and (by + bar_h + 16) < py_c < rh - 24:
                    blf.size(font_id, int(round(13 * ui_s)))
                    w_main, _ = blf.dimensions(font_id, co_txt)
                    w_sub = 0
                    if co_sub:
                        blf.size(font_id, int(round(10 * ui_s)))
                        w_sub, _ = blf.dimensions(font_id, co_sub)
                    pw_c = max(int(round(92 * ui_s)), max(w_main, w_sub) + int(round(22 * ui_s)))
                    ph_c = int(round((38 if co_sub else 24) * ui_s))
                    arm = int(round(28 * ui_s))
                    go_left = (px_c + arm + pw_c + 20 > rw)
                    go_down = (py_c + arm + ph_c + 24 > rh)
                    kx_c = px_c + (-arm if go_left else arm)
                    ky_c = py_c + (-arm if go_down else arm)
                    bx_c = (kx_c - pw_c) if go_left else kx_c
                    by_c = (ky_c - ph_c) if go_down else ky_c
                    # Anchor dot + leader polyline
                    dot_r = max(3, int(round(3.5 * ui_s)))
                    self._draw_rect(px_c - dot_r, py_c - dot_r, dot_r * 2, dot_r * 2, (0.99, 0.78, 0.22, 0.95 * co_a))
                    self._draw_line([(px_c, py_c), (kx_c, ky_c), (bx_c if go_left else (bx_c + pw_c), ky_c)], (0.32, 0.80, 0.99, 0.85 * co_a))
                    self._draw_rect(bx_c, by_c, pw_c, ph_c, (0.055, 0.072, 0.105, 0.86 * co_a))
                    self._draw_rect_outline(bx_c, by_c, pw_c, ph_c, (0.32, 0.80, 0.99, 0.65 * co_a))
                    blf.size(font_id, int(round(13 * ui_s)))
                    blf.color(font_id, 0.97, 0.99, 1.0, 0.98 * co_a)
                    blf.position(font_id, bx_c + int(round(10 * ui_s)), by_c + int(round((18 if co_sub else 7) * ui_s)), 0)
                    blf.draw(font_id, co_txt)
                    if co_sub:
                        blf.size(font_id, int(round(10 * ui_s)))
                        blf.color(font_id, 0.49, 0.84, 0.99, 0.92 * co_a)
                        blf.position(font_id, bx_c + int(round(10 * ui_s)), by_c + int(round(5 * ui_s)), 0)
                        blf.draw(font_id, co_sub)

        gpu.state.blend_set("NONE")


# ---------------------------------------------------------------------------
# Reusable Non-Blocking Demo Director (v0.7.0 — Ultra-Detail Multi-Chapter + i18n)
# ---------------------------------------------------------------------------
class DemoDirector:
    def __init__(self, title="Demo Blender", total_steps=10, script_dir=None, default_speed=1.35, front_axis="-Y", language=None):
        self.title = title
        self.total_steps = max(1, int(total_steps))
        self.front_axis = str(front_axis).strip().upper()
        self.script_dir = script_dir or os.getcwd()
        self.plugin_settings = load_plugin_settings()
        self.opts = parse_cli_options(default_speed=default_speed)
        self.calibration = load_ui_calibration(self.script_dir)
        # Hormati bahasa dari CLI (--lang) > argumen language > settings.json plugin > default "id"
        eff_lang = self.opts.get("lang") or language or self.plugin_settings.get("language") or "id"
        self.lang = str(eff_lang).strip().lower() if str(eff_lang).strip().lower() in ("id", "en") else "id"
        # Hormati speed dari settings.json plugin bila user tidak memberi flag --speed eksplisit di CLI!
        if (not self.opts.get("speed_explicit")) and isinstance(self.plugin_settings.get("speed"), (int, float)):
            self.speed = max(0.3, float(self.plugin_settings["speed"]))
        else:
            self.speed = self.opts["speed"]
        self.auto_quit = self.opts["auto_quit"]
        self.save_shot = self.opts["shot"]
        self.calibrate_out = self.opts["calibrate"]
        self.move_mouse = not self.opts["no_move_mouse"]

        self.hud = ViewportHUD(lang=self.lang)
        feats = self.plugin_settings.get("features") if isinstance(self.plugin_settings.get("features"), dict) else {}
        if "show_hud" in feats:
            self.hud.show_hud = bool(feats["show_hud"])
        if "show_screencast" in feats:
            self.hud.show_screencast = bool(feats["show_screencast"])
        self.hud.show_chapter_cards = bool(feats.get("chapter_cards", True))
        self.hud.show_part_callouts = bool(feats.get("part_callouts", True))
        self.living_camera = bool(feats.get("living_camera", True))
        self.cinema_style = str(self.plugin_settings.get("cinema_style") or "auto").strip().lower()
        self.queue = []
        self._pending_chapter = None
        self.max_step_seen = 0
        self.steps_seen = []
        self.empty_edit_selections = []
        self.cur_idx = -1
        self.cur_start = 0.0
        self.cur_dur = 0.0
        self.cur_tick = None
        self._timeline_elapsed = 0.0
        self._active_phase_dur = 0.0
        self._srt_entries = []
        self._chapter_entries = []
        self.mouse_start = get_cursor_pos()
        self.stopped = False

        # Playback state (SPACE pause/resume, RIGHT skip, UP/DOWN live speed)
        self.paused = False
        self._pause_t0 = 0.0
        self._prev_space = False
        self._prev_right = False
        self._prev_up = False
        self._prev_down = False
        self._speed_mult = 1.0

        # Track viewport orbit state so add_focus_phase glides smoothly from anywhere
        self.cam_state = {
            "target": Vector((0.0, 0.0, 0.35)),
            "yaw": front_yaw_deg(self.front_axis, 36.0),
            "pitch": 68.0,
            "dist": 2.85,
        }

    def set_orbit_state(self, target, yaw, pitch, dist):
        self.cam_state["target"] = Vector(target)
        self.cam_state["yaw"] = float(yaw)
        self.cam_state["pitch"] = float(pitch)
        self.cam_state["dist"] = float(dist)
        set_view_orbit(target, yaw_deg=yaw, pitch_deg=pitch, dist=dist)

    def _begin_living_drift(self, yaw_span=4.2, pitch_span=0.8):
        if not self.living_camera:
            return None
        return (
            self.cam_state["target"].copy(),
            float(self.cam_state["yaw"]),
            float(self.cam_state["pitch"]),
            float(self.cam_state["dist"]),
            float(yaw_span),
            float(pitch_span),
        )

    def _tick_living_drift(self, snap, t):
        if snap is None or not self.living_camera:
            return
        tgt, y0, p0, d0, y_span, p_span = snap
        e = ease_in_out(t)
        yv = y0 + y_span * e
        pv = max(24.0, min(83.0, p0 + p_span * math.sin(math.pi * e)))
        self.set_orbit_state(tgt, yv, pv, d0)

    def shading_btn(self, mode):
        return get_shading_button_screen(mode, self.calibration)

    def props_tab_btn(self, tab_name="MATERIAL"):
        return get_props_tab_screen(tab_name, self.calibration)

    def move_cursor(self, x, y):
        if self.move_mouse:
            set_cursor_pos(x, y)

    def move_cursor_smooth(self, target_xy, factor=0.28, max_step=48.0):
        """Gerakkan kursor mulus dengan batas kecepatan & perlambatan eksponensial (anti-teleport sejati!)."""
        if not self.move_mouse or target_xy is None:
            return
        cx, cy = get_cursor_pos()
        dx = target_xy[0] - cx
        dy = target_xy[1] - cy
        dist = math.hypot(dx, dy)
        if dist < 1.5:
            set_cursor_pos(target_xy[0], target_xy[1])
            return
        step = min(dist, max_step, max(4.0, dist * factor))
        ratio = step / dist
        set_cursor_pos(cx + dx * ratio, cy + dy * ratio)

    def move_mouse_toward(self, target_xy, t, arc=16.0):
        if not self.move_mouse or target_xy is None:
            return
        x0, y0 = self.mouse_start
        x1, y1 = target_xy
        e = ease_in_out(t)
        bend = math.sin(math.pi * e) * min(arc, math.hypot(x1 - x0, y1 - y0) * 0.06)
        set_cursor_pos(x0 + (x1 - x0) * e, y0 + (y1 - y0) * e - bend)

    def log_coords(self):
        win, _, _, hdr = find_view3d_context()
        if win and hdr:
            targets = collect_ui_targets(self.calibration)
            print(
                f"[UI] core=v{CORE_VERSION} ui_scale={get_ui_scale():.2f} "
                f"win=({win.x},{win.y},{win.width}x{win.height}) "
                f"hdr=({hdr.x},{hdr.y},{hdr.width}x{hdr.height}) "
                f"mat_btn={targets['MATERIAL']} ren_btn={targets['RENDERED']} "
                f"props_mat={targets['PROPS_MATERIAL']}",
                flush=True,
            )

    def add_chapter(self, chapter_idx, chapter_total, title):
        """Tempelkan label bab ke fase berikutnya (tanpa fase stub 0.05s yang mengganggu tombol Skip)."""
        self._pending_chapter = (chapter_idx, chapter_total, title)

    def begin_step(self, idx, desc, shortcut="", keys=(), mouse_btn=None, target_badge=""):
        i_val = int(idx)
        self.max_step_seen = max(self.max_step_seen, i_val)
        self.steps_seen.append(i_val)
        t0 = float(self._timeline_elapsed)
        dur = max(0.15, float(self._active_phase_dur or 1.5))
        self._srt_entries.append({
            "idx": i_val,
            "start": t0,
            "end": t0 + dur,
            "desc": str(desc),
            "shortcut": str(shortcut or ""),
        })
        self.hud.set(
            _tr(self.lang, "step_fmt", idx=idx, total=self.total_steps),
            desc,
            shortcut,
            idx / self.total_steps,
            keys=keys,
            mouse_btn=mouse_btn,
            target_badge=target_badge,
        )
        print(f"[{idx}/{self.total_steps}] {desc}  [{shortcut}]", flush=True)

    def add_phase(self, dur, on_start=None, on_tick=None, scale_by_speed=True):
        chap = self._pending_chapter
        self._pending_chapter = None
        if chap is not None:
            orig_start = on_start

            def _wrapped_start(c=chap, fn=orig_start):
                self._chapter_entries.append({
                    "start": float(self._timeline_elapsed),
                    "idx": c[0],
                    "total": c[1],
                    "title": str(c[2]),
                })
                self.hud.set_chapter(c[0], c[1], c[2])
                self.hud.show_chapter_card(c[0], c[1], c[2], duration=1.70)
                if fn:
                    fn()

            on_start = _wrapped_start
        actual = (dur / self.speed) if scale_by_speed else dur
        self.queue.append((max(0.05, actual), on_start, on_tick, bool(scale_by_speed)))

    def add_countdown(self, seconds=3, target=(0.0, 0.0, 0.35), yaw=None, pitch=68.0, dist=2.85):
        eff_yaw = front_yaw_deg(self.front_axis, 36.0) if yaw is None else float(yaw)
        for sec in range(seconds, 0, -1):
            def _start(s=sec):
                self.hud.clear_chapter()
                self.hud.set(
                    _tr(self.lang, "countdown_lbl"),
                    _tr(self.lang, "countdown_desc", title=self.title, s=s),
                    f"{s}",
                    0.0,
                    keys=(),
                    mouse_btn=None,
                )
                maximize_blender_window()
                if s == seconds:
                    dismiss_splash(move_mouse=self.move_mouse)
                self.set_orbit_state(target, eff_yaw, pitch, dist)
                if s == 1:
                    self.log_coords()
            self.add_phase(1.0, on_start=_start, scale_by_speed=False)

    def add_intro_clear_scene(self, step1=1, step2=2, next_orbit=None, dur1=1.8, dur2=1.3):
        """Helper standar anti-boilerplate: pilih kubus default (LMB + ripple 1x) -> hapus (X -> Delete)."""
        state = {"cube": None, "clicked": False}

        def s1_start():
            state["cube"] = bpy.data.objects.get("Cube")
            state["clicked"] = False
            self.begin_step(step1, _tr(self.lang, "intro1_desc"), _tr(self.lang, "intro1_sc"), keys=(), mouse_btn="LMB")
            bpy.ops.object.select_all(action="DESELECT")
            self.mouse_start = get_cursor_pos()

        def s1_tick(t):
            cube = state["cube"]
            pt = cube.location if (cube and cube.name in bpy.data.objects) else Vector((0.0, 0.0, 0.0))
            self.move_mouse_toward(project_3d_to_screen(pt), t)
            self.hud.set_ring_3d(pt, alpha=0.9)
            if t >= 0.90 and not state["clicked"] and cube and cube.name in bpy.data.objects:
                select_only([cube])
                self.hud.pulse_click_3d(pt)
                state["clicked"] = True

        def s2_start():
            self.begin_step(step2, _tr(self.lang, "intro2_desc"), _tr(self.lang, "intro2_sc"), keys=["X"], mouse_btn=None)
            for nm in ("Cube", "Camera", "Light"):
                o = bpy.data.objects.get(nm)
                if o:
                    bpy.data.objects.remove(o, do_unlink=True)
            self.hud.clear_ring()
            if next_orbit is not None:
                tgt, yv, pv, dv = next_orbit
                self.set_orbit_state(tgt, yv, pv, dv)

        self.add_phase(dur1, s1_start, s1_tick)
        self.add_phase(dur2, s2_start)

    def add_camera_glide(self, target=None, yaw=None, pitch=None, dist=None, focus_targets=None, margin=1.65, dur=1.1):
        """Geser/zoom kamera secara sinematik & mulus di antara langkah TANPA memakan nomor langkah."""
        state = {}

        def _start():
            exit_edit_mode()
            self.hud.clear_ring()
            self.hud.target_badge = ""
            state["t0"] = self.cam_state["target"].copy()
            state["y0"] = self.cam_state["yaw"]
            state["p0"] = self.cam_state["pitch"]
            state["d0"] = self.cam_state["dist"]
            if focus_targets is not None:
                b = compute_bounds(focus_targets, include_hidden=True)
                state["t1"] = b["center"]
                state["d1"] = recommended_orbit_distance(b["radius"], margin=margin) if dist is None else float(dist)
            else:
                state["t1"] = Vector(target) if target is not None else state["t0"].copy()
                state["d1"] = state["d0"] if dist is None else float(dist)
            state["y1"] = state["y0"] if yaw is None else shortest_yaw_target(state["y0"], yaw)
            state["p1"] = state["p0"] if pitch is None else float(pitch)

        def _tick(t):
            e = ease_in_out(t)
            self.set_orbit_state(
                state["t0"].lerp(state["t1"], e),
                state["y0"] + (state["y1"] - state["y0"]) * e,
                state["p0"] + (state["p1"] - state["p0"]) * e,
                state["d0"] + (state["d1"] - state["d0"]) * e,
            )

        self.add_phase(dur, _start, _tick)

    def add_focus_phase(self, idx, desc, targets, yaw=None, pitch=None, margin=1.65, dur=1.8, shortcut="Numpad . / Focus"):
        state = {}

        def _start():
            exit_edit_mode()
            self.begin_step(idx, desc, shortcut, keys=["Num ."], mouse_btn="MMB")
            self.hud.clear_ring()
            b = compute_bounds(targets, include_hidden=True)
            state["t0"] = self.cam_state["target"].copy()
            state["t1"] = b["center"]
            state["y0"] = self.cam_state["yaw"]
            state["y1"] = state["y0"] if yaw is None else shortest_yaw_target(state["y0"], yaw)
            state["p0"] = self.cam_state["pitch"]
            state["p1"] = self.cam_state["pitch"] if pitch is None else float(pitch)
            state["d0"] = self.cam_state["dist"]
            state["d1"] = recommended_orbit_distance(b["radius"], margin=margin)
            self.mouse_start = get_cursor_pos()

        def _tick(t):
            e = ease_in_out(t)
            tgt = state["t0"].lerp(state["t1"], e)
            yv = state["y0"] + (state["y1"] - state["y0"]) * e
            pv = state["p0"] + (state["p1"] - state["p0"]) * e
            dv = state["d0"] + (state["d1"] - state["d0"]) * e
            self.set_orbit_state(tgt, yv, pv, dv)
            cx, cy = get_view3d_center_screen()
            self.move_mouse_toward((cx - 60 + 120 * e, cy), t, arc=0)

        self.add_phase(dur, _start, _tick)

    def add_scale_reveal_phase(self, objs_fn, idx, desc, shortcut="Shift+A", dur=2.0, keys=("Shift", "A"), mouse_btn="LMB", start_scale=(0.05, 0.05, 0.05), scale_from_center=True, stagger=0.0, click_each=False):
        """Scale pop halus — aman untuk origin=(0,0,0), rotasi Euler/Quaternion, scale negatif/mini, Parent-Child, & stagger click_each!"""
        state = {}

        def _signed_start(s_val, target_val):
            mag = max(1e-4, abs(float(s_val)))
            if abs(target_val) < 1e-6:
                return mag
            eff = min(mag, abs(target_val) * 0.25) if abs(target_val) < mag else mag
            return math.copysign(eff, target_val)

        def _apply_scale_pose(o, sc0, loc0, piv_local, rot_m, rot_inv, sx, sy, sz):
            o.scale = Vector((sx, sy, sz))
            if scale_from_center:
                rx = sx / sc0.x if abs(sc0.x) > 1e-6 else 1.0
                ry = sy / sc0.y if abs(sc0.y) > 1e-6 else 1.0
                rz = sz / sc0.z if abs(sc0.z) > 1e-6 else 1.0
                dl = rot_inv @ (loc0 - piv_local)
                dl_scaled = Vector((dl.x * rx, dl.y * ry, dl.z * rz))
                o.location = piv_local + (rot_m @ dl_scaled)

        def _start():
            exit_edit_mode()
            self.begin_step(idx, desc, shortcut, keys=keys, mouse_btn=mouse_btn)
            objs = _iter_target_objects(objs_fn)
            state["objs"] = objs
            if not objs:
                return
            state["orig_scale"] = [o.scale.copy() for o in objs]
            state["start_scales"] = [
                Vector((
                    _signed_start(start_scale[0], sc0.x),
                    _signed_start(start_scale[1], sc0.y),
                    _signed_start(start_scale[2], sc0.z),
                ))
                for sc0 in state["orig_scale"]
            ]
            bpy.context.view_layer.update()
            state["orig_loc"] = [o.location.copy() for o in objs]
            state["pivots_world"] = [compute_bounds([o], include_hidden=True)["center"] for o in objs]
            state["pivots_local"] = [
                (ps.inverted_safe() @ pw) if (ps := _object_parent_space(o)) is not None else pw.copy()
                for o, pw in zip(objs, state["pivots_world"])
            ]
            state["rot_m"] = [o.matrix_basis.to_quaternion().to_matrix() for o in objs]
            state["rot_inv"] = [m.inverted() for m in state["rot_m"]]
            state["pulsed"] = [False] * len(objs)
            for i, (o, sc0, st0, loc0, piv_l, rm, rinv) in enumerate(zip(objs, state["orig_scale"], state["start_scales"], state["orig_loc"], state["pivots_local"], state["rot_m"], state["rot_inv"])):
                hide_initially = bool(stagger > 0.0 and len(objs) > 1 and i > 0)
                o.hide_viewport = hide_initially
                o.hide_render = hide_initially
                _apply_scale_pose(o, sc0, loc0, piv_l, rm, rinv, st0.x, st0.y, st0.z)
            select_only(objs)
            state["center"] = compute_bounds(objs, include_hidden=True)["center"]
            state["cam_drift"] = self._begin_living_drift(yaw_span=3.8, pitch_span=0.7)
            if objs:
                lead_lbl = objs[0].name.replace("_", " ")
                sub_lbl = f"+{len(objs) - 1} parts" if len(objs) > 1 else ("Scale Reveal" if self.lang == "en" else "Rakit Scale")
                self.hud.set_callout_3d(state["pivots_world"][0], lead_lbl, sub_lbl, duration=max(1.2, dur * 0.92))
            self.mouse_start = get_cursor_pos()

        def _tick(t):
            objs = state.get("objs", [])
            if not objs:
                return
            self._tick_living_drift(state.get("cam_drift"), t)
            n = len(objs)
            active_pt = state["center"]
            for i, (o, sc0, st0, loc0, piv_w, piv_l, rm, rinv) in enumerate(zip(objs, state["orig_scale"], state["start_scales"], state["orig_loc"], state["pivots_world"], state["pivots_local"], state["rot_m"], state["rot_inv"])):
                lt = stagger_t(t, i, n, stagger)
                if stagger > 0.0 and n > 1 and lt <= 0.0 and t < 1.0:
                    o.hide_viewport = True
                    o.hide_render = True
                    continue
                o.hide_viewport = False
                o.hide_render = False
                e = max(0.02, ease_out_back(lt))
                sx = st0.x + (sc0.x - st0.x) * e
                sy = st0.y + (sc0.y - st0.y) * e
                sz = st0.z + (sc0.z - st0.z) * e
                _apply_scale_pose(o, sc0, loc0, piv_l, rm, rinv, sx, sy, sz)
                if 0.0 < lt < 1.0:
                    active_pt = piv_w
                if click_each and lt >= 0.96 and not state["pulsed"][i]:
                    self.hud.pulse_click_3d(piv_w)
                    state["pulsed"][i] = True
            sp = project_3d_to_screen(active_pt)
            if stagger > 0.0 and n > 1:
                self.move_cursor_smooth(sp, factor=0.28, max_step=48.0)
            else:
                self.move_mouse_toward(sp, t)
            self.hud.set_ring_3d(active_pt, alpha=0.85 * (1.0 - 0.5 * t))
            if t >= 1.0:
                for o, sc0, loc0 in zip(objs, state["orig_scale"], state["orig_loc"]):
                    o.hide_viewport = False
                    o.hide_render = False
                    o.scale = sc0
                    o.location = loc0
                if not click_each:
                    self.hud.pulse_click_3d(state["center"])
                self.hud.clear_ring()

        self.add_phase(dur, _start, _tick)

    def add_slide_assembly_phase(self, objs_fn, idx, desc, shortcut="G → Snap Pasang", slide_offset=(0.0, 0.0, 0.25), dur=2.0, keys=("G",), mouse_btn="LMB", stagger=0.0, click_each=False, per_obj_offsets=None):
        """Efek rakit mekanis (exploded-view slide-in + simetri kiri/kanan per_obj_offsets!), aman untuk Parent-Child, anti-teleport, & ripple click_each!"""
        state = {}

        def _start():
            exit_edit_mode()
            self.begin_step(idx, desc, shortcut, keys=keys, mouse_btn=mouse_btn)
            objs = _iter_target_objects(objs_fn)
            state["objs"] = objs
            if not objs:
                return
            bpy.context.view_layer.update()
            state["dst"] = [o.location.copy() for o in objs]
            def_off = Vector(slide_offset)
            offs_local = []
            for oi, o in enumerate(objs):
                if isinstance(per_obj_offsets, dict) and o in per_obj_offsets:
                    off_w = Vector(per_obj_offsets[o])
                elif isinstance(per_obj_offsets, dict) and o.name in per_obj_offsets:
                    off_w = Vector(per_obj_offsets[o.name])
                elif isinstance(per_obj_offsets, (list, tuple)) and oi < len(per_obj_offsets):
                    off_w = Vector(per_obj_offsets[oi])
                else:
                    off_w = def_off.copy()
                ps = _object_parent_space(o)
                offs_local.append((ps.to_3x3().inverted_safe() @ off_w) if ps is not None else off_w)
            state["offs"] = offs_local
            state["pulsed"] = [False] * len(objs)
            dst_center0 = compute_bounds([objs[0]], include_hidden=True)["center"]
            for i, (o, dst, off_l) in enumerate(zip(objs, state["dst"], state["offs"])):
                hide_initially = bool(stagger > 0.0 and len(objs) > 1 and i > 0)
                o.hide_viewport = hide_initially
                o.hide_render = hide_initially
                o.location = dst + off_l
            select_only(objs)
            state["cam_drift"] = self._begin_living_drift(yaw_span=4.2, pitch_span=0.8)
            lead_lbl = objs[0].name.replace("_", " ")
            sub_lbl = (f"Exploded ×{len(objs)}" if len(objs) > 1 else ("Snap Assembly" if self.lang == "en" else "Rakit Presisi"))
            self.hud.set_callout_3d(dst_center0, lead_lbl, sub_lbl, duration=max(1.2, dur * 0.92))
            self.mouse_start = get_cursor_pos()

        def _tick(t):
            objs = state.get("objs", [])
            if not objs:
                return
            self._tick_living_drift(state.get("cam_drift"), t)
            n = len(objs)
            lead = objs[0]
            for i, (o, dst, off_l) in enumerate(zip(objs, state["dst"], state["offs"])):
                lt = stagger_t(t, i, n, stagger)
                if stagger > 0.0 and n > 1 and lt <= 0.0 and t < 1.0:
                    o.hide_viewport = True
                    o.hide_render = True
                    continue
                o.hide_viewport = False
                o.hide_render = False
                e = ease_out_cubic(lt)
                o.location = dst + off_l * (1.0 - e)
                if 0.0 < lt < 1.0:
                    lead = o
                if click_each and lt >= 0.96 and not state["pulsed"][i]:
                    self.hud.pulse_click_3d(compute_bounds([o], include_hidden=True)["center"])
                    state["pulsed"][i] = True
            pt = compute_bounds([lead], include_hidden=True)["center"]
            sp = project_3d_to_screen(pt)
            if sp:
                if stagger > 0.0 and n > 1:
                    self.move_cursor_smooth(sp, factor=0.28, max_step=48.0)
                elif t < 0.25:
                    self.move_mouse_toward(sp, t / 0.25, arc=10.0)
                else:
                    self.move_cursor(sp[0], sp[1])
            self.hud.set_ring_3d(pt, alpha=0.85 * (1.0 - 0.4 * t))
            if t >= 1.0:
                for o, dst in zip(objs, state["dst"]):
                    o.hide_viewport = False
                    o.hide_render = False
                    o.location = dst
                if not click_each:
                    self.hud.pulse_click_3d(pt)
                self.hud.clear_ring()

        self.add_phase(dur, _start, _tick)

    def add_mesh_build_phase(self, objs_fn, idx, desc, shortcut="Mesh Build", dur=2.0, keys=("Shift", "A", "E"), mouse_btn="LMB"):
        """Bangun poligon mesh secara bertahap (face-by-face via modifier DemoBuild, bersih otomatis & aman untuk non-MESH!)."""
        state = {"objs": [], "other_objs": [], "other_scales": [], "curve_ranges": {}, "p0": Vector((0, 0, 0)), "p1": Vector((0, 0, 0))}

        def _start():
            exit_edit_mode()
            self.begin_step(idx, desc, shortcut, keys=keys, mouse_btn=mouse_btn)
            all_objs = _iter_target_objects(objs_fn)
            mesh_objs = [o for o in all_objs if o.type == "MESH"]
            other_objs = [o for o in all_objs if o.type != "MESH"]
            state["objs"] = mesh_objs
            state["other_objs"] = other_objs
            state["other_scales"] = [o.scale.copy() for o in other_objs]
            state["curve_ranges"] = {}
            if not all_objs:
                return
            for o in mesh_objs:
                o.hide_viewport = False
                o.hide_render = False
                mod = o.modifiers.get("DemoBuild") or o.modifiers.new("DemoBuild", "BUILD")
                mod.frame_start = 1.0
                mod.frame_duration = 100.0
            # Snapshot rentang bevel_factor asli semua CURVE terlebih dahulu sebelum menciutkan (aman untuk datablock bersama!)
            orig_curve_ranges = {}
            for o in other_objs:
                if o.type == "CURVE" and o.data is not None:
                    c_start = float(getattr(o.data, "bevel_factor_start", 0.0))
                    c_end = float(getattr(o.data, "bevel_factor_end", 1.0))
                    if c_end <= c_start + 1e-4:
                        c_start, c_end = 0.0, 1.0
                    orig_curve_ranges[o.name] = (c_start, c_end)
            for o, sc0 in zip(other_objs, state["other_scales"]):
                o.hide_viewport = False
                o.hide_render = False
                if o.type == "CURVE":
                    if o.data is not None and o.data.users > 1:
                        obj_slots = [(idx_s, s.material) for idx_s, s in enumerate(o.material_slots) if s.link == "OBJECT"]
                        o.data = o.data.copy()
                        for idx_s, mat in obj_slots:
                            if idx_s < len(o.material_slots):
                                o.material_slots[idx_s].link = "OBJECT"
                                o.material_slots[idx_s].material = mat
                    c_start, c_end = orig_curve_ranges.get(o.name, (0.0, 1.0))
                    state["curve_ranges"][o.name] = (c_start, c_end)
                    o["_demo_curve_target_end"] = c_end
                    o.data.bevel_factor_start = c_start
                    o.data.bevel_factor_end = c_start + max(0.01 * (c_end - c_start), 0.005)
                else:
                    o.scale = sc0 * 0.05
            if mesh_objs:
                bpy.context.scene.frame_set(1)
            select_only(all_objs)
            b = compute_bounds(all_objs, include_hidden=True)
            state["p0"] = b["min"].copy()
            state["p1"] = b["max"].copy()
            state["cam_drift"] = self._begin_living_drift(yaw_span=5.5, pitch_span=1.0)
            self.hud.set_callout_3d(b["center"], all_objs[0].name.replace("_", " "), "Mesh Build", duration=max(1.4, dur * 0.92))
            self.mouse_start = get_cursor_pos()

        def _tick(t):
            mesh_objs = state["objs"]
            other_objs = state["other_objs"]
            if not mesh_objs and not other_objs:
                return
            self._tick_living_drift(state.get("cam_drift"), t)
            e = ease_in_out(t)
            if mesh_objs:
                bpy.context.scene.frame_set(int(max(1, min(101, 1 + e * 100))))
            for o, sc0 in zip(other_objs, state["other_scales"]):
                if o.type == "CURVE":
                    c_start, c_end = state["curve_ranges"].get(o.name, (0.0, 1.0))
                    span_c = c_end - c_start
                    o.data.bevel_factor_end = c_start + max(0.01 * span_c, span_c * e)
                else:
                    o.scale = sc0 * max(0.05, ease_out_back(t))
            p3 = state["p0"].lerp(state["p1"], e)
            sp = project_3d_to_screen(p3)
            if sp:
                if t < 0.20:
                    self.move_mouse_toward(sp, t / 0.20, arc=10.0)
                else:
                    self.move_cursor_smooth(sp, factor=0.30, max_step=52.0)
            self.hud.set_ring_3d(p3, alpha=0.85 * (1.0 - 0.4 * t))
            if t >= 1.0:
                for o in mesh_objs:
                    mod = o.modifiers.get("DemoBuild")
                    if mod:
                        o.modifiers.remove(mod)
                for o, sc0 in zip(other_objs, state["other_scales"]):
                    o.hide_viewport = False
                    o.hide_render = False
                    if o.type == "CURVE":
                        c_start, c_end = state["curve_ranges"].get(o.name, (0.0, 1.0))
                        o.data.bevel_factor_start = c_start
                        o.data.bevel_factor_end = c_end
                    else:
                        o.scale = sc0
                if mesh_objs:
                    bpy.context.scene.frame_set(1)
                self.hud.pulse_click_3d(state["p0"].lerp(state["p1"], 0.5))
                self.hud.clear_ring()

        self.add_phase(dur, _start, _tick)

    def add_ui_action_phase(self, idx, desc, ui_target="PROPS_MODIFIER", on_click=None, dur=1.8, shortcut="UI Click", keys=(), mouse_btn="LMB", badge_label=None):
        """Gerakkan kursor presisi ke tombol UI Blender (Shading/Properties), jalankan aksi klik & konfirmasi badge!"""
        state = {"done": False}
        key_u = str(ui_target).upper()
        lbl = badge_label or key_u.replace("PROPS_", "").title()

        def _target_xy():
            if key_u in ("WIREFRAME", "SOLID", "MATERIAL", "RENDERED"):
                return self.shading_btn(key_u)
            if key_u.startswith("PROPS_"):
                return self.props_tab_btn(key_u[6:])
            return get_view3d_center_screen()

        def _start():
            exit_edit_mode()
            self.begin_step(idx, desc, shortcut, keys=keys, mouse_btn=mouse_btn, target_badge=f"↗ {lbl}")
            self.hud.clear_ring()
            if key_u.startswith("PROPS_"):
                set_properties_tab(key_u[6:])
            self.mouse_start = get_cursor_pos()

        def _tick(t):
            self.move_mouse_toward(_target_xy(), min(1.0, t * 1.25))
            if t >= 0.72 and not state["done"]:
                if key_u in ("WIREFRAME", "SOLID", "MATERIAL", "RENDERED"):
                    set_viewport_shading(key_u)
                if on_click:
                    on_click()
                self.hud.target_badge = f"✓ {lbl}"
                state["done"] = True

        self.add_phase(dur, _start, _tick)

    def add_studio_stage_phase(self, idx, desc, col_model, col_studio, stage="floor", mat_floor_fn=None, dur=1.8, shortcut="Shift+A → Studio", keys=("Shift", "A"), front_axis=None, mood=None):
        """Pasang komponen studio satu per satu ('floor', 'key', 'fill', 'rim', 'camera') lengkap dengan animasi dimmer lampu & reveal cyclorama!"""
        state = {"created": [], "pt": Vector((0, 0, 0)), "light_targets": [], "floor_obj": None, "floor_scale0": None}
        eff_front = self.front_axis if front_axis is None else str(front_axis).strip().upper()
        st = str(stage).lower()

        def _start():
            exit_edit_mode()
            self.begin_step(idx, desc, shortcut, keys=keys, mouse_btn="LMB")
            mat_floor = mat_floor_fn() if callable(mat_floor_fn) else mat_floor_fn
            created, b = setup_studio_stage(col_model, col_studio, stage=st, mat_floor=mat_floor, front_axis=eff_front, mood=mood)
            state["created"] = created
            state["light_targets"] = []
            state["floor_obj"] = None
            state["floor_scale0"] = None
            if created:
                select_only(created)
                if st == "floor":
                    fl = created[0]
                    state["floor_obj"] = fl
                    state["floor_scale0"] = fl.scale.copy()
                    fl.scale = state["floor_scale0"] * 0.25
                    state["pt"] = Vector((b["center"].x, b["center"].y, 0.02))
                else:
                    for obj_c in created:
                        if obj_c.type == "LIGHT" and getattr(obj_c, "data", None) is not None:
                            tgt_e = float(obj_c.data.energy)
                            state["light_targets"].append((obj_c, tgt_e))
                            obj_c.data.energy = tgt_e * 0.04
                    state["pt"] = created[0].location.copy()
                self.hud.set_callout_3d(state["pt"], created[0].name.replace("_", " "), "Studio Lighting" if st != "floor" else "Infinity Cyclorama", duration=max(1.2, dur * 0.90))
            else:
                state["pt"] = b["center"].copy()
            state["cam_drift"] = self._begin_living_drift(yaw_span=4.0, pitch_span=0.6)
            self.mouse_start = get_cursor_pos()

        def _tick(t):
            self._tick_living_drift(state.get("cam_drift"), t)
            e = ease_in_out(t)
            if state["floor_obj"] is not None and state["floor_scale0"] is not None:
                sc_m = 0.25 + 0.75 * ease_out_cubic(t)
                state["floor_obj"].scale = state["floor_scale0"] * sc_m
            for l_obj, tgt_e in state["light_targets"]:
                if l_obj.name in bpy.data.objects and getattr(l_obj, "data", None) is not None:
                    l_obj.data.energy = tgt_e * (0.04 + 0.96 * e)
            sp = project_3d_to_screen(state["pt"])
            if sp:
                self.move_mouse_toward(sp, min(1.0, t * 1.25))
            self.hud.set_ring_3d(state["pt"], alpha=0.85 * (1.0 - 0.4 * t))
            if t >= 1.0:
                if state["floor_obj"] is not None and state["floor_scale0"] is not None:
                    state["floor_obj"].scale = state["floor_scale0"]
                for l_obj, tgt_e in state["light_targets"]:
                    if l_obj.name in bpy.data.objects and getattr(l_obj, "data", None) is not None:
                        l_obj.data.energy = tgt_e
                self.hud.pulse_click_3d(state["pt"])
                self.hud.clear_ring()

        self.add_phase(dur, _start, _tick)

    def add_modifier_ramp_phase(self, obj_fn, mod_name, prop_name, v0, v1, idx, desc, shortcut="Modifier", dur=2.2, keys=("Ctrl", "B"), mouse_btn="LMB", is_int=False, sweep_pts=None, focus_props_tab="MODIFIER"):
        state = {}

        def _start():
            exit_edit_mode()
            self.begin_step(idx, desc, shortcut, keys=keys, mouse_btn=mouse_btn)
            obj = obj_fn() if callable(obj_fn) else obj_fn
            state["obj"] = obj
            state["mod"] = None
            if obj is None:
                return
            obj.hide_viewport = False
            obj.hide_render = False
            select_only([obj])
            if focus_props_tab:
                set_properties_tab(focus_props_tab)
            state["mod"] = obj.modifiers.get(mod_name)
            if state["mod"] is not None:
                setattr(state["mod"], prop_name, int(round(v0)) if is_int else v0)
            state["cam_drift"] = self._begin_living_drift(yaw_span=4.0, pitch_span=0.7)
            self.hud.set_callout_3d(compute_bounds([obj], include_hidden=True)["center"], obj.name.replace("_", " "), f"Modifier: {mod_name}", duration=max(1.3, dur * 0.92))
            self.mouse_start = get_cursor_pos()

        def _tick(t):
            if state.get("obj") is None:
                return
            self._tick_living_drift(state.get("cam_drift"), t)
            e = ease_in_out(t)
            mod = state.get("mod")
            if mod is not None:
                val = v0 + (v1 - v0) * e
                setattr(mod, prop_name, int(round(val)) if is_int else val)
            if sweep_pts and len(sweep_pts) >= 2:
                if t < 0.20:
                    p3 = Vector(sweep_pts[0])
                    self.move_mouse_toward(project_3d_to_screen(p3), t / 0.20, arc=10.0)
                else:
                    p3 = _sample_polyline(sweep_pts, ease_in_out((t - 0.20) / 0.80))
                    sp = project_3d_to_screen(p3)
                    if sp:
                        self.move_cursor(sp[0], sp[1])
                self.hud.set_ring_3d(p3, alpha=0.85)
            elif focus_props_tab:
                self.move_mouse_toward(self.props_tab_btn(focus_props_tab), min(1.0, t * 1.3))
            if t >= 1.0:
                self.hud.clear_ring()

        self.add_phase(dur, _start, _tick)

    def add_boolean_cut_phase(self, target_fn, cutter_fn, idx, desc, shortcut="Boolean Cut", operation="DIFFERENCE", solver="EXACT", dur=2.4, keys=("Ctrl", "-"), mouse_btn="LMB"):
        """Dukung 1 cutter atau banyak cutter sekaligus (glide mulus + click ripple per lubang!)."""
        state = {"applied": [], "cutters": [], "centers": [], "last_i": -1}

        def _start():
            exit_edit_mode()
            self.begin_step(idx, desc, shortcut, keys=keys, mouse_btn=mouse_btn)
            target = target_fn() if callable(target_fn) else target_fn
            cutters = _iter_target_objects(cutter_fn)
            state["target"] = target
            state["cutters"] = cutters
            state["applied"] = [False] * len(cutters)
            state["centers"] = []
            state["last_i"] = -1
            for c in cutters:
                c.hide_viewport = False
                c.hide_render = True
                c.display_type = "WIRE"
                state["centers"].append(compute_bounds([c], include_hidden=True)["center"])
            select_only(cutters + ([target] if target else []))
            self.mouse_start = get_cursor_pos()

        def _tick(t):
            cutters = state["cutters"]
            target = state.get("target")
            if not cutters or target is None:
                return
            n = len(cutters)
            active_i = min(n - 1, int(t * n))
            if active_i != state["last_i"]:
                state["last_i"] = active_i
                self.mouse_start = get_cursor_pos()
            seg_t = max(0.0, min(1.0, (t * n) - active_i))
            pt_active = state["centers"][active_i]
            self.move_mouse_toward(project_3d_to_screen(pt_active), min(1.0, seg_t * 1.4))
            self.hud.set_ring_3d(pt_active, alpha=0.9)
            for i, c in enumerate(cutters):
                thr = 0.55 if n == 1 else (0.35 + 0.50 * (i / max(1, n - 1)))
                if t >= thr and not state["applied"][i]:
                    mod = target.modifiers.new(f"Bool_{c.name}", "BOOLEAN")
                    mod.operation = operation
                    mod.object = c
                    valid_solvers = [it.identifier for it in mod.bl_rna.properties["solver"].enum_items]
                    mod.solver = solver if solver in valid_solvers else valid_solvers[0]
                    if mod.solver == "EXACT" and hasattr(mod, "use_hole_tolerant"):
                        mod.use_hole_tolerant = True
                    state["applied"][i] = True
                    self.hud.pulse_click_3d(state["centers"][i])
            if t >= 1.0:
                for c in cutters:
                    c.hide_viewport = True
                    c.hide_render = True
                select_only([target])
                self.hud.clear_ring()

        self.add_phase(dur, _start, _tick)

    def add_edit_mode_phase(self, obj_fn, idx, desc, select_mode="EDGE", selector_fn=None, sweep_pts=None, dur=2.2, shortcut="Tab → Edit Mode", keys=("Tab", "2"), clean_modifiers=True, exit_after=True):
        state = {}

        def _start():
            self.begin_step(idx, desc, shortcut, keys=keys, mouse_btn="LMB")
            obj = obj_fn() if callable(obj_fn) else obj_fn
            state["obj"] = obj
            if obj is None:
                state["center"] = Vector((0.0, 0.0, 0.0))
                self.mouse_start = get_cursor_pos()
                return
            enter_edit_mode(obj, select_mode=select_mode, select_all=(selector_fn is None), clean_modifiers=clean_modifiers)
            if selector_fn is not None:
                m = select_mode.upper()
                hit_count = 0
                if m == "EDGE":
                    hit_count = select_edges_where(obj, selector_fn)
                elif m == "VERT":
                    hit_count = select_verts_where(obj, selector_fn)
                elif m == "FACE":
                    hit_count = select_faces_where(obj, selector_fn)
                if hit_count == 0:
                    self.empty_edit_selections.append((int(idx), obj.name))
                    print(f"[WARN] Edit Mode langkah {idx} memilih 0 {m} pada '{obj.name}' — cek selector_fn!", flush=True)
            state["center"] = compute_bounds([obj], include_hidden=True)["center"]
            state["cam_drift"] = self._begin_living_drift(yaw_span=4.8, pitch_span=0.8)
            self.hud.set_callout_3d(state["center"], obj.name.replace("_", " "), f"Edit Mode ({select_mode.upper()})", duration=max(1.3, dur * 0.92))
            self.mouse_start = get_cursor_pos()

        def _tick(t):
            if state.get("obj") is None:
                if t >= 1.0:
                    self.hud.clear_ring()
                return
            self._tick_living_drift(state.get("cam_drift"), t)
            if sweep_pts and len(sweep_pts) >= 2:
                if t < 0.20:
                    p3 = Vector(sweep_pts[0])
                    self.move_mouse_toward(project_3d_to_screen(p3), t / 0.20, arc=10.0)
                else:
                    p3 = _sample_polyline(sweep_pts, ease_in_out((t - 0.20) / 0.80))
                    sp = project_3d_to_screen(p3)
                    if sp:
                        self.move_cursor(sp[0], sp[1])
                self.hud.set_ring_3d(p3, alpha=0.88)
            else:
                self.move_mouse_toward(project_3d_to_screen(state["center"]), t)
                self.hud.set_ring_3d(state["center"], alpha=0.85)
            if t >= 1.0:
                self.hud.clear_ring()
                if exit_after:
                    exit_edit_mode()

        self.add_phase(dur, _start, _tick)

    def add_tube_phase(self, obj_fn, idx, desc, shortcut, pt_start, pt_end, dur=2.0, keys=(), mouse_btn="LMB"):
        """Animasi tumbuh mulus untuk pipa/kabel: mendukung lambda/obj, CURVE parsial/penuh (bevel_factor_end) & MESH (BUILD)."""
        state = {}

        def _start():
            exit_edit_mode()
            self.begin_step(idx, desc, shortcut, keys=keys, mouse_btn=mouse_btn)
            obj = obj_fn() if callable(obj_fn) else obj_fn
            state["obj"] = obj
            if obj is None:
                return
            obj.hide_viewport = False
            obj.hide_render = False
            select_only([obj])
            if obj.type == "CURVE":
                state["mode"] = "CURVE"
                c_start = float(getattr(obj.data, "bevel_factor_start", 0.0))
                c_end = float(getattr(obj.data, "bevel_factor_end", 1.0))
                if c_end <= c_start + 1e-4:
                    c_start, c_end = 0.0, 1.0
                # Pisahkan datablock Curve bersama agar langkah ini tidak ikut menyusutkan kurva lain yg sudah tampil!
                if obj.data is not None and obj.data.users > 1:
                    obj_slots = [(idx_s, s.material) for idx_s, s in enumerate(obj.material_slots) if s.link == "OBJECT"]
                    obj.data = obj.data.copy()
                    for idx_s, mat in obj_slots:
                        if idx_s < len(obj.material_slots):
                            obj.material_slots[idx_s].link = "OBJECT"
                            obj.material_slots[idx_s].material = mat
                state["c_start"] = c_start
                state["c_end"] = c_end
                obj["_demo_curve_target_end"] = c_end
                obj.data.bevel_factor_start = c_start
                obj.data.bevel_factor_end = c_start + max(0.01 * (c_end - c_start), 0.005)
            else:
                state["mode"] = "BUILD"
                mod = obj.modifiers.get("DemoBuild") or obj.modifiers.new("DemoBuild", "BUILD")
                mod.frame_start = 1.0
                mod.frame_duration = 100.0
                bpy.context.scene.frame_set(1)
            self.mouse_start = get_cursor_pos()

        def _tick(t):
            obj = state.get("obj")
            if obj is None:
                return
            e = ease_in_out(t)
            if state["mode"] == "CURVE":
                c_start = state.get("c_start", 0.0)
                c_end = state.get("c_end", 1.0)
                span_c = c_end - c_start
                obj.data.bevel_factor_end = c_start + max(0.01 * span_c, span_c * e)
            else:
                bpy.context.scene.frame_set(int(max(1, min(101, 1 + e * 100))))
            p3 = Vector(pt_start).lerp(Vector(pt_end), e)
            sp = project_3d_to_screen(p3)
            if sp:
                if t < 0.2:
                    self.move_mouse_toward(sp, t / 0.2, arc=10.0)
                else:
                    self.move_cursor(sp[0], sp[1])
            self.hud.set_ring_3d(p3, alpha=0.85 * (1.0 - 0.5 * t))
            if t >= 1.0:
                if state["mode"] == "CURVE":
                    obj.data.bevel_factor_start = state.get("c_start", 0.0)
                    obj.data.bevel_factor_end = state.get("c_end", 1.0)
                else:
                    mod = obj.modifiers.get("DemoBuild")
                    if mod:
                        obj.modifiers.remove(mod)
                    bpy.context.scene.frame_set(1)
                self.hud.clear_ring()

        self.add_phase(dur, _start, _tick)

    def add_tubes_phase(self, specs_fn, idx, desc, shortcut="Curve → Bevel", dur=2.6, keys=("Shift", "A"), mouse_btn="LMB", stagger=0.35):
        """Animasikan banyak pipa/kurva (CURVE parsial/instanced & MESH) tumbuh mulus berurutan tanpa tabrakan datablock/frame!
        specs_fn: list/callable of (obj, pt_start, pt_end).
        """
        state = {"items": [], "has_mesh": False}

        def _start():
            exit_edit_mode()
            self.begin_step(idx, desc, shortcut, keys=keys, mouse_btn=mouse_btn)
            specs = specs_fn() if callable(specs_fn) else specs_fn
            valid_specs = [(obj, Vector(p0), Vector(p1)) for obj, p0, p1 in specs if obj is not None]
            n = len(valid_specs)
            span = max(0.15, 1.0 - min(0.75, stagger * max(0, n - 1))) if (n > 1 and stagger > 0.0) else 1.0
            step = (1.0 - span) / max(1, n - 1) if (n > 1 and stagger > 0.0) else 0.0
            items = []
            has_mesh = False
            # Snapshot nilai bevel_factor asli semua CURVE sebelum ada datablock bersama yang diciutkan!
            orig_curve_ranges = {}
            for obj, _, _ in valid_specs:
                if obj.type == "CURVE" and obj.data is not None:
                    cs = float(getattr(obj.data, "bevel_factor_start", 0.0))
                    ce = float(getattr(obj.data, "bevel_factor_end", 1.0))
                    if ce <= cs + 1e-4:
                        cs, ce = 0.0, 1.0
                    orig_curve_ranges[obj.name] = (cs, ce)
            seen_curve_ptrs = set()
            for i, (obj, p0, p1) in enumerate(valid_specs):
                hide_init = bool(stagger > 0.0 and n > 1 and i > 0)
                obj.hide_viewport = hide_init
                obj.hide_render = hide_init
                c_start, c_end = 0.0, 1.0
                if obj.type == "CURVE":
                    # Pisahkan datablock bersama (termasuk lintas langkah!) agar tidak menyusutkan kurva lain yang sudah tampil!
                    ptr = obj.data.as_pointer() if obj.data is not None else 0
                    if obj.data is not None and (obj.data.users > 1 or (stagger > 0.0 and n > 1 and ptr in seen_curve_ptrs)):
                        obj_slots = [(idx_s, s.material) for idx_s, s in enumerate(obj.material_slots) if s.link == "OBJECT"]
                        obj.data = obj.data.copy()
                        for idx_s, mat in obj_slots:
                            if idx_s < len(obj.material_slots):
                                obj.material_slots[idx_s].link = "OBJECT"
                                obj.material_slots[idx_s].material = mat
                        ptr = obj.data.as_pointer()
                    seen_curve_ptrs.add(ptr)
                    c_start, c_end = orig_curve_ranges.get(obj.name, (0.0, 1.0))
                    obj["_demo_curve_target_end"] = c_end
                    obj.data.bevel_factor_start = c_start
                    obj.data.bevel_factor_end = c_start + max(0.01 * (c_end - c_start), 0.005)
                    mode = "CURVE"
                else:
                    mod = obj.modifiers.get("DemoBuild") or obj.modifiers.new("DemoBuild", "BUILD")
                    mod.frame_start = 1.0 + (i * step) * 100.0
                    mod.frame_duration = max(1.0, span * 100.0)
                    mode = "BUILD"
                    has_mesh = True
                items.append((obj, p0, p1, mode, c_start, c_end))
            state["items"] = items
            state["has_mesh"] = has_mesh
            if has_mesh:
                bpy.context.scene.frame_set(1)
            if items:
                select_only([it[0] for it in items])
            self.mouse_start = get_cursor_pos()

        def _tick(t):
            items = state["items"]
            if not items:
                return
            n = len(items)
            if state["has_mesh"]:
                bpy.context.scene.frame_set(int(max(1, min(101, 1 + t * 100))))
            active_pt = None
            for i, (obj, p0, p1, mode, c_start, c_end) in enumerate(items):
                lt = stagger_t(t, i, n, stagger)
                if stagger > 0.0 and n > 1 and lt <= 0.0 and t < 1.0:
                    obj.hide_viewport = True
                    obj.hide_render = True
                    continue
                obj.hide_viewport = False
                obj.hide_render = False
                e = ease_in_out(lt)
                if mode == "CURVE":
                    span_c = c_end - c_start
                    obj.data.bevel_factor_end = c_start + max(0.01 * span_c, span_c * e)
                if 0.0 < lt < 1.0 or (active_pt is None and lt > 0.0):
                    active_pt = p0.lerp(p1, e)
            if active_pt is not None:
                sp = project_3d_to_screen(active_pt)
                if sp:
                    if stagger > 0.0 and n > 1:
                        self.move_cursor_smooth(sp, factor=0.30, max_step=66.0)
                    elif t < 0.18:
                        self.move_mouse_toward(sp, t / 0.18, arc=10.0)
                    else:
                        self.move_cursor(sp[0], sp[1])
                self.hud.set_ring_3d(active_pt, alpha=0.85 * (1.0 - 0.4 * t))
            if t >= 1.0:
                for obj, _, _, mode, c_start, c_end in items:
                    obj.hide_viewport = False
                    obj.hide_render = False
                    if mode == "CURVE":
                        obj.data.bevel_factor_start = c_start
                        obj.data.bevel_factor_end = c_end
                    else:
                        mod = obj.modifiers.get("DemoBuild")
                        if mod:
                            obj.modifiers.remove(mod)
                if state["has_mesh"]:
                    bpy.context.scene.frame_set(1)
                self.hud.clear_ring()

        self.add_phase(dur, _start, _tick)

    def add_wireframe_inspect_phase(self, idx, desc="Periksa topologi mesh dalam mode Wireframe", dur=2.2, return_shading="SOLID", shortcut="Z → Wireframe", keys=("Z",)):
        """Berpindah sejenak ke mode Wireframe (kursor ke tombol Wireframe di header) lalu kembali rapi (skip-safe!)."""
        state = {"in_wire": False, "restored": False}

        def _start():
            exit_edit_mode()
            self.begin_step(idx, desc, shortcut, keys=keys, mouse_btn="LMB", target_badge="↗ Wireframe")
            self.hud.clear_ring()
            bpy.ops.object.select_all(action="DESELECT")
            self.mouse_start = get_cursor_pos()

        def _tick(t):
            if t < 0.32:
                self.move_mouse_toward(self.shading_btn("WIREFRAME"), min(1.0, t / 0.28))
            elif t < 0.90:
                if not state["in_wire"]:
                    set_viewport_shading("WIREFRAME")
                    self.hud.target_badge = "✓ Wireframe"
                    state["in_wire"] = True
                    self.mouse_start = get_cursor_pos()
                cx, cy = get_view3d_center_screen()
                p = (t - 0.32) / 0.58
                self.move_mouse_toward((cx - 80 + 160 * p, cy), p, arc=0)
            if t >= 0.90 and not state["restored"]:
                if return_shading:
                    set_viewport_shading(return_shading)
                self.hud.target_badge = ""
                state["restored"] = True

        self.add_phase(dur, _start, _tick)

    def add_object_transform_phase(self, objs_fn, idx, desc, rot_delta_deg=(0.0, 0.0, 0.0), loc_delta=(0.0, 0.0, 0.0), ping_pong=True, dur=2.2, shortcut="R → Uji Gerak", keys=("R",), mouse_btn="LMB", space="LOCAL"):
        """Animasikan rotasi/translasi objek secara halus (EULER/QUATERNION/AXIS_ANGLE; space='WORLD' anti-oleng roda/engsel!), kembali rapi bila ping_pong=True."""
        state = {}
        space_u = str(space or "LOCAL").upper()

        def _start():
            exit_edit_mode()
            self.begin_step(idx, desc, shortcut, keys=keys, mouse_btn=mouse_btn)
            objs = _iter_target_objects(objs_fn)
            state["objs"] = objs
            state["loc0"] = [o.location.copy() for o in objs]
            state["rot_mode"] = [o.rotation_mode for o in objs]
            state["rot0_e"] = [o.rotation_euler.copy() for o in objs]
            state["rot0_q"] = [o.rotation_quaternion.copy() for o in objs]
            state["rot0_aa"] = [tuple(o.rotation_axis_angle) for o in objs]
            q0_list = []
            pq_list = []
            pinv_m3_list = []
            for o, rm, r0_e, r0_q, r0_aa in zip(objs, state["rot_mode"], state["rot0_e"], state["rot0_q"], state["rot0_aa"]):
                if rm == "QUATERNION":
                    q0_list.append(r0_q.copy())
                elif rm == "AXIS_ANGLE":
                    ax_v = Vector(r0_aa[1:4])
                    q0_list.append(Matrix.Rotation(r0_aa[0], 3, ax_v).to_quaternion() if ax_v.length > 1e-6 else Euler((0, 0, 0), "XYZ").to_quaternion())
                else:
                    q0_list.append(r0_e.to_quaternion())
                if space_u == "WORLD" and o.parent is not None:
                    pm = _object_parent_space(o)
                    pq_list.append(pm.to_quaternion())
                    try:
                        pinv_m3_list.append(pm.inverted().to_3x3())
                    except Exception:
                        pinv_m3_list.append(None)
                else:
                    pq_list.append(None)
                    pinv_m3_list.append(None)
            state["q0"] = q0_list
            state["pq"] = pq_list
            state["pinv_m3"] = pinv_m3_list
            state["center"] = compute_bounds(objs, include_hidden=True)["center"] if objs else Vector((0.0, 0.0, 0.0))
            state["cam_drift"] = self._begin_living_drift(yaw_span=4.2, pitch_span=0.6)
            if objs:
                self.hud.set_callout_3d(state["center"], objs[0].name.replace("_", " "), "Motion Test" if self.lang == "en" else "Uji Mekanis", duration=max(1.3, dur * 0.92))
            select_only(objs)
            self.mouse_start = get_cursor_pos()

        def _tick(t):
            objs = state.get("objs", [])
            if not objs:
                return
            self._tick_living_drift(state.get("cam_drift"), t)
            w = math.sin(math.pi * max(0.0, min(1.0, t))) if ping_pong else ease_in_out(t)
            rd = Vector([math.radians(a) for a in rot_delta_deg])
            ld = Vector(loc_delta)
            dq = Euler((rd.x * w, rd.y * w, rd.z * w), "XYZ").to_quaternion()
            for o, l0, rm, r0_e, r0_q, r0_aa, q0, pq, pinv_m3 in zip(
                objs, state["loc0"], state["rot_mode"], state["rot0_e"], state["rot0_q"], state["rot0_aa"],
                state["q0"], state["pq"], state["pinv_m3"],
            ):
                if space_u == "WORLD":
                    o.location = l0 + (pinv_m3 @ (ld * w)) if pinv_m3 is not None else (l0 + ld * w)
                    dq_eff = (pq.inverted() @ dq @ pq) if pq is not None else dq
                    q_new = dq_eff @ q0
                    if rm == "QUATERNION":
                        o.rotation_quaternion = q_new
                    elif rm == "AXIS_ANGLE":
                        ax, ang = q_new.to_axis_angle()
                        o.rotation_axis_angle = (ang, ax.x, ax.y, ax.z)
                    else:
                        order = r0_e.order if getattr(r0_e, "order", None) in ("XYZ", "XZY", "YXZ", "YZX", "ZXY", "ZYX") else "XYZ"
                        o.rotation_euler = q_new.to_euler(order, r0_e)
                else:
                    o.location = l0 + ld * w
                    if rm == "QUATERNION":
                        o.rotation_quaternion = r0_q @ dq
                    elif rm == "AXIS_ANGLE":
                        ax, ang = (q0 @ dq).to_axis_angle()
                        o.rotation_axis_angle = (ang, ax.x, ax.y, ax.z)
                    else:
                        order = r0_e.order if getattr(r0_e, "order", None) in ("XYZ", "XZY", "YXZ", "YZX", "ZXY", "ZYX") else "XYZ"
                        o.rotation_euler = Euler((r0_e.x + rd.x * w, r0_e.y + rd.y * w, r0_e.z + rd.z * w), order)
            sp = project_3d_to_screen(state["center"])
            self.move_mouse_toward(sp, min(1.0, t * 1.3))
            self.hud.set_ring_3d(state["center"], alpha=0.82 * (1.0 - 0.4 * t))
            if t >= 1.0:
                if ping_pong:
                    for o, l0, rm, r0_e, r0_q, r0_aa in zip(objs, state["loc0"], state["rot_mode"], state["rot0_e"], state["rot0_q"], state["rot0_aa"]):
                        o.location = l0
                        if rm == "QUATERNION":
                            o.rotation_quaternion = r0_q
                        elif rm == "AXIS_ANGLE":
                            o.rotation_axis_angle = r0_aa
                        else:
                            o.rotation_euler = r0_e
                self.hud.clear_ring()

        self.add_phase(dur, _start, _tick)

    def add_material_apply_phase(self, idx, desc, assignments_fn, dur=2.5, shortcut="Z → Material Preview", keys=("Z",), switch_to_material_preview=True):
        """Pindah Material Preview / Tab Material Properties, auto-select objek target agar slot tampil real-time, lalu terapkan PBR."""
        state = {"applied": False, "pairs": [], "first_obj": None}

        def _start():
            exit_edit_mode()
            self.begin_step(
                idx,
                desc,
                shortcut,
                keys=keys,
                mouse_btn="LMB",
                target_badge="↗ Material Preview" if switch_to_material_preview else "→ Material Tab",
            )
            self.hud.clear_ring()
            pairs = assignments_fn() if callable(assignments_fn) else assignments_fn
            resolved = []
            first_obj = None
            for targets, mat in (pairs or []):
                objs = _iter_target_objects(targets)
                if first_obj is None and objs:
                    first_obj = objs[0]
                resolved.append((objs, mat))
            state["pairs"] = resolved
            state["first_obj"] = first_obj
            if first_obj is not None:
                select_only([first_obj])
            set_properties_tab("MATERIAL")
            self.mouse_start = get_cursor_pos()

        def _tick(t):
            btn = self.shading_btn("MATERIAL") if switch_to_material_preview else self.props_tab_btn("MATERIAL")
            self.move_mouse_toward(btn, min(1.0, t * 1.25))
            if t >= 0.70 and not state["applied"]:
                if switch_to_material_preview:
                    set_viewport_shading("MATERIAL")
                for objs, mat in state["pairs"]:
                    assign_material(objs, mat)
                if state["first_obj"] is not None:
                    self.hud.pulse_click_3d(compute_bounds([state["first_obj"]], include_hidden=True)["center"])
                self.hud.target_badge = "✓ Material Preview" if switch_to_material_preview else _tr(self.lang, "mat_applied")
                state["applied"] = True

        self.add_phase(dur, _start, _tick)

    def add_rendered_studio_phase(self, idx, desc, col_model, col_studio, mat_floor_fn, dur=2.5, shortcut="Z → Rendered", keys=("Z",), front_axis=None, mood=None):
        """Satu panggilan bersih untuk restore Subsurf, pasang Auto-Studio (cyclorama + mood + front_axis!), lalu klik Rendered."""
        state = {"switched": False}
        eff_front = self.front_axis if front_axis is None else str(front_axis).strip().upper()

        def _start():
            exit_edit_mode()
            self.begin_step(
                idx,
                desc,
                shortcut,
                keys=keys,
                mouse_btn="LMB",
                target_badge="↗ Rendered",
            )
            set_subsurf_preview_mode(col_model, preview=False)
            mat_floor = mat_floor_fn() if callable(mat_floor_fn) else mat_floor_fn
            setup_auto_studio(col_model, col_studio, mat_floor=mat_floor, front_axis=eff_front, mood=mood)
            bpy.ops.object.select_all(action="DESELECT")
            bpy.context.view_layer.objects.active = None
            self.mouse_start = get_cursor_pos()

        def _tick(t):
            self.move_mouse_toward(self.shading_btn("RENDERED"), min(1.0, t * 1.25))
            if t >= 0.82 and not state["switched"]:
                set_viewport_shading("RENDERED")
                self.hud.target_badge = "✓ Rendered"
                state["switched"] = True

        self.add_phase(dur, _start, _tick)

    def add_orbit_phase(self, idx, desc, target=None, yaw0=None, yaw1=None, pitch0=None, pitch1=None, dist0=None, dist1=None, dur=2.2, shortcut="MMB Drag Orbit", crane_pitch_wave=0.0, dolly_zoom_ratio=1.0):
        state = {}

        def _start():
            exit_edit_mode()
            self.begin_step(idx, desc, shortcut, keys=(), mouse_btn="MMB")
            self.hud.clear_ring()
            state["tgt"] = Vector(target) if target is not None else self.cam_state["target"].copy()
            state["y0"] = self.cam_state["yaw"] if yaw0 is None else float(yaw0)
            state["y1"] = (state["y0"] + 360.0) if yaw1 is None else float(yaw1)
            state["p0"] = self.cam_state["pitch"] if pitch0 is None else float(pitch0)
            state["p1"] = state["p0"] if pitch1 is None else float(pitch1)
            state["d0"] = self.cam_state["dist"] if dist0 is None else float(dist0)
            state["d1"] = state["d0"] if dist1 is None else float(dist1)
            self.mouse_start = get_cursor_pos()

        def _tick(t):
            e = ease_in_out(t)
            base_p = state["p0"] + (state["p1"] - state["p0"]) * e
            if crane_pitch_wave:
                base_p = max(22.0, min(84.0, base_p + float(crane_pitch_wave) * math.sin(math.tau * e)))
            base_d = state["d0"] + (state["d1"] - state["d0"]) * e
            if dolly_zoom_ratio and abs(float(dolly_zoom_ratio) - 1.0) > 1e-4:
                base_d *= 1.0 + (float(dolly_zoom_ratio) - 1.0) * math.sin(math.pi * e)
            self.set_orbit_state(
                state["tgt"],
                state["y0"] + (state["y1"] - state["y0"]) * e,
                base_p,
                base_d,
            )
            cx, cy = get_view3d_center_screen()
            self.move_mouse_toward((cx - 90 + 180 * e, cy - 20 + 40 * e), t, arc=0)

        self.add_phase(dur, _start, _tick)

    def add_save_and_finish(self, blend_filename="model_hasil.blend", target=None, yaw=None, pitch=None, dist=None, hold_s=3.0, restore_subsurf_col=None):
        def _start():
            exit_edit_mode()
            if restore_subsurf_col is not None:
                set_subsurf_preview_mode(restore_subsurf_col, preview=False)
            self.hud.clear_chapter()
            out_blend = os.path.join(self.script_dir, blend_filename)
            if not self.opts.get("no_save"):
                try:
                    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
                    print("[SAVED]", out_blend, flush=True)
                except Exception as exc:
                    print("[WARN] save failed:", exc, flush=True)
            self.hud.set(
                _tr(self.lang, "done_lbl", total=self.total_steps),
                _tr(self.lang, "done_desc", title=self.title),
                "DONE",
                1.0,
                keys=(),
                mouse_btn=None,
                target_badge="",
            )
            self.hud.clear_ring()
            tgt = self.cam_state["target"] if target is None else target
            yv = self.cam_state["yaw"] if yaw is None else float(yaw)
            pv = self.cam_state["pitch"] if pitch is None else float(pitch)
            dst = self.cam_state["dist"] if dist is None else dist
            self.set_orbit_state(tgt, yv, pv, dst)
            if self.opts.get("export_srt"):
                try:
                    self.export_subtitles()
                except Exception as exc:
                    print("[WARN] SRT export failed:", exc, flush=True)
            if self.save_shot:
                try:
                    bpy.ops.screen.screenshot(filepath=self.save_shot)
                    print("[SHOT]", self.save_shot, flush=True)
                except Exception as exc:
                    print("[WARN] shot failed:", exc, flush=True)

        self.add_phase(hold_s, _start, scale_by_speed=False)

    def export_subtitles(self, out_dir=None, slug=None):
        """Ekspor file subtitle SubRip (.srt) & YouTube Chapter Timestamps (_chapters.txt) presisi sesuai speed aktif."""
        target_dir = out_dir or os.path.join(self.script_dir, "exports")
        os.makedirs(target_dir, exist_ok=True)
        eff_slug = str(slug or os.path.basename(os.path.normpath(self.script_dir)) or "demo").strip()
        srt_path = os.path.join(target_dir, f"{eff_slug}_subtitles.srt")
        chap_path = os.path.join(target_dir, f"{eff_slug}_chapters.txt")

        def _clean_sub_text(s):
            txt = " ".join(str(s or "").replace("\r", " ").replace("\n", " ").split())
            return txt.replace("-->", "→")

        srt_blocks = []
        n_srt = len(self._srt_entries)
        for seq, item in enumerate(self._srt_entries, start=1):
            s_ms = max(0, int(round(float(item["start"]) * 1000.0)))
            e_ms = max(s_ms + 150, int(round(float(item["end"]) * 1000.0)))
            if seq < n_srt:
                nxt_ms = max(s_ms, int(round(float(self._srt_entries[seq]["start"]) * 1000.0)))
                if nxt_ms >= s_ms + 40:
                    e_ms = min(e_ms, nxt_ms - 20)
                elif nxt_ms > s_ms:
                    e_ms = min(e_ms, nxt_ms)
            t_start = _fmt_srt_time(s_ms / 1000.0)
            t_end = _fmt_srt_time(e_ms / 1000.0)
            step_hdr = _tr(self.lang, "step_fmt", idx=item["idx"], total=self.total_steps)
            clean_desc = _clean_sub_text(item["desc"])
            clean_sc = _clean_sub_text(item["shortcut"])
            line1 = f"[{step_hdr}] {clean_desc}"
            line2 = f"Shortcut: {clean_sc}" if clean_sc else ""
            body = f"{line1}\n{line2}" if line2 else line1
            srt_blocks.append(f"{seq}\n{t_start} --> {t_end}\n{body}\n")

        with open(srt_path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(srt_blocks))

        chap_lines = ["00:00 Intro"]
        last_sec = 0
        chap_word = "Chapter" if self.lang == "en" else "Bab"
        for ch in self._chapter_entries:
            clean_title = _clean_sub_text(ch["title"]) or "Chapter"
            raw_sec = max(0, int(round(float(ch["start"]))))
            if ch["idx"] == 1 and raw_sec == 0:
                chap_lines[0] = f"00:00 {chap_word} {ch['idx']}: {clean_title}"
                last_sec = 0
                continue
            # YouTube Chapters mewajibkan timestamp naik ketat (strictly monotonic, nol duplikat detik!)
            sec = max(last_sec + 1, raw_sec)
            last_sec = sec
            chap_lines.append(f"{_fmt_yt_time(sec)} {chap_word} {ch['idx']}: {clean_title}")

        with open(chap_path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(chap_lines) + "\n")

        total_s = round(float(self._timeline_elapsed), 1)
        print(
            f"[SRT_EXPORT] OK | srt={srt_path} | chapters={chap_path} | "
            f"steps={len(self._srt_entries)} | chapters_count={len(chap_lines)} | total_s={total_s}",
            flush=True,
        )
        return {"srt_path": srt_path, "chapters_path": chap_path, "steps_count": len(self._srt_entries), "chapters_count": len(chap_lines), "total_s": total_s}

    def build_timeline(self):
        raise NotImplementedError

    def _run_calibration_mode(self):
        maximize_blender_window()
        dismiss_splash(move_mouse=self.move_mouse)

        def _cap():
            self.log_coords()
            save_calibration_screenshot(self.calibrate_out, self.calibration)
            if self.auto_quit:
                bpy.ops.wm.quit_blender()
            return None

        bpy.app.timers.register(_cap, first_interval=1.2)

    def start(self):
        try:
            bpy.context.preferences.view.show_splash = False
        except Exception:
            pass
        if self.calibrate_out:
            self._run_calibration_mode()
            return
        maximize_blender_window()
        self.hud.install()
        self.build_timeline()
        self.cur_idx = -1
        bpy.app.timers.register(self._timer_cb, first_interval=0.25)

    def _poll_playback_controls(self):
        """SPACE = Pause/Resume, RIGHT = Skip, UP/DOWN = Kecepatan live (hanya saat Blender foreground)."""
        if not is_blender_foreground():
            self._prev_space = False
            self._prev_right = False
            self._prev_up = False
            self._prev_down = False
            return False

        sp_now = key_down(VK_SPACE)
        if sp_now and not self._prev_space and self.cur_idx >= 0:
            self.paused = not self.paused
            self.hud.paused = self.paused
            if self.paused:
                self._pause_t0 = time.time()
                print("[PAUSE] Demo dijeda (SPACE untuk lanjut).", flush=True)
            else:
                self.cur_start += (time.time() - self._pause_t0)
                self.mouse_start = get_cursor_pos()
                print("[RESUME] Demo dilanjutkan.", flush=True)
            redraw_all()
        self._prev_space = sp_now

        up_now = key_down(VK_UP)
        dn_now = key_down(VK_DOWN)
        if (up_now and not self._prev_up) or (dn_now and not self._prev_down):
            delta = 0.25 if (up_now and not self._prev_up) else -0.25
            old_mult = self._speed_mult
            self._speed_mult = max(0.5, min(3.0, round(self._speed_mult + delta, 2)))
            if self._speed_mult != old_mult:
                if self.cur_dur > 0 and getattr(self, "_cur_scalable", True):
                    now = time.time()
                    cur_t = max(0.0, min(1.0, (now - self.cur_start) / self.cur_dur))
                    self.cur_dur = max(0.05, self.cur_dur * (old_mult / self._speed_mult))
                    self.cur_start = now - cur_t * self.cur_dur
                eff = self.speed * self._speed_mult
                self.hud.show_toast(_tr(self.lang, "speed_toast", eff=eff), duration=1.4)
                print(f"[SPEED] Kecepatan live diubah ke {eff:.2f}x", flush=True)
                redraw_all()
        self._prev_up = up_now
        self._prev_down = dn_now

        rt_now = key_down(VK_RIGHT)
        skip_now = bool(rt_now and not self._prev_right and self.cur_idx >= 0 and not self.paused)
        self._prev_right = rt_now
        if skip_now:
            print("[SKIP] Melompat ke langkah berikutnya.", flush=True)
        return skip_now

    def _timer_cb(self):
        if self.stopped or esc_pressed():
            if esc_pressed():
                self.hud.paused = False
                self.hud.set(
                    _tr(self.lang, "stopped_lbl"),
                    _tr(self.lang, "stopped_desc"),
                    "ESC",
                    self.hud.progress,
                    keys=["ESC"],
                    mouse_btn=None,
                )
                print("[STOP] Demo dibatalkan oleh ESC.", flush=True)
                redraw_all()
            self.stop()
            return None

        skip_phase = self._poll_playback_controls()
        if self.paused:
            return 0.05

        now = time.time()
        if self.cur_idx < 0 or skip_phase or (now - self.cur_start) >= self.cur_dur:
            if self.cur_tick is not None:
                try:
                    self.cur_tick(1.0)
                except Exception as exc:
                    print("[ERR] tick final:", exc, flush=True)
            if self.cur_idx >= 0:
                self._timeline_elapsed += max(0.0, float(self._active_phase_dur))
            self.cur_idx += 1
            if self.cur_idx >= len(self.queue):
                self.stop()
                if self.auto_quit:
                    bpy.ops.wm.quit_blender()
                return None
            entry = self.queue[self.cur_idx]
            dur, on_start, on_tick = entry[0], entry[1], entry[2]
            scalable = entry[3] if len(entry) >= 4 else True
            self._cur_scalable = scalable
            self.cur_dur = max(0.05, dur / self._speed_mult) if scalable else dur
            self._active_phase_dur = self.cur_dur
            self.cur_start = now
            self.cur_tick = on_tick
            if on_start:
                try:
                    on_start()
                except Exception as exc:
                    print("[ERR] start:", exc, flush=True)
            redraw_all()
            return 0.02

        t = max(0.0, min(1.0, (now - self.cur_start) / self.cur_dur))
        # Perbarui timer durasi live di HUD (ikut dinamis bila kecepatan diubah via panah Atas/Bawah)
        cur_elapsed = self._timeline_elapsed + min(self._active_phase_dur, max(0.0, now - self.cur_start))
        rem_total = 0.0
        for e in self.queue[self.cur_idx + 1:]:
            sc_flag = e[3] if len(e) >= 4 else True
            rem_total += max(0.05, e[0] / self._speed_mult) if sc_flag else e[0]
        est_total = max(cur_elapsed, self._timeline_elapsed + self._active_phase_dur + rem_total)
        self.hud.time_label = f"{_fmt_yt_time(cur_elapsed)} / {_fmt_yt_time(est_total)}"
        if self.cur_tick is not None:
            try:
                self.cur_tick(t)
            except Exception as exc:
                print("[ERR] tick:", exc, flush=True)
        redraw_all()
        return 0.02

    def stop(self):
        self.stopped = True
        self.paused = False
        self.hud.paused = False
        self.hud.clear_ring()
        self.hud.clear_callout()
        self.hud.chapter_card = None
        self.hud.ripples.clear()
        exit_edit_mode()
        cleanup_temp_demo_modifiers()
        restore_all_subsurf_levels()
        redraw_all()
        if not self.auto_quit:
            def _delayed_cleanup():
                try:
                    self.hud.remove()
                    redraw_all()
                except Exception:
                    pass
                return None
            bpy.app.timers.register(_delayed_cleanup, first_interval=3.5)
        else:
            self.hud.remove()


def schedule_demo(director_factory, delay_s=0.6):
    holder = {"d": None}

    def _boot():
        holder["d"] = director_factory()
        holder["d"].start()
        return None

    bpy.app.timers.register(_boot, first_interval=delay_s)
    return holder
