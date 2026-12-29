from functools import lru_cache

import numpy as np

from .scene import Block, Vec


@lru_cache(8192)
def rotation(angles: Vec) -> np.ndarray:
    x, y, z = np.radians(angles)
    a, b, c = np.cos([x, y, z])
    i, j, k = np.sin([x, y, z])
    return (
        np.array([[c, -k, 0], [k, c, 0], [0, 0, 1]])
        @ np.array([[b, 0, j], [0, 1, 0], [-j, 0, b]])
        @ np.array([[1, 0, 0], [0, a, -i], [0, i, a]])
    )


class Camera:
    def __init__(self, eye=(22, 20, 28), yaw=-38, pitch=-27):
        self.eye = np.array(eye, float)
        self.yaw = yaw
        self.pitch = pitch

    def data(self):
        return dict(eye=self.eye.tolist(), yaw=float(self.yaw), pitch=float(self.pitch))

    def basis(self):
        y, p = np.radians([self.yaw, self.pitch])
        right = np.array([np.cos(y), 0, np.sin(y)])
        forward = np.array([np.sin(y) * np.cos(p), np.sin(p), -np.cos(y) * np.cos(p)])
        return right, np.cross(right, forward), forward

    def matrix(self, w, h):
        r, u, f = self.basis()
        view = np.eye(4)
        view[:3, :3] = [r, u, -f]
        view[:3, 3] = -view[:3, :3] @ self.eye
        s = np.sqrt(3)
        near, far = 0.05, 10000
        return (
            np.array(
                [
                    [s * h / w, 0, 0, 0],
                    [0, s, 0, 0],
                    [
                        0,
                        0,
                        -(far + near) / (far - near),
                        -2 * far * near / (far - near),
                    ],
                    [0, 0, -1, 0],
                ]
            )
            @ view
        )

    def ray(self, x, y, w, h):
        r, u, f = self.basis()
        v = f + (r * (2 * x - w) + u * (h - 2 * y)) / (h * np.sqrt(3))
        return v / np.linalg.norm(v)

    def focus(self, items, aspect=1):
        if not items:
            return
        bounds = np.array(
            [
                [
                    np.array(b.pos) + sign * (abs(rotation(b.rot)) @ b.size) / 2
                    for sign in (-1, 1)
                ]
                for b in items
            ]
        )
        lo, hi = bounds[:, 0].min(0), bounds[:, 1].max(0)
        self.eye = (lo + hi) / 2 - self.basis()[2] * max(
            2, np.linalg.norm(hi - lo) * 1.2 / min(1, aspect)
        )


def pick(items: tuple[Block, ...], eye, direction):
    visible = [b for b in items if b.visible]
    if not visible:
        return None
    matrices = np.array([rotation(b.rot) for b in visible])
    origins = np.einsum(
        "ni,nij->nj", eye - np.array([b.pos for b in visible]), matrices
    )
    rays = np.einsum("i,nij->nj", direction, matrices)
    half = np.array([b.size for b in visible]) / 2
    safe = np.where(abs(rays) < 1e-12, 1e-15, rays)
    a, b = (-half - origins) / safe, (half - origins) / safe
    near = np.minimum(a, b).max(1)
    far = np.maximum(a, b).min(1)
    hits = np.where((far >= near) & (far > 0), np.where(near >= 0, near, far), np.inf)
    from .polygons import ray_hit

    for i in np.flatnonzero(np.isfinite(hits)):
        if visible[i].vertices:
            hits[i] = ray_hit(visible[i], eye, direction)[0]
    return visible[hits.argmin()] if np.isfinite(hits.min()) else None


def ground(eye, direction, height, step):
    if abs(direction[1]) < 1e-6:
        return None
    t = (height - eye[1]) / direction[1]
    if not 0.05 < t < 8000:
        return None
    p = eye + direction * t
    if step:
        p[[0, 2]] = np.round(p[[0, 2]] / step) * step
    return p


def rotate_selection(state, axis, amount):
    from dataclasses import replace

    if not amount:
        return state
    chosen = state.chosen()
    if len(chosen) < 2 or not any(b.group for b in chosen):

        def single(b):
            angles = list(b.rot)
            angles[axis] += float(amount)
            return replace(b, rot=tuple(angles))

        return state.map_selected(single)
    pivot = np.mean([b.pos for b in chosen], axis=0)
    delta = rotation(tuple(np.eye(3)[axis] * amount))

    def turn(b):
        m = delta @ rotation(b.rot)
        horizontal = np.hypot(m[0, 0], m[1, 0])
        y = np.arctan2(-m[2, 0], horizontal)
        if horizontal > 1e-9:
            x = np.arctan2(m[2, 1], m[2, 2])
            z = np.arctan2(m[1, 0], m[0, 0])
        else:
            x = np.arctan2(-m[1, 2], m[1, 1])
            z = 0
        pos = pivot + delta @ (b.pos - pivot)
        return replace(
            b, pos=tuple(map(float, pos)), rot=tuple(map(float, np.degrees([x, y, z])))
        )

    return state.map_selected(turn)
