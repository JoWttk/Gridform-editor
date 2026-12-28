import numpy as np
from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QColor, QPen, QPolygonF

from gridform.core.polygons import (
    edges,
    faces,
    move_component,
    primitive,
    ray_hit,
    world,
)
from gridform.core.spatial import pick

MODES = ("Vertex", "Edge", "Face")


class Components:
    def __init__(self, view):
        self.view = view
        self.kind = "Block"
        self.segments = 12
        self.clear()

    def clear(self):
        self.owner = None
        self.indices = ()
        self.face = None

    def create(self):
        return primitive(
            self.kind,
            self.segments,
            f"{self.kind} {len(self.view.state.blocks) + 1:03}",
        )

    def current(self):
        selected = self.view.state.chosen()
        return selected[0] if len(selected) == 1 and selected[0].visible else None

    def active(self):
        b = self.current()
        return bool(
            b
            and self.owner == b.id
            and self.indices
            and max(self.indices) < len(world(b))
        )

    def pivot(self):
        return world(self.current())[list(self.indices)].mean(0)

    def move(self, state, delta):
        return state.map_selected(lambda b: move_component(b, self.indices, delta))

    def project(self, b):
        v = self.view
        matrix = v.camera.matrix(v.width(), v.height())
        points = world(b)
        clip = np.column_stack((points, np.ones(len(points)))) @ matrix.T
        return (clip[:, :2] / np.maximum(clip[:, 3:], 0.001) * [1, -1] + 1) * [
            v.width() / 2,
            v.height() / 2,
        ]

    def targets(self, b):
        if self.view.mode == "Vertex":
            return [(i,) for i in range(len(world(b)))]
        if self.view.mode == "Edge":
            return edges(b)
        return faces(b)

    def paint(self, p, pts, camera=False):
        b = self.current()
        if not b or self.view.mode not in MODES:
            return
        p.save()
        if self.active():
            q = [QPointF(*pts[i]) for i in self.indices]
            p.setPen(QPen(QColor("#ffcd46"), 3))
            if self.view.mode == "Face":
                p.setBrush(QColor(255, 181, 25, 85))
                p.drawPolygon(QPolygonF(q))
            if self.view.mode == "Edge" and len(q) == 2:
                p.drawLine(*q)
        if self.view.mode != "Face" or not camera:
            for ids in self.targets(b):
                pos = pts[list(ids)].mean(0)
                chosen = self.active() and set(ids).issubset(self.indices)
                color = (
                    "#ffb627"
                    if chosen
                    else ("#6ae6fa" if self.view.mode == "Edge" else "#ffffff")
                )
                p.fillRect(QRectF(*(pos - 4), 8, 8), QColor("#171717"))
                p.fillRect(QRectF(*(pos - 3), 6, 6), QColor(color))
        p.restore()

    def choose(self, b, ids, face=None, ctrl=False):
        if ctrl and self.view.mode == "Vertex" and self.owner == b.id:
            ids = tuple(sorted(set(ids) ^ set(self.indices)))
        self.owner = b.id
        self.indices = tuple(ids)
        self.face = face
        self.view.history.select([b.id])
        self.view.changed.emit()

    def marker(self, pts, xy, ctrl):
        b = self.current()
        if not b:
            return False
        targets = self.targets(b)
        distances = [np.linalg.norm(pts[list(ids)].mean(0) - xy) for ids in targets]
        i = int(np.argmin(distances))
        if distances[i] > 10:
            return False
        self.choose(b, targets[i], i if self.view.mode == "Face" else None, ctrl)
        return True

    def click3d(self, xy, ctrl):
        v = self.view
        b = self.current()
        if b and v.mode != "Face" and self.marker(self.project(b), xy, ctrl):
            return
        ray = v.ray(xy)
        b = pick(v.state.blocks, v.camera.eye, ray)
        self.clear()
        if b and v.mode == "Face":
            _, index = ray_hit(b, v.camera.eye, ray)
            self.choose(b, faces(b)[index], index)
        else:
            v.history.select([b.id] if b else [])
            v.changed.emit()
