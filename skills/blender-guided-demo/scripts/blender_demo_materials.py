"""
blender_demo_materials.py — Pustaka material prosedural PBR reusable untuk Blender 4.x / 5.x+.
Versi: 0.5.1 — Zero dependensi eksternal, zero deprecation warning, Object-space mapping,
               tex_scale multi-skala (5 cm – 10 m), kaca mode="thin" (BLENDED glossy anti-bercak EEVEE)
               vs mode="solid" (raytrace refraction), cat otomotif clearcoat+orange-peel+metallic_flakes,
               logam brushed anisotropic, serat karbon 2x2 twill (make_carbon_fiber), & plastik bertekstur.
"""
import bpy

MATERIALS_VERSION = "0.5.1"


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


def _set_input(node, names, value):
    """Set input socket dengan fallback nama lintas versi Blender (4.x / 5.x / 6.x)."""
    if isinstance(names, str):
        names = (names,)
    for nm in names:
        if nm in node.inputs:
            node.inputs[nm].default_value = value
            return True
    return False


def _find_node(nt, name, node_type):
    if nt is None:
        return None
    node = nt.nodes.get(name)
    if node is not None:
        return node
    for n in nt.nodes:
        if n.type == node_type:
            return n
    return None


def _new_material(name, overwrite=False):
    old = bpy.data.materials.get(name)
    if old is not None and not overwrite:
        nt = ensure_nodes(old)
        return old, nt, _find_node(nt, "Principled BSDF", "BSDF_PRINCIPLED"), True
    if old is not None and overwrite:
        bpy.data.materials.remove(old, do_unlink=True)
    mat = bpy.data.materials.new(name)
    nt = ensure_nodes(mat)
    bsdf = _find_node(nt, "Principled BSDF", "BSDF_PRINCIPLED")
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        out = _find_node(nt, "Material Output", "OUTPUT_MATERIAL") or nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, False


def _add_micro_bump(nt, bsdf, scale=45.0, detail=5.0, strength=0.06, dist=0.002, vec_out=None):
    if vec_out is None:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        vec_out = tc.outputs["Object"]
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = detail
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = dist
    nt.links.new(vec_out, noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return noise, bump


# ---------------------------------------------------------------------------
# Wood presets
# ---------------------------------------------------------------------------
_WOOD_PRESETS = {
    "oak": ((0.30, 0.16, 0.07, 1.0), (0.58, 0.36, 0.17, 1.0), 0.30, 0.35),
    "plywood": ((0.36, 0.21, 0.10, 1.0), (0.64, 0.44, 0.23, 1.0), 0.32, 0.28),
    "walnut": ((0.12, 0.06, 0.03, 1.0), (0.28, 0.15, 0.07, 1.0), 0.28, 0.38),
    "teak": ((0.24, 0.11, 0.04, 1.0), (0.48, 0.24, 0.09, 1.0), 0.26, 0.42),
}


def make_wood(name="Mat_Kayu", preset="oak", grain_axis="X", coat=None, roughness=None, tex_scale=1.0, overwrite=False):
    """Kayu prosedural berserat realistis dengan clearcoat & micro-bump."""
    mat, nt, bsdf, reused = _new_material(name, overwrite=overwrite)
    if reused:
        return mat
    c0, c1, def_rough, def_coat = _WOOD_PRESETS.get(preset, _WOOD_PRESETS["oak"])

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    if grain_axis.upper() == "X":
        mp.inputs["Scale"].default_value = (1.4 * tex_scale, 8.5 * tex_scale, 8.5 * tex_scale)
    elif grain_axis.upper() == "Y":
        mp.inputs["Scale"].default_value = (8.5 * tex_scale, 1.4 * tex_scale, 8.5 * tex_scale)
    else:
        mp.inputs["Scale"].default_value = (8.5 * tex_scale, 8.5 * tex_scale, 1.4 * tex_scale)

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 8.5
    noise.inputs["Detail"].default_value = 7.0
    noise.inputs["Roughness"].default_value = 0.58
    noise.inputs["Distortion"].default_value = 0.35

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.24
    ramp.color_ramp.elements[0].color = c0
    ramp.color_ramp.elements[1].position = 0.78
    ramp.color_ramp.elements[1].color = c1

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.045
    bump.inputs["Distance"].default_value = 0.0015

    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_input(bsdf, "Roughness", def_rough if roughness is None else roughness)
    _set_input(bsdf, ("Coat Weight", "Clearcoat"), def_coat if coat is None else coat)
    _set_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.14)
    return mat


