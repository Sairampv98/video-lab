"""Colours for the points of a simplified TRELLIS.2 model, from the network's own cells.

The network fills a shell some cells thick: cloth outside, skin right below. Simplifying moves the surface by about a cell, so a plain look-up reads the skin through the cloth: brown patches all
over a blue uniform. Here every point asks only the cells that can be seen from outside. Numpy and scipy only: also mends finished models.

    python outer_colour.py IN_pbr.npz OUT.glb       npz with vertices, faces, coords, attrs, origin, voxel_size"""
import sys
import numpy as np
from scipy.ndimage import maximum_filter
from scipy.spatial import cKDTree


def seen(q, ways=200, wide=1.5, deep=.8):
    """which cells (q, counted in cells) are the front one from some direction; needs no surface, whose sides TRELLIS.2 does not keep facing outwards"""
    k = np.arange(ways) + .5; z = 1 - 2 * k / ways; az = np.pi * (1 + 5 ** .5) * k; out = np.zeros(len(q), bool)
    for w in np.c_[np.sqrt(1 - z * z) * np.cos(az), z, np.sqrt(1 - z * z) * np.sin(az)]:
        e = np.cross(w, (0, 1, 0) if abs(w[1]) < .9 else (1, 0, 0)); e /= np.linalg.norm(e); i, j = ((q @ x / wide).astype(int) for x in (e, np.cross(w, e))); i -= i.min(); j -= j.min(); far = (q @ w).astype(np.float32)
        top = np.full((i.max() + 3, j.max() + 3), -np.inf, np.float32); np.maximum.at(top, (i + 1, j + 1), far); out |= far > maximum_filter(top, 3)[i + 1, j + 1] - deep
    return out


def outer(v, coords, attrs, origin, size, k=8):
    """v in the frame of the cells; gives every value of the cells for every point. Where no seen cell is near (deep folds) the nearest cells answer."""
    q = coords.astype(float); see = seen(q); p = (v - origin) / size - .5; d, i = cKDTree(q[see]).query(p, k=k); i = np.flatnonzero(see)[i]; deep = d[:, 0] > 4
    if deep.any(): d[deep], i[deep] = cKDTree(q).query(p[deep], k=k)
    w = np.exp(-(d ** 2 - d[:, :1] ** 2)); return (np.clip(attrs[i].astype(float), 0, 1) * w[..., None]).sum(1) / w.sum(1, keepdims=True)


def linear(c): return np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92)     # a GLB wants the colours of points linear


if __name__ == '__main__':
    import json, struct
    z = np.load(sys.argv[1]); v, f = z['vertices'].astype(float), z['faces'].astype(np.uint32); s = float(z['voxel_size']); c = z['origin'] + (z['coords'][::20] + .5) * s
    v = min((v, v @ np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]]).T), key=lambda q: cKDTree(q).query(c)[0].mean())        # back into the frame of the cells
    a = outer(v, z['coords'], z['attrs'], z['origin'], s); p = (v @ np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]])).astype(np.float32); k = np.c_[np.round(linear(a[:, :3]) * 65535), np.full(len(p), 65535)].astype(np.uint16)
    np.savez_compressed(sys.argv[2].replace('.glb', '_maps.npz'), v=p, f=f, a=(a * 255).round().astype(np.uint8)); parts = [f.tobytes(), p.tobytes(), k.tobytes()]; at = np.cumsum([0, *map(len, parts)]).tolist()
    j = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0}], 'meshes': [{'primitives': [{'attributes': {'POSITION': 1, 'COLOR_0': 2}, 'indices': 0, 'material': 0}]}],
         'materials': [{'doubleSided': True, 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': .8}}], 'buffers': [{'byteLength': at[-1]}], 'bufferViews': [{'buffer': 0, 'byteOffset': at[i], 'byteLength': len(x)} for i, x in enumerate(parts)],
         'accessors': [{'bufferView': 0, 'componentType': 5125, 'count': f.size, 'type': 'SCALAR'}, {'bufferView': 1, 'componentType': 5126, 'count': len(p), 'type': 'VEC3', 'min': p.min(0).tolist(), 'max': p.max(0).tolist()},
                       {'bufferView': 2, 'componentType': 5123, 'normalized': True, 'count': len(p), 'type': 'VEC4'}]}
    h = json.dumps(j).encode(); h += b' ' * (-len(h) % 4); b = b''.join(parts); b += b'\0' * (-len(b) % 4)
    open(sys.argv[2], 'wb').write(struct.pack('<4sIIII', b'glTF', 2, 28 + len(h) + len(b), len(h), 0x4E4F534A) + h + struct.pack('<II', len(b), 0x004E4942) + b)
