"""
render_turntable.py — Renderer video Turntable 360° MP4 (H.264 bawaan Blender, nol dependensi FFmpeg eksternal!).
Berjalan 100% di background (--background), nol jendela GUI & nol gerak mouse.

Pemakaian:
  blender --background --factory-startup --gpu-backend opengl --python render_turntable.py -- \
      <input.blend> <output.mp4> [--frames=72] [--fps=24] [--res=1280x720] [--samples=16] [--margin=1.28]
"""
import json
import math
import os
import re
import sys

import bpy
from mathutils import Euler, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import blender_demo_core as core
import blender_demo_materials as matlib


def _parse_args():
    if "--" not in sys.argv:
        raise SystemExit("Usage: blender --background --python render_turntable.py -- <input.blend> <output.mp4> [options]")
    args = sys.argv[sys.argv.index("--") + 1:]
    if len(args) < 2:
        raise SystemExit("Need <input.blend> and <output.mp4> arguments.")
    cfg = {
        "blend_path": os.path.abspath(args[0]),
        "out_mp4": os.path.abspath(args[1]),
        "frames": 72,
        "fps": 24,
        "res_x": 1280,
        "res_y": 720,
        "samples": 16,
        "margin": 1.28,
        "pitch_deg": 22.0,
        "front_axis": None,
        "mode": "turntable",
        "mood": "auto",
    }
    for a in args[2:]:
        if a.startswith("--frames="):
            try:
                cfg["frames"] = max(12, min(360, int(a.split("=", 1)[1])))
            except ValueError:
                pass
        elif a.startswith("--fps="):
            try:
                cfg["fps"] = max(12, min(60, int(a.split("=", 1)[1])))
            except ValueError:
                pass
        elif a.startswith("--res="):
            try:
                w, h = a.split("=", 1)[1].lower().split("x", 1)
                # H.264 memerlukan dimensi genap
                cfg["res_x"] = (max(320, min(3840, int(w))) // 2) * 2
                cfg["res_y"] = (max(240, min(2160, int(h))) // 2) * 2
            except ValueError:
                pass
        elif a.startswith("--samples="):
            try:
                cfg["samples"] = max(4, min(128, int(a.split("=", 1)[1])))
            except ValueError:
                pass
        elif a.startswith("--margin="):
            try:
                cfg["margin"] = max(0.85, min(2.5, float(a.split("=", 1)[1])))
            except ValueError:
                pass
        elif a.startswith("--pitch="):
            try:
                cfg["pitch_deg"] = max(5.0, min(65.0, float(a.split("=", 1)[1])))
            except ValueError:
                pass
        elif a.startswith("--front="):
            v = a.split("=", 1)[1].strip().upper()
            if v in ("-Y", "+Y", "+X", "-X"):
                cfg["front_axis"] = v
        elif a.startswith("--mode="):
            v = a.split("=", 1)[1].strip().lower()
            if v in ("turntable", "cinematic"):
                cfg["mode"] = v
        elif a.startswith("--mood="):
            v = a.split("=", 1)[1].strip().lower()
            if v in ("auto", "clean", "moody", "blueprint"):
                cfg["mood"] = v
    return cfg


def _compute_visible_bounds():
    studio_col = bpy.data.collections.get("Studio")
    studio_names = {o.name for o in studio_col.all_objects} if studio_col is not None else set()
    model_col = bpy.data.collections.get("Model_Utama")
    pool = list(model_col.all_objects) if model_col is not None else list(bpy.context.scene.objects)

    vis_objs = [
        o for o in pool
        if o.name not in studio_names
        and not o.name.startswith("Cutter_")
        and not o.name.startswith("Lantai_Studio")
        and not bool(o.get("_demo_mod_support"))
        and o.type in ("MESH", "CURVE", "SURFACE", "FONT", "META")
        and not o.hide_viewport
        and not o.hide_render
    ]
    if not vis_objs:
        return Vector((0.0, 0.0, 0.5)), Vector((1.0, 1.0, 1.0)), 1.0, 0.0
    b = core.compute_bounds(vis_objs, include_hidden=False)
    if b["size"].length < 1e-6:
        return Vector((0.0, 0.0, 0.5)), Vector((1.0, 1.0, 1.0)), 1.0, 0.0
    return b["center"], b["size"], max(0.002, float(b["radius"])), float(b["min"].z)


def _freeze_scene_animations():
    """Bekukan pose, transform, Shape Keys, & animasi data pada frame awal agar objek tidak terbang/berubah saat orbit 360°."""
    bpy.context.view_layer.update()
    for obj in list(bpy.data.objects):
        if obj.name.startswith("__Turntable_"):
            continue
        if obj.type == "ARMATURE":
            saved_pose = {pb.name: pb.matrix_basis.copy() for pb in obj.pose.bones} if obj.pose else {}
            mw = obj.matrix_world.copy()
            if obj.animation_data is not None:
                obj.animation_data_clear()
            obj.matrix_world = mw
            if obj.pose and saved_pose:
                for pb in obj.pose.bones:
                    if pb.name in saved_pose:
                        pb.matrix_basis = saved_pose[pb.name]
        elif obj.animation_data is not None:
            mw = obj.matrix_world.copy()
            obj.animation_data_clear()
            obj.matrix_world = mw
    # Bekukan animasi Shape Keys agar ekspresi/morph tidak berubah sendiri selama 360° turntable
    for sk in list(bpy.data.shape_keys):
        if sk.animation_data is not None:
            saved_vals = [(kb.name, float(kb.value)) for kb in sk.key_blocks]
            sk.animation_data_clear()
            for kb_name, kb_val in saved_vals:
                kb = sk.key_blocks.get(kb_name)
                if kb is not None:
                    kb.value = kb_val
    # Bersihkan animasi data non-turntable (material/lampu/kurva/world/node_group) agar tampilan tetap stabil
    for pool in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.lights, bpy.data.worlds, bpy.data.node_groups):
        for datablock in list(pool):
            if getattr(datablock, "animation_data", None) is not None:
                try:
                    datablock.animation_data_clear()
                except Exception:
                    pass
    bpy.context.view_layer.update()


def _infer_meta(blend_path, explicit_front):
    front = explicit_front
    interior = None
    cutaway_names = set()
    p_dir = os.path.dirname(blend_path)
    plan_path = os.path.join(p_dir, "import_plan.json")
    if os.path.isfile(plan_path):
        try:
            with open(plan_path, "r", encoding="utf-8-sig") as fh:
                plan = json.load(fh)
            v = str(plan.get("front_axis", "")).strip().upper()
            if front is None and v in ("-Y", "+Y", "+X", "-X"):
                front = v
            interior = bool(plan.get("interior_mode"))
            cutaway_names = {str(n) for n in (plan.get("cutaway_objects") or []) if isinstance(n, str)}
        except Exception:
            pass
    if front is None:
        demo_py = os.path.join(p_dir, "model_demo.py")
        if os.path.isfile(demo_py):
            try:
                txt = open(demo_py, "r", encoding="utf-8").read(8192)
                m = re.search(r'front_axis\s*=\s*["\']([+-][XY])["\']', txt)
                if m:
                    front = m.group(1).upper()
            except Exception:
                pass
    return front or "-Y", interior, cutaway_names


def _front_axis_to_yaw(front):
    base_map = {"-Y": 35.0, "+Y": 145.0, "+X": 125.0, "-X": 305.0}
    return math.radians(base_map.get(str(front or "-Y").upper(), 35.0))


def _detect_front_yaw(blend_path, explicit_front):
    front, _, _ = _infer_meta(blend_path, explicit_front)
    return _front_axis_to_yaw(front)


def main():
    cfg = _parse_args()
    blend_path = cfg["blend_path"]
    out_mp4 = cfg["out_mp4"]
    if not os.path.isfile(blend_path):
        raise SystemExit(f"[TURNTABLE] FAILED — file .blend tidak ditemukan: {blend_path}")

    inferred_front, plan_interior, cutaway_names = _infer_meta(blend_path, cfg["front_axis"])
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

    _freeze_scene_animations()
    center, size, radius, min_z = _compute_visible_bounds()

    # Fallback lampu & lantai otomatis jika .blend mentah belum memiliki pencahayaan (selaras front_axis!)
    has_active_light = any(
        o.type == "LIGHT"
        and not o.hide_render
        and not o.hide_viewport
        and float(getattr(getattr(o, "data", None), "energy", 0.0) or 0.0) > 0.01
        for o in sc.objects
    )
    if not has_active_light:
        model_col = bpy.data.collections.get("Model_Utama")
        targets = model_col if model_col is not None else [
            o for o in sc.objects
            if o.type in ("MESH", "CURVE", "SURFACE", "FONT", "META")
            and not o.hide_render
            and not o.hide_viewport
            and not o.name.startswith("Lantai_Studio")
        ]
        studio_col = core.ensure_collection("Studio")
        floor_mat = matlib.make_studio_floor("Mat_Lantai_Studio")
        for stg in ("floor", "key", "fill", "rim"):
            core.setup_studio_stage(targets, studio_col, stage=stg, mat_floor=floor_mat if stg == "floor" else None, front_axis=inferred_front)

    start_yaw = _front_axis_to_yaw(inferred_front)
    elev = math.radians(cfg["pitch_deg"])
    lens_mm = 50.0
    sensor_w = 36.0
    # Hitung jarak eksak AABB lintas 8 sudut orbit 360° (presisi untuk cincin 2 cm hingga gedung 180 m, 16:9 & 9:16!)
    bounds_dict = {"center": center, "size": size, "radius": radius}
    margin_eff = max(1.08, cfg["margin"] * 0.96)
    dist = 0.03
    for k in range(8):
        ang = start_yaw + k * (math.tau / 8.0)
        vdir = Vector((math.sin(ang) * math.cos(elev), -math.cos(ang) * math.cos(elev), math.sin(elev)))
        d_k = core.recommended_camera_distance(
            bounds_dict,
            res=(cfg["res_x"], cfg["res_y"]),
            view_dir=vdir,
            margin=margin_eff,
            lens_mm=lens_mm,
            sensor_w=sensor_w,
        )
        if d_k > dist:
            dist = d_k

    # Perluas & pusatkan Lantai_Studio selaras jarak orbit agar cakrawala tetap mulus (upgrade ke Infinity Cyclorama pada mode cinematic!)
    is_cinematic = (cfg.get("mode") == "cinematic")
    if is_cinematic:
        model_col_c = bpy.data.collections.get("Model_Utama")
        targets_c = model_col_c if model_col_c is not None else [
            o for o in sc.objects
            if o.type in ("MESH", "CURVE", "SURFACE", "FONT", "META")
            and not o.hide_render and not o.hide_viewport and not o.name.startswith("Lantai_Studio")
        ]
        studio_col_c = core.ensure_collection("Studio")
        eff_mood_c = core.resolve_studio_mood(None if cfg.get("mood") == "auto" else cfg.get("mood"))
        core.setup_studio_stage(targets_c, studio_col_c, stage="floor", front_axis=inferred_front, curved=True, mood=eff_mood_c, upgrade_curved=True)

    floor_obj = bpy.data.objects.get("Lantai_Studio")
    if floor_obj is not None and floor_obj.type == "MESH":
        bpy.context.view_layer.update()
        cur_w = max(0.01, float(floor_obj.dimensions.x), float(floor_obj.dimensions.y))
        want_w = max(24.0, dist * 16.0, radius * 60.0)
        if cur_w < want_w:
            mult = want_w / cur_w
            floor_obj.scale.x *= mult
            floor_obj.scale.y *= mult
            if len(floor_obj.data.polygons) > 8:
                floor_obj.scale.z *= mult
        floor_obj.location.x = center.x
        floor_obj.location.y = center.y
        want_fz = (0.0 if abs(min_z) <= 0.02 else min_z) - (0.025 if interior_mode else 0.0)
        if abs(floor_obj.location.z - want_fz) > 0.05 or floor_obj.location.z > min_z + 0.01:
            floor_obj.location.z = want_fz

    # Buat pivot Empty + Kamera Turntable untuk loop 360° tanpa gimbal-lock
    pivot = bpy.data.objects.new("__Turntable_Pivot__", None)
    pivot.location = center
    pivot.rotation_mode = "XYZ"
    sc.collection.objects.link(pivot)

    cam_data = bpy.data.cameras.new("__Turntable_Cam__")
    cam_data.lens = 58.0 if is_cinematic else lens_mm
    cam_data.clip_start = max(0.0002, min(0.05, dist * 0.002))
    cam_data.clip_end = max(1500.0, dist * 25.0)
    cam_obj = bpy.data.objects.new("__Turntable_Cam__", cam_data)
    sc.collection.objects.link(cam_obj)

    # Posisi lokal kamera relatif pivot (menghadap pusat dari sisi depan 3/4)
    horiz = dist * math.cos(elev)
    local_dir = Vector((math.sin(start_yaw) * horiz, -math.cos(start_yaw) * horiz, dist * math.sin(elev)))
    cam_obj.parent = pivot
    cam_obj.location = local_dir
    cam_obj.rotation_euler = (-local_dir).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam_obj

    # Keyframe animasi kamera: Turntable datar 360° ATAU Cinematic Product Reel (low hero -> arc -> high crane -> seamless loop!)
    frames = cfg["frames"]
    sc.frame_start = 1
    sc.frame_end = frames
    sc.frame_step = 1
    sc.render.fps = cfg["fps"]

    def _set_action_interp(obj_anim, interp="LINEAR"):
        if not (obj_anim.animation_data and obj_anim.animation_data.action):
            return
        act = obj_anim.animation_data.action
        fcurves = getattr(act, "fcurves", None)
        if fcurves is None and hasattr(act, "layers"):
            fcurves = []
            for lay in act.layers:
                for strip in getattr(lay, "strips", []):
                    for bag in getattr(strip, "channelbags", []):
                        fcurves.extend(getattr(bag, "fcurves", []))
        for fc in (fcurves or []):
            for kp in fc.keyframe_points:
                kp.interpolation = interp

    if is_cinematic:
        # Multi-shot sinematik mulus: Low-Angle Hero -> Side Rise -> High Crane -> Seamless 360° Loop
        c_yaw0 = start_yaw - math.radians(18.0)
        beats = [
            (1, 0.0, 10.0, 0.90),
            (max(2, int(round(frames * 0.30))), math.radians(95.0), 20.0, 0.94),
            (max(3, int(round(frames * 0.65))), math.radians(235.0), 32.0, 1.04),
            (frames, math.tau * ((frames - 1) / float(frames)), 10.0, 0.90),
        ]
        for fr, pyaw, pelev_deg, dmult in beats:
            pivot.rotation_euler = Euler((0.0, 0.0, pyaw), "XYZ")
            pivot.keyframe_insert(data_path="rotation_euler", index=2, frame=fr)
            er = math.radians(pelev_deg)
            dc = dist * dmult * (58.0 / 50.0)
            hc = dc * math.cos(er)
            cam_obj.location = Vector((math.sin(c_yaw0) * hc, -math.cos(c_yaw0) * hc, dc * math.sin(er)))
            cam_obj.keyframe_insert(data_path="location", frame=fr)
        _set_action_interp(pivot, "BEZIER")
        _set_action_interp(cam_obj, "BEZIER")
    else:
        pivot.rotation_euler = Euler((0.0, 0.0, 0.0), "XYZ")
        pivot.keyframe_insert(data_path="rotation_euler", index=2, frame=1)
        pivot.rotation_euler = Euler((0.0, 0.0, math.tau * ((frames - 1) / float(frames))), "XYZ")
        pivot.keyframe_insert(data_path="rotation_euler", index=2, frame=frames)
        _set_action_interp(pivot, "LINEAR")

    # Konfigurasi EEVEE cepat & tajam + FFmpeg H.264 MP4 bawaan Blender (normalkan perangkap border/VSE/DOF!)
    core.sanitize_render_scene(sc, cam_obj)
    if is_cinematic:
        # Pasang TRACK_TO & Depth-of-Field SETELAH sanitize_render_scene agar kamera selalu terkunci presisi + bokeh lembut!
        tr = cam_obj.constraints.new(type="TRACK_TO")
        tr.target = pivot
        tr.track_axis = "TRACK_NEGATIVE_Z"
        tr.up_axis = "UP_Y"
        if hasattr(cam_data, "dof"):
            cam_data.dof.use_dof = True
            cam_data.dof.focus_object = pivot
            cam_data.dof.aperture_fstop = 4.5
        eff_mood_post = core.resolve_studio_mood(None if cfg.get("mood") == "auto" else cfg.get("mood"))
        core.apply_studio_mood(sc, mood=eff_mood_post, floor_obj=floor_obj)
    sc.render.engine = "BLENDER_EEVEE"
    if hasattr(sc, "eevee") and hasattr(sc.eevee, "taa_render_samples"):
        sc.eevee.taa_render_samples = int(cfg["samples"])
    sc.render.resolution_x = cfg["res_x"]
    sc.render.resolution_y = cfg["res_y"]
    sc.render.resolution_percentage = 100

    ims = sc.render.image_settings
    if hasattr(ims, "media_type"):
        ims.media_type = "VIDEO"
    ims.file_format = "FFMPEG"
    sc.render.ffmpeg.format = "MPEG4"
    sc.render.ffmpeg.codec = "H264"
    if hasattr(sc.render.ffmpeg, "constant_rate_factor"):
        sc.render.ffmpeg.constant_rate_factor = "HIGH"
    if hasattr(sc.render.ffmpeg, "ffmpeg_preset"):
        sc.render.ffmpeg.ffmpeg_preset = "GOOD"
    if hasattr(sc.render.ffmpeg, "audio_codec"):
        sc.render.ffmpeg.audio_codec = "NONE"

    parent = os.path.dirname(out_mp4)
    if parent:
        os.makedirs(parent, exist_ok=True)
    sc.render.use_file_extension = False
    sc.render.filepath = out_mp4

    bpy.ops.render.render(animation=True)

    if not os.path.isfile(out_mp4):
        raise SystemExit(f"[TURNTABLE] FAILED — file video MP4 tidak terbentuk: {out_mp4}")

    size_bytes = os.path.getsize(out_mp4)
    if size_bytes < 4096:
        raise SystemExit(f"[TURNTABLE] FAILED — file video terlalu kecil ({size_bytes} bytes): {out_mp4}")

    print(
        f"[TURNTABLE] OK | path={out_mp4} | bytes={size_bytes} | frames={frames} | "
        f"fps={cfg['fps']} | res={cfg['res_x']}x{cfg['res_y']} | samples={cfg['samples']} | mode={cfg['mode']}",
        flush=True,
    )


if __name__ == "__main__":
    main()