# ---------------------------------------------------------------------------
# Metal presets
# ---------------------------------------------------------------------------
_METAL_PRESETS = {
    "powder_dark": ((0.11, 0.125, 0.15, 1.0), 0.78, 0.38, 0.055),
    "steel": ((0.56, 0.58, 0.61, 1.0), 0.94, 0.26, 0.03),
    "chrome": ((0.88, 0.90, 0.93, 1.0), 1.00, 0.08, 0.0),
    "aluminum": ((0.76, 0.78, 0.81, 1.0), 0.92, 0.24, 0.025),
    "brushed_aluminum": ((0.78, 0.80, 0.83, 1.0), 0.95, 0.26, 0.045),
    "brushed_steel": ((0.52, 0.54, 0.57, 1.0), 0.96, 0.28, 0.050),
    "brass": ((0.78, 0.58, 0.22, 1.0), 0.96, 0.20, 0.02),
    "copper": ((0.82, 0.42, 0.26, 1.0), 0.96, 0.22, 0.02),
}


def make_metal(name="Mat_Logam", preset="powder_dark", color=None, roughness=None, brushed_axis="X", tex_scale=1.0, overwrite=False):
    mat, nt, bsdf, reused = _new_material(name, overwrite=overwrite)
    if reused:
        return mat
    c, metallic, def_rough, bump_str = _METAL_PRESETS.get(preset, _METAL_PRESETS["powder_dark"])
    _set_input(bsdf, "Base Color", c if color is None else color)
    _set_input(bsdf, "Metallic", metallic)
    _set_input(bsdf, "Roughness", def_rough if roughness is None else roughness)

    if str(preset).startswith("brushed_"):
        _set_input(bsdf, "Anisotropic", 0.65)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        ax = str(brushed_axis).upper()
        if ax == "Y":
            mp.inputs["Scale"].default_value = (18.0 * tex_scale, 1.2 * tex_scale, 18.0 * tex_scale)
        elif ax == "Z":
            mp.inputs["Scale"].default_value = (18.0 * tex_scale, 18.0 * tex_scale, 1.2 * tex_scale)
        else:
            mp.inputs["Scale"].default_value = (1.2 * tex_scale, 18.0 * tex_scale, 18.0 * tex_scale)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        _add_micro_bump(nt, bsdf, scale=60.0, detail=8.0, strength=bump_str, dist=0.0008, vec_out=mp.outputs["Vector"])
    elif bump_str > 0.0:
        _add_micro_bump(nt, bsdf, scale=95.0 * tex_scale, detail=6.0, strength=bump_str, dist=0.001)
    return mat


