import logging
from pathlib import Path
from time import monotonic

import moderngl
import numpy as np
from PySide6.QtCore import QEvent, Qt, QTimer
from PySide6.QtGui import QColor, QCursor, QPainter
from PySide6.QtOpenGLWidgets import QOpenGLWidget
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from gridform.core.play import Player, custom, mannequin
from gridform.core.scene import State
from gridform.importers.models import EXTENSIONS
from gridform.rendering.renderer import Renderer

from .import_dialog import convert
from .language import t

MODES = ["First person", "Third person", "Free camera"]


def choose(parent, title, labels, hint):
    box = QDialog(parent)
    box.setWindowTitle(t("Playtest"))
    layout = QVBoxLayout(box)
    layout.setContentsMargins(20, 18, 20, 18)
    layout.addWidget(QLabel("<b>" + t(title) + "</b>"))
    for i, label in enumerate(labels):
        b = QPushButton(t(label))
        b.setMinimumHeight(38)
        b.clicked.connect(lambda _, n=i: box.done(n + 1))
        layout.addWidget(b)
    note = QLabel(t(hint))
    note.setWordWrap(True)
    layout.addWidget(note)
    box.setMinimumWidth(370)
    result = box.exec() - 1
    box.deleteLater()
    return result


def rig_from_file(editor):
    name, _ = QFileDialog.getOpenFileName(
        editor,
        t("Custom rig…"),
        editor.settings.value("rig/folder", ""),
        t("3D models") + " (" + " ".join("*" + s for s in EXTENSIONS) + ")",
    )
    if not name:
        return None
    path = Path(name)
    editor.settings.setValue("rig/folder", str(path.parent))
    dialog = QDialog(editor)
    dialog.setWindowTitle(t("Custom rig…"))
    form = QFormLayout(dialog)
    height = QDoubleSpinBox()
    height.setRange(1, 30)
    height.setValue(5)
    axis = QComboBox()
    axis.addItems([t("Y up / automatic"), t("Convert Z up to Y up")])
    turn = QComboBox()
    turn.addItems(["0°", "90°", "180°", "270°"])
    form.addRow(t("Height") + " (studs)", height)
    form.addRow(t("Axes"), axis)
    form.addRow(t("Rotation °"), turn)
    buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    form.addRow(buttons)
    dialog.setMinimumWidth(340)
    dialog.finished.connect(dialog.deleteLater)
    if not dialog.exec():
        return None
    h, angle, z = height.value(), turn.currentIndex() * 90, bool(axis.currentIndex())
    items = convert(editor, path, dict(place=True, z_up=z))
    if items:
        return custom(items, h, angle), h


def start(editor):
    editor.view.cancel()
    choice = choose(
        editor,
        "Choose a rig",
        ["Roblox · R6", "Custom rig…"],
        "Select a floor before Play to start on it. Otherwise aim the editor camera at the spawn point.",
    )
    if choice < 0:
        return
    try:
        avatar = rig_from_file(editor) if choice else (mannequin(), 5)
        if avatar is None:
            return
        mode = choose(
            editor,
            "Choose a camera",
            MODES,
            "Free camera follows the character. Hold the right mouse button to orbit and scroll to zoom.",
        )
        if mode < 0:
            return
        dialog = Session(editor, *avatar, mode)
        try:
            dialog.exec()
        finally:
            dialog.screen.stop()
            if dialog.screen.renderers:
                dialog.screen.cleanup()
            dialog.deleteLater()
            editor.view.setFocus()
    except Exception as exc:
        logging.exception("Playtest")
        QMessageBox.warning(editor, t("Playtest"), t(str(exc)))


class Session(QDialog):
    def __init__(self, editor, rig, height, mode):
        super().__init__(editor)
        self.setWindowTitle("Gridform  /  " + t("Playtest"))
        self.setWindowFlag(Qt.WindowMaximizeButtonHint, True)
        self.resize(editor.size())
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        row = QHBoxLayout()
        self.status = QLabel()
        row.addWidget(self.status)
        row.addStretch()
        layout.addLayout(row)
        self.screen = Screen(self, editor, rig, height, mode)
        layout.addWidget(self.screen, 1)
        for name, action in [
            ("Respawn · R", self.screen.player.reset),
            ("Stop · Esc", self.reject),
        ]:
            b = QPushButton(t(name))
            b.setFocusPolicy(Qt.NoFocus)
            b.setAutoDefault(False)
            b.clicked.connect(action)
            row.addWidget(b)
        self.finished.connect(self.screen.stop)
        self.screen.setFocus()

    def event(self, e):
        if e.type() == QEvent.WindowDeactivate and hasattr(self, "screen"):
            self.screen.pause()
        return super().event(e)


