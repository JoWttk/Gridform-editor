import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QLabel,
    QMessageBox,
    QWidget,
)

from gridform.core.play import mannequin
from gridform.core.scene import Block
from gridform.importers.models import EXTENSIONS
from gridform.importers.sizing import Measurements, default_mode

from .jobs import run_job
from .language import t


class ScalePreview(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(148)
        self.size3 = None

    def paintEvent(self, event):
        p = QPainter(self)
        try:
            p.fillRect(self.rect(), QColor("#141b25"))
            if self.size3 is None:
                return
            width, height, _ = self.size3
            baseline = 119
            factor = min(
                104 / max(5, height), (self.width() * 0.63) / max(0.001, width)
            )
            x = self.width() * 0.365

            def box(px, w, h, base, color):
                p.fillRect(
                    QRectF(px - w / 2, base - max(1, h), max(1, w), max(1, h)),
                    QColor(color),
                )

            p.setPen(QColor("#304254"))
            for y in range(0, int(105 / max(5 * factor, 8)) + 1):
                if 5 * factor >= 8:
                    off = int(baseline - 5 * y * factor)
                    p.drawLine(8, off, self.width() - 8, off)
            box(x, width * factor, height * factor, baseline, "#4f85a6")
            p.setPen(QColor("#9bd9ff"))
            p.drawRect(
                QRectF(
                    x - width * factor / 2,
                    baseline - height * factor,
                    width * factor,
                    height * factor,
                )
            )
            rx = self.width() * 0.84
            for b in mannequin().blocks:
                box(
                    rx + b.pos[0] * factor,
                    b.size[0] * factor,
                    b.size[1] * factor,
                    baseline - (b.pos[1] - b.size[1] / 2) * factor,
                    b.color,
                )
            p.setPen(QColor("#d3e4f3"))
            p.drawLine(8, baseline, self.width() - 8, baseline)
            p.drawText(
                QRectF(0, 122, self.width() * 0.73, 23),
                Qt.AlignCenter,
                t("Front bounds"),
            )
            p.drawText(
                QRectF(self.width() * 0.69, 122, self.width() * 0.30, 23),
                Qt.AlignCenter,
                "R6 · 5 studs",
            )
        finally:
            p.end()


class ImportDialog(QDialog):
    def __init__(self, editor, path, measurements):
        super().__init__(editor)
        self.setWindowTitle(t("Import model"))
        self.measures = measurements
        form = QFormLayout(self)
        form.setVerticalSpacing(7)
        self.setMinimumWidth(510)
        title = QLabel()
        title.setTextFormat(Qt.PlainText)
        title.setText(path.name)
        title.setWordWrap(True)
        form.addRow(title)
        self.preview = ScalePreview()
        form.addRow(self.preview)
        self.summary = QLabel()
        self.summary.setMinimumHeight(self.fontMetrics().lineSpacing() * 2 + 8)
        self.summary.setWordWrap(True)
        form.addRow(self.summary)
        self.mode = QComboBox()
        for key, name in [
            ("rig", "Map · match detected R6"),
            ("source", "Source · studs"),
            ("meters", "Source · meters"),
            ("cm", "Source · centimeters"),
            ("model", "Model · 5 studs tall"),
            ("reference", "Map · match a known dimension"),
            ("manual", "Manual scale"),
        ]:
            if key != "rig" or measurements.rig:
                self.mode.addItem(t(name), key)
        self.mode.setCurrentIndex(self.mode.findData(default_mode(path, measurements)))
        form.addRow(t("Scale"), self.mode)
        self.part = QComboBox()
        self.part.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.part.setMinimumContentsLength(20)
        self.part.addItem(t("Entire scene"))
        for i, k in enumerate(measurements.names):
            self.part.addItem(f"{i + 1} · {k}")
        form.addRow(t("Reference part"), self.part)
        self.dimension = QComboBox()
        self.dimension.addItems([t("Width (X)"), t("Height (Y)"), t("Depth (Z)")])
        self.dimension.setCurrentIndex(1)
        form.addRow(t("Measure"), self.dimension)
        self.target = QDoubleSpinBox()
        self.target.setDecimals(3)
        self.target.setRange(0.001, 100000)
        self.target.setValue(5)
        self.target.setSuffix(" studs")
        form.addRow(t("Target size"), self.target)
        self.scale = QDoubleSpinBox()
        self.scale.setDecimals(8)
        self.scale.setRange(0.00000001, 10000000)
        self.scale.setValue(1.0)
        form.addRow(t("Scale factor"), self.scale)
        self.placement = QComboBox()
        self.placement.addItems(
            [t("Keep file coordinates"), t("Center on grid at Base Y")]
        )
        self.axis = QComboBox()
        self.axis.addItems([t("Y up / automatic"), t("Convert Z up to Y up")])
        form.addRow(t("Placement"), self.placement)
        form.addRow(t("Axes"), self.axis)
        hint = QLabel(
            t(
                "One factor applies to the entire scene. For a map, use a known dimension such as the height of a door."
            )
        )
        hint.setWordWrap(True)
        form.addRow(hint)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.ok = buttons.button(QDialogButtonBox.Ok)
        self.ok.setText(t("Import"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)
        for c in (self.mode, self.part, self.dimension, self.axis):
            c.currentIndexChanged.connect(self.update_size)
        self.scale.valueChanged.connect(self.update_size)
        self.target.valueChanged.connect(self.update_size)
        self.update_size()
        self.resize(510, self.sizeHint().height())

    def update_size(self, *_):
        mode = self.mode.currentData()
        for field in (self.part, self.dimension, self.target):
            self.layout().setRowVisible(field, mode == "reference")
        self.layout().setRowVisible(self.scale, mode == "manual")
        z = bool(self.axis.currentIndex())
        index = self.part.currentIndex() - 1 if mode == "reference" else -1
        self.factor = self.measures.factor(
            mode,
            z,
            index,
            self.dimension.currentIndex(),
            self.target.value(),
            self.scale.value(),
        )
        self.ok.setEnabled(self.factor is not None)
        if self.factor is None:
            self.summary.setText(t("Zero dimension. Choose another axis or part."))
            self.preview.size3 = None
        else:
            dims = self.measures.size(-1, z) * self.factor
            self.preview.size3 = self.measures.size(index, z) * self.factor
            summary = " × ".join(f"{v:.5g}" for v in dims)
            self.summary.setText(
                f"{t('Entire scene')}   {summary} studs    ·    {dims[1] / 5:.3g} × R6 (Y)\n{t('Scale factor')}   {self.factor:.8g}"
            )
        self.preview.update()
        self.layout().invalidate()
        self.setMinimumHeight(self.layout().sizeHint().height() + 16)


def convert(editor, path: Path, options: dict):
    # Keep native model readers outside the editor process.
    with TemporaryDirectory() as tmp:
        output = Path(tmp) / "mesh.json"
        args = [
            "-m",
            "gridform.importers.models",
            str(path.resolve()),
            str(output),
            json.dumps(options),
        ]
        if not run_job(
            editor, sys.executable, args, "Import model", "Reading geometry…"
        ):
            return []
        if not output.exists():
            raise ValueError(t("The model reader could not open this file."))
        result = json.loads(output.read_text(encoding="utf8"))
        if "error" in result:
            raise ValueError(t(result["error"]))
        if options.get("probe"):
            return Measurements(**result["bounds"])
        return [Block(**b) for b in result["items"]]


def import_model(editor):
    patterns = " ".join("*" + ext for ext in EXTENSIONS)
    filename, _ = QFileDialog.getOpenFileName(
        editor,
        t("Import model"),
        editor.settings.value("import/folder", "", type=str),
        f"{t('3D models')} ({patterns})",
    )
    if not filename:
        return
    path = Path(filename)
    dialog = None
    try:
        measures = convert(editor, path, {"probe": True})
        if not measures:
            return
        dialog = ImportDialog(editor, path, measures)
        if not dialog.exec() or dialog.factor is None:
            return
        items = convert(
            editor,
            path,
            dict(
                scale=dialog.factor,
                place=bool(dialog.placement.currentIndex()),
                level=editor.view.level,
                z_up=bool(dialog.axis.currentIndex()),
            ),
        )
        if not items:
            return
        editor.tool("Select")
        editor.hierarchy.search.clear()
        editor.commit("Import", editor.history.state.add(*items))
        editor.settings.setValue("import/folder", str(path.parent))
        editor.frame()
        editor.statusBar().showMessage(
            t("Imported {n} meshes").format(n=len(items)), 7000
        )
    except Exception as exc:
        editor.log(str(exc))
        QMessageBox.warning(editor, t("Import failed"), str(exc))
    finally:
        if dialog is not None:
            dialog.deleteLater()