def make_car_paint(
    name="Mat_Cat_Otomotif",
    color=(0.10, 0.26, 0.58, 1.0),
    metallic=0.65,
    roughness=0.22,
    coat=0.88,
    coat_roughness=0.06,
    coat_ior=1.50,
    orange_peel=0.0,
    metallic_flakes=0.0,
    flake_scale=420.0,
    tex_scale=1.0,
    overwrite=False,
):
    """Cat bodi kendaraan/mecha solid maupun metalik dengan clearcoat, micro orange-peel, & metallic flakes halus."""
    mat, nt, bsdf, reused = _new_material(name, overwrite=overwrite)
    if reused:
        return mat
    _set_input(bsdf, "Base Color", color)
    _set_input(bsdf, "Metallic", metallic)
    _set_input(bsdf, "Roughness", roughness)
    _set_input(bsdf, ("Coat Weight", "Clearcoat"), coat)
    _set_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), coat_roughness)
    _set_input(bsdf, "Coat IOR", coat_ior)

    tc = None
    normal_out = None
    if orange_peel > 0.0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        _, bump_op = _add_micro_bump(nt, bsdf, scale=180.0 * tex_scale, detail=4.0, strength=orange_peel, dist=0.0008, vec_out=tc.outputs["Object"])
        normal_out = bump_op.outputs["Normal"]

    if metallic_flakes > 0.0:
        if tc is None:
            tc = nt.nodes.new("ShaderNodeTexCoord")
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.inputs["Scale"].default_value = float(flake_scale) * tex_scale
        nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])

        # Variasi mikro roughness & sedikit kilau serpihan metalik (realistis, tidak seperti glitter besar)
        map_r = nt.nodes.new("ShaderNodeMapRange")
        map_r.inputs["From Min"].default_value = 0.0
        map_r.inputs["From Max"].default_value = 1.0
        r_lo = max(0.06, float(roughness) - 0.07 * float(metallic_flakes))
        r_hi = min(0.55, float(roughness) + 0.09 * float(metallic_flakes))
        map_r.inputs["To Min"].default_value = r_lo
        map_r.inputs["To Max"].default_value = r_hi
        nt.links.new(vor.outputs["Distance"], map_r.inputs["Value"])
        nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

        bump_fl = nt.nodes.new("ShaderNodeBump")
        bump_fl.inputs["Strength"].default_value = min(0.12, 0.055 * float(metallic_flakes))
        bump_fl.inputs["Distance"].default_value = 0.0003
        nt.links.new(vor.outputs["Distance"], bump_fl.inputs["Height"])
        if normal_out is not None:
            nt.links.new(normal_out, bump_fl.inputs["Normal"])
        nt.links.new(bump_fl.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_carbon_fiber(
    name="Mat_Karbon_Twill",
    color_dark=(0.032, 0.035, 0.040, 1.0),
    color_light=(0.115, 0.122, 0.135, 1.0),
    coat=0.92,
    tex_scale=1.0,
    overwrite=False,
):
    """Serat karbon 2x2 twill prosedural dengan variasi roughness anyaman & clearcoat glossy."""
    mat, nt, bsdf, reused = _new_material(name, overwrite=overwrite)
    if reused:
        return mat
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0.0, 0.0, 0.785398)  # 45° diagonal twill
    mp.inputs["Scale"].default_value = (1.0 * tex_scale, 1.0 * tex_scale, 1.0 * tex_scale)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    chk = nt.nodes.new("ShaderNodeTexChecker")
    chk.inputs["Scale"].default_value = 180.0
    chk.inputs["Color1"].default_value = color_dark
    chk.inputs["Color2"].default_value = color_light
    nt.links.new(mp.outputs["Vector"], chk.inputs["Vector"])

    nt.links.new(chk.outputs["Color"], bsdf.inputs["Base Color"])

    map_r = nt.nodes.new("ShaderNodeMapRange")
    map_r.inputs["To Min"].default_value = 0.24
    map_r.inputs["To Max"].default_value = 0.44
    nt.links.new(chk.outputs["Fac"], map_r.inputs["Value"])
    nt.links.new(map_r.outputs["Result"], bsdf.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.11
    bump.inputs["Distance"].default_value = 0.0008
    nt.links.new(chk.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_input(bsdf, "Metallic", 0.22)
    _set_input(bsdf, "Anisotropic", 0.45)
    _set_input(bsdf, ("Coat Weight", "Clearcoat"), coat)
    _set_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.05)
    return mat


def make_glass(
    name="Mat_Kaca",
    tint=(0.88, 0.95, 0.98, 1.0),
    roughness=0.02,
    ior=1.50,
    alpha=0.28,
    mode="thin",
    overwrite=False,
):
    """Kaca transparan EEVEE/Cycles:
    - mode="thin" (default): jendela mobil/arsitektur/visor/lensa — BLENDED glossy bening tanpa bercak dithered!
    - mode="solid": balok kaca tebal/botol — DITHERED + Transmission 0.94 + raytrace refraction.
    """
    mat, nt, bsdf, reused = _new_material(name, overwrite=overwrite)
    if reused:
        return mat
    _set_input(bsdf, "Base Color", tint)
    _set_input(bsdf, "Metallic", 0.0)
    _set_input(bsdf, "Roughness", roughness)
    _set_input(bsdf, "IOR", ior)
    if str(mode).lower() == "solid":
        _set_input(bsdf, ("Transmission Weight", "Transmission"), 0.94)
        _set_input(bsdf, "Alpha", 1.0)
        if hasattr(mat, "use_raytrace_refraction"):
            mat.use_raytrace_refraction = True
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "DITHERED"
        if hasattr(mat, "use_backface_culling"):
            mat.use_backface_culling = False
    else:
        _set_input(bsdf, ("Specular IOR Level", "Specular"), 0.90)
        _set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.90)
        _set_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.02)
        _set_input(bsdf, ("Transmission Weight", "Transmission"), 0.0)
        _set_input(bsdf, "Alpha", alpha)
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "BLENDED"
        if hasattr(mat, "use_backface_culling"):
            mat.use_backface_culling = True
    return mat


