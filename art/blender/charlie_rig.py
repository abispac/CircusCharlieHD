"""Charlie, built from code so every stage renders the same character.

Run inside Blender:  blender -b --python art/blender/charlie_rig.py
builds the character and saves art/blender/charlie.blend.  The stage scripts
(render_stage2.py, ...) import build_charlie() from here, pose the rig and
render; they never model anything themselves, so the face, the outfit and
the proportions can only change in this file.  The model sheet is
art/source/refs/charlie-turnaround.jpg.

The body is metaballs -- soft blobs that melt into each other -- converted
to meshes and weighted to the rig by distance to the bones, so the chubby
cartoon volumes bend at the joints without seams.  Hard details (eyes,
hat, belt, buttons, laces) are ordinary meshes pinned to one bone each.

Units: 1.0 ~ the head's diameter.  Charlie stands about 3.6 units from
sole to the top of his hair; the hat adds its cone.  He faces +X, the
camera looks along +Y, so +X is screen-right.
"""
import math
import os

import bpy
from mathutils import Vector

# ---------------------------------------------------------------- palette
COLORS = {
    "skin":      (1.00, 0.82, 0.66),
    "hair":      (0.98, 0.76, 0.18),
    "hat_a":     (0.08, 0.32, 0.86),
    "hat_b":     (0.70, 0.86, 1.00),
    "pompom_r":  (0.90, 0.10, 0.10),
    "pompom_y":  (1.00, 0.85, 0.10),
    "pompom_b":  (0.12, 0.40, 0.90),
    "nose":      (0.92, 0.08, 0.08),
    "cheek":     (0.30, 0.58, 1.00),
    "eye_white": (1.00, 1.00, 1.00),
    "eye_blue":  (0.12, 0.40, 0.88),
    "pupil":     (0.02, 0.02, 0.03),
    "mouth":     (0.62, 0.08, 0.10),
    "shirt":     (0.72, 0.07, 0.09),
    "collar":    (0.58, 0.05, 0.07),
    "strap":     (0.82, 0.10, 0.08),
    "clip":      (0.95, 0.72, 0.15),
    "button":    (1.00, 0.85, 0.10),
    "pants":     (0.88, 0.14, 0.08),
    "sock":      (1.00, 0.85, 0.10),
    "lace":      (0.90, 0.12, 0.10),
    "shoe":      (0.10, 0.32, 0.88),
}

_materials = {}
HERE = os.path.dirname(os.path.abspath(__file__))


