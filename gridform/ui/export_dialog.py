import os
import re
from pathlib import Path
from tempfile import TemporaryDirectory

from PySide6.QtCore import QStandardPaths, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
)

from gridform.exporters.fbx import export_fbx, validate_fbx, write_atomic
from gridform.exporters.gltf import export_gltf

from .jobs import run_job
from .language import t


def last_export(editor):
    saved = editor.settings.value("fbx/last", "", type=str)
    paths = [Path(saved)] if saved else []
    for suffix in ("", ".1", ".2"):
        try:
            lines = (
                (editor.storage / ("editor.log" + suffix))
                .read_text(encoding="utf8", errors="replace")
                .splitlines()
            )
        except OSError:
            continue
        for line in reversed(lines):
            match = re.search(r"Exported \d+ meshes to (.+\.fbx)$", line, re.I)
            if match:
                paths.append(Path(match[1]))
    for path in paths:
        if path.is_absolute() and path.suffix.lower() == ".fbx" and path.is_file():
            return path
    return None


def show_file(editor, path, count=None):
    box = QMessageBox(editor)
    box.setWindowTitle(
        t("{fmt} exported").format(fmt=path.suffix[1:].upper())
        if count
        else t("Last FBX export")
    )
    box.setTextFormat(Qt.PlainText)
    box.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.TextSelectableByKeyboard)
    box.setText(
        t("Exported {n} meshes.").format(n=count)
        if count
        else t("Most recent FBX found")
    )
    box.setInformativeText(f"{path}\n\n{path.stat().st_size:,} bytes")
    folder = box.addButton(t("Open folder"), QMessageBox.ActionRole)
    copy = box.addButton(t("Copy path"), QMessageBox.ActionRole)
    box.addButton(QMessageBox.Close)
    box.exec()
    if box.clickedButton() == folder:
        if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.parent))):
            QMessageBox.warning(editor, t("Could not open folder"), str(path.parent))
    elif box.clickedButton() == copy:
        QGuiApplication.clipboard().setText(str(path))


def locate_export(editor):
    path = last_export(editor)
    if path:
        show_file(editor, path)
    else:
        QMessageBox.information(
            editor,
            t("Last FBX export"),
            t(
                "No previous FBX found at a recorded location. Open your project and use File > Export FBX."
            ),
        )


def destination(folder, name, ext="fbx"):
    directory = Path(folder.strip().strip('"')).expanduser()
    if not directory.is_absolute() or not directory.is_dir():
        raise ValueError("Choose an existing folder or paste its full path.")
    name = name.strip()
    if name.lower().endswith((".fbx", ".gltf")):
        name = name.rsplit(".", 1)[0]
    if not name or name.endswith((".", " ")) or any(c in name for c in '<>:"/\\|?*'):
        raise ValueError("Enter a file name without a folder path.")
    return directory / (name + "." + ext)


