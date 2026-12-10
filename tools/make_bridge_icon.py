"""Bridge-menu icon for the Longhaul Steel Trestle: a side elevation like the base bridge icons, from the real meshes.

  blender --background --factory-startup --python make_bridge_icon.py -- <absolute scratch dir>
Writes <scratch>/bridge_icon.png; convert_bridge_icon() (plain Python, Pillow) turns it into the 60x38 TGA.
"""
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent / "content" / "longhaul"


def convert_bridge_icon(scratch):
    from PIL import Image
    im = Image.open(pathlib.Path(scratch) / "bridge_icon.png").convert("RGBA")
    im.resize((60, 38), Image.LANCZOS).save(ROOT / "bridge" / "longhaul_trestle.tga")
    print("icon written", ROOT / "bridge" / "longhaul_trestle.tga")


if __name__ == "__main__" and "bpy" not in sys.modules:
    try:
        import bpy  # noqa: F401
    except ImportError:
        convert_bridge_icon(sys.argv[1])
        sys.exit(0)

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

sys.path.insert(0, str(HERE))
import tf3mesh  # noqa: E402

SCRATCH = pathlib.Path(sys.argv[sys.argv.index("--") + 1])
assert SCRATCH.is_absolute()
bpy.ops.wm.read_factory_settings(use_empty=True)
mat = bpy.data.materials.new("m")
mat.use_nodes = True
bsdf = mat.node_tree.nodes["Principled BSDF"]
tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
tex.image = bpy.data.images.load(str(ROOT / "mat/tex/longhaul_alb.dds"))
mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.5
scene = bpy.context.scene


def place(path, loc, scale=(1, 1, 1)):
    pools, ind = tf3mesh.read((ROOT / (path + "_lod0.msh")).read_text(), (ROOT / (path + "_lod0.msh.blob")).read_bytes())
    pos = [tuple(pools["position"][i:i + 3]) for i in range(0, len(pools["position"]), 3)]
    uvs = [tuple(pools["uv0"][i:i + 2]) for i in range(0, len(pools["uv0"]), 2)]
    faces = [tuple(ind["position"][i:i + 3]) for i in range(0, len(ind["position"]), 3)]
    me = bpy.data.meshes.new(path)
    me.from_pydata(pos, [], faces)
    layer = me.uv_layers.new()
    for loop, ui in enumerate(ind["uv0"]):
        layer.data[loop].uv = uvs[ui]
    me.materials.append(mat)
    ob = bpy.data.objects.new(path, me)
    ob.location, ob.scale = loc, scale
    scene.collection.objects.link(ob)


H = 7.0                                    # line level above ground
for x in (2.0, 18.0):                      # two bents, as the bridge places them
    place("bridge/msh/lh_bent_foot", (x, 0, 0))
    free = H - 1.60 - 0.60
    place("bridge/msh/lh_bent_leg", (x, 0, 0.60), (1, 1, free / 3.0))
    place("bridge/msh/lh_bent_head", (x, 0, H))
for k in range(5):
    place("bridge/msh/lh_deck_span", (k * 4.0, 0, H))
    place("msh/belt_stand", (k * 4.0 + 2.0, -2.10, H))       # the street's stand asset (axis offset 2.10), every 4 m
for k in range(20):
    place("msh/belt_module", (k + 0.5, -2.10, H))            # the belt asset, every 1 m

w = bpy.data.worlds.new("w")
scene.world = w
w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.75, 0.8, 0.9, 1)
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
sun = bpy.data.lights.new("s", "SUN")
sun.energy = 3.0
so = bpy.data.objects.new("s", sun)
so.rotation_euler = (math.radians(55), 0, math.radians(-30))
scene.collection.objects.link(so)
cam = bpy.data.cameras.new("c")
cam.type = "ORTHO"
cam.ortho_scale = 20.0
co = bpy.data.objects.new("c", cam)
co.location = (10.0, -40.0, 4.6)
co.rotation_euler = (math.radians(90), 0, 0)
scene.collection.objects.link(co)
scene.camera = co
scene.render.engine = "CYCLES"
scene.cycles.samples = 32
scene.render.film_transparent = True
scene.render.resolution_x, scene.render.resolution_y = 600, 380
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.filepath = str(SCRATCH / "bridge_icon.png")
if "--check" in sys.argv:                  # 3/4 view for checking the model (not the icon)
    cam.type = "PERSP"
    cam.lens = 30
    co.location = (26.0, -14.0, 2.5)
    co.rotation_euler = (Vector((9.0, 0, 5.5)) - co.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.resolution_x, scene.render.resolution_y = 1400, 900
    scene.render.film_transparent = False
    scene.render.filepath = str(SCRATCH / "bridge_check.png")
bpy.ops.render.render(write_still=True)
print("rendered", scene.render.filepath)
