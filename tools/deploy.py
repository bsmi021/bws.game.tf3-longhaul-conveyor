"""Check every file reference in the mod, then copy it into the game's local mods folder.

--staging copies into local/staging_area instead, ready for Mod Hub > My Mods > Upload.
--check only checks the references and copies nothing.
"""
import pathlib
import re
import shutil
import sys
import zipfile

GAME = pathlib.Path("C:/Program Files (x86)/Steam/steamapps/common/Transport Fever 3")
STEAM = pathlib.Path("C:/Program Files (x86)/Steam")


def mods_dir():
    """Local mods folder: TF3_MODS_DIR if set, else the one Steam userdata folder for TF3."""
    import os
    if os.environ.get("TF3_MODS_DIR"):
        return pathlib.Path(os.environ["TF3_MODS_DIR"])
    found = sorted((STEAM / "userdata").glob("*/3493540/local/mods"))
    if len(found) != 1:
        sys.exit("Set TF3_MODS_DIR: found %d TF3 local mods folders under Steam userdata" % len(found))
    return found[0]


MODS = mods_dir()
if "--staging" in sys.argv:
    MODS = MODS.parent / "staging_area"
KEEP = {"mod.io_fileid.txt"}   # written by the game after an upload; it links later uploads to the same mod.io entry
SRC = pathlib.Path(__file__).resolve().parent.parent
CONTENT = SRC / "content"

base = set()
for z in (GAME / "base/content").rglob("*.zip"):
    top = z.relative_to(GAME / "base/content").parent.as_posix()
    for n in zipfile.ZipFile(z).namelist():
        base.add(("" if top == "." else top + "/") + n)

problems, checked = [], 0
for f in sorted(CONTENT.rglob("*")):
    if f.suffix not in (".lua", ".mdl", ".mtl"):
        continue
    text = f.read_text(encoding="utf-8")
    if text.count("{") != text.count("}"):
        problems.append("%s: braces do not match" % f.name)
    for ref in re.findall(r'"((?:[a-z_]+)?(?:::)?[^"]*\.(?:mdl|msh|mtl|dds|tga|gtex|street|builder_audio|script|snd|wav))"', text):
        checked += 1
        if ref.startswith("bws_longhaul::/"):
            target = CONTENT / ref[len("bws_longhaul::/"):]
            ok = any(c.exists() for c in (target, target.with_name(target.name + ".lua"),
                                           target.with_name(target.name.replace(".tga", "@2x.tga"))))
        elif ref.startswith("::/"):
            path = ref[3:]
            ok = any(c in base for c in (path, path + ".lua", path.replace(".tga", "@2x.tga")))
        else:
            target = CONTENT / ref[1:] if ref.startswith("/") else f.parent / ref
            ok = any(c.exists() for c in (target, target.with_name(target.name + ".lua"),
                                           target.with_name(target.name.replace(".tga", "@2x.tga"))))
        if not ok:
            problems.append("%s: missing %s" % (f.name, ref))
    if f.name.endswith(".snd.lua"):                    # sound sets name their wav files relative to the set's folder
        for ref in re.findall(r'"([^"]+\.wav)"', text):
            checked += 1
            if not (f.parent / ref).exists():
                problems.append("%s: missing %s" % (f.name, ref))
    for ref in re.findall(r"""require\s*\(?\s*["']([^"']+\.lua)["']""", text):
        checked += 1
        if ref.startswith("::/"):
            ok = ref[3:] in base
        elif ref.startswith("/"):
            ok = (CONTENT / ref[1:]).exists()
        else:
            ok = (f.parent / ref).exists()
        if not ok:
            problems.append("%s: require %s not found" % (f.name, ref))
    for ref in re.findall(r'resolve\("([^"]+)"\)', text):
        checked += 1
        if not (f.parent / ref.replace(".tga", "@2x.tga")).exists():
            problems.append("%s: missing %s" % (f.name, ref))
print("references checked:", checked)
for p in problems:
    print("PROBLEM", p)
if problems:
    sys.exit(1)
if "--check" in sys.argv:
    print("check only: nothing copied")
    sys.exit(0)

dest = MODS / SRC.name
dest.mkdir(exist_ok=True)
for name in ("mod.json", "strings.json"):
    if (SRC / name).exists():
        shutil.copy2(SRC / name, dest / name)
for sub in ("_metadata", "content"):
    shutil.copytree(SRC / sub, dest / sub, dirs_exist_ok=True)
    for old in sorted((dest / sub).rglob("*"), reverse=True):   # mirror: drop files this build no longer has
        if old.name not in KEEP and not (SRC / sub / old.relative_to(dest / sub)).exists():
            old.unlink() if old.is_file() else old.rmdir()
print("copied to", dest, "-", sum(1 for p in dest.rglob("*") if p.is_file()), "files")
