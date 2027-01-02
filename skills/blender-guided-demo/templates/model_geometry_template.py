"""
Template builder geometri & material v0.27.0 (skala 1 unit = 1 meter, lantai z = 0.0).
Memakai blender_demo_core.py & blender_demo_materials.py.
Jalankan headless untuk audit matematika + contact sheet 4 sudut (tanpa buka GUI!):
  blender --background --factory-startup --gpu-backend opengl --python model_geometry.py -- contact_sheet.png
"""
import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import blender_demo_core as core
import blender_demo_materials as matlib


# ---------------------------------------------------------------------------
# Konstanta dimensi (Single Source of Truth)
# ---------------------------------------------------------------------------
TOP_W = 0.800
TOP_D = 0.500
TOP_Z = 0.720
TOP_THICK = 0.024
LEG_W = 0.036
LEG_INSET_X = 0.060
LEG_INSET_Y = 0.060
FOOT_H = 0.018
GROMMET_R = 0.028
GROMMET_POS = (0.28, 0.14, TOP_Z - TOP_THICK * 0.5)


def build_materials():
    return {
        "wood": matlib.make_wood("Mat_Kayu_Pernis", preset="oak", grain_axis="X"),
        "metal": matlib.make_metal("Mat_Besi_PowderCoat", preset="powder_dark"),
        "rubber": matlib.make_rubber("Mat_Karet_Hitam"),
        "chrome": matlib.make_metal("Mat_Krom", preset="chrome"),
        "floor": matlib.make_studio_floor("Mat_Lantai_Studio"),
    }


def create_top_panel(col, name="Papan_Atas"):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=4, y_segments=2, size=0.5)
    for v in bm.verts:
        v.co.x *= TOP_W
        v.co.y *= TOP_D
        v.co.z = TOP_Z
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    core.link_to_col(obj, col)
    sol = obj.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = TOP_THICK
    sol.offset = -1.0
    bev = obj.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.004
    bev.segments = 3
    core.set_smooth(obj)
    return obj


def create_grommet_cutter(col, name="Cutter_Lubang_Kabel"):
    """Silinder pemotong Boolean untuk lubang kabel di sudut kanan-belakang meja."""
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=28,
        radius1=GROMMET_R,
        radius2=GROMMET_R,
        depth=TOP_THICK * 2.4,
    )
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(GROMMET_POS)
    core.link_to_col(obj, col)
    return obj


def create_grommet_ring(col, name="Cincin_Lubang_Kabel"):
    """Cincin krom berlubang (ring) di sekeliling lubang kabel."""
    bm = bmesh.new()
    segs = 32
    r_in = GROMMET_R - 0.001
    r_out = GROMMET_R + 0.007
    z_bot, z_top = -0.003, 0.003
    ring_verts = []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        ring_verts.append((
            bm.verts.new((r_in * ca, r_in * sa, z_bot)),
            bm.verts.new((r_out * ca, r_out * sa, z_bot)),
            bm.verts.new((r_out * ca, r_out * sa, z_top)),
            bm.verts.new((r_in * ca, r_in * sa, z_top)),
        ))
    for i in range(segs):
        a0, a1, a2, a3 = ring_verts[i]
        b0, b1, b2, b3 = ring_verts[(i + 1) % segs]
        bm.faces.new((a0, b0, b1, a1))  # bottom
        bm.faces.new((a1, b1, b2, a2))  # outer
        bm.faces.new((a2, b2, b3, a3))  # top
        bm.faces.new((a3, b3, b0, a0))  # inner
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (GROMMET_POS[0], GROMMET_POS[1], TOP_Z + 0.001)
    core.link_to_col(obj, col)
    core.set_smooth(obj)
    return obj


def create_leg_proto(col, name="Kaki_FL", x_sign=-1, y_sign=-1):
    lx = (TOP_W * 0.5 - LEG_INSET_X) * x_sign
    ly = (TOP_D * 0.5 - LEG_INSET_Y) * y_sign
    leg_h = (TOP_Z - TOP_THICK) - FOOT_H
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= LEG_W
        v.co.y *= LEG_W
        v.co.z = FOOT_H + (v.co.z + 0.5) * leg_h
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = (lx, ly, 0.0)
    core.link_to_col(obj, col)
    bev = obj.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.003
    bev.segments = 2
    core.set_smooth(obj)
    return obj


def create_all_legs(col):
    """Contoh instancing: 1 mesh kaki dipakai ulang ke 4 posisi (ringan untuk model kompleks)."""
    fl = create_leg_proto(col, "Kaki_FL", -1, -1)
    legs = [fl]
    for lbl, sx, sy in (("FR", 1, -1), ("BL", -1, 1), ("BR", 1, 1)):
        lx = (TOP_W * 0.5 - LEG_INSET_X) * sx
        ly = (TOP_D * 0.5 - LEG_INSET_Y) * sy
        inst = core.instance_object(fl, f"Kaki_{lbl}", location=(lx, ly, 0.0), col=col)
        bev = inst.modifiers.new("Bevel", "BEVEL")
        bev.width = 0.003
        bev.segments = 2
        legs.append(inst)
    return legs


def create_all_feet(col):
    """Contoh instancing 4 sepatu karet tepat di z = 0.0."""
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=20,
        radius1=LEG_W * 0.62,
        radius2=LEG_W * 0.54,
        depth=FOOT_H,
    )
    for v in bm.verts:
        v.co.z += FOOT_H * 0.5
    mesh = bpy.data.meshes.new("Sepatu_Karet_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    feet = []
    for i, (lbl, sx, sy) in enumerate((("FL", -1, -1), ("FR", 1, -1), ("BL", -1, 1), ("BR", 1, 1))):
        lx = (TOP_W * 0.5 - LEG_INSET_X) * sx
        ly = (TOP_D * 0.5 - LEG_INSET_Y) * sy
        if i == 0:
            obj = bpy.data.objects.new(f"Sepatu_Karet_{lbl}", mesh)
            obj.location = (lx, ly, 0.0)
            core.link_to_col(obj, col)
            core.set_smooth(obj)
            feet.append(obj)
        else:
            feet.append(core.instance_object(feet[0], f"Sepatu_Karet_{lbl}", location=(lx, ly, 0.0), col=col))
    return feet


def build_complete_headless():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    col = core.ensure_collection("Model_Utama")
    studio_col = core.ensure_collection("Studio")
    mats = build_materials()

    top = create_top_panel(col)
    cutter = create_grommet_cutter(studio_col)
    cutter.hide_viewport = True
    cutter.hide_render = True
    bmod = top.modifiers.new("Bool_Grommet", "BOOLEAN")
    bmod.operation = "DIFFERENCE"
    bmod.object = cutter
    bmod.solver = "EXACT"

    ring = create_grommet_ring(col)
    legs = create_all_legs(col)
    feet = create_all_feet(col)

    core.assign_material([top], mats["wood"])
    core.assign_material([ring], mats["chrome"])
    core.assign_material(legs, mats["metal"])
    core.assign_material(feet, mats["rubber"])

    core.setup_auto_studio(col, studio_col, mat_floor=mats["floor"], front_axis="-Y")
    return col, studio_col


if __name__ == "__main__":
    out_path = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else os.path.join(SCRIPT_DIR, "contact_sheet.png")
    col, _ = build_complete_headless()
    report = core.audit_scene_geometry(col)
    core.render_4angle_contact_sheet(col, out_path)
    print("HEADLESS_OK passed=", report["passed"], flush=True)
