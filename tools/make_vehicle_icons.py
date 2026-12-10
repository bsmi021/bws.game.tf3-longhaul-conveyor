"""Vehicle icons for the section: store picture, 80x80 and 40x40 list icons (+ blend masks), rendered from the game files.

Run with Blender, then Pillow converts to TGA:
  blender --background --factory-startup --python make_vehicle_icons.py -- <absolute scratch dir>
Needs the scratch dir to exist. Renders <model>_store.png for each of the six section models (Bulk and Unit x Light, Standard, High) from the real meshes.
"""
import math
import pathlib
import struct
import sys

import bpy
from mathutils import Vector

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import tf3mesh  # noqa: E402
import tiers  # noqa: E402

ROOT = HERE.parent / "content" / "longhaul"
SCRATCH = pathlib.Path(sys.argv[sys.argv.index("--") + 1])
assert SCRATCH.is_absolute()

bpy.ops.wm.read_factory_settings(use_empty=True)
mat = bpy.data.materials.new("m")
mat.use_nodes = True
bsdf = mat.node_tree.nodes["Principled BSDF"]
tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
tex.image = bpy.data.images.load(str(ROOT / "mat/tex/longhaul_alb.dds"))
mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.55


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
for name, loc in (("section_wheel", (1.2, 0, 0.9)), ("section_wheel", (-1.2, 0, 0.9))):
    ob = bpy.data.objects.new(name, load(name))
    ob.location = loc
    scene.collection.objects.link(ob)
w = bpy.data.worlds.new("w")
scene.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.7, 0.78, 0.9, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.9
sun = bpy.data.lights.new("s", "SUN")
sun.energy = 3.5
so = bpy.data.objects.new("s", sun)
so.rotation_euler = (math.radians(50), 0, math.radians(35))
scene.collection.objects.link(so)
cam = bpy.data.cameras.new("c")
cam.lens = 55
co = bpy.data.objects.new("c", cam)
co.location = (4.6, -5.6, 3.2)
co.rotation_euler = (Vector((0, 0, 1.05)) - co.location).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(co)
scene.camera = co
scene.render.engine = "CYCLES"
scene.cycles.samples = 48
scene.cycles.use_denoising = True
scene.render.film_transparent = True
scene.render.resolution_x, scene.render.resolution_y = 1520, 855
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
# one store picture per section model (family x tier), the real mesh with the real tier colour
extra = []
for mod in tiers.models():
    for ob in extra:
        bpy.data.objects.remove(ob)
    extra = [bpy.data.objects.new(mod["body"], load(mod["body"]))]
    for ob in extra:
        scene.collection.objects.link(ob)
    scene.render.filepath = str(SCRATCH / (mod["stem"] + "_store.png"))
    bpy.ops.render.render(write_still=True)
    print("rendered", scene.render.filepath)
