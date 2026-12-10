"""Render the module from the GAME FILES (msh + blob + albedo), to catch broken UVs or winding before the game does.

blender --background --factory-startup --python preview.py -- <absolute output .jpg>
Backface culling is on, so a wrongly wound face shows as a hole.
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
pools, ind = tf3mesh.read((ROOT / "msh/belt_module_lod0.msh").read_text(),
                          (ROOT / "msh/belt_module_lod0.msh.blob").read_bytes())
pos = [tuple(pools["position"][i:i + 3]) for i in range(0, len(pools["position"]), 3)]
uvs = [tuple(pools["uv0"][i:i + 2]) for i in range(0, len(pools["uv0"]), 2)]
faces = [tuple(ind["position"][i:i + 3]) for i in range(0, len(ind["position"]), 3)]
me = bpy.data.meshes.new("m")
me.from_pydata(pos, [], faces)
layer = me.uv_layers.new()
for loop, ui in enumerate(ind["uv0"]):
    layer.data[loop].uv = uvs[ui]

mat = bpy.data.materials.new("m")
mat.use_nodes = True
nt = mat.node_tree
bsdf = nt.nodes["Principled BSDF"]
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = bpy.data.images.load(str(ROOT / "mat/tex/longhaul_alb.dds"))
geo = nt.nodes.new("ShaderNodeNewGeometry")
mix = nt.nodes.new("ShaderNodeMix")
mix.data_type = "RGBA"
mix.inputs["B"].default_value = (1, 0, 1, 1)         # back faces glow magenta
nt.links.new(tex.outputs["Color"], mix.inputs["A"])
nt.links.new(geo.outputs["Backfacing"], mix.inputs["Factor"])
nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.6
me.materials.append(mat)

scene = bpy.context.scene
for k in range(-4, 5):                                  # chained like the street asset, 4 m apart
    ob = bpy.data.objects.new("m%d" % k, me)
    ob.location = (k * 4.0, -2.10, 0)
    scene.collection.objects.link(ob)
bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, -0.001))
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
cam = bpy.data.cameras.new("c")
cam.lens = 45
co = bpy.data.objects.new("c", cam)
co.location = (-9.0, -6.5, 4.8)
co.rotation_euler = (Vector((0.5, 0.2, 0.5)) - co.location).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(co)
scene.camera = co
scene.render.engine = "CYCLES"
scene.cycles.samples = 32
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 1600, 900
scene.render.image_settings.file_format = "JPEG"
scene.render.filepath = str(OUT)
bpy.ops.render.render(write_still=True)
print("rendered", OUT)
