from dataclasses import replace

import manifold3d as md
import numpy as np

from .polygons import faces, normal, rebuild, triangles, unit, world
from .scene import uid


def solid(b):
    m = md.Manifold(
        md.Mesh64(
            np.ascontiguousarray(world(b), dtype=np.float64),
            np.ascontiguousarray(triangles(b)[0], dtype=np.uint64),
        )
    )
    if m.is_empty() or m.volume() <= 1e-10:
        raise ValueError("Select a closed solid with outward faces")
    return m


def bake(b, m):
    if m.is_empty() or m.volume() < 1e-10:
        raise ValueError("Empty result. Check overlap and dimensions.")
    mesh = m.to_mesh64()
    return rebuild(b, mesh.vert_properties[:, :3], mesh.tri_verts)


def convex_planes(b):
    points = world(b)
    for f in faces(b):
        p = points[list(f)]
        n = normal(p)
        d = float(n @ p[0])
        if np.max(points @ n) > d + 1e-6:
            raise ValueError("This tool requires a convex brush")
        yield f, n, d


def hollow(b, width):
    outer = solid(b)
    inner = outer
    for _, n, d in convex_planes(b):
        inner = inner.split_by_plane(n, d - width)[1]
    if inner.is_empty():
        raise ValueError("Thickness too large")
    return bake(b, outer - inner)


def bevel(b, width, edge=None):
    result = solid(b)
    previous = {}
    changed = False
    for f, n, d in convex_planes(b):
        for i, j in zip(f, f[1:] + f[:1]):
            key = tuple(sorted((i, j)))
            if edge is not None and key != tuple(sorted(edge)):
                continue
            if key in previous:
                other = previous[key]
                if n @ other > 0.999999:
                    continue
                direction = unit(n + other)
                offset = float(direction @ world(b)[i]) - width
                result = result.split_by_plane(direction, offset)[1]
                changed = True
            previous[key] = n
    if not changed:
        raise ValueError("Choose a convex edge")
    return bake(b, result)


def combine(state, op):
    brushes = state.chosen()
    if len(brushes) < 2:
        raise ValueError("Select two or more solids")
    result = solid(brushes[0])
    for b in brushes[1:]:
        other = solid(b)
        if op == "Union":
            result = result + other
        elif op == "Carve":
            result = result - other
        else:
            result = result ^ other
    return state.remove().add(bake(brushes[0], result))


def clip(state, axes, start, end):
    if not state.chosen():
        raise ValueError("Select a solid first")
    delta = end - start
    n = np.zeros(3)
    n[axes] = [-delta[1], delta[0]]
    n = unit(n)
    parts = []
    for b in state.chosen():
        a, c = solid(b).split_by_plane(n, float(start @ n[axes]))
        if a.is_empty() or c.is_empty():
            raise ValueError("The line must cross each selected solid")
        parts.extend(
            (bake(b, a), bake(replace(b, id=uid(), name=b.name[:122] + " split"), c))
        )
    return state.remove().add(*parts)