def make_emission(name="Mat_Lampu_Emisi", color=(0.35, 0.82, 1.0, 1.0), strength=4.5, overwrite=False):
    """Material menyala untuk lampu, LED, layar, atau aksen sci-fi."""
    mat, nt, bsdf, reused = _new_material(name, overwrite=overwrite)
    if reused:
        return mat
    _set_input(bsdf, "Base Color", color)
    _set_input(bsdf, "Roughness", 0.15)
    _set_input(bsdf, ("Emission Color", "Emission"), color)
    _set_input(bsdf, "Emission Strength", strength)
    return mat


def make_rubber(name="Mat_Karet_Hitam", color=(0.035, 0.038, 0.042, 1.0), roughness=0.76, tex_scale=1.0, overwrite=False):
    mat, nt, bsdf, reused = _new_material(name, overwrite=overwrite)
    if reused:
        return mat
    _set_input(bsdf, "Base Color", color)
    _set_input(bsdf, "Roughness", roughness)
    _add_micro_bump(nt, bsdf, scale=140.0 * tex_scale, detail=5.0, strength=0.05, dist=0.001)
    return mat


def make_plastic(name="Mat_Plastik", color=(0.82, 0.84, 0.86, 1.0), glossy=False, roughness=None, grain=0.0, tex_scale=1.0, overwrite=False):
    """Plastik matte/glossy; set grain>0 (misal 0.045) untuk plastik bumper/dashboard/casing bertekstur."""
    mat, nt, bsdf, reused = _new_material(name, overwrite=overwrite)
    if reused:
        return mat
    _set_input(bsdf, "Base Color", color)
    _set_input(bsdf, "Metallic", 0.0)
    _set_input(bsdf, "Roughness", (0.16 if glossy else 0.44) if roughness is None else roughness)
    _set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.25 if glossy else 0.0)
    if grain > 0.0:
        _add_micro_bump(nt, bsdf, scale=220.0 * tex_scale, detail=6.0, strength=grain, dist=0.0012)
    return mat


def make_fabric(name="Mat_Kain", color=(0.18, 0.26, 0.38, 1.0), tex_scale=1.0, overwrite=False):
    mat, nt, bsdf, reused = _new_material(name, overwrite=overwrite)
    if reused:
        return mat
    _set_input(bsdf, "Base Color", color)
    _set_input(bsdf, "Roughness", 0.88)
    _set_input(bsdf, ("Sheen Weight", "Sheen"), 0.65)
    _add_micro_bump(nt, bsdf, scale=220.0 * tex_scale, detail=8.0, strength=0.14, dist=0.0015)
    return mat


