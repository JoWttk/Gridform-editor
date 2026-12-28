from dataclasses import replace
from functools import lru_cache

import manifold3d as md
import numpy as np

from .scene import Block

SHAPES = (
    "Block",
    "Cylinder",
    "Sphere",
    "Wedge",
    "Cone",
    "Prism",
    "Plane",
    "Arch",
    "Stairs",
)


def vec(a):
    return tuple(map(float, a))


def unit(v):
    length = np.linalg.norm(v)
    if length < 1e-10:
        raise ValueError("Degenerate geometry")
    return v / length


def normal(p):
    v = p - p[0]
    return unit(np.cross(v, np.roll(v, -1, axis=0)).sum(0))


def profile(points, axis=2):
    n = len(points)
    p = np.array(points, float)
    if np.sum(p[:, 0] * np.roll(p[:, 1], -1) - p[:, 1] * np.roll(p[:, 0], -1)) < 0:
        p = p[::-1]
    verts = [np.roll([a, b, z], axis - 2) for z in (-0.5, 0.5) for a, b in p]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    faces.extend((i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n))
    return verts, faces


def lathe(rows, n):
    verts = []
    rings = []
    faces = []
    for height, r in rows:
        ring = []
        for i in range(n if r else 1):
            angle = 2 * np.pi * i / n
            ring.append(len(verts))
            verts.append([r * np.cos(angle), height, -r * np.sin(angle)])
        rings.append(ring)
    if len(rings[0]) > 1:
        faces.append(tuple(reversed(rings[0])))
    if len(rings[-1]) > 1:
        faces.append(tuple(rings[-1]))
    for low, high in zip(rings, rings[1:]):
        for i in range(n):
            faces.append(
                tuple(
                    dict.fromkeys(
                        [
                            low[i % len(low)],
                            low[(i + 1) % len(low)],
                            high[(i + 1) % len(high)],
                            high[i % len(high)],
                        ]
                    )
                )
            )
    return verts, faces


