"""Uniform import scale shared by every part of a scene."""

import re
from dataclasses import dataclass

import numpy as np

R6_HEIGHT = 5.0
METERS_PER_STUD = 0.28


def measure(chunks):
    names = []
    lo, hi = [], []
    for label, points, _, _ in chunks:
        names.append(label)
        lo.append(points.min(axis=0))
        hi.append(points.max(axis=0))
    return dict(names=names, low=np.asarray(lo).tolist(), high=np.asarray(hi).tolist())


def rig_indices(names):
    slots = {}
    for i, name in enumerate(names):
        key = re.sub("[^a-z]", "", name.lower())
        if key in (
            "head",
            "torso",
            "leftleg",
            "rightleg",
            "lleg",
            "rleg",
            "leftarm",
            "rightarm",
            "larm",
            "rarm",
        ):
            if key in slots:
                return []
            slots[key] = i
    for prefix in [("left", "right"), ("l", "r")]:
        keys = ["head", "torso"] + [
            side + part for side in prefix for part in ("arm", "leg")
        ]
        if all(k in slots for k in keys):
            return [slots[k] for k in keys]
    return []


@dataclass
class Measurements:
    names: list
    low: list
    high: list

    def __post_init__(self):
        self.lo = np.asarray(self.low, float)
        self.hi = np.asarray(self.high, float)
        self.rig = rig_indices(self.names)
        self.bounds = self.hi.max(0) - self.lo.min(0)
        self.rig_size = (
            self.hi[self.rig].max(0) - self.lo[self.rig].min(0) if self.rig else None
        )

    def size(self, index=-1, z_up=False):
        v = self.bounds if index < 0 else self.hi[index] - self.lo[index]
        return v[[0, 2, 1]] if z_up else v

    def factor(self, mode, z_up=False, index=-1, axis=1, target=5.0, manual=1.0):
        if mode == "source":
            return 1.0
        if mode == "meters":
            return 1 / METERS_PER_STUD
        if mode == "cm":
            return 0.01 / METERS_PER_STUD
        if mode == "manual":
            return manual
        if mode == "rig":
            if self.rig_size is None:
                return None
            dimension = self.rig_size[2 if z_up else 1]
            target = R6_HEIGHT
        elif mode == "model":
            dimension = self.size(-1, z_up)[1]
            target = R6_HEIGHT
        elif mode == "reference":
            dimension = self.size(index, z_up)[axis]
        else:
            raise ValueError(mode)
        if dimension <= 1e-10 or target <= 0:
            return None
        return float(target / dimension)


def default_mode(path, measurements):
    if measurements.rig and measurements.factor("rig"):
        return "rig"
    if path.suffix.lower() in (".glb", ".gltf"):
        with path.open("rb") as stream:
            head = stream.read(65536)
        if not re.search(rb'"generator"\s*:\s*"Gridform', head, re.I):
            return "meters"
    return "source"
