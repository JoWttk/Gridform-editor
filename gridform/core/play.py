"""Local character controller. Y is up, positions are in studs."""

import numpy as np

from .polygons import rebuild, triangles, world
from .scene import Block, State
from .spatial import Camera, rotation


def mannequin():
    return State(
        tuple(
            Block(name, pos, size, color=color)
            for name, pos, size, color in [
                ("Head", (0, 4.5, 0), (2, 1, 1), "#f1bd79"),
                ("Torso", (0, 3, 0), (2, 2, 1), "#4398e3"),
                ("L arm", (-1.5, 3, 0), (1, 2, 1), "#f1bd79"),
                ("R arm", (1.5, 3, 0), (1, 2, 1), "#f1bd79"),
                ("L leg", (-0.5, 1, 0), (1, 2, 1), "#465978"),
                ("R leg", (0.5, 1, 0), (1, 2, 1), "#465978"),
            ]
        )
    )


def custom(items, height=5, turn=0):
    parts = [world(b) for b in items]
    lo = np.min([p.min(0) for p in parts], 0)
    hi = np.max([p.max(0) for p in parts], 0)
    if hi[1] - lo[1] < 0.0001:
        raise ValueError("Check model height and axes.")
    center = (lo + hi) / 2
    center[1] = lo[1]
    matrix = rotation((0, turn, 0)).T * (height / (hi[1] - lo[1]))
    return State(
        tuple(rebuild(b, (p - center) @ matrix, b.faces) for b, p in zip(items, parts))
    )


class Terrain:
    def __init__(self, state, level=0):
        self.level = float(level)
        meshes = [world(b)[triangles(b)[0]] for b in state.blocks if b.visible]
        self.faces = np.concatenate(meshes) if meshes else np.empty((0, 3, 3))
        self.low = self.faces.min(1)
        self.high = self.faces.max(1)
        self.bottom = self.low[:, 1].min() if meshes else level
        self.origin = None

    def nearby(self, p, r):
        lo = p - r
        hi = p + r
        return self.faces[
            (self.high[:, 0] >= lo[0])
            & (self.high[:, 2] >= lo[2])
            & (self.low[:, 0] <= hi[0])
            & (self.low[:, 2] <= hi[2])
        ]

    def ray(self, p, d, limit):
        tris = self.nearby(p + d * limit / 2, abs(d) * limit / 2 + 0.01)
        if not len(tris):
            return limit
        a, b, c = tris.transpose(1, 0, 2)
        h = np.cross(d, c - a)
        det = ((b - a) * h).sum(1)
        good = abs(det) > 1e-10
        det[~good] = 1
        u = ((p - a) * h).sum(1) / det
        q = np.cross(p - a, b - a)
        v = (q @ d) / det
        t = ((c - a) * q).sum(1) / det
        hits = t[good & (u >= -1e-7) & (v >= -1e-7) & (u + v <= 1.0000001) & (t > 0)]
        return float(hits.min(initial=limit))

    def intervals(self, p, r):
        # Intersect a vertical line with triangles expanded by the foot rectangle.
        # SAT needs the face normal, box axes and nine edge cross products.
        if not len(self.faces):
            return np.array([[self.level, self.level]])
        if (
            self.origin is None
            or max(abs(self.origin - p)[[0, 2]]) > 5
            or r != self.radius
        ):
            self.origin = p.copy()
            self.radius = r
            tri = self.nearby(p, 5 + r)
            edges = np.roll(tri, 1, axis=1) - tri
            axes = np.concatenate(
                [
                    np.broadcast_to(np.eye(3), (len(tri), 3, 3)),
                    np.cross(edges[:, 0], edges[:, 1])[:, None, :],
                    np.cross(edges[:, :, None], np.eye(3)).reshape(len(tri), 9, 3),
                ],
                1,
            )
            axes *= np.where(axes[:, :, 1:2] < 0, -1, 1)
            axes /= np.maximum(np.linalg.norm(axes, axis=2, keepdims=True), 1e-12)
            bounds = np.einsum("ijk,ilk->ijl", axes, tri)
            self.x, self.y, self.z = axes.transpose(2, 0, 1)
            padding = r * (abs(self.x) + abs(self.z))
            self.lo = bounds.min(2) - padding
            self.hi = bounds.max(2) + padding
            self.vertical = self.y > 1e-9
            self.div = np.where(self.vertical, self.y, 1.0)
        delta = self.x * p[0] + self.z * p[2]
        valid = np.all(
            self.vertical | ((self.lo <= delta + 1e-8) & (self.hi >= delta - 1e-8)), 1
        )
        low = np.where(self.vertical, (self.lo - delta) / self.div, -np.inf).max(1)
        high = np.where(self.vertical, (self.hi - delta) / self.div, np.inf).min(1)
        return np.column_stack([low, high])[valid & (low <= high + 1e-7)]


