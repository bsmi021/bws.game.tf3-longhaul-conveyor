"""Render the terminal hall, a belt stub and three sections from the GAME FILES (msh + blob + albedo).

blender --background --factory-startup --python preview_kit.py -- <absolute output dir>
Writes kit_outside.jpg and kit_gate.jpg. Back faces glow magenta; the terminal's +y is the belt direction.
"""
import math
import pathlib
import sys

import bpy
from mathutils import Vector

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import tf3mesh  # noqa: E402

ROOT = HERE.parent / "content" / "longhaul"
OUT = pathlib.Path(sys.argv[sys.argv.index("--") + 1])
assert OUT.is_absolute(), "Blender writes relative paths to the drive root"

bpy.ops.wm.read_factory_settings(use_empty=True)

mat = bpy.data.materials.new("m")
mat.use_nodes = True
nt = mat.node_tree
bsdf = nt.nodes["Principled BSDF"]
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = bpy.data.images.load(str(ROOT / "mat/tex/longhaul_alb.dds"))
geo = nt.nodes.new("ShaderNodeNewGeometry")
mix = nt.nodes.new("ShaderNodeMix")
mix.data_type = "RGBA"
mix.inputs["B"].default_value = (1, 0, 1, 1)
nt.links.new(tex.outputs["Color"], mix.inputs["A"])
nt.links.new(geo.outputs["Backfacing"], mix.inputs["Factor"])
nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.6


def load(name):
    pools, ind = tf3mesh.read((ROOT / ("msh/%s_lod0.msh" % name)).read_text(),
                              (ROOT / ("msh/%s_lod0.msh.blob" % name)).read_bytes())
    pos = [tuple(pools["position"][i:i + 3]) for i in range(0, len(pools["position"]), 3)]
    uvs = [tuple(pools["uv0"][i:i + 2]) for i in range(0, len(pools["uv0"]), 2)]
    faces = [tuple(ind["position"][i:i + 3]) for i in range(0, len(ind["position"]), 3)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(pos, [], faces)
    layer = me.uv_layers.new()
    for loop, ui in enumerate(ind["uv0"]):
        layer.data[loop].uv = uvs[ui]
    me.materials.append(mat)
    return me


scene = bpy.context.scene


def put(mesh, x, y, rot=0.0):
    ob = bpy.data.objects.new(mesh.name, mesh)
    ob.location = (x, y, 0)
    ob.rotation_euler = (0, 0, math.radians(rot))
    scene.collection.objects.link(ob)


hall, belt, section = load("terminal_hall"), load("belt_module"), load("section_body")
put(hall, 0, 0)
# belt asset: +x along the road, axis at local y = 2.10. Rotated +90 deg, local (x, y) -> world (-y, x).
for k in range(-6, 0):
    put(belt, 2.10, k * 4.0 + 2.0, 90)
# sections ride the lane x = +1 (way in) and x = -1 (way out), model +x = driving direction
for y in (-14.0, -9.0, -3.5):
    put(section, 1.0, y, 90)
for y in (-12.0, -6.5):
    put(section, -1.0, y, -90)

bpy.ops.mesh.primitive_plane_add(size=120, location=(0, 0, -0.001))
g = bpy.data.materials.new("g")
g.use_nodes = True
g.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.16, 0.12, 0.08, 1)
bpy.context.object.data.materials.append(g)

w = bpy.data.worlds.new("w")
scene.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.65, 0.8, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.8
sun = bpy.data.lights.new("s", "SUN")
sun.energy = 3.5
so = bpy.data.objects.new("s", sun)
so.rotation_euler = (math.radians(48), 0, math.radians(35))
scene.collection.objects.link(so)
scene.render.engine = "CYCLES"
scene.cycles.samples = 32
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 1280, 720
scene.render.image_settings.file_format = "JPEG"

cam = bpy.data.cameras.new("c")
cam.lens = 38
co = bpy.data.objects.new("c", cam)
scene.collection.objects.link(co)
scene.camera = co
for name, loc, target in (("kit_outside", (-17, -24, 9), (0, 0, 1.5)),
                          ("kit_gate", (3.2, -17, 2.4), (0, -2, 1.6))):
    co.location = loc
    co.rotation_euler = (Vector(target) - co.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(OUT / (name + ".jpg"))
    bpy.ops.render.render(write_still=True)
    print("rendered", scene.render.filepath)
