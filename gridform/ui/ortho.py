from dataclasses import replace
from functools import lru_cache
from itertools import product

import numpy as np
from PySide6.QtCore import QEvent, QLineF, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QSplitter, QWidget

from gridform.core.polygons import drawn, edges, vec
from gridform.core.polygons import world as corners
from gridform.core.solids import clip
from gridform.core.spatial import rotate_selection

from .components import MODES
from .language import t


@lru_cache(256)
def edge_indices(pairs):
    return np.asarray(pairs, dtype=np.intp)


class Plan(QWidget):
    def __init__(self, editor, title, axes):
        super().__init__()
        self.editor = editor
        self.view = editor.view
        self.title = title
        self.axes = list(axes)
        self.depth = 3 - sum(axes)
        self.sign = np.array([1, 1 if axes[1] == 2 else -1])
        self.scale = 9.0
        self.center = np.zeros(2)
        self.drag = None
        self.paths = {}
        self.layers = {}
        self.setMouseTracking(True)
        self.setMinimumSize(145, 110)
        self.setFocusPolicy(Qt.StrongFocus)

    def screen(self, pts):
        return (pts - self.center) * self.sign * self.scale + [
            self.width() / 2,
            self.height() / 2,
        ]

    def world(self, pt):
        return (
            self.center
            + (pt - [self.width() / 2, self.height() / 2]) * self.sign / self.scale
        )

    def snap(self, v):
        step = self.view.step
        return np.rint(v / step) * step if self.view.snap else v

    def frame(self, items):
        if not items:
            return
        pts = np.vstack([corners(b)[:, self.axes] for b in items])
        self.center = (pts.min(0) + pts.max(0)) / 2
        self.scale = float(
            np.clip(
                0.8
                * min(
                    np.array([self.width(), self.height()])
                    / np.maximum(np.ptp(pts, 0), 0.01)
                ),
                0.001,
                500,
            )
        )
        self.update()

    def grid(self, p):
        w, h = self.width(), self.height()
        p.fillRect(self.rect(), QColor("#050607"))
        spacing = self.view.step * self.scale
        while spacing < 6:
            spacing *= 2
        origin = self.screen(np.zeros(2))
        for axis, extent in enumerate((w, h)):
            for n in range(
                int(np.floor(-origin[axis] / spacing)),
                int(np.ceil((extent - origin[axis]) / spacing)) + 1,
            ):
                coord = round(origin[axis] + n * spacing)
                color = (
                    ("#386074" if axis == 0 else "#824d44")
                    if n == 0
                    else ("#434549" if n % 8 == 0 else "#222528")
                )
                p.setPen(QColor(color))
                if axis == 0:
                    p.drawLine(coord, 0, coord, h)
                else:
                    p.drawLine(0, coord, w, coord)

    def points(self, b):
        return self.screen(corners(b)[:, self.axes])

    def handles(self):
        chosen = self.view.state.chosen()
        if (
            len(chosen) != 1
            or not chosen[0].visible
            or any(chosen[0].rot)
            or self.view.mode not in ("Select", "Scale", "Move")
        ):
            return []
        pts = self.points(chosen[0])
        lo, hi = pts.min(0), pts.max(0)
        return [
            ((lo + hi) / 2 + np.array(d) * ((hi - lo) / 2 + 5), np.array(d) * self.sign)
            for d in product((-1, 0, 1), repeat=2)
            if any(d)
        ]

    def outline(self, b):
        cached = self.paths.get(b.id)
        if cached is not None and cached[0] is b:
            return cached[1]
        pts = corners(b)[:, self.axes].tolist()
        path = QPainterPath()
        for a, c in edges(b):
            if pts[a] != pts[c]:
                path.moveTo(*pts[a])
                path.lineTo(*pts[c])
        self.paths[b.id] = (b, path)
        return path

    def layer(self, p, state, selected):
        items = tuple(
            b
            for b in state.blocks
            if b.visible and (b.id in state.selected) == selected
        )
        if not items:
            self.layers.pop(selected, None)
            return
        dpr = self.devicePixelRatioF()
        key = (self.width(), self.height(), dpr, self.scale, *self.center, items)
        old = self.layers.get(selected)
        if old is not None and old[0] == key:
            p.drawPixmap(0, 0, old[1])
            return
        # During a drag only the moving layer needs repainting.
        cache = (
            not selected or len(items) >= 32 or sum(len(b.faces) for b in items) > 1024
        )
        if cache:
            pix = QPixmap(self.size() * dpr)
            pix.setDevicePixelRatio(dpr)
            pix.fill(Qt.transparent)
            painter = QPainter(pix)
        else:
            self.layers.pop(selected, None)
            painter = p
        painter.save()
        try:
            origin = self.screen(np.zeros(2))
            sx, sy = self.sign * self.scale
            painter.translate(*origin)
            painter.scale(sx, sy)
            pens = {}
            previous = None
            ax, ay = self.axes
            dx, dy = 2 / self.scale, 2 / self.scale
            left, top = self.center - np.array(
                [self.width() + 8, self.height() + 8]
            ) / (2 * self.scale)
            right, bottom = 2 * self.center - [left, top]
            for b in items:
                x, y = b.pos[ax], b.pos[ay]
                half_w, half_h = b.size[ax] * 0.5, b.size[ay] * 0.5
                if any(b.rot):
                    half_w = half_h = sum(b.size) * 0.5
                if (
                    x + half_w < left
                    or y + half_h < top
                    or x - half_w > right
                    or y - half_h > bottom
                ):
                    continue
                color = "#ff554e" if selected else b.color
                if previous != color:
                    if color not in pens:
                        pen = QPen(QColor(color), 2 if selected else 1)
                        pen.setCosmetic(True)
                        pens[color] = pen
                    painter.setPen(pens[color])
                    previous = color
                if not b.vertices and not any(b.rot):
                    painter.drawRect(
                        QRectF(x - half_w, y - half_h, 2 * half_w, 2 * half_h)
                    )
                else:
                    painter.drawPath(self.outline(b))
                painter.drawLine(QLineF(x - dx, y, x + dx, y))
                painter.drawLine(QLineF(x, y - dy, x, y + dy))
        finally:
            painter.restore()
            if cache:
                painter.end()
        if cache:
            self.layers[selected] = (key, pix)
            p.drawPixmap(0, 0, pix)

    def paintEvent(self, event):
        p = QPainter(self)
        try:
            self.grid(p)
            state = self.view.state
            if len(self.paths) > len(state.blocks) * 1.25 + 32:
                self.paths.clear()
            self.layer(p, state, False)
            self.layer(p, state, True)
            parts = self.view.parts
            if self.view.mode in MODES and parts.current():
                parts.paint(p, self.points(parts.current()))
            if self.drag and self.drag[0] == "Clip":
                p.setPen(QPen(QColor("#fff065"), 2, Qt.DashLine))
                p.drawLine(
                    QPointF(*self.screen(self.drag[1])),
                    QPointF(*self.screen(self.drag[2])),
                )
            for pt, _ in self.handles():
                p.fillRect(QRectF(*(pt - 3), 6, 6), QColor("white"))
            if self.drag and self.drag[0] == "Area":
                p.setPen(QPen(QColor("#ffdb6b"), 1, Qt.DashLine))
                p.drawRect(self.area)
            p.fillRect(0, 0, 115, 21, QColor("#050607"))
            p.setPen(QColor("#ffffff"))
            p.drawText(6, 15, t(self.title))
            if self.hasFocus():
                p.setPen(QColor("#459ad5"))
                p.drawRect(self.rect().adjusted(0, 0, -1, -1))
            if self.view.preview and state.chosen():
                b = state.chosen()[0]
                p.setPen(QColor("#ffe089"))
                p.drawText(
                    7,
                    self.height() - 8,
                    self.view.unit.dimensions(b.size),
                )
        finally:
            p.end()

    def hit(self, xy):
        hits = []
        ax, ay = self.axes
        x, y = self.world(xy)
        margin = 6 / self.scale
        for b in reversed(self.view.state.blocks):
            if not b.visible:
                continue
            hw, hh = b.size[ax] * 0.5, b.size[ay] * 0.5
            if any(b.rot):
                hw = hh = sum(b.size) * 0.5
            if abs(x - b.pos[ax]) > hw + margin or abs(y - b.pos[ay]) > hh + margin:
                continue
            pts = self.points(b)
            segments = pts[edge_indices(edges(b))]
            vector = segments[:, 1] - segments[:, 0]
            delta = xy - segments[:, 0]
            along = (delta * vector).sum(1) / np.maximum((vector * vector).sum(1), 1e-9)
            d = np.linalg.norm(
                delta - vector * np.clip(along, 0, 1)[:, None], axis=1
            ).min()
            if d <= 5 or np.linalg.norm(xy - pts.mean(0)) < 6:
                hits.append((d, b))
        return min(hits, key=lambda item: item[0])[1] if hits else None

    def mousePressEvent(self, e):
        self.setFocus()
        xy = np.array(e.position().toTuple())
        if e.button() in (Qt.MiddleButton, Qt.RightButton):
            self.drag = ("Pan", xy, self.center.copy())
            return
        if e.button() != Qt.LeftButton:
            return
        state = self.editor.history.state
        pos = self.world(xy)
        if self.view.mode == "Clip":
            self.drag = ("Clip", self.snap(pos), self.snap(pos))
            return
        if self.view.mode in MODES:
            parts = self.view.parts
            ctrl = bool(e.modifiers() & Qt.ControlModifier)
            keep = False
            if parts.active() and not ctrl:
                selected = self.points(parts.current())[list(parts.indices)]
                markers = selected if self.view.mode == "Vertex" else [selected.mean(0)]
                keep = any(np.linalg.norm(xy - pt) <= 10 for pt in markers)
            if keep:
                self.drag = (self.view.mode, pos, xy)
            elif parts.current() and parts.marker(
                self.points(parts.current()), xy, ctrl
            ):
                if parts.active() and not ctrl:
                    self.drag = (self.view.mode, pos, xy)
            else:
                hit = self.hit(xy)
                parts.clear()
                self.editor.history.select([hit.id] if hit else [])
                self.editor.refresh()
            return
        if self.view.mode == "Block":
            self.drag = (
                "Block",
                self.snap(pos),
                self.view.parts.create(),
            )
            return
        alt = bool(e.modifiers() & Qt.AltModifier)
        for pt, d in [] if alt else self.handles():
            if max(abs(pt - xy)) < 5:
                self.drag = ("Resize", pos, d)
                return
        hit = self.hit(xy)
        ctrl = bool(e.modifiers() & Qt.ControlModifier)
        if hit:
            ids = state.clicked(hit, alt=alt, ctrl=ctrl)
            if ctrl or alt or not ids <= state.selected:
                self.editor.history.select(ids)
            if not ctrl:
                self.drag = (
                    "Rotate" if self.view.mode == "Rotate" else "Move",
                    pos,
                    xy,
                )
            self.editor.refresh()
        else:
            self.area = QRectF(e.position(), e.position())
            self.drag = ("Area", xy, (state.selected if ctrl else frozenset(), alt))
        self.update()

    def transform(self, pos, xy):
        mode, start, arg = self.drag
        state = self.editor.history.state
        if mode == "Block":
            end = self.snap(pos)
            if min(abs(end - start)) < 0.001:
                return None
            size = np.full(3, float(self.view.height_value))
            center = np.zeros(3)
            center[1] = self.view.level + size[1] / 2
            size[self.axes] = abs(end - start)
            center[self.axes] = (end + start) / 2
            return state.add(drawn(arg, center, size, self.depth))
        delta = self.snap(pos - start)
        if mode in MODES:
            if self.view.parts.operation != "Move":
                axis = self.depth if self.view.parts.operation == "Rotate" else None
                return self.view.parts.drag_transform(
                    state, axis, float(xy[0] - arg[0])
                )
            shift = np.zeros(3)
            shift[self.axes] = delta
            return self.view.parts.move(state, shift)

        if mode == "Rotate":
            amount = (xy[0] - arg[0]) * 0.6
            return rotate_selection(
                state, self.depth, round(amount / 15) * 15 if self.view.snap else amount
            )

        def edit(b):
            center = np.array(b.pos, float)
            size = np.array(b.size, float)
            if mode == "Resize":
                new = np.maximum(0.001, size[self.axes] + delta * arg)
                center[self.axes] += (new - size[self.axes]) * arg / 2
                size[self.axes] = new
            else:
                center[self.axes] += delta
            return replace(b, pos=vec(center), size=vec(size))

        return state.map_selected(edit)

    def mouseMoveEvent(self, e):
        xy = np.array(e.position().toTuple())
        pos = self.world(xy)
        self.view.message.emit(
            "    ".join(
                f"{'XYZ'[a]}  {self.view.unit.text(n)}"
                for a, n in zip(self.axes, self.snap(pos))
            )
        )
        if not self.drag:
            return
        mode, start, arg = self.drag
        if mode == "Clip":
            self.drag = (mode, start, self.snap(pos))
        elif mode == "Pan":
            self.center = arg - (xy - start) * self.sign / self.scale
        elif mode == "Area":
            self.area = QRectF(QPointF(*start), e.position()).normalized()
        else:
            try:
                self.view.preview = self.transform(pos, xy)
            except ValueError as exc:
                self.view.message.emit(t(str(exc)))
                self.view.preview = None
            self.view.update()
        self.update()

    def mouseReleaseEvent(self, e):
        if not self.drag:
            return
        mode, start, arg = self.drag
        self.drag = None
        if mode == "Clip":
            try:
                self.editor.commit(
                    "Clip", clip(self.editor.history.state, self.axes, start, arg)
                )
            except ValueError as error:
                self.view.message.emit(t(str(error)))
        elif mode == "Area":
            base, alt = arg
            ids = set()
            for b in self.editor.history.state.blocks:
                pts = self.points(b)
                if b.visible and self.area.contains(
                    QRectF(QPointF(*pts.min(0)), QPointF(*pts.max(0)))
                ):
                    ids.add(b.id)
            self.editor.history.select(
                base | (ids if alt else self.editor.history.state.expand(ids))
            )
            self.editor.refresh()
        elif mode != "Pan" and self.view.preview:
            result = self.view.preview
            self.view.preview = None
            self.editor.commit(mode, result)
        self.update()

    def wheelEvent(self, e):
        if self.drag:
            return
        xy = np.array(e.position().toTuple())
        old = self.world(xy)
        self.scale = float(
            np.clip(self.scale * 1.2 ** (e.angleDelta().y() / 120), 0.001, 500)
        )
        self.center += old - self.world(xy)
        self.update()

    def cancel(self):
        if self.drag:
            self.drag = None
            self.view.preview = None
            self.view.update()
        self.update()

    def focusOutEvent(self, e):
        self.cancel()
        super().focusOutEvent(e)

    def event(self, e):
        if e.type() == QEvent.ShortcutOverride and self.drag:
            e.accept()
            return True
        return super().event(e)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.cancel()
        else:
            super().keyPressEvent(e)


