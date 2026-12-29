from dataclasses import replace

from PySide6.QtCore import QFileSystemWatcher, QSignalBlocker, QSize, Qt, QTimer, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QIcon, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListView,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from gridform.core.textures import EXTENSIONS

from .language import t
from .lengths import LengthField


def image_icon(catalog, key):
    thumb = catalog.thumbnail(key)
    return QIcon(QPixmap.fromImage(thumb)) if thumb is not None else QIcon()


class Gallery(QDialog):
    def __init__(self, owner, current):
        super().__init__(owner)
        self.owner = owner
        self.catalog = owner.catalog
        self.setWindowTitle(t("Textures"))
        self.resize(670, 470)
        layout = QVBoxLayout(self)
        tools = QHBoxLayout()
        layout.addLayout(tools)
        self.search = QLineEdit(placeholderText=t("Search textures…"))
        tools.addWidget(self.search)
        for text, action in [
            ("Add images…", self.add),
            ("Open folder", self.open_folder),
            ("Refresh", self.reload),
        ]:
            btn = QPushButton(t(text))
            btn.clicked.connect(action)
            btn.setAutoDefault(False)
            tools.addWidget(btn)
        self.list = QListWidget()
        self.list.setViewMode(QListView.IconMode)
        self.list.setMovement(QListView.Static)
        self.list.setResizeMode(QListView.Adjust)
        self.list.setIconSize(QSize(100, 92))
        self.list.setGridSize(QSize(124, 128))
        self.list.setUniformItemSizes(True)
        self.list.setTextElideMode(Qt.ElideMiddle)
        layout.addWidget(self.list)
        self.info = QLabel()
        self.info.setTextFormat(Qt.PlainText)
        self.info.setWordWrap(True)
        layout.addWidget(self.info)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.apply = buttons.button(QDialogButtonBox.Ok)
        self.apply.setText(t("Apply"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.list.itemDoubleClicked.connect(
            lambda item: self.accept() if item.flags() & Qt.ItemIsEnabled else None
        )
        self.list.currentItemChanged.connect(self.selection)
        self.search.textChanged.connect(self.filter)
        self.fill(current)

    def key(self):
        item = self.list.currentItem()
        if item and not item.isHidden() and item.flags() & Qt.ItemIsEnabled:
            return item.data(Qt.UserRole)
        return ""

    def selection(self, *_):
        key = self.key()
        self.apply.setEnabled(bool(key))
        self.info.setText(
            str(self.catalog.files[key][0])
            if key in self.catalog.files
            else t("Choose a texture or add images to the textures folder.")
        )

    def fill(self, current):
        self.list.clear()
        for key in sorted(self.catalog.files, key=str.casefold):
            icon = image_icon(self.catalog, key)
            item = QListWidgetItem(icon, key)
            item.setData(Qt.UserRole, key)
            item.setToolTip(str(self.catalog.files[key][0]))
            if icon.isNull():
                item.setFlags(Qt.NoItemFlags)
                item.setToolTip(t("Unreadable image"))
            self.list.addItem(item)
            if key == current:
                self.list.setCurrentItem(item)
        self.filter(self.search.text())

    def filter(self, text):
        for i in range(self.list.count()):
            item = self.list.item(i)
            item.setHidden(text.casefold() not in item.text().casefold())
        self.selection()

    def reload(self):
        self.owner.rescan(True)

    def open_folder(self):
        try:
            self.catalog.folder.mkdir(exist_ok=True, parents=True)
            if not QDesktopServices.openUrl(
                QUrl.fromLocalFile(str(self.catalog.folder))
            ):
                raise OSError(str(self.catalog.folder))
        except OSError as exc:
            QMessageBox.warning(self, t("Could not open folder"), str(exc))

    def add(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            t("Add images…"),
            "",
            t("Images")
            + " ("
            + " ".join("*" + ext for ext in sorted(EXTENSIONS))
            + ")",
        )
        last = self.key()
        for path in paths:
            try:
                last = self.catalog.add(path)
            except (OSError, ValueError) as exc:
                QMessageBox.warning(self, t("Unreadable image"), str(exc))
        if paths:
            self.search.clear()
            self.owner.rescan(True)
            self.fill(last)


class Appearance(QWidget):
    def __init__(self, inspector):
        super().__init__()
        self.inspector = inspector
        self.editor = inspector.editor
        self.catalog = self.editor.view.catalog
        self.gallery = None
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(4)

        def row():
            layout = QHBoxLayout()
            layout.setSpacing(4)
            root.addLayout(layout)
            return layout

        rgb = row()
        self.channels = []
        for i, label in enumerate("RGB"):
            rgb.addWidget(QLabel(label))
            spin = QSpinBox()
            spin.setRange(0, 255)
            spin.setButtonSymbols(QSpinBox.NoButtons)
            spin.setKeyboardTracking(False)
            spin.valueChanged.connect(lambda value, i=i: self.change_channel(i, value))
            spin.editingFinished.connect(lambda i=i, s=spin: self.finish_channel(i, s))
            self.channels.append(spin)
            rgb.addWidget(spin)
        self.picker = QPushButton()
        self.picker.setFixedSize(36, 25)
        self.picker.clicked.connect(self.pick_color)
        rgb.addWidget(self.picker)
        line = row()
        self.hex = QLineEdit()
        self.hex.setMaxLength(7)
        self.hex.setPlaceholderText("#RRGGBB")
        self.hex.editingFinished.connect(self.hex_changed)
        line.addWidget(QLabel("HEX"))
        line.addWidget(self.hex)
        self.pick_button = QPushButton("Choose color…")
        self.pick_button.clicked.connect(self.pick_color)
        line.addWidget(self.pick_button)
        line = row()
        self.texture_button = QPushButton()
        self.texture_button.setIconSize(QSize(40, 32))
        self.texture_button.setMinimumHeight(38)
        self.texture_button.clicked.connect(self.browse)
        line.addWidget(self.texture_button, 1)
        self.remove = QPushButton("×")
        self.remove.setFixedWidth(28)
        self.remove.clicked.connect(lambda: self.inspector.apply("texture", ""))
        line.addWidget(self.remove)
        self.options = QWidget()
        col = QVBoxLayout(self.options)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(3)
        root.addWidget(self.options)
        line = QHBoxLayout()
        col.addLayout(line)
        self.mode = QComboBox()
        self.mode.addItems(["Repeat", "Stretch"])
        self.mode.activated.connect(
            lambda i: self.inspector.apply("mapping", ("repeat", "stretch")[i])
        )
        line.addWidget(self.mode)
        self.tint = QCheckBox("Tint with RGB")
        self.tint.clicked.connect(lambda checked: self.inspector.apply("tint", checked))
        line.addWidget(self.tint)
        line = QHBoxLayout()
        col.addLayout(line)
        self.tile_label = QLabel()
        self.tile = LengthField(0.001)
        self.tile.editingFinished.connect(self.update_tile)
        line.addWidget(self.tile_label)
        line.addWidget(self.tile, 1)
        self.watcher = QFileSystemWatcher(self)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(lambda: self.rescan(True))
        self.watcher.directoryChanged.connect(lambda *_: self.timer.start(300))
        self.watcher.fileChanged.connect(lambda *_: self.timer.start(300))
        self.watch()

    def watch(self):
        old = set(self.watcher.directories() + self.watcher.files())
        new = set(self.catalog.folders) | {
            str(v[0]) for v in self.catalog.files.values()
        }
        if old - new:
            self.watcher.removePaths(list(old - new))
        if new - old:
            self.watcher.addPaths(list(new - old))

    def rescan(self, force=False):
        self.catalog.scan(force)
        self.watch()
        self.refresh(self.editor.history.state.chosen())
        self.editor.view.update()
        if self.gallery:
            self.gallery.fill(self.gallery.key())

    def browse(self):
        items = self.editor.history.state.chosen()
        if not items:
            return
        self.rescan()
        dlg = Gallery(self, items[0].texture)
        self.gallery = dlg
        try:
            if dlg.exec() and dlg.key():
                self.inspector.apply("texture", dlg.key())
        finally:
            self.gallery = None
            dlg.deleteLater()

    def finish_channel(self, index, spin):
        if spin.text() and any(
            bytes.fromhex(b.color[1:])[index] != spin.value()
            for b in self.editor.history.state.chosen()
        ):
            self.change_channel(index, spin.value())

    def change_channel(self, index, value):
        def update(b):
            rgb = bytearray.fromhex(b.color[1:])
            rgb[index] = value
            return replace(b, color="#" + rgb.hex())

        state = self.editor.history.state
        self.editor.commit("Color", state.map_selected(update))

    def pick_color(self):
        items = self.editor.history.state.chosen()
        if not items:
            return
        color = QColorDialog.getColor(
            QColor(items[0].color),
            self,
            t("Brush color"),
            QColorDialog.DontUseNativeDialog,
        )
        if color.isValid():
            self.inspector.apply("color", color.name())

    def hex_changed(self):
        if not self.hex.isModified():
            return
        value = self.hex.text().strip().lstrip("#")
        if len(value) == 6 and QColor("#" + value).isValid():
            self.inspector.apply("color", "#" + value.lower())
        else:
            self.refresh(self.editor.history.state.chosen())

    def update_tile(self):
        items = self.editor.history.state.chosen()
        if not items:
            return
        amount = self.tile.read_studs(items[0].tile)
        if amount != items[0].tile:
            self.inspector.apply("tile", amount)

    def refresh(self, items):
        self.setEnabled(bool(items))
        b = items[0] if items else None
        same = bool(b and all(x.color == b.color for x in items))
        colors = [bytes.fromhex(x.color[1:]) for x in items]
        for i, spin in enumerate(self.channels):
            with QSignalBlocker(spin):
                spin.setValue(colors[0][i] if b else 0)
                if not b or any(rgb[i] != colors[0][i] for rgb in colors):
                    spin.clear()
        self.hex.setText(b.color.upper() if same else "")
        self.picker.setStyleSheet(
            "background-color:"
            + (b.color if same else "transparent")
            + ";border:1px solid #808080"
        )
        self.remove.setToolTip(t("Remove texture"))
        self.remove.setEnabled(any(x.texture for x in items))
        key = b.texture if b else ""
        mixed = any(x.texture != key for x in items)
        icon = image_icon(self.catalog, key) if key and not mixed else QIcon()
        self.texture_button.setIcon(icon)
        title = t("Mixed textures") if mixed else t("Add texture…")
        if key and not mixed:
            title = (t("Missing") + " · " if icon.isNull() else "") + key.split("/")[-1]
        self.texture_button.setText(
            title if len(title) <= 24 else title[:11] + "…" + title[-11:]
        )
        self.texture_button.setToolTip(key or t("Add texture…"))
        self.options.setVisible(any(x.texture for x in items))
        if not b:
            return
        self.mode.setItemText(0, t("Repeat"))
        self.mode.setItemText(1, t("Stretch"))
        self.mode.setCurrentIndex(
            (
                -1
                if any(x.mapping != b.mapping for x in items)
                else int(b.mapping == "stretch")
            )
        )
        self.tint.setTristate(any(x.tint != b.tint for x in items))
        self.tint.setCheckState(
            Qt.PartiallyChecked
            if self.tint.isTristate()
            else (Qt.Checked if b.tint else Qt.Unchecked)
        )
        unit = self.editor.view.unit
        self.tile_label.setText(t("Tile height") + " (" + unit.symbol + ")")
        self.tile.configure(unit, self.editor.view.step)
        self.tile.show_studs(b.tile)
        if any(x.tile != b.tile for x in items):
            self.tile.clear()
        self.tile.setEnabled(any(x.mapping == "repeat" for x in items))