def srgb_to_linear(c):
    """COLORS are the sRGB values seen in the painted references; the
    shader nodes want linear light."""
    out = []
    for v in c:
        out.append(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def rgb(name):
    return srgb_to_linear(COLORS[name])


# the painted look: a lit tone, a warm darker shade, a thin core shadow
SHADE = (0.60, 0.42, 0.44, 1.0)
SHADE_CORE = (0.46, 0.30, 0.34, 1.0)
LIT_AT = 0.20
CORE_AT = 0.08


def _cel_tree(mat, color_socket_source=None, color=None, flat=False):
    """Two-tone cel shading: the diffuse light is thresholded, so every
    surface is a lit tone and a shade tone of its own colour (plus a thin
    darker band at the terminator) -- the painted look."""
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Strength"].default_value = 1.0
    nt.links.new(emit.outputs[0], out.inputs[0])
    if color is not None:
        base = nt.nodes.new("ShaderNodeRGB")
        base.outputs[0].default_value = (*srgb_to_linear(color), 1.0)
        base_out = base.outputs[0]
    else:
        base_out = color_socket_source
    if flat:
        nt.links.new(base_out, emit.inputs["Color"])
        return nt
    diffuse = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diffuse.inputs["Color"].default_value = (1, 1, 1, 1)
    to_rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    nt.links.new(diffuse.outputs[0], to_rgb.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = SHADE_CORE
    ramp.color_ramp.elements[1].position = LIT_AT
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    e = ramp.color_ramp.elements.new(CORE_AT)
    e.color = SHADE
    nt.links.new(to_rgb.outputs["Color"], ramp.inputs["Fac"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    nt.links.new(base_out, mix.inputs[6])
    nt.links.new(ramp.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], emit.inputs["Color"])
    return nt


def material(name, flat=False):
    key = (name, flat)
    if key in _materials:
        return _materials[key]
    mat = bpy.data.materials.new(name)
    _cel_tree(mat, color=COLORS[name], flat=flat)
    _materials[key] = mat
    return mat


def stripe_material(name, color_a, color_b, axis="Z", period=0.3):
    key = ("stripes", name)
    if key in _materials:
        return _materials[key]
    mat = bpy.data.materials.new(name)
    _cel_tree_with_source(mat, lambda nt: _stripes(nt, color_a, color_b, axis, period))
    _materials[key] = mat
    return mat


def _stripes(nt, color_a, color_b, axis, period):
    coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(coord.outputs["Object"], sep.inputs[0])
    div = nt.nodes.new("ShaderNodeMath")
    div.operation = "DIVIDE"
    div.inputs[1].default_value = period
    nt.links.new(sep.outputs[axis], div.inputs[0])
    frac = nt.nodes.new("ShaderNodeMath")
    frac.operation = "FRACT"
    nt.links.new(div.outputs[0], frac.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].color = (*rgb(color_a), 1.0)
    ramp.color_ramp.elements[1].position = 0.5
    ramp.color_ramp.elements[1].color = (*rgb(color_b), 1.0)
    nt.links.new(frac.outputs[0], ramp.inputs[0])
    return ramp.outputs["Color"]


def _image(nt, filename):
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(os.path.join(HERE, "textures", filename))
    tex.interpolation = "Closest"
    return tex.outputs["Color"]


def _banded(nt, base_name, bands):
    """Base colour with painted image strips wrapped around the body between
    z ranges: bands = [(filename, z0, z1, repeats), ...]."""
    base = nt.nodes.new("ShaderNodeRGB")
    base.outputs[0].default_value = (*rgb(base_name), 1.0)
    current = base.outputs[0]
    uv_xy = nt.nodes.new("ShaderNodeUVMap")
    uv_xy.uv_map = "restxy"
    uv_z = nt.nodes.new("ShaderNodeUVMap")
    uv_z.uv_map = "restz"
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv_xy.outputs[0], sep.inputs[0])
    sep_z = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv_z.outputs[0], sep_z.inputs[0])
    angle = nt.nodes.new("ShaderNodeMath")
    angle.operation = "ARCTAN2"
    nt.links.new(sep.outputs["Y"], angle.inputs[0])
    nt.links.new(sep.outputs["X"], angle.inputs[1])
    for filename, z0, z1, repeats in bands:
        u = nt.nodes.new("ShaderNodeMath")
        u.operation = "MULTIPLY"
        u.inputs[1].default_value = repeats / (2 * math.pi)
        nt.links.new(angle.outputs[0], u.inputs[0])
        v = nt.nodes.new("ShaderNodeMapRange")
        v.inputs["From Min"].default_value = z0
        v.inputs["From Max"].default_value = z1
        v.clamp = False
        nt.links.new(sep_z.outputs["X"], v.inputs["Value"])
        vec = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(u.outputs[0], vec.inputs["X"])
        nt.links.new(v.outputs[0], vec.inputs["Y"])
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(os.path.join(HERE, "textures", filename))
        tex.interpolation = "Closest"
        tex.extension = "REPEAT"
        nt.links.new(vec.outputs[0], tex.inputs["Vector"])
        # inside the band?  (0 <= v <= 1)
        lo = nt.nodes.new("ShaderNodeMath")
        lo.operation = "GREATER_THAN"
        lo.inputs[1].default_value = 0.0
        nt.links.new(v.outputs[0], lo.inputs[0])
        hi = nt.nodes.new("ShaderNodeMath")
        hi.operation = "LESS_THAN"
        hi.inputs[1].default_value = 1.0
        nt.links.new(v.outputs[0], hi.inputs[0])
        both = nt.nodes.new("ShaderNodeMath")
        both.operation = "MULTIPLY"
        nt.links.new(lo.outputs[0], both.inputs[0])
        nt.links.new(hi.outputs[0], both.inputs[1])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        nt.links.new(both.outputs[0], mix.inputs["Factor"])
        nt.links.new(current, mix.inputs[6])
        nt.links.new(tex.outputs["Color"], mix.inputs[7])
        current = mix.outputs[2]
    return current


def banded_material(name, base_name, bands):
    key = ("banded", name)
    if key in _materials:
        return _materials[key]
    mat = bpy.data.materials.new(name)
    _cel_tree_with_source(mat, lambda nt: _banded(nt, base_name, bands))
    _materials[key] = mat
    return mat


def _cel_tree_with_source(mat, make_source):
    """Cel tree whose base colour comes from nodes built by make_source(nt)."""
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    source = make_source(nt)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emit = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(emit.outputs[0], out.inputs[0])
    diffuse = nt.nodes.new("ShaderNodeBsdfDiffuse")
    to_rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    nt.links.new(diffuse.outputs[0], to_rgb.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].color = SHADE_CORE
    ramp.color_ramp.elements[1].position = LIT_AT
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    e = ramp.color_ramp.elements.new(CORE_AT)
    e.color = SHADE
    nt.links.new(to_rgb.outputs["Color"], ramp.inputs["Fac"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    nt.links.new(source, mix.inputs[6])
    nt.links.new(ramp.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], emit.inputs["Color"])
    return mat


def image_material(name, filename):
    key = ("image", name)
    if key in _materials:
        return _materials[key]
    mat = bpy.data.materials.new(name)
    _cel_tree_with_source(mat, lambda nt: _image(nt, filename))
    _materials[key] = mat
    return mat


# ---------------------------------------------------------------- skeleton
SOLE_Z = 0.0
ANKLE_Z = 0.26
KNEE_Z = 0.70
HIP_Z = 1.18
WAIST_Z = 1.60
CHEST_TOP_Z = 2.34
NECK_TOP_Z = 2.50
HEAD_C = Vector((0.0, 0.0, 3.06))
HEAD_R = 0.62
SHOULDER_Y = 0.46
HIP_Y = 0.21
ELBOW_Z = 1.74
WRIST_Z = 1.24

BONES = {
    "root":   ((0, 0, 0.0), (0, 0, 0.3), None),
    "hips":   ((0, 0, HIP_Z), (0, 0, WAIST_Z), "root"),
    "chest":  ((0, 0, WAIST_Z), (0, 0, CHEST_TOP_Z), "hips"),
    "head":   ((0, 0, NECK_TOP_Z - 0.1), (0, 0, HEAD_C.z + HEAD_R), "chest"),
    "hat":    ((0.0, 0, HEAD_C.z + 0.40), (-0.5, 0, HEAD_C.z + 1.3), "head"),
    "arm.L":  ((0, SHOULDER_Y, CHEST_TOP_Z - 0.04), (0, SHOULDER_Y + 0.08, ELBOW_Z), "chest"),
    "fore.L": ((0, SHOULDER_Y + 0.08, ELBOW_Z), (0, SHOULDER_Y + 0.14, WRIST_Z), "arm.L"),
    "arm.R":  ((0, -SHOULDER_Y, CHEST_TOP_Z - 0.04), (0, -SHOULDER_Y - 0.08, ELBOW_Z), "chest"),
    "fore.R": ((0, -SHOULDER_Y - 0.08, ELBOW_Z), (0, -SHOULDER_Y - 0.14, WRIST_Z), "arm.R"),
    "leg.L":  ((0, HIP_Y, HIP_Z), (0, HIP_Y, KNEE_Z), "hips"),
    "shin.L": ((0, HIP_Y, KNEE_Z), (0, HIP_Y, ANKLE_Z), "leg.L"),
    "foot.L": ((0, HIP_Y, ANKLE_Z), (0.45, HIP_Y, 0.12), "shin.L"),
    "leg.R":  ((0, -HIP_Y, HIP_Z), (0, -HIP_Y, KNEE_Z), "hips"),
    "shin.R": ((0, -HIP_Y, KNEE_Z), (0, -HIP_Y, ANKLE_Z), "leg.R"),
    "foot.R": ((0, -HIP_Y, ANKLE_Z), (0.45, -HIP_Y, 0.12), "shin.R"),
}


def build_armature():
    arm_data = bpy.data.armatures.new("CharlieRig")
    rig = bpy.data.objects.new("CharlieRig", arm_data)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for name, (head, tail, parent) in BONES.items():
        bone = arm_data.edit_bones.new(name)
        bone.head = Vector(head)
        bone.tail = Vector(tail)
        bone.use_connect = False
        if parent:
            bone.parent = arm_data.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in rig.pose.bones:
        pb.rotation_mode = "XYZ"
    return rig


# ---------------------------------------------------------------- helpers
def _mesh_object(name, bone, mat):
    obj = bpy.context.active_object
    obj.name = name
    obj["bone"] = bone
    obj.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return obj


def sphere(name, bone, mat, center, radius, scale=(1, 1, 1), rot=(0, 0, 0),
           segments=24, rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings,
                                         radius=radius, location=center,
                                         rotation=rot, scale=scale)
    return _mesh_object(name, bone, mat)


def capsule(name, bone, mat, a, b, radius_a, radius_b=None, segments=16):
    radius_b = radius_a if radius_b is None else radius_b
    a, b = Vector(a), Vector(b)
    axis = b - a
    rot = axis.to_track_quat("Z", "Y").to_euler()
    bpy.ops.mesh.primitive_cone_add(vertices=segments, radius1=radius_a,
                                    radius2=radius_b, depth=axis.length,
                                    location=(a + b) / 2, rotation=rot)
    body = _mesh_object(name, bone, mat)
    return [body, sphere(name + ".a", bone, mat, a, radius_a, segments=segments, rings=10),
            sphere(name + ".b", bone, mat, b, radius_b, segments=segments, rings=10)]


class Blob:
    """A metaball family: blobs of one material that melt together."""

    def __init__(self, name, mat, bones, resolution=0.045, threshold=0.6):
        self.mb = bpy.data.metaballs.new(name)
        self.mb.resolution = resolution
        self.mb.threshold = threshold
        self.mb.render_resolution = resolution
        self.obj = bpy.data.objects.new(name, self.mb)
        bpy.context.scene.collection.objects.link(self.obj)
        self.mat = mat
        self.bones = bones          # bones this mesh may be weighted to

    def ball(self, center, visible_radius, scale=None, stiffness=2.0):
        e = self.mb.elements.new()
        e.co = Vector(center)
        # a lone ball shows at about 0.7 of its influence radius
        e.radius = visible_radius / 0.7
        e.stiffness = stiffness
        if scale is not None:
            e.type = "ELLIPSOID"
            e.size_x, e.size_y, e.size_z = scale
        return e

    def chain(self, a, b, r_a, r_b, count=4):
        a, b = Vector(a), Vector(b)
        for i in range(count):
            t = i / max(1, count - 1)
            self.ball(a.lerp(b, t), r_a + (r_b - r_a) * t)

    def to_mesh(self):
        bpy.ops.object.select_all(action="DESELECT")
        self.obj.select_set(True)
        bpy.context.view_layer.objects.active = self.obj
        bpy.ops.object.convert(target="MESH")
        obj = bpy.context.active_object
        obj.data.materials.append(self.mat)
        for poly in obj.data.polygons:
            poly.use_smooth = True
        obj["bones"] = ",".join(self.bones)
        # rest-pose coordinates, kept as UVs so painted bands stay put when
        # the armature bends the mesh
        mesh = obj.data
        xy = mesh.uv_layers.new(name="restxy")
        z = mesh.uv_layers.new(name="restz")
        for loop in mesh.loops:
            co = mesh.vertices[loop.vertex_index].co
            xy.data[loop.index].uv = (co.x, co.y)
            z.data[loop.index].uv = (co.z, 0.0)
        return obj


# ---------------------------------------------------------------- the body
def build_body():
    parts = []
    H = HEAD_C
    skin = material("skin")

    # --- skin: head, chubby cheeks, chin, ears, neck, hands ----------------
    s = Blob("Skin", skin, ["head", "chest", "fore.L", "fore.R"])
    s.ball(H, HEAD_R, scale=(1.0, 0.96, 1.0))
    s.ball(H + Vector((0.22, 0.40, -0.20)), 0.30)
    s.ball(H + Vector((0.22, -0.40, -0.20)), 0.30)
    s.ball(H + Vector((0.26, 0.0, -0.42)), 0.24)      # chin
    s.ball(H + Vector((-0.04, 0.62, -0.02)), 0.14)    # ears
    s.ball(H + Vector((-0.04, -0.62, -0.02)), 0.14)
    s.chain(H + Vector((0, 0, -0.55)), (0, 0, CHEST_TOP_Z - 0.02), 0.19, 0.21, 3)
    for side, sg in (("L", 1), ("R", -1)):
        wrist = Vector(BONES[f"fore.{side}"][1])
        s.ball(wrist + Vector((0.02, 0, -0.12)), 0.17, scale=(1.0, 0.75, 1.15))
        s.ball(wrist + Vector((0.08, 0, -0.22)), 0.11)
    parts.append(s.to_mesh())

    # --- hair: a soft blond mop with a wavy fringe --------------------------
    h = Blob("Hair", material("hair"), ["head"])
    h.ball(H + Vector((-0.18, 0, 0.30)), 0.60, scale=(1.02, 1.08, 0.78))
    for (dx, dy, dz, r) in [
            (0.26, 0.00, 0.60, 0.20), (0.32, 0.30, 0.54, 0.18), (0.32, -0.30, 0.54, 0.18),
            (0.22, 0.54, 0.42, 0.17), (0.22, -0.54, 0.42, 0.17),
            (0.00, 0.66, 0.26, 0.18), (0.00, -0.66, 0.26, 0.18),
            (-0.32, 0.62, 0.14, 0.18), (-0.32, -0.62, 0.14, 0.18),
            (-0.58, 0.30, 0.00, 0.20), (-0.58, -0.30, 0.00, 0.20), (-0.66, 0.0, -0.10, 0.20),
            (0.40, 0.14, 0.50, 0.12), (0.40, -0.14, 0.50, 0.12), (0.38, 0.44, 0.40, 0.11),
            (0.38, -0.44, 0.40, 0.11)]:
        h.ball(H + Vector((dx, dy, dz)), r)
    parts.append(h.to_mesh())

    # --- face details (hard meshes) -------------------------------------------
    parts.append(sphere("nose", "head", material("nose"), H + Vector((0.60, 0, -0.12)), 0.18))
    white, blue, pupil = material("eye_white", flat=True), material("eye_blue", flat=True), material("pupil", flat=True)
    cheek, hair_m = material("cheek", flat=True), material("hair")
    for sg in (1, -1):
        a = math.radians(34.0) * sg
        n = Vector((math.cos(a), math.sin(a), 0.0))
        ec = H + n * 0.53 + Vector((0.0, 0.0, 0.10))
        parts.append(sphere(f"eye.{sg}", "head", white, ec, 0.155, scale=(0.5, 1.0, 1.2), rot=(0, 0, a)))
        parts.append(sphere(f"iris.{sg}", "head", blue, ec + n * 0.065 + Vector((0, 0, -0.01)), 0.105,
                            scale=(0.5, 1.0, 1.0), rot=(0, 0, a)))
        parts.append(sphere(f"pupil.{sg}", "head", pupil, ec + n * 0.11 + Vector((0, 0, -0.01)), 0.058,
                            scale=(0.5, 1.0, 1.0), rot=(0, 0, a)))
        parts.append(sphere(f"glint.{sg}", "head", white, ec + n * 0.15 + Vector((0, 0.03 * sg, 0.04)), 0.028,
                            scale=(0.5, 1.0, 1.0), rot=(0, 0, a)))
        parts.append(sphere(f"brow.{sg}", "head", hair_m, ec + n * 0.03 + Vector((0, 0, 0.24)), 0.12,
                            scale=(0.35, 1.0, 0.26), rot=(math.radians(-10 * sg), 0, a)))
        ca = math.radians(55.0) * sg
        cn = Vector((math.cos(ca), math.sin(ca), 0.0))
        parts.append(sphere(f"cheek.{sg}", "head", cheek, H + cn * 0.66 + Vector((0.08, 0, -0.20)), 0.10,
                            scale=(0.3, 1, 0.85), rot=(0, 0, ca)))
    # mouth: a tube on the face, corners lifted
    pts = []
    for k in range(25):
        phi = math.radians(-36 + 72 * k / 24)
        z = -0.30 + 0.08 * (1 - math.cos(phi)) / (1 - math.cos(math.radians(36)))
        r = HEAD_R + 0.10
        horizontal = math.sqrt(max(r * r - z * z, 0.0))
        pts.append(H + Vector((horizontal * math.cos(phi) + 0.10, horizontal * math.sin(phi), z)))
    curve = bpy.data.curves.new("smile", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = 0.024
    curve.bevel_resolution = 4
    curve.use_fill_caps = True
    spline = curve.splines.new("POLY")
    spline.points.add(len(pts) - 1)
    for point, co in zip(spline.points, pts):
        point.co = (*co, 1.0)
    smile = bpy.data.objects.new("smile", curve)
    bpy.context.scene.collection.objects.link(smile)
    bpy.ops.object.select_all(action="DESELECT")
    smile.select_set(True)
    bpy.context.view_layer.objects.active = smile
    bpy.ops.object.convert(target="MESH")
    smile = bpy.context.active_object
    smile["bone"] = "head"
    smile.data.materials.append(material("mouth", flat=True))
    bpy.ops.object.shade_smooth()
    parts.append(smile)

    # --- hat: striped cone that bends back, three pompoms -------------------
    hat = stripe_material("hat", "hat_a", "hat_b", axis="Z", period=0.34)
    base = H + Vector((0.04, 0, 0.42))
    mid = H + Vector((-0.30, 0, 1.28))
    tip = H + Vector((-0.98, 0, 1.46))
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.68, radius2=0.26,
                                    depth=(mid - base).length, location=(base + mid) / 2,
                                    rotation=(mid - base).to_track_quat("Z", "Y").to_euler())
    parts.append(_mesh_object("hat.lower", "hat", hat))
    parts.append(sphere("hat.knee", "hat", hat, mid, 0.26))
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.26, radius2=0.06,
                                    depth=(tip - mid).length, location=(mid + tip) / 2,
                                    rotation=(tip - mid).to_track_quat("Z", "Y").to_euler())
    parts.append(_mesh_object("hat.upper", "hat", hat))
    parts.append(sphere("hat.brim", "hat", material("hat_a"), base, 0.69, scale=(1, 1, 0.18),
                        rot=(0, math.radians(-16), 0)))
    parts.append(sphere("pompom.b", "hat", material("pompom_b"), tip + Vector((-0.02, 0.0, 0.17)), 0.16))
    parts.append(sphere("pompom.r", "hat", material("pompom_r"), tip + Vector((-0.22, 0.0, -0.06)), 0.16))
    parts.append(sphere("pompom.y", "hat", material("pompom_y"), tip + Vector((-0.46, 0.0, -0.20)), 0.16))

    # --- shirt: torso, shoulders, sleeves with cuffs -------------------------
    chest_c = (WAIST_Z + CHEST_TOP_Z) / 2 + 0.02
    band = (chest_c + 0.06, chest_c + 0.26)
    belt = (WAIST_Z - 0.08, WAIST_Z + 0.08)
    shirt_mat = banded_material("shirt-banded", "shirt",
                                [("zigzag.png", band[0], band[1], 5), ("belt.png", belt[0], belt[1], 4)])
    sh = Blob("Torso", shirt_mat, ["chest"])
    sh.ball((0.0, 0, chest_c), 0.56, scale=(0.84, 1.0, 0.80))
    sh.ball((0.0, 0, chest_c - 0.2), 0.50, scale=(0.9, 1.0, 0.6))
    sh.ball((0.02, 0, CHEST_TOP_Z - 0.14), 0.40, scale=(0.85, 1.3, 0.55))    # shoulders
    parts.append(sh.to_mesh())
    sh = Blob("Sleeves", material("shirt"), ["arm.L", "arm.R", "fore.L", "fore.R"])
    for side in ("L", "R"):
        a0, a1 = Vector(BONES[f"arm.{side}"][0]), Vector(BONES[f"arm.{side}"][1])
        f0, f1 = Vector(BONES[f"fore.{side}"][0]), Vector(BONES[f"fore.{side}"][1])
        sh.ball(a0 + Vector((0, 0, 0.02)), 0.20)
        sh.chain(a0, a1, 0.17, 0.15, 4)
        sh.chain(f0, f1 - Vector((0, 0, 0.02)), 0.15, 0.145, 4)
        sh.ball(f1 - Vector((0, 0, 0.0)), 0.165)                                 # cuff
    parts.append(sh.to_mesh())

    # --- trousers: belly, thighs, shins, puffy cuffs --------------------------
    pants_mat = banded_material("pants-banded", "pants", [("belt.png", belt[0], belt[1], 4)])
    pa = Blob("Pants", pants_mat, ["hips", "leg.L", "leg.R", "shin.L", "shin.R"])
    pa.ball((0.05, 0, (HIP_Z + WAIST_Z) / 2 - 0.02), 0.58, scale=(0.9, 1.0, 0.70))
    pa.ball((0.02, 0, HIP_Z + 0.04), 0.46, scale=(0.95, 1.1, 0.6))
    for side in ("L", "R"):
        l0, l1 = Vector(BONES[f"leg.{side}"][0]), Vector(BONES[f"leg.{side}"][1])
        s0, s1 = Vector(BONES[f"shin.{side}"][0]), Vector(BONES[f"shin.{side}"][1])
        pa.chain(l0 + Vector((0, 0, 0.1)), l1, 0.26, 0.21, 4)
        pa.chain(s0, s0.lerp(s1, 0.72), 0.21, 0.19, 3)
        pa.ball(s0.lerp(s1, 0.76), 0.22, scale=(1.05, 1.05, 0.7))             # cuff
    parts.append(pa.to_mesh())

    # --- socks and shoes -------------------------------------------------------
    so = Blob("Socks", material("sock"), ["shin.L", "shin.R", "foot.L", "foot.R"])
    shoe = Blob("Shoes", material("shoe"), ["foot.L", "foot.R"])
    for side in ("L", "R"):
        s0, s1 = Vector(BONES[f"shin.{side}"][0]), Vector(BONES[f"shin.{side}"][1])
        fh = Vector(BONES[f"foot.{side}"][0])
        so.chain(s0.lerp(s1, 0.8), s1 + Vector((0.02, 0, -0.02)), 0.14, 0.15, 3)
        so.ball(fh + Vector((0.10, 0, 0.0)), 0.17, scale=(1.2, 0.95, 0.8))        # yellow upper
        shoe.ball(fh + Vector((-0.10, 0, -0.06)), 0.19, scale=(1.0, 1.0, 0.9))   # heel
        shoe.ball(fh + Vector((0.20, 0, -0.08)), 0.21, scale=(1.5, 1.0, 0.72))
        shoe.ball(fh + Vector((0.52, 0, -0.02)), 0.16, scale=(1.0, 0.85, 0.85))
        shoe.ball(fh + Vector((0.66, 0, 0.10)), 0.10)
        shoe.ball(fh + Vector((0.70, 0, 0.22)), 0.07)                             # curled tip
    parts.append(so.to_mesh())
    parts.append(shoe.to_mesh())

    # --- hard clothing details ---------------------------------------------------
    parts.append(sphere("collar", "chest", material("collar"), (0.02, 0, CHEST_TOP_Z + 0.04), 0.31,
                        scale=(1.0, 1.0, 0.28)))
    strap, clip = material("strap"), material("clip")
    for sg in (1, -1):
        y = sg * 0.19
        parts += capsule(f"strap.front.{sg}", "chest", strap, (0.53, y, WAIST_Z + 0.09),
                         (0.14, y + sg * 0.07, CHEST_TOP_Z + 0.08), 0.055)
        parts += capsule(f"strap.back.{sg}", "chest", strap, (-0.48, y, WAIST_Z + 0.09),
                         (-0.16, y + sg * 0.07, CHEST_TOP_Z + 0.08), 0.055)
        parts.append(sphere(f"clip.{sg}", "chest", clip, (0.55, y, WAIST_Z + 0.12), 0.065, scale=(0.5, 1, 1)))
    lace = material("lace")
    for side, sg in (("L", 1), ("R", -1)):
        fh = Vector(BONES[f"foot.{side}"][0])
        for k in range(3):
            parts.append(sphere(f"lace.{side}.{k}", f"foot.{side}", lace,
                                fh + Vector((0.12 + 0.07 * k, 0, 0.16 - 0.03 * k)), 0.035, scale=(1, 2.4, 0.6)))
    return parts


# ---------------------------------------------------------------- binding
def _segment_distance(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-9)))
    return (p - (a + ab * t)).length