class ExportDialog(QDialog):
    def __init__(self, editor, ext="fbx"):
        super().__init__(editor)
        self.editor = editor
        self.ext = ext
        self.label = "FBX" if ext == "fbx" else "glTF"
        self.setWindowTitle(t("Export") + " " + self.label)
        self.resize(560, 260)
        layout = QFormLayout(self)
        downloads = QStandardPaths.writableLocation(QStandardPaths.DownloadLocation)
        recent = editor.settings.value("fbx/folder", "", type=str)
        initial = next(
            (Path(d) for d in (recent, downloads) if d and Path(d).is_dir()),
            Path.home(),
        )
        self.folder = QLineEdit(str(initial))
        self.browse = QPushButton(t("Browse…"))
        self.browse.setAutoDefault(False)
        self.browse.clicked.connect(self.pick_folder)
        row = QHBoxLayout()
        row.addWidget(self.folder)
        row.addWidget(self.browse)
        layout.addRow(t("Folder"), row)
        self.name = QLineEdit(editor.path.stem if editor.path else "Untitled")
        layout.addRow(t("File name"), self.name)
        self.preview = QLabel()
        self.preview.setWordWrap(True)
        self.preview.setTextFormat(Qt.PlainText)
        self.preview.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.folder.textChanged.connect(self.update_preview)
        self.name.textChanged.connect(self.update_preview)
        self.update_preview()
        layout.addRow(t("Save to"), self.preview)
        self.scope = QComboBox()
        visible = [b for b in editor.history.state.blocks if b.visible]
        count = sum(b.id in editor.history.state.selected for b in visible)
        self.scope.addItems(
            [f"{t('All visible')} ({len(visible)})", f"{t('Selection only')} ({count})"]
        )
        self.scope.model().item(1).setEnabled(count > 0)
        layout.addRow(t("Objects"), self.scope)
        self.writer = QComboBox()
        self.writer.addItems(["Gridform", t("Blender (optional)")])
        if self.ext == "fbx":
            layout.addRow(t("FBX writer"), self.writer)
        else:
            self.colors = QComboBox()
            self.colors.addItems(
                [t("Roblox · embedded RGB palette"), t("Standard · material colors")]
            )
            layout.addRow(t("Colors"), self.colors)
        self.factor = QDoubleSpinBox()
        self.factor.setDecimals(4)
        self.factor.setRange(0.0001, 10000)
        self.factor.setValue(1)
        layout.addRow(t("Scale factor"), self.factor)
        layout.addRow(QLabel(t("Roblox Studio: use 1.0 and import as Studs.")))
        self.buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        self.buttons.button(QDialogButtonBox.Save).setText(
            t("Export") + " " + self.label
        )
        self.buttons.accepted.connect(self.write_file)
        self.buttons.rejected.connect(self.reject)
        layout.addRow(self.buttons)

    def update_preview(self):
        try:
            self.preview.setText(
                str(destination(self.folder.text(), self.name.text(), self.ext))
            )
        except (ValueError, OSError, RuntimeError) as error:
            self.preview.setText(t(str(error)))

    def pick_folder(self):
        picker = QFileDialog(self)
        picker.setOption(QFileDialog.DontUseNativeDialog, True)
        picker.setWindowTitle(t("Choose export folder"))
        picker.setFileMode(QFileDialog.Directory)
        picker.setOption(QFileDialog.ShowDirsOnly, True)
        picker.setDirectory(self.folder.text())
        if picker.exec() and picker.selectedFiles():
            self.folder.setText(str(Path(picker.selectedFiles()[0])))

    def blender_export(self, out, state, selected, scale):
        executable = Path(self.editor.settings.value("blender/path", "", type=str))
        if not executable.is_absolute() or not executable.is_file():
            filename, _ = QFileDialog.getOpenFileName(
                self,
                t("Select Blender executable"),
                "",
                "Blender (blender.exe)" if os.name == "nt" else "Blender (blender)",
            )
            if not filename:
                return None
            executable = Path(filename)
        if executable.name.lower() not in ("blender.exe", "blender"):
            raise ValueError(t("Choose blender.exe from your Blender installation."))
        bridge = Path(__file__).resolve().parents[1] / "exporters" / "blender_bridge.py"
        with TemporaryDirectory() as folder:
            source = Path(folder) / "source.fbx"
            target = Path(folder) / "result.fbx"
            count = export_fbx(source, state, selected, scale)
            args = [
                "-b",
                "--factory-startup",
                "--disable-autoexec",
                "--python-exit-code",
                "1",
                "-P",
                str(bridge),
                "--",
                str(source),
                str(target),
            ]
            if not run_job(self, executable, args, "Export", "Exporting with Blender…"):
                return None
            if not target.is_file():
                raise RuntimeError(t("Blender did not generate an FBX."))
            data = target.read_bytes()
            if not data.startswith(b"Kaydara FBX Binary") or len(data) < 180:
                raise ValueError(t("Blender did not generate an FBX."))
            write_atomic(out, data)
        self.editor.settings.setValue("blender/path", str(executable))
        return count

    def write_file(self):
        try:
            out = destination(self.folder.text(), self.name.text(), self.ext)
            if out.exists():
                answer = QMessageBox.question(
                    self,
                    t("Replace file?"),
                    t("Replace the existing file?") + "\n" + str(out),
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No,
                )
                if answer != QMessageBox.Yes:
                    return
            writer = export_fbx if self.ext == "fbx" else export_gltf
            via_blender = self.ext == "fbx" and self.writer.currentIndex() == 1
            if via_blender:
                writer = self.blender_export
            count = writer(
                out,
                self.editor.history.state,
                self.scope.currentIndex() == 1,
                self.factor.value(),
                **(
                    {"embedded_colors": self.colors.currentIndex() == 0}
                    if self.ext == "gltf"
                    else {}
                ),
            )
            if count is None:
                return
            if self.ext == "fbx" and not via_blender:
                validate_fbx(out.read_bytes())
            elif not out.is_file() or out.stat().st_size < 100:
                raise OSError(f"Could not verify the glTF file at {out}")
        except Exception as error:
            self.editor.log(f"{self.label} export failed: {error}")
            QMessageBox.warning(
                self, self.label + " | " + t("Export failed"), str(error)
            )
            return
        self.editor.settings.setValue("fbx/folder", str(out.parent))
        if self.ext == "fbx":
            self.editor.settings.setValue("fbx/last", str(out))
        self.editor.settings.sync()
        message = f"Exported {count} meshes to {out}"
        self.editor.log(message)
        self.editor.statusBar().showMessage(
            t("Exported {n} meshes.").format(n=count) + " " + str(out), 8000
        )
        self.accept()
        show_file(self.editor, out, count)


def export_scene(editor, ext="fbx"):
    if not any(b.visible for b in editor.history.state.blocks):
        QMessageBox.information(
            editor, t("Export"), t("Create or show a brush before exporting.")
        )
        return
    ExportDialog(editor, ext).exec()