def make_leather(name="Mat_Kulit", color=(0.16, 0.09, 0.05, 1.0), tex_scale=1.0, overwrite=False):
    mat, nt, bsdf, reused = _new_material(name, overwrite=overwrite)
    if reused:
        return mat
    _set_input(bsdf, "Base Color", color)
    _set_input(bsdf, "Roughness", 0.42)
    _set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.15)
    _add_micro_bump(nt, bsdf, scale=120.0 * tex_scale, detail=6.0, strength=0.10, dist=0.0015)
    return mat


def make_concrete(name="Mat_Beton", color_dark=(0.30, 0.31, 0.32, 1.0), color_light=(0.48, 0.49, 0.50, 1.0), tex_scale=1.0, overwrite=False):
    mat, nt, bsdf, reused = _new_material(name, overwrite=overwrite)
    if reused:
        return mat
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 6.5 * tex_scale
    noise.inputs["Detail"].default_value = 10.0
    noise.inputs["Roughness"].default_value = 0.68
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = color_dark
    ramp.color_ramp.elements[1].color = color_light
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.16
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    _set_input(bsdf, "Roughness", 0.82)
    return mat


def make_ceramic(name="Mat_Keramik", color=(0.90, 0.89, 0.86, 1.0), overwrite=False):
    mat, nt, bsdf, reused = _new_material(name, overwrite=overwrite)
    if reused:
        return mat
    _set_input(bsdf, "Base Color", color)
    _set_input(bsdf, "Roughness", 0.12)
    _set_input(bsdf, ("Coat Weight", "Clearcoat"), 0.70)
    _set_input(bsdf, ("Coat Roughness", "Clearcoat Roughness"), 0.04)
    return mat


def make_studio_floor(name="Mat_Lantai_Studio", color=(0.28, 0.30, 0.34, 1.0), roughness=0.64, overwrite=False):
    mat, nt, bsdf, reused = _new_material(name, overwrite=overwrite)
    if reused:
        return mat
    _set_input(bsdf, "Base Color", color)
    _set_input(bsdf, "Roughness", roughness)
    return mat


def build_material_library(tex_scale=1.0):
    """Bangun paket material dasar serbaguna untuk dipakai cepat di demo."""
    return {
        "wood": make_wood("Mat_Kayu_Pernis", preset="oak", tex_scale=tex_scale),
        "wood_walnut": make_wood("Mat_Kayu_Walnut", preset="walnut", tex_scale=tex_scale),
        "metal": make_metal("Mat_Besi_PowderCoat", preset="powder_dark", tex_scale=tex_scale),
        "steel": make_metal("Mat_Baja", preset="steel", tex_scale=tex_scale),
        "brushed_aluminum": make_metal("Mat_Alumunium_Brushed", preset="brushed_aluminum", tex_scale=tex_scale),
        "brushed_steel": make_metal("Mat_Baja_Brushed", preset="brushed_steel", tex_scale=tex_scale),
        "carbon": make_carbon_fiber("Mat_Karbon_Twill", tex_scale=tex_scale),
        "chrome": make_metal("Mat_Krom", preset="chrome", tex_scale=tex_scale),
        "brass": make_metal("Mat_Kuningan", preset="brass", tex_scale=tex_scale),
        "paint": make_car_paint("Mat_Cat_Metalik"),
        "glass": make_glass("Mat_Kaca"),
        "glow": make_emission("Mat_Lampu_Emisi"),
        "rubber": make_rubber("Mat_Karet_Hitam", tex_scale=tex_scale),
        "plastic": make_plastic("Mat_Plastik"),
        "fabric": make_fabric("Mat_Kain", tex_scale=tex_scale),
        "leather": make_leather("Mat_Kulit", tex_scale=tex_scale),
        "concrete": make_concrete("Mat_Beton", tex_scale=tex_scale),
        "ceramic": make_ceramic("Mat_Keramik"),
        "floor": make_studio_floor("Mat_Lantai_Studio"),
    }
