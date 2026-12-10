"""Menu icons for Longhaul: white conveyor pictogram on black, 8-bit grayscale TGA (the format the game's own menu icons use).

Writes the 60x60 main-toolbar icon and the 48x48 menu-category icon. Rows are stored bottom-up (descriptor 0).
"""
import pathlib
import struct

from PIL import Image, ImageDraw

CONTENT = pathlib.Path(__file__).resolve().parent.parent / "content"
SS = 8   # supersampling


def glyph(size):
    """Belt loop on two legs with three crates riding on it."""
    s = size * SS
    u = s / 60.0
    im = Image.new("L", (s, s), 0)
    d = ImageDraw.Draw(im)
    box = lambda x0, y0, x1, y1, r=0: d.rounded_rectangle([x0 * u, y0 * u, x1 * u, y1 * u], radius=r * u, fill=255)
    # belt: a stadium outline with two end drums
    box(5, 27, 55, 40, 6.5)
    d.rounded_rectangle([10 * u, 31.5 * u, 50 * u, 35.5 * u], radius=2 * u, fill=0)
    for cx in (11.5, 48.5):
        d.ellipse([(cx - 3.2) * u, 30.3 * u, (cx + 3.2) * u, 36.7 * u], fill=255)
    # crates on the upper run
    for x0, x1, h in ((11, 21, 9), (25, 36, 12), (40, 49, 7)):
        box(x0, 27 - h, x1, 26, 1.2)
    # legs
    for x in (14, 44):
        box(x - 2, 40, x + 2, 53, 0.8)
    box(8, 52, 20, 55, 1)
    box(38, 52, 50, 55, 1)
    return im.resize((size, size), Image.LANCZOS)


def write_tga(path, im):
    path.parent.mkdir(parents=True, exist_ok=True)
    w, h = im.size
    rows = im.tobytes()
    bottom_up = b"".join(rows[r * w:(r + 1) * w] for r in range(h - 1, -1, -1))
    path.write_bytes(struct.pack("<BBBHHBHHHHBB", 0, 0, 3, 0, 0, 0, 0, 0, w, h, 8, 0) + bottom_up)


write_tga(CONTENT / "gui" / "bws_longhaul_tool@2x.tga", glyph(60))
write_tga(CONTENT / "gui" / "construction" / "menu" / "menu_categories" / "category_bws_longhaul@2x.tga", glyph(48))
print("icons written")