class Player:
    def __init__(self, state, camera, level=0, height=5):
        self.map = Terrain(state, level)
        self.height = height
        self.radius = 0.18 * height
        self.yaw = camera.yaw
        self.pitch = -16.0
        self.distance = height * 2.4
        self.facing = self.yaw
        selected = [b for b in state.chosen() if b.visible]
        d = camera.basis()[2]
        hit = self.map.ray(camera.eye, d, 10000.0)
        if selected:
            point = np.array(selected[0].pos, float)
            point[1] = world(selected[0])[:, 1].max()
        elif hit < 10000:
            point = camera.eye + d * hit
        elif len(self.map.faces):
            point = (self.map.low.min(0) + self.map.high.max(0)) / 2
            point[1] = self.map.high[:, 1].max()
        else:
            point = np.array([0.0, level, 0.0])
        rows = self.map.intervals(point, self.radius)
        if not len(rows):
            i = np.argmin(np.linalg.norm(self.map.faces.mean(1) - point, axis=1))
            point = self.map.faces[i].mean(0)
            rows = self.map.intervals(point, self.radius)
        surfaces = sorted(rows[:, 1], key=lambda y: abs(y - point[1]))
        for y in surfaces:
            if not self.blocked(rows, y):
                point[1] = y
                break
        self.spawn = point
        self.reset()

    def blocked(self, rows, y):
        return np.any((rows[:, 1] > y + 1e-5) & (rows[:, 0] < y + self.height - 1e-5))

    def reset(self):
        self.pos = self.spawn.copy()
        self.speed = 0.0
        self.grounded = True

    def tick(self, dt, side, forward, jump, orbit):
        right, _, front = Camera(yaw=self.yaw, pitch=0).basis()
        move = right * side + front * forward
        move /= max(1, np.linalg.norm(move))
        if not orbit:
            self.facing = self.yaw
        elif side or forward:
            self.facing = np.degrees(np.arctan2(move[0], -move[2]))
        if self.grounded and not (side or forward or jump):
            return
        if jump and self.grounded:
            self.speed = 50.0
            self.grounded = False
        dt = min(max(dt, 0.0), 0.2)
        n = max(1, int(np.ceil(dt * 100)))
        for _ in range(n):
            self.step(dt / n, move)

    def step(self, dt, move):
        for axis in (0, 2):
            if abs(move[axis]) < 1e-9:
                continue
            p = self.pos.copy()
            p[axis] += move[axis] * 16 * dt
            rows = self.map.intervals(p, self.radius)
            if self.blocked(rows, p[1]):
                if not self.grounded:
                    continue
                top = rows[
                    (rows[:, 1] > p[1]) & (rows[:, 0] < p[1] + self.height), 1
                ].max(initial=p[1])
                if top - p[1] > 0.8 or self.blocked(rows, top):
                    continue
                p[1] = top
            self.pos = p
        rows = self.map.intervals(self.pos, self.radius)
        y = self.pos[1]
        self.speed = max(-140, self.speed - 196.2 * dt)
        new = y + self.speed * dt
        floor = rows[rows[:, 1] <= y + 1e-5, 1].max(initial=-np.inf)
        ceiling = (
            rows[rows[:, 0] >= y + self.height - 1e-5, 0].min(initial=np.inf)
            - self.height
        )
        self.grounded = self.speed <= 0 and new <= floor + 0.00001
        if self.grounded:
            new = floor
            self.speed = 0
        elif new >= ceiling:
            new = ceiling
            self.speed = 0
        self.pos[1] = new
        if new < self.map.bottom - 35:
            self.reset()

    def cameras(self, mode):
        first = mode == 0 or (mode == 2 and self.distance < 0.6)
        center = self.pos + [0, self.height * (0.9 if first else 0.76), 0]
        cam = Camera(center, self.yaw, self.pitch)
        if first:
            return cam, None
        back = -cam.basis()[2]
        dist = self.distance if mode == 2 else self.height * 1.85
        offset = max(0, self.map.ray(center, back, dist + 0.25) - 0.25)
        if offset < self.radius:
            cam.eye[1] = self.pos[1] + self.height * 0.9
            return cam, None
        cam.eye = center + back * offset
        local = Camera(
            rotation((0, self.facing, 0)) @ (cam.eye - self.pos),
            self.yaw - self.facing,
            self.pitch,
        )
        return cam, local
