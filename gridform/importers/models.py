"""Convert Assimp node instances to editable, world-space triangle meshes."""

import json
import re
import sys
from pathlib import Path

import numpy as np

from gridform.core.polygons import rebuild
from gridform.core.scene import COLORS, Block
from gridform.importers.sizing import measure

EXTENSIONS = (".obj", ".fbx", ".gltf", ".glb", ".ply", ".stl", ".dae")


def color_for(material: dict, linear: bool) -> str:
    if linear:
        match = re.fullmatch(r"Gridform_RGB_([0-9a-fA-F]{6})", material.get("NAME", ""))
        if match:
            return "#" + match[1].lower()
    rgb = material.get("COLOR_DIFFUSE")
    if rgb is None:
        return COLORS[0]
    values = np.clip(np.asarray(rgb[:3], float), 0, 1)
    if linear:
        values = np.where(
            values <= 0.0031308, values * 12.92, 1.055 * values ** (1 / 2.4) - 0.055
        )
    return "#" + bytes(np.rint(values * 255).astype("u1")).hex()


def instances(scene):
    pending = [(scene.root_node, np.eye(4))]
    while pending:
        node, parent = pending.pop()
        matrix = parent @ np.asarray(node.transformation).reshape(4, 4)
        for i in node.mesh_indices:
            yield node.name, scene.meshes[i], matrix
        pending.extend((c, matrix) for c in reversed(node.children))


def read_model(
    path: Path, scale=1.0, place=False, level=0.0, z_up=False, probe=False
) -> list[Block] | dict:
    import assimp_py as ai

    suffix = path.suffix.lower()
    if suffix not in EXTENSIONS:
        raise ValueError("Unsupported format")
    if not np.isfinite(scale) or scale <= 0:
        raise ValueError("Invalid scale")
    flags = (
        ai.Process_Triangulate
        | ai.Process_JoinIdenticalVertices
        | ai.Process_SortByPType
        | ai.Process_ValidateDataStructure
    )
    scene = ai.import_file(str(path.resolve()), flags)
    chunks = []
    for node_name, mesh, matrix in instances(scene):
        if mesh.num_indices != mesh.num_faces * 3 or not mesh.num_faces:
            continue
        points = np.asarray(mesh.vertices, dtype=float).reshape(-1, 3)
        points = (points @ matrix[:3, :3].T + matrix[:3, 3]) * scale
        if z_up:
            points = points[:, [0, 2, 1]] * [1, 1, -1]
        if not np.isfinite(points).all():
            raise ValueError("Invalid vertex coordinates")
        indices = np.asarray(mesh.indices, dtype=np.int64).reshape(-1, 3)
        name = (node_name or mesh.name or path.stem).strip() or "Mesh"
        if probe:
            # Preview only needs extrema of vertices used by valid triangles.
            a, b, c = points[indices].transpose(1, 0, 2)
            valid = indices[np.linalg.norm(np.cross(b - a, c - a), axis=1) > 1e-12]
            if len(valid):
                used = points[valid.ravel()]
                chunks.append((name, np.stack([used.min(0), used.max(0)]), None, None))
            continue
        if np.linalg.det(matrix[:3, :3]) < 0:
            indices = indices[:, ::-1]
        # Reconnect corners split for shading normals and UV seams.
        points, remap = np.unique(points, axis=0, return_inverse=True)
        indices = remap.ravel()[indices]
        a, b, c = points[indices].transpose(1, 0, 2)
        indices = indices[np.linalg.norm(np.cross(b - a, c - a), axis=1) > 1e-12]
        if not len(indices):
            continue
        used, local = np.unique(indices.ravel(), return_inverse=True)
        color = color_for(
            scene.materials[mesh.material_index], suffix in (".gltf", ".glb")
        )
        chunks.append((name, points[used], local.reshape(-1, 3), color))
    if not chunks:
        raise ValueError("No triangle meshes in this file")
    if probe:
        return measure(chunks)
    offset = np.zeros(3)
    if place:
        lo = np.min([p.min(0) for _, p, _, _ in chunks], axis=0)
        hi = np.max([p.max(0) for _, p, _, _ in chunks], axis=0)
        offset = -(lo + hi) / 2
        offset[1] = level - lo[1]
    items = []
    used = set()
    for label, points, faces, color in chunks:
        name = label[:128]
        k = 1
        while name in used:
            k += 1
            name = f"{label[:110]} {k}"
        used.add(name)
        base = Block(name, (0, 0, 0), (1, 1, 1), color=color)
        items.append(rebuild(base, points + offset, faces))
    return items


def main():
    src, out, options = sys.argv[1:]
    try:
        opts = json.loads(options)
        items = read_model(Path(src), **opts)
        result = (
            {"bounds": items}
            if opts.get("probe")
            else {"items": [vars(b) for b in items]}
        )
    except Exception as exc:
        result = {"error": str(exc) or type(exc).__name__}
    Path(out).write_text(
        json.dumps(result, allow_nan=False, separators=(",", ":")), encoding="utf8"
    )


if __name__ == "__main__":
    main()
