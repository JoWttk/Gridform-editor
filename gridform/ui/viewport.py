import logging
from dataclasses import replace
from time import monotonic

import moderngl
import numpy as np
from PySide6.QtCore import QPointF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QCursor, QGuiApplication, QPainter, QPen
from PySide6.QtOpenGLWidgets import QOpenGLWidget

from gridform.core.polygons import drawn
from gridform.core.scene import State
from gridform.core.spatial import Camera, ground, pick, rotate_selection
from gridform.core.textures import TextureCatalog
from gridform.core.units import UNITS
from gridform.rendering.renderer import Renderer

from .components import MODES, Components
from .language import t
from .speed import DEFAULT_SPEED, MAX_SPEED, MIN_SPEED

LEFT, RIGHT, MIDDLE = Qt.LeftButton, Qt.RightButton, Qt.MiddleButton
AXES = ("#ff7269", "#80d493", "#62a6ff")


class Viewport(QOpenGLWidget):
    previewChanged = Signal()

    @property
    def preview(self):
        return self._preview

    @preview.setter
    def preview(self, value):
        self._preview = value
        self.previewChanged.emit()

    message = Signal(str)
    changed = Signal()
    committed = Signal(str, object)

    def __init__(self, history):
        super().__init__()
        self.catalog = TextureCatalog()
        self.history = history
        self.parts = Components(self)
        self.camera = Camera()
        self.unit = UNITS["studs"]
        self.step = 1
        self.snap = True
        self.level = 0
        self.height_value = 4
        self.mode = "Select"
        self.wire = False
        self.preview = None
        self.drag = None
        self.nav = None
        self.keys = set()
        self.speed = DEFAULT_SPEED
        self.flight_speed = None
        self.renderer = None
        self.failure = ""
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMinimumSize(160, 110)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.setTimerType(Qt.PreciseTimer)

    @property
    def state(self) -> State:
        return self.preview or self.history.state

    def initializeGL(self):
        try:
            self.ctx = moderngl.create_context(require=330)
            self.renderer = Renderer(self.ctx, self.catalog)
            self.context().aboutToBeDestroyed.connect(self.cleanup)
        except Exception as error:
            logging.exception("OpenGL initialization failed")
            self.failure = str(error)
            self.message.emit(
                "OpenGL 3.3 required. Check graphics drivers. " + self.failure
            )

    def cleanup(self):
        self.makeCurrent()
        if self.renderer:
            self.renderer.release()
        self.renderer = None
        self.doneCurrent()

    def paintGL(self):
        painter = QPainter(self)
        if self.renderer and not self.failure:
            painter.beginNativePainting()
            try:
                target = self.ctx.detect_framebuffer(self.defaultFramebufferObject())
                self.renderer.draw(
                    target, self.camera, self.state, self.step, self.level, self.wire
                )
            except Exception as error:
                logging.exception("Viewport render failed")
                self.failure = "Rendering failed. " + str(error)
                self.message.emit(self.failure)
            finally:
                painter.endNativePainting()
        try:
            self.overlay(painter)
        finally:
            painter.end()

    def handles(self):
        if self.mode not in ("Move", "Scale", "Rotate") and not (
            self.mode in MODES and self.parts.active()
        ):
            return []
        items = self.state.chosen()
        if not items:
            return []
        pivot = (
            self.parts.pivot()
            if self.mode in MODES
            else np.mean([b.pos for b in items], axis=0)
        )
        vp = self.camera.matrix(self.width(), self.height())

        def project(p):
            q = vp @ np.append(p, 1)
            if q[3] < 0.05:
                return None
            return (1 + q[:2] / q[3] * [1, -1]) * [self.width() / 2, self.height() / 2]

        origin = project(pivot)
        if origin is None:
            return []
        result = []
        for i, axis in enumerate(np.eye(3)):
            end = project(pivot + axis * 0.01)
            if end is None:
                continue
            delta = end - origin
            length = np.linalg.norm(delta)
            if length > 0.0001:
                result.append((i, origin, delta / length, 0.01 / length))
        return result

    def overlay(self, p):
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QColor("#d5dce6"))
        label = t("camera") + "  /  " + t(self.mode).lower()
        if self.mode in MODES and self.parts.active():
            label += "  ·  " + t(self.parts.operation) + "  W / E / R"
        p.drawText(7, 16, label)
        if self.mode in MODES and self.parts.current():
            self.parts.paint(p, self.parts.project(self.parts.current()), True)
        if self.failure:
            p.drawText(16, 54, self.failure)
        if self.mode == "Block" and self.preview:
            b = self.preview.blocks[-1]
            p.drawText(16, 51, self.unit.dimensions(b.size))
        for i, o, d, _ in self.handles():
            a, b = QPointF(*o), QPointF(*(o + d * 72))
            p.setPen(QPen(QColor(AXES[i]), 3))
            p.drawLine(a, b)
            p.drawEllipse(b, 4, 4)
            p.drawText(QPointF(*(o + d * 88 + [-4, 4])), "XYZ"[i])
        r, u, _ = self.camera.basis()
        for i in range(3):
            p.setPen(QPen(QColor(AXES[i]), 2))
            a = QPointF(self.width() - 55, 55)
            v = QPointF(r[i], -u[i])
            p.drawLine(a, a + v * 26)
            p.drawText(a + v * 37 + QPointF(-4, 4), "XYZ"[i])
        p.setPen(QColor("#a5b3c4"))
        p.drawText(
            16,
            self.height() - 16,
            t("RMB  Fly    ·    F  Frame    ·    Space  Maximize"),
        )

    def ray(self, point):
        return self.camera.ray(*point, self.width(), self.height())

    def floor_point(self, point):
        return ground(
            self.camera.eye, self.ray(point), self.level, self.step if self.snap else 0
        )

    def cancel(self):
        if self.flight_speed is not None:
            self.flight_speed = None
            self.message.emit("")
        self.preview = self.drag = self.nav = None
        self.unsetCursor()
        self.timer.stop()
        self.keys.clear()
        self.update()

    def mousePressEvent(self, e):
        self.setFocus()
        if self.nav or self.drag:
            return
        xy = np.array(e.position().toTuple())
        if e.button() in (RIGHT, MIDDLE):
            self.nav = e.button()
            self.last = xy
            if self.nav == RIGHT:
                self.setCursor(Qt.BlankCursor)
                self.center = self.rect().center()
                QCursor.setPos(self.mapToGlobal(self.center))
                self.previous = monotonic()
                self.timer.start(16)
            return
        if e.button() != LEFT:
            return
        if self.mode == "Clip":
            self.message.emit(t("Draw the cutting line in a 2D view"))
            return
        if self.mode == "Block":
            start = self.floor_point(xy)
            if start is not None:
                self.drag = ("Block", start)
                self.pending = self.parts.create()
            return
        alt = bool(e.modifiers() & Qt.AltModifier)
        skip = (alt and self.mode not in MODES) or (
            self.mode == "Vertex" and e.modifiers() & Qt.ControlModifier
        )
        for i, o, d, units in [] if skip else self.handles():
            v = xy - o
            if 5 < v @ d < 83 and abs(v @ np.array([-d[1], d[0]])) < 9:
                self.drag = (self.mode, xy, i, d, units)
                return
        if self.mode in MODES:
            self.parts.click3d(xy, bool(e.modifiers() & Qt.ControlModifier))
            return
        hit = pick(self.state.blocks, self.camera.eye, self.ray(xy))
        self.history.select(
            self.state.clicked(
                hit, alt=alt, ctrl=bool(e.modifiers() & Qt.ControlModifier)
            )
        )
        self.changed.emit()

    def mouseMoveEvent(self, e):
        xy = np.array(e.position().toTuple())
        if self.nav == RIGHT:
            dx, dy = xy - np.array(self.center.toTuple())
            if dx or dy:
                self.camera.yaw += dx * 0.18
                self.camera.pitch = float(
                    np.clip(self.camera.pitch - dy * 0.18, -89, 89)
                )
                QCursor.setPos(self.mapToGlobal(self.center))
                self.update()
            return
        if self.nav == MIDDLE:
            dx, dy = xy - self.last
            self.last = xy
            r, u, _ = self.camera.basis()
            self.camera.eye += (u * dy - r * dx) * self.speed * 0.002
            self.update()
            return
        point = self.floor_point(xy)
        if point is not None:
            self.message.emit(
                "    ".join(
                    f"{axis}  {self.unit.text(n)}" for axis, n in zip("XYZ", point)
                )
            )
        if self.drag:
            try:
                self.preview = self.transform(xy, point)
            except ValueError as exc:
                self.message.emit(t(str(exc)))
                self.preview = None
            self.update()

    def transform(self, xy, point):
        mode, start, *rest = self.drag
        state = self.history.state
        if mode == "Block":
            if point is None:
                return
            size = abs(point - start)
            size[1] = self.height_value
            if min(size) < 0.001:
                return
            pos = (start + point) / 2
            pos[1] += size[1] / 2
            return state.add(drawn(self.pending, pos, size))
        i, d, units = rest
        if mode in MODES and self.parts.operation != "Move":
            return self.parts.drag_transform(state, i, float((xy - start) @ d))
        amount = float((xy - start) @ d) * (0.6 if mode == "Rotate" else units)
        step = 15 if mode == "Rotate" else self.step
        if self.snap:
            amount = round(amount / step) * step
        if mode in MODES:
            return self.parts.move(state, np.eye(3)[i] * amount)
        if mode == "Rotate":
            return rotate_selection(state, i, amount)
        attr = {"Move": "pos", "Scale": "size"}[mode]

        def edit(b):
            value = list(getattr(b, attr))
            value[i] += amount
            if mode == "Scale":
                value[i] = max(0.001, value[i])
            return replace(b, **{attr: tuple(value)})

        return state.map_selected(edit)

    def mouseReleaseEvent(self, e):
        if e.button() == self.nav:
            self.cancel()
        elif e.button() == LEFT and self.drag:
            result = self.preview
            label = self.drag[0]
            self.cancel()
            if result:
                self.committed.emit(label, result)

    def wheelEvent(self, e):
        n = e.angleDelta().y() / 120
        if self.nav == RIGHT:
            base = self.flight_speed if self.flight_speed is not None else self.speed
            self.flight_speed = float(
                np.clip(base * 1.22 ** np.clip(n, -40, 40), MIN_SPEED, MAX_SPEED)
            )
            self.message.emit(
                f"{t('Fly speed')}  {self.unit.text(self.flight_speed)} {self.unit.symbol}/s"
            )
        elif not self.drag:
            self.camera.eye += self.camera.basis()[2] * n * self.speed * 0.16
        self.update()

    def tick(self):
        now = monotonic()
        dt = min(0.25, max(0, now - self.previous))
        self.previous = now
        r, _, f = self.camera.basis()

        def axis(a, b):
            return int(ord(a) in self.keys) - int(ord(b) in self.keys)

        v = f * axis("W", "S") + r * axis("D", "A") + np.array([0, axis("E", "Q"), 0])
        if v.any():
            speed = self.flight_speed if self.flight_speed is not None else self.speed
            boost = QGuiApplication.queryKeyboardModifiers() & Qt.ShiftModifier
            self.camera.eye += v / np.linalg.norm(v) * dt * speed * (3 if boost else 1)
            self.update()

    def event(self, e):
        from PySide6.QtCore import QEvent

        if e.type() in (QEvent.WindowDeactivate, QEvent.Hide) and getattr(
            self, "nav", None
        ):
            self.cancel()
        if e.type() == QEvent.ShortcutOverride and (self.nav or self.drag):
            e.accept()
            return True
        return super().event(e)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.cancel()
        elif self.nav and e.key() in map(ord, "WASDEQ"):
            self.keys.add(e.key())
        else:
            super().keyPressEvent(e)

    def keyReleaseEvent(self, e):
        if not e.isAutoRepeat():
            self.keys.discard(e.key())

    def focusOutEvent(self, e):
        self.cancel()
        super().focusOutEvent(e)
