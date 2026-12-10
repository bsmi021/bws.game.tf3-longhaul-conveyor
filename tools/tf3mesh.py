"""Transport Fever 3 mesh files: a Lua descriptor (.msh) plus a binary blob (.msh.blob).

Blob: float32 vertex pools and uint32 index lists. Offsets and counts in the descriptor are in BYTES.
Every attribute has its own index list (as in OBJ).
"""
import array
import re

ORDER_POOL = ("position", "uv0", "normal", "tangent")
COMP = {"position": 3, "uv0": 2, "normal": 3, "tangent": 4}


def _tables(text, key):
    body = text[text.index(key + " = {"):]
    return {m.group(1): dict((k, int(v)) for k, v in re.findall(r"(\w+) = (\d+)", m.group(2)))
            for m in re.finditer(r"(position|uv0|uv1|normal|tangent|color)\s*=\s*\{([^{}]*)\}", body)}


def read(text, blob):
    """Return (pools, indices) of a single-submesh file."""
    start = text.index("vertexAttr")
    pools, indices = {}, {}
    for name, t in _tables(text[start:], "vertexAttr").items():
        pools[name] = array.array("f", blob[t["offset"]:t["offset"] + t["count"]])
    for name, t in _tables(text[:start], "indices").items():
        indices[name] = array.array("I", blob[t["offset"]:t["offset"] + t["count"]])
    return pools, indices


def write(pools, indices, pool_order=ORDER_POOL, index_order=ORDER_POOL):
    """Return (descriptor text, blob). pools: name -> flat floats; indices: name -> ints."""
    blob = bytearray()
    attr, idx = {}, {}
    for n in pool_order:
        data = array.array("f", pools[n]).tobytes()
        attr[n] = (len(data), len(blob))
        blob += data
    for n in index_order:
        data = array.array("I", indices[n]).tobytes()
        idx[n] = (len(data), len(blob))
        blob += data
    out = ["function data()", "return {", "\tsubMeshes = {", "\t\t{", "\t\t\tindices = {"]
    for n in sorted(idx):
        out.append("\t\t\t\t%s = { count = %d, offset = %d, }," % (n, *idx[n]))
    out += ["\t\t\t},", "\t\t},", "\t},", "\tvertexAttr = {"]
    for n in sorted(attr):
        out.append("\t\t%s = { count = %d, numComp = %d, offset = %d, }," % (n, attr[n][0], COMP[n], attr[n][1]))
    out += ["\t},", "}", "end", ""]
    return "\n".join(out), bytes(blob)
