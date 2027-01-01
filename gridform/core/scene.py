import json
import math
import os
import re
import tempfile
from collections import Counter
from dataclasses import dataclass, field, replace
from pathlib import Path
from uuid import uuid4

Vec = tuple[float, float, float]
GRID = (0.125, 0.25, 0.5, 1, 2, 4, 8, 16, 32, 64, 128)
COLORS = (
    "#95a7bc",
    "#628dd0",
    "#dc8d50",
    "#68a89a",
    "#b99acd",
    "#d1bc8e",
    "#687988",
    "#d9dfe5",
)


def uid() -> str:
    return uuid4().hex


def triple(v, lower=-100000, upper=100000) -> Vec:
    if (
        not isinstance(v, (list, tuple))
        or len(v) != 3
        or not all(type(n) in (int, float) and lower <= n <= upper for n in v)
    ):
        raise ValueError("Invalid coordinates or dimensions")
    return tuple(map(float, v))


@dataclass(frozen=True)
class Block:
    name: str
    pos: Vec
    size: Vec
    rot: Vec = (0, 0, 0)
    color: str = COLORS[0]
    visible: bool = True
    id: str = field(default_factory=uid)

    kind: str = "Block"
    vertices: tuple[Vec, ...] = ()
    faces: tuple[tuple[int, ...], ...] = ()

    texture: str = ""
    mapping: str = "repeat"
    tile: float = 4.0
    tint: bool = False
    group: str = ""

    def __post_init__(self):
        if not isinstance(self.group, str) or len(self.group) > 128:
            raise ValueError("Invalid group")
        if not isinstance(self.texture, str) or (
            self.texture
            and (
                any(part in ("", ".", "..") for part in self.texture.split("/"))
                or any(c in self.texture for c in ("\\", ":", "\0"))
            )
        ):
            raise ValueError("Invalid texture key")
        if (
            self.mapping not in ("repeat", "stretch")
            or type(self.tile) not in (float, int)
            or not 0.001 <= self.tile <= 100000
            or type(self.tint) != bool
        ):
            raise ValueError("Invalid texture settings")
        if not isinstance(self.kind, str) or bool(self.vertices) != bool(self.faces):
            raise ValueError("Incomplete mesh")
        if not self.vertices:
            object.__setattr__(self, "vertices", ())
            object.__setattr__(self, "faces", ())
        if self.vertices:
            verts = tuple(triple(v) for v in self.vertices)
            faces = tuple(tuple(f) for f in self.faces)
            if any(
                len(set(f)) != len(f)
                or len(f) < 3
                or any(type(i) != int or not 0 <= i < len(verts) for i in f)
                for f in faces
            ):
                raise ValueError("Invalid polygon")
            object.__setattr__(self, "vertices", verts)
            object.__setattr__(self, "faces", faces)
        if (
            not isinstance(self.name, str)
            or not self.name.strip()
            or len(self.name) > 128
            or not isinstance(self.id, str)
            or not self.id
            or not isinstance(self.color, str)
            or not re.fullmatch(r"#[0-9a-fA-F]{6}", self.color)
            or type(self.visible) != bool
        ):
            raise ValueError("Invalid brush")
        for key, v in [
            ("pos", triple(self.pos)),
            ("size", triple(self.size, 0.001)),
            ("rot", triple(self.rot)),
        ]:
            object.__setattr__(self, key, v)


