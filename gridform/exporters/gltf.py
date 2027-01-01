"""Single-file glTF 2.0 with embedded geometry and vertex normals."""

import base64
import json
from math import isqrt
from pathlib import Path

import numpy as np
from PySide6.QtCore import QBuffer, QByteArray, QIODevice
from PySide6.QtGui import QColor, QImage, QPainter

from gridform.core.polygons import triangles, world
from gridform.core.scene import State

from .fbx import write_atomic


def palette_image(colors, side):
    # Each color gets a padded cell to protect against texture filtering.
    cell = max(1, min(32, 4096 // side))
    image = QImage(side * cell, side * cell, QImage.Format_RGB32)
    if image.isNull():
        raise ValueError("Palette is too large")
    image.fill(QColor(colors[0]))
    painter = QPainter(image)
    try:
        for i, color in enumerate(colors):
            painter.fillRect(
                i % side * cell, i // side * cell, cell, cell, QColor(color)
            )
    finally:
        painter.end()
    data = QByteArray()
    device = QBuffer(data)
    device.open(QIODevice.WriteOnly)
    if not image.save(device, "PNG"):
        raise ValueError("Could not encode the palette")
    device.close()
    return bytes(data)


def export_gltf(
    path: Path, state: State, selected=False, scale=1.0, *, embedded_colors=True
) -> int:
    items = [
        b
        for b in state.blocks
        if b.visible and (not selected or b.id in state.selected)
    ]
    if not items or not np.isfinite(scale) or scale <= 0:
        raise ValueError("Choose visible brushes and a positive scale.")
    nodes, meshes, materials, views, accessors = [], [], [], [], []
    palette = {}
    side = 1 << isqrt(len({b.color for b in items}) - 1).bit_length()
    buffer = bytearray()

    def attribute(values, kind, bounds=False):
        indices = kind == "SCALAR"
        values = np.asarray(values, dtype="<u4" if indices else "<f4")
        if not np.isfinite(values).all():
            raise ValueError("Invalid mesh coordinates")
        views.append(
            dict(
                buffer=0,
                byteOffset=len(buffer),
                byteLength=values.nbytes,
                target=34963 if indices else 34962,
            )
        )
        buffer.extend(values.tobytes())
        access = dict(
            bufferView=len(views) - 1,
            componentType=5125 if indices else 5126,
            count=len(values),
            type=kind,
        )
        if bounds:
            access.update(min=values.min(0).tolist(), max=values.max(0).tolist())
        accessors.append(access)
        return len(accessors) - 1

    used = set()
    for i, b in enumerate(items):
        if b.color not in palette:
            palette[b.color] = len(materials)
            rgb = np.array(list(bytes.fromhex(b.color[1:]))) / 255.0
            linear = np.where(
                rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4
            )
            materials.append(
                dict(
                    name="Brush_" + b.color[1:],
                    doubleSided=True,
                    pbrMetallicRoughness=dict(
                        baseColorFactor=[*linear.tolist(), 1.0],
                        metallicFactor=0.0,
                        roughnessFactor=0.85,
                    ),
                )
            )
            if embedded_colors:
                mat = materials[-1]
                mat["name"] = "Gridform_RGB_" + b.color[1:]
                pbr = mat["pbrMetallicRoughness"]
                # The texture is already sRGB. Multiplying by the RGB again darkens it.
                pbr["baseColorFactor"] = [1.0, 1.0, 1.0, 1.0]
                pbr["baseColorTexture"] = {"index": 0}
        p = (world(b) - b.pos)[triangles(b)[0]] * scale
        n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        length = np.linalg.norm(n, axis=1)
        if np.any(length < 1e-14):
            raise ValueError(f"{b.name} contains a degenerate triangle")
        n /= length[:, None]
        if embedded_colors:
            slot = palette[b.color]
            # glTF UV origin is the upper left. Keep every triangle inside one cell.
            patch = (
                np.array([[0.4, 0.4], [0.6, 0.4], [0.4, 0.6]])
                + [slot % side, slot // side]
            ) / side
            uv = np.broadcast_to(patch, (len(p), 3, 2))
        else:
            axis = np.argmax(abs(n), axis=1)
            uv = np.stack(
                [
                    np.take_along_axis(p, ((axis + j) % 3)[:, None, None], axis=2)[
                        :, :, 0
                    ]
                    for j in (1, 2)
                ],
                axis=2,
            ) / (4 * scale)
            uv[:, :, 1] = 1 - uv[:, :, 1]
        attrs = dict(
            POSITION=attribute(p.reshape(-1, 3), "VEC3", True),
            NORMAL=attribute(n.repeat(3, axis=0), "VEC3"),
            TEXCOORD_0=attribute(uv.reshape(-1, 2), "VEC2"),
        )
        name = b.name
        if name in used:
            name += f"_{i + 1:03}"
        while name in used:
            name += "_"
        used.add(name)
        meshes.append(
            dict(
                name=name,
                primitives=[
                    dict(
                        attributes=attrs,
                        indices=attribute(np.arange(len(p) * 3), "SCALAR"),
                        material=palette[b.color],
                    )
                ],
            )
        )
        nodes.append(
            dict(name=name, mesh=i, translation=(np.array(b.pos) * scale).tolist())
        )
    if embedded_colors:
        png = palette_image(list(palette), side)
        views.append(dict(buffer=0, byteOffset=len(buffer), byteLength=len(png)))
        buffer.extend(png)
        buffer.extend(bytes(-len(buffer) % 4))
    uri = "data:application/octet-stream;base64," + base64.b64encode(buffer).decode(
        "ascii"
    )
    doc = dict(
        asset=dict(version="2.0", generator="Gridform 0.6.5"),
        scene=0,
        scenes=[dict(nodes=list(range(len(nodes))))],
        nodes=nodes,
        meshes=meshes,
        materials=materials,
        buffers=[dict(byteLength=len(buffer), uri=uri)],
        bufferViews=views,
        accessors=accessors,
    )
    if embedded_colors:
        doc.update(
            images=[
                dict(
                    name="Gridform_RGB", bufferView=len(views) - 1, mimeType="image/png"
                )
            ],
            samplers=[dict(magFilter=9728, minFilter=9728, wrapS=33071, wrapT=33071)],
            textures=[dict(sampler=0, source=0)],
        )
    write_atomic(
        path, json.dumps(doc, allow_nan=False, separators=(",", ":")).encode("utf8")
    )
    return len(items)
