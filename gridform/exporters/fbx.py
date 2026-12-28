"""Binary FBX 7.4 writer for static Gridform brush scenes."""

import os
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from struct import pack, pack_into
from tempfile import NamedTemporaryFile

import numpy as np

from gridform.core.polygons import triangles, world
from gridform.core.scene import Block, State

VERSION = 7400
END = bytes(13)


class ID(int):
    """Object references are 64-bit integers, including the scene root."""


def encode(value):
    if isinstance(value, ID):
        return b"L" + pack("<q", value)
    if isinstance(value, bool):
        return b"C" + pack("<?", value)
    if isinstance(value, int):
        return b"I" + pack("<i", value)
    if isinstance(value, float):
        return b"D" + pack("<d", value)
    if isinstance(value, np.ndarray):
        kind, dtype = (b"i", "<i4") if value.dtype.kind in "iu" else (b"d", "<f8")
        data = value.astype(dtype, copy=False).tobytes()
        return kind + pack("<III", value.size, 0, len(data)) + data
    if isinstance(value, str):
        data = value.encode("utf8")
        return b"S" + pack("<I", len(data)) + data
    if isinstance(value, bytes):
        return b"R" + pack("<I", len(value)) + value
    raise TypeError(type(value))


@dataclass
class Node:
    name: str
    props: tuple = ()
    children: tuple = ()

    def write(self, out: bytearray):
        key = self.name.encode("ascii")
        offset = len(out)
        out.extend(END + key)
        start = len(out)
        for prop in self.props:
            out.extend(encode(prop))
        size = len(out) - start
        if self.children or not self.props:
            for child in self.children:
                child.write(out)
            out.extend(END)
        pack_into("<IIIB", out, offset, len(out), len(self.props), size, len(key))


def leaf(name, *values):
    return Node(name, values)


def group(name, *nodes):
    return Node(name, (), nodes)


def prop(name, kind, *values, label="", flags=""):
    return leaf("P", name, kind, label, flags, *values)


def named(name, kind):
    return name.replace("\x00", "_") + "\x00\x01" + kind