class Workspace(QSplitter):
    def __init__(self, editor):
        super().__init__(Qt.Vertical)
        self.setChildrenCollapsible(False)
        self.plans = [
            Plan(editor, label, axes)
            for label, axes in [
                ("top (x/z)", (0, 2)),
                ("front (x/y)", (0, 1)),
                ("side (z/y)", (2, 1)),
            ]
        ]
        self.views = [editor.view, *self.plans]
        self.rows = []
        self.single = False
        for i in (0, 2):
            row = QSplitter(Qt.Horizontal)
            row.setChildrenCollapsible(False)
            self.rows.append(row)
            self.addWidget(row)
            for view in self.views[i : i + 2]:
                row.addWidget(view)
                view.installEventFilter(self)
            row.setSizes([500, 500])
        self.setSizes([400, 400])
        for row, other in (self.rows, self.rows[::-1]):
            row.splitterMoved.connect(
                lambda pos, index, o=other: o.setSizes(
                    [pos, max(1, o.width() - pos - o.handleWidth())]
                )
            )
        editor.view.previewChanged.connect(self.redraw)

    def redraw(self):
        for view in self.plans:
            view.update()

    def eventFilter(self, obj, e):
        if e.type() == QEvent.MouseButtonDblClick and e.button() == Qt.LeftButton:
            obj.setFocus()
            obj.cancel()
            self.toggle()
            return True
        return super().eventFilter(obj, e)

    def toggle(self):
        active = next((v for v in self.views if v.hasFocus()), self.views[0])
        if not self.single:
            self.sizes_before = [s.sizes() for s in [self, *self.rows]]
        self.single = not self.single
        for i, row in enumerate(self.rows):
            row.setVisible(not self.single or active in self.views[i * 2 : i * 2 + 2])
        for view in self.views:
            view.setVisible(not self.single or view == active)
        if not self.single:
            for s, sizes in zip([self, *self.rows], self.sizes_before):
                s.setSizes(sizes)
        active.setFocus()

    def set_appearance(self, appearance):
        if appearance == "four":
            if self.single:
                self.toggle()
            return
        if appearance != "3d":
            raise ValueError(f"Unknown viewport appearance: {appearance}")
        if self.single and not self.views[0].hasFocus():
            self.toggle()
        if not self.single:
            self.views[0].setFocus()
            self.toggle()
