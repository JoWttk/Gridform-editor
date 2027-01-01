import logging
from pathlib import Path

from PySide6.QtCore import QSettings, QSize, Qt, QTimer
from PySide6.QtGui import QAction, QActionGroup
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDockWidget,
    QFileDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QScrollArea,
    QToolBar,
)

from gridform.core.scene import GRID, History, State, load, save
from gridform.core.spatial import Camera

from . import modeling, play
from .export_dialog import export_scene, locate_export
from .import_dialog import import_model
from .language import apply_language, controls, preferences, t
from .lengths import LengthField, apply_unit, show_lengths
from .ortho import Workspace
from .panels import Hierarchy, Inspector
from .reference import Reference
from .speed import DEFAULT_SPEED, load_speed
from .style import CLASSIC, PATHS, STYLE, icon
from .viewport import Viewport
from .viewportAppearence import load as load_viewport_appearance


class Editor(QMainWindow):
    def __init__(self, storage: Path):
        super().__init__()
        self.storage = storage
        self.recovery = storage / "recovery.gridform"
        self.settings = QSettings(str(storage / "layout.ini"), QSettings.IniFormat)
        self.history = History()
        self.path = None
        self.baseline = None
        self.setWindowIcon(icon("Block"))
        self.resize(1280, 800)
        self.view = Viewport(self.history)
        self.view.speed = load_speed(self.settings)
        self.workspace = Workspace(self)
        self.setCentralWidget(self.workspace)
        self.view.changed.connect(self.refresh)
        self.view.committed.connect(self.commit)
        self.view.message.connect(lambda text: self.statusBar().showMessage(text))
        self.count = QLabel()
        self.statusBar().addPermanentWidget(self.count)
        self.menus = {
            key: self.menuBar().addMenu(key)
            for key in "File Edit View Tools Object Geometry Window Help".split()
        }
        self.console = QPlainTextEdit(readOnly=True)
        self.console.setMaximumBlockCount(300)
        self.console.setMaximumHeight(180)
        self.console.setMinimumHeight(50)
        self.hierarchy = Hierarchy(self)
        self.inspector = Inspector(self)
        self.docks = []
        for title, widget in [
            ("Scene Hierarchy", self.hierarchy),
            ("Object Inspector", self.inspector),
            ("Console", self.console),
        ]:
            dock = QDockWidget(title, self)
            dock.setObjectName(title)
            if widget == self.inspector:
                scroll = QScrollArea()
                scroll.setWidgetResizable(True)
                scroll.setWidget(widget)
                scroll.setMinimumHeight(160)
                dock.setWidget(scroll)
            else:
                dock.setWidget(widget)
            self.addDockWidget(
                Qt.BottomDockWidgetArea
                if widget == self.console
                else Qt.RightDockWidgetArea,
                dock,
            )
            self.menus["Window"].addAction(dock.toggleViewAction())
            self.docks.append(dock)
        self.resizeDocks([self.docks[2]], [90], Qt.Vertical)
        self.docks[2].hide()
        self.reference = Reference(self)
        self.action("Window", "Reference image", "", self.reference.present)
        self.build_actions()
        self.theme_action = self.action("Window", "Classic theme", "", self.theme)
        self.theme_action.setCheckable(True)
        self.theme_action.setChecked(self.settings.value("classic", True, type=bool))
        self.theme()
        self.resizeDocks([self.docks[0]], [324], Qt.Horizontal)
        self.resizeDocks(self.docks[:2], [185, 515], Qt.Vertical)
        self.default = self.saveState()
        if self.settings.contains("quad_layout"):
            self.restoreState(self.settings.value("quad_layout"))
            self.restoreGeometry(self.settings.value("geometry"))
        self.tools_toolbar.show()
        self.workspace.set_appearance(load_viewport_appearance(self.settings))
        self.autosave = QTimer(self)
        self.autosave.timeout.connect(self.backup)
        self.autosave.start(60000)
        self.baseline = self.options()
        apply_unit(self, self.settings.value("length_unit", "studs", type=str))
        apply_language(self, self.settings.value("language", "en", type=str))
        self.log(
            "Gridform   /   "
            + t("Ready. Press B and drag on the grid to create a brush.")
        )

    def theme(self):
        classic = self.theme_action.isChecked()
        self.settings.setValue("classic", classic)
        self.setStyleSheet(CLASSIC if classic else STYLE)
        for menu in self.menus.values():
            for action in menu.actions():
                source = action.property("sourceLabel")
                if source in PATHS:
                    action.setIcon(icon(source, classic))
        self.reference.setStyleSheet(self.styleSheet())
        self.hierarchy.old = None
        self.hierarchy.refresh()

    def action(self, menu, label, shortcut, fn, bar=None):
        a = QAction(icon(label), label, self)
        a.setProperty("sourceLabel", label)
        if shortcut:
            a.setShortcut(shortcut)
        a.setToolTip(label + ("   " + shortcut if shortcut else ""))
        a.triggered.connect(lambda checked=False: fn())
        self.menus[menu].addAction(a)
        if bar:
            bar.addAction(a)
        return a

    def build_actions(self):
        bar = QToolBar("Project")
        bar.setObjectName("Project")
        bar.setMovable(False)
        bar.setIconSize(QSize(18, 18))
        self.addToolBar(bar)
        tools = QToolBar("Tools")
        tools.setObjectName("Tools")
        tools.setMovable(False)
        tools.setIconSize(QSize(24, 24))
        self.tools_toolbar = tools
        self.addToolBar(Qt.LeftToolBarArea, tools)
        self.action("File", "New", "Ctrl+N", self.new, bar)
        self.action("File", "Open", "Ctrl+O", self.open_file, bar)
        self.action("File", "Import…", "Ctrl+I", lambda: import_model(self))
        self.action("File", "Save", "Ctrl+S", self.write, bar)
        self.action("File", "Save As", "Ctrl+Shift+S", lambda: self.write(True))
        self.action(
            "File", "Export glTF…", "Ctrl+Alt+E", lambda: export_scene(self, "gltf")
        )
        self.action("File", "Export FBX…", "Ctrl+Shift+E", lambda: export_scene(self))
        self.action("File", "Last FBX export…", "", lambda: locate_export(self))
        self.action("File", "Exit", "Alt+F4", self.close)
        bar.addSeparator()
        self.undo = self.action(
            "Edit", "Undo", "Ctrl+Z", lambda: self.travel(False), bar
        )
        self.redo = self.action(
            "Edit", "Redo", "Ctrl+Y", lambda: self.travel(True), bar
        )
        self.action("Edit", "Select All", "Ctrl+A", self.select_all)
        self.menus["Edit"].addSeparator()
        self.action("Edit", "Preferences…", "Ctrl+,", lambda: preferences(self))
        bar.addSeparator()
        self.duplicate_action = self.action(
            "Object", "Duplicate", "Ctrl+D", self.duplicate, bar
        )
        self.group_action = self.action(
            "Object",
            "Group",
            "Ctrl+G",
            lambda: self.commit("Group", self.history.state.group_selection()),
        )
        self.ungroup_action = self.action(
            "Object",
            "Ungroup",
            "Ctrl+Shift+G",
            lambda: self.commit("Ungroup", self.history.state.ungroup_selection()),
        )
        self.delete_action = self.action(
            "Object",
            "Delete",
            "Delete",
            lambda: self.commit("Delete", self.history.state.remove()),
            bar,
        )
        self.action("View", "Focus", "F", self.frame, bar)
        bar.addSeparator()
        self.play_action = self.action(
            "Tools", "Play", "F5", lambda: play.start(self), bar
        )
        bar.widgetForAction(self.play_action).setToolButtonStyle(
            Qt.ToolButtonTextBesideIcon
        )
        self.action(
            "View", "Open reference…", "Ctrl+Shift+I", self.reference.choose, bar
        )
        self.action("View", "Reset camera", "Home", self.reset_camera)
        self.action("View", "Reset fly speed", "Ctrl+Home", self.reset_speed)
        self.action("View", "Wireframe", "Shift+Z", self.toggle_wire).setCheckable(True)
        self.action(
            "View",
            "Smaller grid",
            "[",
            lambda: self.grid.setCurrentIndex(max(0, self.grid.currentIndex() - 1)),
        )
        self.action(
            "View",
            "Larger grid",
            "]",
            lambda: self.grid.setCurrentIndex(
                min(self.grid.count() - 1, self.grid.currentIndex() + 1)
            ),
        )
        self.action(
            "Window", "Reset layout", "", lambda: self.restoreState(self.default)
        )
        self.action("View", "Maximize viewport", "Space", self.workspace.toggle)
        self.action("Help", "Controls", "F1", self.help)
        self.group = QActionGroup(self)
        self.modes = {}
        for mode, key in [
            ("Select", "1"),
            ("Move", "W"),
            ("Rotate", "E"),
            ("Scale", "R"),
            ("Block", "B"),
            ("Vertex", "V"),
            ("Edge", "2"),
            ("Face", "3"),
            ("Clip", "C"),
        ]:
            a = self.action(
                "Geometry" if mode == "Block" else "Tools",
                mode,
                key,
                lambda m=mode: self.tool(m),
                tools,
            )
            self.group.addAction(a)
            a.setCheckable(True)
            self.modes[mode] = a
        self.modes["Select"].setChecked(True)
        bar.addSeparator()
        self.snap = QCheckBox("Snap")
        self.snap.setChecked(True)
        bar.addWidget(self.snap)
        self.grid = QComboBox()
        for step in GRID:
            self.grid.addItem(f"{step:g} studs", step)
        self.grid.setCurrentIndex(3)
        bar.addWidget(self.grid)
        self.level = LengthField(-100000)
        self.height_input = LengthField(0.001)
        self.height_input.setValue(4)
        for label, n in [(" Base Y ", self.level), (" Height ", self.height_input)]:
            bar.addWidget(QLabel(label))
            n.setFixedWidth(70)
            bar.addWidget(n)
            n.valueChanged.connect(self.sync)
        modeling.install(self, bar)
        self.snap.toggled.connect(self.sync)
        self.grid.currentIndexChanged.connect(self.sync)

    def sync(self):
        self.view.step = self.grid.currentData()
        self.view.snap = self.snap.isChecked()
        self.view.level = self.level.read_studs(self.view.level)
        self.view.height_value = self.height_input.read_studs(self.view.height_value)
        for field in (self.level, self.height_input):
            field.setSingleStep(self.view.unit.display(self.view.step))
        self.refresh()

    def tool(self, mode):
        self.view.cancel()
        for plan in self.workspace.plans:
            if plan.drag:
                plan.cancel()
        parts = self.view.parts
        if (
            self.view.mode in modeling.MODES
            and parts.active()
            and mode in ("Move", "Rotate", "Scale")
        ):
            self.modes[self.view.mode].setChecked(True)
            if mode != "Move" and len(parts.indices) < 2:
                self.statusBar().showMessage(t("Select at least two vertices"), 4000)
                return
            parts.operation = mode
            self.statusBar().showMessage(
                f"{t(self.view.mode)} · {t(mode)}   /   {t('Drag an axis')}", 4000
            )
            self.view.update()
            self.workspace.redraw()
            return
        self.view.parts.clear()
        self.view.mode = mode
        self.inspector.refresh()
        self.modes[mode].setChecked(True)
        if not any(v.hasFocus() for v in self.workspace.views):
            next(v for v in self.workspace.views if not v.isHidden()).setFocus()
        self.workspace.redraw()

    def frame(self):
        s = self.history.state
        for plan in self.workspace.plans:
            plan.frame([b for b in (s.chosen() or s.blocks) if b.visible])
        self.view.camera.focus(
            [b for b in (s.chosen() or s.blocks) if b.visible],
            self.view.width() / self.view.height(),
        )
        self.view.update()

    def reset_speed(self):
        self.view.cancel()
        self.view.speed = DEFAULT_SPEED
        self.settings.setValue("viewport_speed", DEFAULT_SPEED)
        self.statusBar().showMessage(
            f"{t('Fly speed')}  {DEFAULT_SPEED:g} studs/s", 3000
        )

    def reset_camera(self):
        self.view.camera = Camera()
        self.view.update()

    def toggle_wire(self):
        self.view.wire = not self.view.wire
        self.view.update()

    def select_all(self):
        self.history.select(b.id for b in self.history.state.blocks if b.visible)
        self.refresh()

    def log(self, text):
        logging.info(text)
        self.console.appendPlainText(text)

    def commit(self, label, state):
        if label in modeling.MODES and self.view.parts.current() and state.chosen():
            from gridform.core.polygons import world

            if len(world(self.view.parts.current())) != len(world(state.chosen()[0])):
                self.view.parts.clear()
        self.history.commit(label, state)
        self.log(
            t(label) + "    /    " + str(len(state.selected)) + " " + t("selected")
        )
        self.refresh()

    def duplicate(self):
        try:
            self.commit("Duplicate", self.history.state.duplicate(self.view.step))
        except ValueError as error:
            self.log(str(error))

    def travel(self, forward):
        self.view.parts.clear()
        if forward:
            self.history.redo()
        else:
            self.history.undo()
        self.refresh()

    def options(self):
        return self.view.step, self.view.snap, self.view.level, self.view.height_value

    def dirty(self):
        return (
            self.history.state.blocks != self.history.saved
            or self.options() != self.baseline
        )

    def refresh(self):
        s = self.history.state
        if self.view.parts.owner not in s.selected or len(s.selected) != 1:
            self.view.parts.clear()
        name = self.path.name if self.path else t("Untitled")
        self.setWindowTitle(("* " if self.dirty() else "") + name + "   |   Gridform")
        self.undo.setEnabled(bool(self.history.done))
        self.redo.setEnabled(bool(self.history.future))
        chosen = s.chosen()
        self.group_action.setEnabled(
            len(chosen) > 1
            and (not chosen[0].group or any(b.group != chosen[0].group for b in chosen))
        )
        self.ungroup_action.setEnabled(any(b.group for b in chosen))
        self.duplicate_action.setEnabled(bool(s.selected))
        self.delete_action.setEnabled(bool(s.selected))
        self.count.setText(
            f"{len(s.blocks)} {t('brushes')}     /     {len(s.selected)} {t('selected')}     /     {self.view.unit.symbol}   "
        )
        self.hierarchy.refresh()
        self.inspector.refresh()
        self.view.update()
        self.workspace.redraw()

    def confirm(self):
        if not self.dirty():
            return True
        result = QMessageBox.question(
            self,
            "Gridform",
            t("Save changes to this project?"),
            QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel,
            QMessageBox.Save,
        )
        return result == QMessageBox.Discard or (
            result == QMessageBox.Save and self.write()
        )

    def reset(self, state=State(), camera=None, step=1, snap=True, path=None):
        self.view.cancel()
        self.history = History(state)
        self.view.history = self.history
        self.path = path
        self.view.catalog.set_project(path)
        self.inspector.appearance.watch()
        camera = dict(camera or {})
        show_lengths(self, camera.pop("level", 0), camera.pop("height", 4), step)
        self.view.camera = Camera(**camera)
        if self.workspace.single:
            self.workspace.toggle()
        for plan in self.workspace.plans:
            plan.layers.clear()
            plan.paths.clear()
            plan.center[:] = 0
            plan.scale = 9
            plan.frame([b for b in state.blocks if b.visible])

        self.snap.setChecked(snap)
        self.hierarchy.search.clear()
        self.sync()
        self.baseline = self.options()
        self.tool("Select")
        self.refresh()

    def new(self):
        if self.confirm():
            self.reset()
            self.clear_backup()

    def open_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, t("Open project"), "", "Gridform (*.gridform)"
        )
        if path and self.confirm():
            self.read(Path(path))

    def read(self, path, recovered=False):
        try:
            data = load(path)
            self.reset(*data, path=None if recovered else path)
            if recovered:
                self.history.saved = None
                self.refresh()
            else:
                self.clear_backup()
            self.log(t("Opened") + " " + str(path))
        except Exception as error:
            self.report(error)

    def persist(self, path):
        camera = dict(
            self.view.camera.data(),
            level=self.view.level,
            height=self.view.height_value,
        )
        save(path, self.history.state, camera, self.view.step, self.view.snap)

    def write(self, choose=False):
        path = self.path
        if choose or not path:
            name, _ = QFileDialog.getSaveFileName(
                self,
                t("Save project"),
                str(path or "Untitled.gridform"),
                "Gridform (*.gridform)",
            )
            if not name:
                return False
            path = Path(
                name if name.lower().endswith(".gridform") else name + ".gridform"
            )
        try:
            self.persist(path)
        except Exception as error:
            self.report(error)
            return False
        self.path = path
        self.view.catalog.set_project(path)
        self.inspector.appearance.watch()
        self.baseline = self.options()
        self.history.saved = self.history.state.blocks
        self.clear_backup()
        self.refresh()
        self.log(t("Saved") + " " + str(path))
        return True

    def clear_backup(self):
        try:
            self.recovery.unlink(missing_ok=True)
        except OSError as error:
            self.log(str(error))

    def backup(self):
        if not self.dirty():
            self.clear_backup()
            return
        try:
            self.persist(self.recovery)
        except Exception as error:
            self.log("Autosave failed. " + str(error))

    def recover(self):
        if (
            self.recovery.exists()
            and QMessageBox.question(
                self, t("Recovery"), t("Restore the last autosave?")
            )
            == QMessageBox.Yes
        ):
            self.read(self.recovery, True)

    def report(self, error):
        logging.exception("Project error")
        QMessageBox.warning(self, t("Project error"), t(str(error)))

    def closeEvent(self, e):
        if not self.confirm():
            e.ignore()
            return
        self.reference.close()
        self.settings.setValue("quad_layout", self.saveState())
        self.settings.setValue("geometry", self.saveGeometry())
        self.clear_backup()
        e.accept()

    def help(self):
        QMessageBox.information(
            self,
            "Gridform 0.6.5   /   " + t("Controls"),
            controls()
            or "Ctrl+I   Import model. Ctrl+,   Preferences.\nCtrl+Alt+E   Export glTF. Ctrl+Shift+E   Export FBX.\nB   Draw the selected Shape. V / 2 / 3   Vertex, edge, face.\nClick a marker, then drag a colored axis. Ctrl-click vertices to add.\nGeometry   Extrude, inset, bevel, hollow, carve and booleans.\nC   Drag a line across a selected solid in a 2D view to split it.\nSpace / double-click   Maximize or restore a view.\nB   Drag on a grid to create a brush. Height sets hidden thickness.\n1   Drag edges or center crosses to move. White grips resize unrotated boxes.\nDrag empty space to select enclosed boxes. Wheel zooms.\n1   Select. Ctrl-click to toggle more brushes.\nW / E / R   Move, rotate or resize. Ctrl+T rotates a component by angle.\nF   Frame selection or scene. Home resets the camera.\nRMB + WASD   Fly. Q / E down / up. Shift boosts speed.\nScroll   Dolly or temporarily change speed during flight. Ctrl+Home resets speed.\nMMB   Pan. Escape cancels a drag.\n[ / ]   Change snap step. Rotation snaps to 15°.\nCtrl+G   Group. Ctrl+Shift+G   Ungroup. Alt-click   Select one part.\nCtrl+D   Duplicate. Delete removes selected brushes.\nCtrl+Z / Ctrl+Y   Undo / redo. Shift+Z   Wireframe.",
        )