class Screen(QOpenGLWidget):
    def __init__(self, dialog, editor, rig, height, mode):
        super().__init__()
        self.dialog = dialog
        self.mode = mode
        self.rig = rig
        self.catalog = editor.view.catalog
        state = editor.history.state
        self.player = Player(state, editor.view.camera, editor.view.level, height)
        self.scene = State(state.blocks)
        self.level = self.player.map.bottom - 0.01
        self.renderers = []
        self.failure = ""
        self.paused = False
        self.keys = set()
        self.orbiting = False
        self.jump = False
        self.last = monotonic()
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.timeout.connect(self.tick)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMouseTracking(True)
        self.timer.start(16)
        self.set_mode(mode)

    def initializeGL(self):
        try:
            self.ctx = moderngl.create_context(require=330)
            self.context().aboutToBeDestroyed.connect(self.cleanup)
            for _ in range(2):
                self.renderers.append(Renderer(self.ctx, self.catalog))
        except Exception as ex:
            self.fail(ex)

    def fail(self, ex):
        logging.exception("Playtest rendering")
        self.failure = str(ex)
        self.stop()

    def cleanup(self):
        self.makeCurrent()
        for renderer in self.renderers:
            renderer.release()
        self.renderers.clear()
        self.doneCurrent()

    def paintGL(self):
        p = QPainter(self)
        if len(self.renderers) == 2 and not self.failure:
            p.beginNativePainting()
            try:
                target = self.ctx.detect_framebuffer(self.defaultFramebufferObject())
                camera, local = self.player.cameras(self.mode)
                self.renderers[0].draw(
                    target,
                    camera,
                    self.scene,
                    1,
                    self.level,
                    show_grid=not len(self.player.map.faces),
                )
                if local:
                    self.renderers[1].draw(target, local, self.rig, 1, 0, overlay=True)
            except Exception as ex:
                self.fail(ex)
            finally:
                p.endNativePainting()
        self.overlay(p)
        p.end()

    def overlay(self, p):
        p.setPen(Qt.white)
        if self.failure or self.paused:
            p.fillRect(self.rect(), QColor(10, 15, 22, 180))
            p.drawText(
                self.rect(),
                Qt.AlignCenter | Qt.TextWordWrap,
                self.failure or t("Click to resume"),
            )
        elif self.mode == 0 or (self.mode == 2 and self.player.distance < 0.6):
            p.setBrush(Qt.white)
            p.drawEllipse(self.rect().center(), 2, 2)

    def stop(self, *_):
        self.timer.stop()
        self.pause()

    def pause(self):
        self.keys.clear()
        self.jump = self.orbiting = False
        self.paused = True
        self.unsetCursor()
        self.update()

    def set_mode(self, i):
        self.mode = i
        self.orbiting = False
        if i == 2 and self.player.distance < 0.6:
            self.player.distance = self.player.height * 2.4
        self.dialog.status.setText(
            "  "
            + t(MODES[i])
            + "    /    "
            + t("WASD · Space to jump · 1/2/3 camera · Tab cursor")
        )
        if self.isVisible():
            self.cursor_mode()

    def cursor_mode(self):
        if self.locked():
            self.setCursor(Qt.BlankCursor)
            QCursor.setPos(self.mapToGlobal(self.rect().center()))
        else:
            self.unsetCursor()

    def locked(self):
        return not self.paused and (
            self.mode != 2 or self.orbiting or self.player.distance < 0.6
        )

    def showEvent(self, e):
        super().showEvent(e)
        QTimer.singleShot(0, self.cursor_mode)

    def event(self, e):
        if e.type() == QEvent.KeyPress and e.key() == Qt.Key_Tab:
            if not e.isAutoRepeat():
                if self.paused:
                    self.resume()
                else:
                    self.pause()
            return True
        return super().event(e)

    def resume(self):
        if self.failure:
            return
        self.setFocus()
        self.paused = False
        self.cursor_mode()

    def keyPressEvent(self, e):
        k = e.key()
        if k == Qt.Key_Escape:
            self.dialog.reject()
            return
        if e.isAutoRepeat():
            return
        if k in (Qt.Key_1, Qt.Key_2, Qt.Key_3):
            self.set_mode(k - Qt.Key_1)
        elif k == Qt.Key_R:
            self.player.reset()
        elif not self.paused:
            self.keys.add(k)
            if k == Qt.Key_Space:
                self.jump = True

    def keyReleaseEvent(self, e):
        if not e.isAutoRepeat():
            self.keys.discard(e.key())

    def mouseMoveEvent(self, e):
        if not self.locked() or not self.isActiveWindow():
            return
        center = self.rect().center()
        delta = e.position().toPoint() - center
        if delta.isNull():
            return
        self.player.yaw = (self.player.yaw + delta.x() * 0.18) % 360
        self.player.pitch = float(
            np.clip(self.player.pitch - delta.y() * 0.18, -85, 85)
        )
        QCursor.setPos(self.mapToGlobal(center))

    def mousePressEvent(self, e):
        if self.paused:
            self.resume()
            return
        if self.mode == 2 and e.button() == Qt.RightButton:
            self.previous = e.globalPosition().toPoint()
            self.orbiting = True
            self.cursor_mode()

    def mouseReleaseEvent(self, e):
        if self.orbiting and e.button() == Qt.RightButton:
            self.orbiting = False
            self.cursor_mode()
            if not self.locked():
                QCursor.setPos(self.previous)

    def wheelEvent(self, e):
        if self.mode == 2 and not self.paused:
            self.player.distance = float(
                np.clip(
                    self.player.distance * 1.25 ** (-e.angleDelta().y() / 120), 0.45, 80
                )
            )
            self.cursor_mode()

    def tick(self):
        now = monotonic()
        dt = now - self.last
        self.last = now
        if self.paused:
            return
        k = self.keys
        self.player.tick(
            dt,
            (Qt.Key_D in k) - (Qt.Key_A in k),
            (Qt.Key_W in k) - (Qt.Key_S in k),
            self.jump,
            self.mode == 2 and self.player.distance >= 0.6,
        )
        self.jump = False
        self.update()