def attach(parts, rig):
    """Join everything into one mesh bound to the rig.  Hard parts are
    weighted 100% to their bone; blob meshes are weighted by distance to
    their allowed bones, so the volumes bend smoothly at the joints."""
    flat = []
    for item in parts:
        flat.extend(item if isinstance(item, list) else [item])
    parts = flat
    segments = {name: (Vector(h), Vector(t)) for name, (h, t, _) in BONES.items()}
    for obj in parts:
        obj.vertex_groups.clear()
        if "bones" in obj:
            allowed = obj["bones"].split(",")
            groups = {b: obj.vertex_groups.new(name=b) for b in allowed}
            for v in obj.data.vertices:
                p = obj.matrix_world @ v.co
                dists = sorted((_segment_distance(p, *segments[b]), b) for b in allowed)
                d0, b0 = dists[0]
                if len(dists) == 1 or dists[1][0] - d0 > 0.22:
                    groups[b0].add([v.index], 1.0, "REPLACE")
                else:
                    d1, b1 = dists[1]
                    # inside the joint zone: blend by closeness
                    w0 = 0.5 + 0.5 * (d1 - d0) / 0.22
                    groups[b0].add([v.index], w0, "REPLACE")
                    groups[b1].add([v.index], 1.0 - w0, "REPLACE")
        else:
            vg = obj.vertex_groups.new(name=obj["bone"])
            vg.add(list(range(len(obj.data.vertices))), 1.0, "REPLACE")
    bpy.ops.object.select_all(action="DESELECT")
    for obj in parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    body = bpy.context.active_object
    body.name = "Charlie"
    body.parent = rig
    mod = body.modifiers.new("Armature", "ARMATURE")
    mod.object = rig
    return body


def build_charlie():
    """Fresh scene with Charlie and his rig; returns (rig, body)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rig = build_armature()
    parts = build_body()
    body = attach(parts, rig)
    bpy.ops.object.select_all(action="DESELECT")
    return rig, body


if __name__ == "__main__":
    build_charlie()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "charlie.blend"))
    print("Saved", os.path.join(HERE, "charlie.blend"))
