"""Turns the rendered <model>_store.png of each tier into the TGA files the game asks for. Usage: python convert_vehicle_icons.py <scratch dir>"""
import pathlib
import struct
import sys

from PIL import Image

OUT = pathlib.Path(__file__).resolve().parent.parent / "content" / "longhaul" / "icons"
SRC_DIR = pathlib.Path(sys.argv[1])
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import tiers  # noqa: E402

MODELS = [m["stem"] for m in tiers.models()]


def tga(path, im):
    """Uncompressed, bottom-up. RGBA -> 32 bit (alpha 8); L -> 8 bit grayscale (type 3)."""
    w, h = im.size
    im = im.transpose(Image.FLIP_TOP_BOTTOM)
    if im.mode == "L":
        head = struct.pack("<BBBHHBHHHHBB", 0, 0, 3, 0, 0, 0, 0, 0, w, h, 8, 0)
        data = im.tobytes()
    else:
        im = im.convert("RGBA")
        px = im.tobytes()
        data = bytearray()
        for i in range(0, len(px), 4):
            data += bytes((px[i + 2], px[i + 1], px[i], px[i + 3]))
        head = struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0, w, h, 32, 8)
    path.write_bytes(head + bytes(data))


OUT.mkdir(parents=True, exist_ok=True)
for model in MODELS:
    im = Image.open(SRC_DIR / (model + "_store.png")).convert("RGBA")
    im = im.crop(im.getbbox())
    tga(OUT / (model + "_store.tga"), im)
    for suffix, size in (("_icon_small@2x", 80), ("_icon20@2x", 40)):
        canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        thumb = im.copy()
        thumb.thumbnail((size - 4, size - 4), Image.LANCZOS)
        canvas.paste(thumb, ((size - thumb.width) // 2, (size - thumb.height) // 2), thumb)
        tga(OUT / (model + suffix + ".tga"), canvas)
        tga(OUT / (model + suffix.replace("@2x", "_cblend@2x") + ".tga"), Image.new("L", (size, size), 0))   # no colour-blend area
    print("icons written", model, im.size)
