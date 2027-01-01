from pathlib import Path

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QGraphicsScene,
    QGraphicsView,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from gridform.core.textures import EXTENSIONS, image_at

from .language import t


class Canvas(QGraphicsView):
    def __init__(self):
        super().__init__()
        self.setScene(QGraphicsScene(self))
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setRenderHint(QPainter.SmoothPixmapTransform)
        self.setMinimumSize(165, 110)
        self.setFocusPolicy(Qt.NoFocus)
        self.auto = True

    def fit(self):
        self.auto = True
        if self.scene().items():
            self.fitInView(self.sceneRect(), Qt.KeepAspectRatio)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self.auto:
            self.fit()

    def wheelEvent(self, e):
        factor = 1.2 ** (e.angleDelta().y() / 120)
        if 0.003 < self.transform().m11() * factor < 100:
            self.auto = False
            self.scale(factor, factor)
        e.accept()

    def mouseDoubleClickEvent(self, e):
        self.fit()


class Reference(QWidget):
    def __init__(self, editor):
        # A parentless window remains visible when the main window is minimized.
        super().__init__(
            None,
            Qt.Window
            | Qt.WindowStaysOnTopHint
            | Qt.CustomizeWindowHint
            | Qt.WindowTitleHint
            | Qt.WindowCloseButtonHint,
        )
        self.setWindowIcon(editor.windowIcon())
        self.setAttribute(Qt.WA_QuitOnClose, False)
        self.setWindowTitle(t("Reference image"))
        self.editor = editor
        self.setObjectName("Reference image")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        row = QHBoxLayout()
        self.canvas = Canvas()
        self.label = QLabel()
        self.label.setTextFormat(Qt.PlainText)
        self.buttons = {}
        for label, fn in [
            ("Open", self.choose),
            ("Fit", self.canvas.fit),
            ("Clear", self.clear),
        ]:
            b = QPushButton(t(label))
            self.buttons[label] = b
            b.clicked.connect(fn)
            row.addWidget(b)
        layout.addLayout(row)
        layout.addWidget(self.canvas)
        layout.addWidget(self.label)
        self.resize(395, 360)
        geom = editor.settings.value("reference/geometry")
        if geom:
            self.restoreGeometry(geom)

    def translate(self):
        self.setWindowTitle(t("Reference image"))
        for key, button in self.buttons.items():
            button.setText(t(key))

    def closeEvent(self, event):
        self.editor.settings.setValue("reference/geometry", self.saveGeometry())
        super().closeEvent(event)

    def present(self):
        if not self.canvas.scene().items():
            self.choose()
            return
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def clear(self):
        self.canvas.scene().clear()
        self.label.clear()
        self.label.setToolTip("")

    def choose(self):
        path, _ = QFileDialog.getOpenFileName(
            self.editor,
            t("Open reference…"),
            self.editor.settings.value("reference/folder", ""),
            t("Images")
            + " ("
            + " ".join("*" + ext for ext in sorted(EXTENSIONS))
            + ")",
        )
        if path:
            try:
                self.load(Path(path))
            except (ValueError, OSError) as ex:
                QMessageBox.warning(self, t("Unreadable image"), str(ex))

    def load(self, path):
        image = image_at(path, 4096)
        self.clear()
        pix = QPixmap.fromImage(image)
        self.canvas.scene().addPixmap(pix)
        self.canvas.setSceneRect(QRectF(pix.rect()))
        self.label.setText(
            path.name if len(path.name) < 25 else path.name[:12] + "…" + path.name[-10:]
        )
        self.label.setToolTip(str(path))
        self.editor.settings.setValue("reference/folder", str(path.parent))
        self.present()
        self.canvas.fit()
