"""Prove tf3mesh against base game meshes: byte-identical round trip, index width, winding, tangent handedness."""
import sys
import zipfile

import numpy as np

import tf3mesh

GAME = sys.argv[1] if len(sys.argv) > 1 else "C:/Program Files (x86)/Steam/steamapps/common/Transport Fever 3"
z = zipfile.ZipFile(GAME + "/base/content/assets/streets.zip")
total = same = 0
agree, handed = [], []
for name in z.namelist():
    if not name.endswith(".msh"):
        continue
    text, blob = z.read(name).decode(), z.read(name + ".blob")
    if text.count("indices = {") != 1 or "uv1" in text or "color" in text:
        continue
    pools, ind = tf3mesh.read(text, blob)
    if sorted(pools) != sorted(tf3mesh.ORDER_POOL):
        continue
    order = lambda key, start: sorted(pools, key=lambda n: int(
        text[start:].split(n + " = {")[1].split("offset = ")[1].split(",")[0]))
    po = order("pool", text.index("vertexAttr"))
    io = order("idx", 0)
    total += 1
    same += tf3mesh.write(pools, ind, po, io)[1] == blob
    p = np.array(pools["position"]).reshape(-1, 3)
    n = np.array(pools["normal"]).reshape(-1, 3)
    uv = np.array(pools["uv0"]).reshape(-1, 2)
    t = np.array(pools["tangent"]).reshape(-1, 4)
    for k in ind:
        assert max(ind[k]) < len(pools[k]) // tf3mesh.COMP[k], (name, k)
    pi, ni, ui, ti = (np.array(ind[k]).reshape(-1, 3) for k in ("position", "normal", "uv0", "tangent"))
    v, w = p[pi], uv[ui]
    e1, e2 = v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]
    face = np.cross(e1, e2)
    d = (face * n[ni].mean(axis=1)).sum(axis=1)
    agree += list(d[np.abs(d) > 1e-10] > 0)
    d1, d2 = w[:, 1] - w[:, 0], w[:, 2] - w[:, 0]
    det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    ok = np.abs(det) > 1e-9
    tu = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2])[ok] / det[ok, None]
    tv = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1])[ok] / det[ok, None]
    tg = t[ti[ok, 0]]
    nn = n[ni[ok, 0]]
    along = (tu * tg[:, :3]).sum(axis=1) > 0
    sign = np.sign((np.cross(nn, tg[:, :3]) * tv).sum(axis=1))
    handed += list(zip(along, sign * np.sign(tg[:, 3])))
print("round trip identical: %d / %d" % (same, total))
print("faces counter-clockwise seen from the normal side: %.1f %%" % (100 * np.mean(agree)))
a = np.array([h[0] for h in handed]); s = np.array([h[1] for h in handed])
print("tangent follows +u: %.1f %%" % (100 * a.mean()))
print("w * dot(cross(n,t), dP/dv): positive %.1f %%, negative %.1f %%" % (100 * (s > 0).mean(), 100 * (s < 0).mean()))
