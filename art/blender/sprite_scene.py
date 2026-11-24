"""Camera, light and render settings shared by every sprite sheet.

Orthographic side camera on +X-facing Charlie (screen-right is +X), one
key light for the two-tone cel shading, ink outline, transparent background.
Eevee renders it (headless Linux needs `xvfb-run -a blender -b ...`; a Mac
runs it as is).  px_per_unit decides the sprite's size: 70 px/unit makes
Charlie about 250 px tall without his hat.
"""
import math

import bpy
from mathutils import Vector


def setup(scene, px_per_unit=70.0, width=400, height=440, view="side",
          ground_z=0.0, samples=16, outline=2.2, yaw=0.0):
    cam_data = bpy.data.cameras.new("SpriteCam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = max(width, height) / px_per_unit
    cam_data.clip_end = 100
    cam = bpy.data.objects.new("SpriteCam", cam_data)
    scene.collection.objects.link(cam)
    centre_z = ground_z + (max(width, height) / px_per_unit) / 2.0 - 0.30
    if view == "side":
        angle = math.radians(yaw)
        cam.location = Vector((math.sin(angle) * 20, -math.cos(angle) * 20, centre_z))
        cam.rotation_euler = (math.pi / 2, 0, angle)
    elif view == "front":
        cam.location = Vector((20, 0, centre_z))
        cam.rotation_euler = (math.pi / 2, 0, math.pi / 2)
    elif view == "three":
        a = math.radians(-50)
        cam.location = Vector((math.cos(a) * 20, math.sin(a) * 20, centre_z))
        cam.rotation_euler = (math.pi / 2, 0, a + math.pi / 2)
    scene.camera = cam

    # one key light from the camera's upper left; the cel ramp does the rest
    key = bpy.data.lights.new("Key", "SUN")
    key.energy = 3.0
    key.angle = math.radians(2)
    key.use_shadow = False
    key_obj = bpy.data.objects.new("Key", key)
    scene.collection.objects.link(key_obj)
    # from Charlie's front (+X), above, and the camera's side: the sprite is
    # lit the way the painted ones are
    key_obj.rotation_euler = Vector((-0.55, 0.55, -0.65)).to_track_quat("-Z", "Y").to_euler()
    world = bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    bg.inputs["Strength"].default_value = 0.0

    r = scene.render
    r.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = samples
    scene.eevee.use_soft_shadows = False
    scene.eevee.use_gtao = False
    scene.eevee.use_bloom = False
    r.resolution_x = width
    r.resolution_y = height
    r.resolution_percentage = 100
    r.film_transparent = True
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA"
    r.image_settings.compression = 50
    r.filter_size = 1.3
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"

    r.use_freestyle = outline > 0
    if outline > 0:
        r.line_thickness_mode = "ABSOLUTE"
        r.line_thickness = outline
        view_layer = scene.view_layers[0]
        view_layer.use_freestyle = True
        fs = view_layer.freestyle_settings
        fs.crease_angle = math.radians(125)
        fs.use_culling = True
        ls = fs.linesets[0] if fs.linesets else fs.linesets.new("Ink")
        if ls.linestyle is None:
            ls.linestyle = bpy.data.linestyles.new("Ink")
        ls.select_silhouette = True
        ls.select_border = True
        ls.select_crease = True
        ls.select_edge_mark = False
        ls.select_contour = False
        ls.select_external_contour = False
        ls.select_material_boundary = True
        ls.linestyle.color = (0.16, 0.06, 0.08)
        ls.linestyle.thickness = outline
        ls.linestyle.use_chaining = True
        ls.linestyle.caps = "ROUND"
    return cam


def render(scene, path):
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path