@dataclass(frozen=True)
class State:
    blocks: tuple[Block, ...] = ()
    selected: frozenset[str] = frozenset()

    def chosen(self) -> list[Block]:
        return [b for b in self.blocks if b.id in self.selected]

    def map_selected(self, fn):
        return replace(
            self,
            blocks=tuple(fn(b) if b.id in self.selected else b for b in self.blocks),
        )

    def add(self, *items):
        return State(self.blocks + items, frozenset(b.id for b in items))

    def expand(self, ids):
        ids = frozenset(ids)
        groups = {b.group for b in self.blocks if b.group and b.id in ids}
        return (
            ids | frozenset(b.id for b in self.blocks if b.group in groups)
            if groups
            else ids
        )

    def clicked(self, hit, *, alt=False, ctrl=False):
        ids = frozenset([hit.id]) if hit else frozenset()
        if not alt and hit and hit.group:
            ids = self.expand(ids)
        if not ctrl:
            return ids
        return self.selected - ids if ids <= self.selected else self.selected | ids

    def group_selection(self):
        if len(self.selected) < 2:
            return self
        key = uid()
        return self.map_selected(lambda b: replace(b, group=key)).clean_groups()

    def ungroup_selection(self):
        groups = {b.group for b in self.chosen() if b.group}
        return replace(
            self,
            blocks=tuple(
                replace(b, group="") if b.group in groups else b for b in self.blocks
            ),
        )

    def clean_groups(self):
        counts = Counter(b.group for b in self.blocks if b.group)
        if 1 not in counts.values():
            return self
        return replace(
            self,
            blocks=tuple(
                replace(b, group="") if counts[b.group] == 1 else b for b in self.blocks
            ),
        )

    def duplicate(self, step: float):
        counts = Counter(b.group for b in self.chosen() if b.group)
        copies = {key: uid() for key, n in counts.items() if n > 1}
        return self.add(
            *(
                replace(
                    b,
                    id=uid(),
                    group=copies.get(b.group, ""),
                    name=b.name[:122] + " copy",
                    pos=(b.pos[0], b.pos[1], b.pos[2]),
                )
                for b in self.chosen()
            )
        )

    def remove(self):
        return State(tuple(b for b in self.blocks if b.id not in self.selected))


@dataclass(frozen=True)
class Command:
    label: str
    before: State
    after: State


class History:
    def __init__(self, state=State()):
        self.state = state
        self.done: list[Command] = []
        self.future: list[Command] = []
        self.saved = state.blocks

    def select(self, ids):
        self.state = replace(self.state, selected=frozenset(ids))

    def commit(self, label: str, state: State):
        state = state.clean_groups()
        if self.state.blocks == state.blocks:
            return
        self.done.append(Command(label, self.state, state))
        self.done = self.done[-150:]
        self.future.clear()
        self.state = state

    def undo(self):
        if self.done:
            self.future.append(self.done.pop())
            self.state = self.future[-1].before

    def redo(self):
        if self.future:
            self.done.append(self.future.pop())
            self.state = self.done[-1].after


def save(path: Path, state: State, camera: dict, step: float, snap: bool):
    data = dict(
        version=4 if any(b.group for b in state.blocks) else 3,
        unit="stud",
        camera=camera,
        grid=step,
        snap=snap,
        blocks=[vars(b).copy() for b in state.blocks],
    )
    if data["version"] == 3:
        for item in data["blocks"]:
            item.pop("group")
    f = tempfile.NamedTemporaryFile(
        dir=path.parent, delete=False, mode="w", encoding="utf8"
    )
    try:
        with f:
            f.write(json.dumps(data, allow_nan=False, separators=(",", ": ")))
        os.replace(f.name, path)
    finally:
        Path(f.name).unlink(missing_ok=True)


def load(path: Path):
    d = json.loads(path.read_text(encoding="utf8"))
    if (
        d["version"] not in (1, 2, 3, 4)
        or d["unit"] != "stud"
        or type(d["grid"]) not in (int, float)
        or not 0.01 <= d["grid"] <= 256
        or type(d["snap"]) != bool
    ):
        raise ValueError("Invalid or unsupported project")
    items = tuple(Block(**b) for b in d["blocks"])
    from .polygons import triangles

    for b in items:
        if b.vertices:
            triangles(b)
    if len({b.id for b in items}) != len(items):
        raise ValueError("Duplicate brush ID")
    c = d["camera"]
    if (
        set(c) - {"eye", "pitch", "yaw", "level", "height"}
        or not -100000 <= c.get("level", 0) <= 100000
        or not 0.001 <= c.get("height", 4) <= 100000
    ):
        raise ValueError("Invalid tool settings")
    triple(c["eye"], -1e7, 1e7)
    if not math.isfinite(c["yaw"]) or not -89 <= c["pitch"] <= 89:
        raise ValueError("Invalid camera")
    return State(items).clean_groups(), c, d["grid"], d["snap"]