def header():
    now = datetime.now()
    stamp = group(
        "CreationTimeStamp",
        leaf("Version", 1000),
        leaf("Year", now.year),
        leaf("Month", now.month),
        leaf("Day", now.day),
        leaf("Hour", now.hour),
        leaf("Minute", now.minute),
        leaf("Second", now.second),
        leaf("Millisecond", now.microsecond // 1000),
    )
    info = Node(
        "SceneInfo",
        (named("GlobalInfo", "SceneInfo"), "UserData"),
        (
            leaf("Type", "UserData"),
            leaf("Version", 100),
            group(
                "MetaData",
                leaf("Version", 100),
                *(
                    leaf(k, "")
                    for k in (
                        "Title",
                        "Subject",
                        "Author",
                        "Keywords",
                        "Revision",
                        "Comment",
                    )
                ),
            ),
            group(
                "Properties70",
                prop("Original|ApplicationName", "KString", "Gridform"),
                prop("LastSaved|ApplicationName", "KString", "Gridform"),
            ),
        ),
    )
    yield group(
        "FBXHeaderExtension",
        leaf("FBXHeaderVersion", 1003),
        leaf("FBXVersion", VERSION),
        leaf("EncryptionType", 0),
        stamp,
        leaf("Creator", "Gridform 0.3.3"),
        info,
    )
    # Conventional FBX 7.4 identifier and creation-time pair. Scene time is stored above.
    yield leaf("FileId", bytes.fromhex("28b32aebb624ccc2bfc8b02aa92bfcf1"))
    yield leaf("CreationTime", "1970-01-01 10:00:00:000")
    yield leaf("Creator", "Gridform")
    settings = [
        prop(key, "int", value, label="Integer")
        for key, value in (
            ("UpAxis", 1),
            ("UpAxisSign", 1),
            ("FrontAxis", 2),
            ("FrontAxisSign", 1),
            ("CoordAxis", 0),
            ("CoordAxisSign", 1),
            ("OriginalUpAxis", -1),
            ("OriginalUpAxisSign", 1),
        )
    ]
    settings.extend(
        prop(key, "double", 1.0, label="Number")
        for key in ("UnitScaleFactor", "OriginalUnitScaleFactor")
    )
    yield group(
        "GlobalSettings", leaf("Version", 1000), group("Properties70", *settings)
    )
    yield group(
        "Documents",
        leaf("Count", 1),
        Node(
            "Document",
            (ID(1), "Scene", "Scene"),
            (
                group("Properties70", prop("ActiveAnimStackName", "KString", "")),
                leaf("RootNode", ID(0)),
            ),
        ),
    )
    yield group("References")


def material(key, color):
    rgb = [c / 255 for c in bytes.fromhex(color[1:])]
    return Node(
        "Material",
        (key, named("Brush_" + color[1:], "Material"), ""),
        (
            leaf("Version", 102),
            leaf("ShadingModel", "Phong"),
            leaf("MultiLayer", 0),
            group(
                "Properties70",
                prop("DiffuseColor", "Color", *rgb, flags="A"),
                prop("DiffuseFactor", "Number", 1.0, flags="A"),
                prop("SpecularFactor", "Number", 0.0, flags="A"),
                prop("Opacity", "Number", 1.0, flags="A"),
            ),
        ),
    )


def model(key, name, translation):
    return Node(
        "Model",
        (key, named(name, "Model"), "Mesh"),
        (
            leaf("Version", 232),
            group(
                "Properties70",
                prop(
                    "Lcl Translation",
                    "Lcl Translation",
                    *map(float, translation),
                    flags="A",
                ),
                prop("Lcl Rotation", "Lcl Rotation", 0.0, 0.0, 0.0, flags="A"),
                prop("Lcl Scaling", "Lcl Scaling", 1.0, 1.0, 1.0, flags="A"),
                prop("InheritType", "enum", 1),
            ),
            leaf("Shading", True),
            leaf("Culling", "CullingOff"),
        ),
    )


def geometry(key, name, b: Block, scale):
    points = (world(b) - b.pos) * scale
    indices = triangles(b)[0].copy()
    p = points[indices]
    normals = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    lengths = np.linalg.norm(normals, axis=1)
    if not np.all(lengths > 1e-14):
        raise ValueError(
            f"{name} contains a zero-area triangle. Repair it before exporting."
        )
    normals /= lengths[:, None]
    # Project each triangle along its dominant normal axis, one tile per four studs.
    axes = abs(normals).argmax(1)
    uv = np.stack(
        [
            np.take_along_axis(p, ((axes + i) % 3)[:, None, None], axis=2)[:, :, 0]
            for i in (1, 2)
        ],
        axis=2,
    ) / (4 * scale)
    pairs = np.stack((indices, np.roll(indices, -1, axis=1)), axis=2).reshape(-1, 2)
    _, edge_indices = np.unique(np.sort(pairs, axis=1), axis=0, return_index=True)
    indices[:, -1] = -indices[:, -1] - 1

    def element(kind, mapping, ref, *data):
        return Node(
            "LayerElement" + kind,
            (0,),
            (
                leaf("Version", 101),
                leaf("Name", "UVMap" if kind == "UV" else ""),
                leaf("MappingInformationType", mapping),
                leaf("ReferenceInformationType", ref),
                *data,
            ),
        )

    layers = [
        element(
            "Normal",
            "ByPolygonVertex",
            "Direct",
            leaf("Normals", normals.repeat(3, axis=0)),
        ),
        element(
            "UV",
            "ByPolygonVertex",
            "IndexToDirect",
            leaf("UV", uv),
            leaf("UVIndex", np.arange(indices.size)),
        ),
        element(
            "Material", "AllSame", "IndexToDirect", leaf("Materials", np.array([0]))
        ),
    ]
    layer = Node(
        "Layer",
        (0,),
        (
            leaf("Version", 100),
            *(
                group("LayerElement", leaf("Type", item.name), leaf("TypedIndex", 0))
                for item in layers
            ),
        ),
    )
    return Node(
        "Geometry",
        (key, named(name, "Geometry"), "Mesh"),
        (
            leaf("Vertices", points),
            leaf("PolygonVertexIndex", indices),
            leaf("Edges", np.sort(edge_indices)),
            leaf("GeometryVersion", 124),
            *layers,
            layer,
        ),
    )


def binary(items: list[Block], scale: float) -> bytes:
    if not items:
        raise ValueError("No visible brushes to export.")
    if not np.isfinite(scale) or scale <= 0:
        raise ValueError("Scale must be positive.")
    out = bytearray(b"Kaydara FBX Binary  \x00\x1a\x00" + pack("<I", VERSION))
    for item in header():
        item.write(out)
    palette = {
        c: ID(100 + i) for i, c in enumerate(dict.fromkeys(b.color for b in items))
    }
    counts = {
        "GlobalSettings": 1,
        "Model": len(items),
        "Geometry": len(items),
        "Material": len(palette),
    }
    group(
        "Definitions",
        leaf("Version", 100),
        leaf("Count", sum(counts.values())),
        *(Node("ObjectType", (k,), (leaf("Count", v),)) for k, v in counts.items()),
    ).write(out)
    objects = [material(k, c) for c, k in palette.items()]
    connections = []
    names = set()
    for i, b in enumerate(items):
        key, geo = ID(1000 + i * 2), ID(1001 + i * 2)
        name = b.name
        if name in names:
            name = f"{name}_{i + 1:03}"
        while name in names:
            name += "_"
        names.add(name)
        objects.extend(
            (geometry(geo, name, b, scale), model(key, name, np.array(b.pos) * scale))
        )
        for child, parent in ((key, ID(0)), (geo, key), (palette[b.color], key)):
            connections.append(leaf("C", "OO", child, parent))
    group("Objects", *objects).write(out)
    group("Connections", *connections).write(out)
    group("Takes", leaf("Current", "")).write(out)
    out.extend(END)
    out.extend(bytes.fromhex("fabcab09d0c8d466b176fb831cf7267e"))
    out.extend(bytes(16 - (len(out) + 4) % 16))
    out.extend(
        pack("<II", 0, VERSION)
        + bytes(120)
        + bytes.fromhex("f85a8c6adef5d97eece90ce3758f290b")
    )
    data = bytes(out)
    validate_fbx(data)
    return data


def validate_fbx(data):
    if (
        len(data) < 180
        or not data.startswith(
            b"Kaydara FBX Binary  \x00\x1a\x00" + pack("<I", VERSION)
        )
        or (len(data) - 140) % 16
        or data[-140:-136] != pack("<I", VERSION)
        or data[-16:] != bytes.fromhex("f85a8c6adef5d97eece90ce3758f290b")
    ):
        raise ValueError("Incomplete or misaligned FBX file")


def export_fbx(path: Path, state: State, selected=False, scale=1.0) -> int:
    items = [
        b
        for b in state.blocks
        if b.visible and (not selected or b.id in state.selected)
    ]
    data = binary(items, scale)
    write_atomic(path, data)
    return len(items)


def write_atomic(path, data):
    f = NamedTemporaryFile(dir=path.parent, delete=False)
    try:
        with f:
            f.write(data)
        os.replace(f.name, path)
    finally:
        Path(f.name).unlink(missing_ok=True)
