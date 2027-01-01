"""Menu icon and preview of each warehouse, rendered from the GAME FILES (msh + blob + albedo).

blender --background --factory-startup --python make_warehouse_icons.py -- <absolute out dir>
then plain:  python make_warehouse_icons.py <same out dir>       (writes the .tga files into content/longhaul/warehouse)
Stand-in heaps and crates show what is stored; they are made here and are not part of the mod. Back faces glow magenta.
"""
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ROOT = HERE.parent / "content" / "longhaul"
FAMILIES = ("bulk", "unit")


def render(out):
    import bpy
    from mathutils import Vector
    import tf3mesh
    assert out.is_absolute(), "Blender writes relative paths to the drive root"
    out.mkdir(parents=True, exist_ok=True)

    def plain(name, colour, emit=0.0):
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        b = mat.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*colour, 1)
        b.inputs["Roughness"].default_value = 0.9
        if emit:
            b.inputs["Emission Color"].default_value = (*colour, 1)
            b.inputs["Emission Strength"].default_value = emit
        return mat

    def load(name, mat):
        pools, ind = tf3mesh.read((ROOT / ("msh/%s_lod0.msh" % name)).read_text(),
                                  (ROOT / ("msh/%s_lod0.msh.blob" % name)).read_bytes())
        pos = [tuple(pools["position"][i:i + 3]) for i in range(0, len(pools["position"]), 3)]
        uvs = [tuple(pools["uv0"][i:i + 2]) for i in range(0, len(pools["uv0"]), 2)]
        me = bpy.data.meshes.new(name)
        me.from_pydata(pos, [], [tuple(ind["position"][i:i + 3]) for i in range(0, len(ind["position"]), 3)])
        layer = me.uv_layers.new()
        for loop, ui in enumerate(ind["uv0"]):
            layer.data[loop].uv = uvs[ui]
        me.materials.append(mat)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)

    for family in FAMILIES:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        steel = bpy.data.materials.new("steel")
        steel.use_nodes = True
        nt = steel.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(ROOT / "mat/tex/longhaul_alb.dds"))
        geo, mix = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs["B"].default_value = (1, 0, 1, 1)
        nt.links.new(tex.outputs["Color"], mix.inputs["A"])
        nt.links.new(geo.outputs["Backfacing"], mix.inputs["Factor"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.6
        load("warehouse_" + family, steel)
        load("warehouse_%s_lights" % family, plain("lamp", (1, 0.8, 0.45), 3))
        if family == "bulk":
            colours = ((0.03, 0.03, 0.035), (0.55, 0.42, 0.22), (0.30, 0.10, 0.05))
            for x, c in zip((-12.4, 0.0, 12.4), colours):
                n, verts, faces = 24, [], []
                for i in range(n + 1):
                    for j in range(n + 1):
                        u, v = i / n, j / n                       # v: 0 at the toe, 1 at the back wall
                        z = 4.9 * min(1, v * 1.25) - 1.3 * abs(2 * u - 1) ** 1.6 * min(1, v * 2)
                        z += 0.12 * math.sin(i * 2.1 + j) * math.cos(j * 1.7)
                        verts.append((x - 6 + 12 * u, -8.3 + 21.6 * v, max(0.0, z) if 0 < v else 0.0))
                for i in range(n):
                    for j in range(n):
                        a = i * (n + 1) + j
                        faces.append((a, a + n + 1, a + n + 2, a + 1))
                me = bpy.data.meshes.new("heap")
                me.from_pydata(verts, [], faces)
                me.materials.append(plain("heap", c))
                bpy.context.scene.collection.objects.link(bpy.data.objects.new("heap", me))
        else:
            wood, card = plain("wood", (0.42, 0.26, 0.12)), plain("steelplate", (0.35, 0.38, 0.42))
            for b, x in enumerate((-13.95, -4.65, 4.65, 13.95)):
                for side in (-2.1, 2.1):
                    for k in range(7):
                        y = -8.0 + 3.0 * k
                        if (b * 5 + k + (side > 0)) % 6 == 0:
                            continue
                        size = (2.4, 2.0, 1.7) if b < 2 else (2.8, 2.6, 0.7)
                        bpy.ops.mesh.primitive_cube_add(size=1, location=(x + side, y, 1.1 + size[2] / 2), scale=size)
                        bpy.context.object.data.materials.append(wood if b < 2 else card)
        bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, -0.02))
        bpy.context.object.data.materials.append(plain("ground", (0.045, 0.06, 0.085)))
        sc = bpy.context.scene
        world = bpy.data.worlds.new("w")
        world.use_nodes = True
        world.node_tree.nodes["Background"].inputs[0].default_value = (0.35, 0.45, 0.6, 1)
        world.node_tree.nodes["Background"].inputs[1].default_value = 0.7
        sc.world = world
        sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        sun.data.energy, sun.data.angle = 3.2, 0.05
        sun.rotation_euler = (math.radians(48), 0, math.radians(-38))
        sc.collection.objects.link(sun)
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        cam.location = (-31, -46, 29)
        cam.rotation_euler = (Vector((0, 1.0, 2.0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = 42
        sc.collection.objects.link(cam)
        sc.camera = cam
        sc.render.engine = "CYCLES"
        sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "CPU", 48, True
        sc.view_settings.view_transform = "Standard"
        sc.render.threads_mode, sc.render.threads = "FIXED", 8
        sc.render.resolution_x, sc.render.resolution_y = 1440, 810
        sc.render.filepath = str(out / ("warehouse_%s.png" % family))
        bpy.ops.render.render(write_still=True)


def convert(out):
    from PIL import Image
    import build_kit as kit
    for family in FAMILIES:
        im = Image.open(out / ("warehouse_%s.png" % family)).convert("RGB")
        stem = ROOT / "warehouse" / ("longhaul_warehouse_" + family)
        kit.write_tga(pathlib.Path(str(stem) + "_preview.tga"), im.resize((720, 405), Image.LANCZOS), False)
        w, h = im.size
        crop_w = int(h * 240 / 150)
        left = (w - crop_w) // 2
        kit.write_tga(pathlib.Path(str(stem) + "@2x.tga"), im.crop((left, 0, left + crop_w, h)).resize((240, 150), Image.LANCZOS), True)
        print("icons", family)


if "--" in sys.argv:
    render(pathlib.Path(sys.argv[sys.argv.index("--") + 1]))
elif __name__ == "__main__":
    convert(pathlib.Path(sys.argv[1]))