@lru_cache(256)
def shape(kind, n):
    if kind == "Block":
        v, f = profile([(-1, -1), (1, -1), (1, 1), (-1, 1)])
    elif kind == "Wedge":
        v, f = profile([(-1, -1), (1, -1), (1, 1)])
    elif kind == "Plane":
        v, f = (
            [(-0.5, 0, 0.5), (0.5, 0, 0.5), (0.5, 0, -0.5), (-0.5, 0, -0.5)],
            [(0, 1, 2, 3)],
        )
    elif kind == "Stairs":
        pts = [(0, 0), (n, 0)]
        for i in range(n, 0, -1):
            pts.extend([(i, i), (i - 1, i)])
        v, f = profile(pts)
    elif kind == "Arch":
        t = np.linspace(0, np.pi, n + 1)
        v, f = profile(
            [
                (r * np.cos(a), r * np.sin(a))
                for r, angles in ((1, t), (0.72, t[::-1]))
                for a in angles
            ]
        )
    elif kind == "Sphere":
        angles = np.linspace(-np.pi / 2, np.pi / 2, max(4, n // 2) + 1)
        v, f = lathe([(np.sin(a), round(float(np.cos(a)), 12)) for a in angles], n)
    elif kind in ("Cylinder", "Cone", "Prism"):
        v, f = lathe(
            [(-1, 1), (1, 0 if kind == "Cone" else 1)], 3 if kind == "Prism" else n
        )
    else:
        raise ValueError("Unknown primitive")
    v = np.array(v)
    v = (v - v.min(0)) / np.where(np.ptp(v, 0) > 1e-9, np.ptp(v, 0), 1) - 0.5
    if kind == "Plane":
        v[:, 1] = 0
    return tuple(map(vec, v)), tuple(f)


BOX, BOX_FACES = shape("Block", 4)


def primitive(kind: str, n: int, name: str) -> Block:
    b = Block(name, (0, 0, 0), (1, 1, 1))
    if kind == "Block":
        return b
    v, f = shape(kind, n)
    return replace(b, kind=kind, vertices=v, faces=f)


def faces(b):
    return b.faces or BOX_FACES


@lru_cache(2048)
def world(b):
    from .spatial import rotation

    return (np.asarray(b.vertices or BOX) * b.size) @ rotation(b.rot).T + b.pos


@lru_cache(512)
def boundary(fs):
    return tuple(
        dict.fromkeys(
            tuple(sorted((a, c))) for f in fs for a, c in zip(f, f[1:] + f[:1])
        )
    )


def edges(b):
    return boundary(faces(b))


@lru_cache(1024)
def triangulation(vertices, fs):
    pts = np.array(vertices)
    out = []
    owners = []
    for fi, f in enumerate(fs):
        if len(f) == 3:
            tris = [f]
        else:
            q = pts[list(f)]
            axis = int(abs(normal(q)).argmax())
            flat = q[:, [(axis + 1) % 3, (axis + 2) % 3]]
            sign = normal(q)[axis]
            if sign < 0:
                flat[:, 1] *= -1
            indices = md.triangulate([np.ascontiguousarray(flat)])
            if len(indices) != len(f) - 2:
                raise ValueError("Invalid polygon triangulation")
            tris = np.array(f)[indices]
        out.extend(tris)
        owners.extend([fi] * len(tris))
    return np.array(out, dtype=int), np.array(owners)


def triangles(b):
    return triangulation(b.vertices or BOX, faces(b))


def ray_hit(b, eye, direction):
    tri, ids = triangles(b)
    a, c, d = world(b)[tri].transpose(1, 0, 2)
    u, v = c - a, d - a
    p = np.cross(direction, v)
    det = (u * p).sum(1)
    inv = 1 / np.where(abs(det) > 1e-10, det, 1.0)
    s = eye - a
    x = (s * p).sum(1) * inv
    q = np.cross(s, u)
    y = (q @ direction) * inv
    t = (q * v).sum(1) * inv
    t = np.where(
        (abs(det) > 1e-10)
        & (x >= -1e-8)
        & (y >= -1e-8)
        & (x + y <= 1 + 1e-8)
        & (t > 0),
        t,
        np.inf,
    )
    i = t.argmin()
    return float(t[i]), int(ids[i])


def rebuild(b, points, fs):
    points = np.asarray(points, float)
    size = np.ptp(points, 0)
    center = (points.min(0) + points.max(0)) / 2
    if sum(size > 0.00099) < 2:
        raise ValueError("Brush collapsed")
    size = np.maximum(size, 0.001)
    result = replace(
        b,
        kind="Mesh",
        pos=vec(center),
        size=vec(size),
        rot=(0, 0, 0),
        vertices=tuple(map(vec, (points - center) / size)),
        faces=tuple(tuple(map(int, f)) for f in fs),
    )
    triangles(result)
    return result


def move_component(b, indices, delta):
    if not np.any(delta):
        return b
    points = world(b).copy()
    points[list(indices)] += delta
    unique, remap = np.unique(points.round(8), axis=0, return_inverse=True)
    if len(unique) == len(points):
        return rebuild(b, points, faces(b))
    polygons = []
    for face in faces(b):
        welded = tuple(dict.fromkeys(int(remap[i]) for i in face))
        if len(welded) >= 3:
            polygons.append(welded)
    if not polygons or (len(faces(b)) > 1 and len(polygons) < 4):
        raise ValueError("Cannot collapse a solid into a plane")
    return rebuild(b, unique, polygons)


def face_edit(b, index, op, value):
    fs = list(faces(b))
    f = fs.pop(index)
    points = world(b)
    p = points[list(f)]
    if op == "Inset":
        n = normal(p)
        turns = np.cross(p - np.roll(p, 1, axis=0), np.roll(p, -1, axis=0) - p) @ n
        if np.min(turns) < -1e-7:
            raise ValueError("Inset needs a convex face")
        if not 0 < value < 1:
            raise ValueError("Inset fraction must be between zero and one")
        q = p + (p.mean(0) - p) * value
    else:
        if not value:
            raise ValueError("Choose a non-zero distance")
        q = p + normal(p) * value
    cap = tuple(range(len(points), len(points) + len(f)))
    for j in range(len(f)):
        fs.append((f[j - 1], f[j], cap[j], cap[j - 1]))
    if len(faces(b)) == 1 and op == "Extrude":
        fs.append(f[::-1])
        if value < 0:
            fs = [face[::-1] for face in fs]
            cap = cap[::-1]
    fs.append(cap)
    return rebuild(b, np.vstack((points, q)), fs)


def drawn(b, center, size, depth=1):
    if b.kind == "Plane":
        v = np.array(b.vertices)
        if depth != 1:
            v[:, [1, depth]] = v[:, [depth, 1]]
            v = v[::-1]
        center = center.copy()
        if depth == 1:
            center[1] -= size[1] / 2
        size = size.copy()
        size[depth] = 0.001
        b = replace(b, vertices=tuple(map(vec, v)))
    return replace(b, pos=vec(center), size=vec(size))
