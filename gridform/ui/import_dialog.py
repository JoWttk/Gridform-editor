import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QLabel,
    QMessageBox,
)

from gridform.core.scene import Block
from gridform.importers.models import EXTENSIONS

from .jobs import run_job
from .language import t


class ImportDialog(QDialog):
    def __init__(self, editor, path):
        super().__init__(editor)
        self.setWindowTitle(t("Import model"))
        form = QFormLayout(self)
        self.scale = QDoubleSpinBox()
        self.scale.setDecimals(5)
        self.scale.setRange(0.00001, 10000)
        self.scale.setValue(1.0)
        self.placement = QComboBox()
        self.placement.addItems(
            [t("Keep file coordinates"), t("Center on grid at Base Y")]
        )
        self.axis = QComboBox()
        self.axis.addItems([t("Y up / automatic"), t("Convert Z up to Y up")])
        title = QLabel()
        title.setTextFormat(Qt.PlainText)
        title.setText(path.name)
        form.addRow(title)
        form.addRow(t("Scale factor"), self.scale)
        form.addRow(t("Placement"), self.placement)
        form.addRow(t("Axes"), self.axis)
        hint = QLabel(
            t(
                "Static editable meshes and base colors only. Textures and animations are not imported."
            )
        )
        hint.setWordWrap(True)
        form.addRow(hint)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText(t("Import"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)
        self.resize(420, 230)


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
    dialog = ImportDialog(editor, path)
    if not dialog.exec():
        return
    try:
        items = convert(
            editor,
            path,
            dict(
                scale=dialog.scale.value(),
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
