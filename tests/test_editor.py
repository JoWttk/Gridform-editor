import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QPainter
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QWidget

from gridform.ui.style import STYLE


class Surface(QWidget):
    def paintEvent(self, event):
        painter = QPainter(self)
        self.overlay(painter)
        painter.end()


with patch("PySide6.QtOpenGLWidgets.QOpenGLWidget", Surface):
    from gridform.ui.window import Editor


class EditorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setStyle("Fusion")
        cls.app.setStyleSheet(STYLE)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.w = Editor(Path(self.tmp.name))
        self.w.show()
        self.v = self.w.view
        self.v.setFocus()
        self.app.processEvents()

    def tearDown(self):
        self.w.reset()
        self.w.close()
        self.tmp.cleanup()

    def draw(self):
        QTest.keyClick(self.v, Qt.Key_B)
        self.assertEqual(self.v.mode, "Block")
        p = self.v.rect().center()
        QTest.mousePress(self.v, Qt.LeftButton, pos=p - QPoint(90, 15))
        QTest.mouseMove(self.v, p + QPoint(80, 45))
        self.assertTrue(self.v.preview)
        QTest.mouseRelease(self.v, Qt.LeftButton, pos=p + QPoint(80, 45))
        self.assertEqual(len(self.w.history.state.blocks), 1)

    def test_edit(self):
        self.draw()
        for key, attr in [(Qt.Key_W, "pos"), (Qt.Key_E, "rot"), (Qt.Key_R, "size")]:
            before = self.w.history.state.blocks[0]
            QTest.keyClick(self.v, key)
            i, o, d, _ = self.v.handles()[0]
            start = QPoint(*map(int, o + d * 50))
            end = QPoint(*map(int, o + d * 100))
            QTest.mousePress(self.v, Qt.LeftButton, pos=start)
            QTest.mouseMove(self.v, end)
            QTest.mouseRelease(self.v, Qt.LeftButton, pos=end)
            self.assertNotEqual(
                getattr(before, attr), getattr(self.w.history.state.blocks[0], attr)
            )
        QTest.keyClick(self.v, Qt.Key_D, Qt.ControlModifier)
        self.assertEqual(len(self.w.history.state.blocks), 2)
        QTest.keyClick(self.v, Qt.Key_Delete)
        self.assertEqual(len(self.w.history.state.blocks), 1)
        QTest.keyClick(self.v, Qt.Key_Z, Qt.ControlModifier)
        self.assertEqual(len(self.w.history.state.blocks), 2)
        QTest.keyClick(self.v, Qt.Key_Y, Qt.ControlModifier)
        self.assertEqual(len(self.w.history.state.blocks), 1)

    def test_recovery(self):
        self.draw()
        self.w.level.setValue(3)
        self.w.backup()
        self.w.reset()
        self.w.read(self.w.recovery, True)
        self.assertTrue(self.w.dirty())
        self.assertEqual(self.v.level, 3)
        self.w.path = Path(self.tmp.name) / "map.gridform"
        self.assertTrue(self.w.write())
        self.assertFalse(self.w.dirty())
        self.assertFalse(self.w.recovery.exists())

    def test_panels(self):
        self.draw()
        self.w.inspector.fields["size", 1].setValue(7)
        self.w.inspector.edit("size", 1)
        self.assertEqual(self.w.history.state.blocks[0].size[1], 7)
        self.w.hierarchy.tree.topLevelItem(0).setCheckState(0, Qt.Unchecked)
        self.assertFalse(self.w.history.state.blocks[0].visible)
        self.w.hierarchy.search.setText("zzzzz")
        self.assertEqual(self.w.hierarchy.tree.topLevelItemCount(), 0)

    def test_transform_toolbar_visible_after_layout_restore(self):
        self.w.tools_toolbar.hide()
        self.w.settings.setValue("quad_layout", self.w.saveState())
        self.w.settings.setValue("geometry", self.w.saveGeometry())
        self.w.settings.sync()
        self.w.close()

        self.w = Editor(Path(self.tmp.name))
        self.w.show()
        self.app.processEvents()

        self.assertTrue(self.w.tools_toolbar.isVisible())
        self.assertTrue(
            self.w.tools_toolbar.widgetForAction(self.w.modes["Rotate"]).isVisible()
        )
        self.assertTrue(
            self.w.tools_toolbar.widgetForAction(self.w.modes["Scale"]).isVisible()
        )

    def test_navigation(self):
        self.draw()
        old = self.v.camera.eye.copy()
        QTest.mousePress(self.v, Qt.RightButton)
        QTest.keyPress(self.v, Qt.Key_W)
        QTest.qWait(70)
        QTest.keyRelease(self.v, Qt.Key_W)
        QTest.mouseRelease(self.v, Qt.RightButton)
        self.assertTrue((old != self.v.camera.eye).any())
        self.assertEqual(self.v.mode, "Block")

    def test_cancel_and_grid(self):
        QTest.keyClick(self.v, Qt.Key_BracketRight)
        self.assertEqual(self.v.step, 2)
        self.w.snap.setChecked(False)
        self.assertFalse(self.v.snap)
        p = self.v.rect().center()
        self.w.tool("Block")
        QTest.mousePress(self.v, Qt.LeftButton, pos=p)
        QTest.mouseMove(self.v, p + QPoint(70, 5))
        self.assertIsNotNone(self.v.preview)
        QTest.keyClick(self.v, Qt.Key_Escape)
        QTest.mouseRelease(self.v, Qt.LeftButton, pos=p + QPoint(70, 5))
        self.assertFalse(self.w.history.state.blocks)

    def test_example(self):
        self.w.read(
            Path(__file__).resolve().parents[1] / "examples" / "Courtyard.gridform"
        )
        self.assertEqual(len(self.w.history.state.blocks), 39)
        self.w.select_all()
        self.assertEqual(len(self.w.history.state.selected), 39)
        self.w.duplicate()
        self.assertEqual(len(self.w.history.state.blocks), 78)
        self.w.travel(False)
        self.assertFalse(self.w.dirty())

    def test_pick_and_rename(self):
        self.draw()
        self.w.frame()
        self.w.tool("Select")
        self.w.history.select([])
        QTest.mouseClick(self.v, Qt.LeftButton, pos=self.v.rect().center())
        self.assertEqual(len(self.w.history.state.selected), 1)
        field = self.w.inspector.name
        field.setFocus()
        field.selectAll()
        QTest.keyClicks(field, "Wall")
        QTest.keyClick(field, Qt.Key_Return)
        self.assertEqual(self.w.history.state.blocks[0].name, "Wall")

    def test_three_planes(self):
        for plan in self.w.workspace.plans:
            self.w.tool("Block")
            start = plan.rect().center() - QPoint(40, 36)
            end = start + QPoint(99, 72)
            QTest.mousePress(plan, Qt.LeftButton, pos=start)
            QTest.mouseMove(plan, end)
            self.assertIsNotNone(self.v.preview)
            preview = self.v.preview.blocks[-1]
            self.assertEqual(preview.size[plan.depth], 4)
            QTest.mouseRelease(plan, Qt.LeftButton, pos=end)
            self.assertEqual(self.w.history.state.blocks[-1], preview)
        self.assertEqual(len(self.w.history.state.blocks), 3)
        self.w.travel(False)
        self.assertEqual(len(self.w.history.state.blocks), 2)

    def test_resize_across_views(self):
        top, front, side = self.w.workspace.plans
        self.w.tool("Block")
        p = top.rect().center()
        QTest.mousePress(top, Qt.LeftButton, pos=p)
        QTest.mouseMove(top, p + QPoint(90, 72))
        QTest.mouseRelease(top, Qt.LeftButton, pos=p + QPoint(90, 72))
        self.w.tool("Select")
        pt = next(pt for pt, d in front.handles() if tuple(d) == (0, 1))
        start = QPoint(*map(round, pt))
        end = start - QPoint(0, 27)
        QTest.mousePress(front, Qt.LeftButton, pos=start)
        QTest.mouseMove(front, end)
        QTest.mouseRelease(front, Qt.LeftButton, pos=end)
        b = self.w.history.state.blocks[0]
        self.assertEqual(b.size, (10, 7, 8))
        self.assertEqual(b.pos[1], 3.5)
        self.assertAlmostEqual(
            float(side.points(b)[:, 1].max() - side.points(b)[:, 1].min()), 63
        )
        self.w.travel(False)
        self.assertEqual(self.w.history.state.blocks[0].size[1], 4)

    def test_workspace(self):
        top = self.w.workspace.plans[0]
        top.setFocus()
        QTest.keyClick(top, Qt.Key_Space)
        self.assertTrue(top.isVisible())
        self.assertFalse(self.v.isVisible())
        QTest.keyClick(top, Qt.Key_Space)
        self.assertTrue(all(v.isVisible() for v in self.w.workspace.views))
        self.w.theme_action.trigger()
        self.assertFalse(self.w.theme_action.isChecked())

    def test_build_cylinder(self):
        self.w.shape.setCurrentText("Cylinder")
        self.draw()
        b = self.w.history.state.blocks[0]
        self.assertEqual(b.kind, "Cylinder")
        self.assertEqual(len(b.faces), 14)

    def test_face_modeling(self):
        from gridform.ui.modeling import run

        self.draw()
        self.w.frame()
        self.w.tool("Face")
        QTest.mouseClick(self.v, Qt.LeftButton, pos=self.v.rect().center())
        self.assertTrue(self.v.parts.active())
        run(self.w, "Inset", 25)
        self.assertEqual(len(self.w.history.state.blocks[0].faces), 10)
        run(self.w, "Extrude", 2)
        self.assertEqual(len(self.w.history.state.blocks[0].faces), 14)
        self.w.travel(False)
        self.assertEqual(len(self.w.history.state.blocks[0].faces), 10)

    def test_components(self):
        self.draw()
        self.w.frame()
        top = self.w.workspace.plans[0]
        for mode in ["Vertex", "Edge", "Face"]:
            self.w.tool(mode)
            b = self.w.history.state.blocks[0]
            ids = self.v.parts.targets(b)[0]
            p = top.points(b)[list(ids)].mean(0)
            start = QPoint(*map(round, p))
            end = start + QPoint(round(top.scale), 0)
            QTest.mousePress(top, Qt.LeftButton, pos=start)
            QTest.mouseMove(top, end)
            QTest.mouseRelease(top, Qt.LeftButton, pos=end)
            self.assertNotEqual(self.w.history.state.blocks[0], b)
            self.w.travel(False)

    def test_cut_drag(self):
        self.draw()
        self.w.frame()
        self.w.tool("Clip")
        top = self.w.workspace.plans[0]
        p = top.rect().center()
        QTest.mousePress(top, Qt.LeftButton, pos=p - QPoint(0, 70))
        QTest.mouseMove(top, p + QPoint(0, 70))
        QTest.mouseRelease(top, Qt.LeftButton, pos=p + QPoint(0, 70))
        self.assertEqual(len(self.w.history.state.blocks), 2)

    def test_export_action(self):
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QDialogButtonBox

        from gridform.ui.export_dialog import ExportDialog, last_export

        self.draw()
        path = Path(self.tmp.name) / "Mapa João.fbx"
        original = self.w.history.state

        def fill():
            dialog = QApplication.activeModalWidget()
            dialog.folder.setText(str(path.parent))
            dialog.name.setText(path.stem)
            dialog.buttons.button(QDialogButtonBox.Save).click()

        with patch("gridform.ui.export_dialog.show_file") as show:
            QTimer.singleShot(60, fill)
            QTest.keyClick(self.v, Qt.Key_E, Qt.ControlModifier | Qt.ShiftModifier)
            show.assert_called_once_with(self.w, path, 1)
        self.assertTrue(path.read_bytes().startswith(b"Kaydara"))
        self.assertEqual(last_export(self.w), path)
        self.assertEqual(ExportDialog(self.w).folder.text(), str(path.parent))
        self.assertIs(original, self.w.history.state)
        self.assertTrue(self.w.dirty())

    def test_fbx_browse(self):
        from PySide6.QtCore import QTimer

        from gridform.ui.export_dialog import ExportDialog

        folder = Path(self.tmp.name) / "Meus Mapas"
        folder.mkdir()
        dialog = ExportDialog(self.w)

        def choose():
            picker = QApplication.activeModalWidget()
            picker.setDirectory(str(folder))
            picker.accept()

        QTimer.singleShot(80, choose)
        dialog.browse.click()
        self.assertEqual(dialog.folder.text(), str(folder))
        self.assertEqual(dialog.preview.text(), str(folder / "Untitled.fbx"))

    def test_fbx_history_and_overwrite(self):
        from PySide6.QtWidgets import QMessageBox

        from gridform.ui.export_dialog import ExportDialog, last_export

        self.draw()
        folder = Path(self.tmp.name)
        path = folder / "Mapa.fbx"
        path.write_bytes(b"older")
        (folder / "editor.log").write_text(
            f"INFO:root:Exported 27 meshes to {path}\n", encoding="utf8"
        )
        self.assertEqual(last_export(self.w), path)
        dialog = ExportDialog(self.w)
        dialog.folder.setText(str(folder))
        dialog.name.setText("Mapa.fbx")
        with patch.object(QMessageBox, "question", return_value=QMessageBox.No):
            dialog.write_file()
        self.assertEqual(path.read_bytes(), b"older")
        with patch.object(QMessageBox, "warning") as warn:
            dialog.folder.setText(str(folder / "missing"))
            dialog.write_file()
            warn.assert_called_once()
        self.assertEqual(dialog.result(), 0)

    def test_gltf_dialog(self):
        import json

        from gridform.ui.export_dialog import ExportDialog

        self.draw()
        dialog = ExportDialog(self.w, "gltf")
        dialog.folder.setText(self.tmp.name)
        dialog.name.setText("teste.fbx")
        path = Path(self.tmp.name) / "teste.gltf"
        self.assertEqual(str(path), dialog.preview.text())
        with patch("gridform.ui.export_dialog.show_file") as success:
            dialog.write_file()
            success.assert_called_once_with(self.w, path, 1)
        self.assertEqual(len(json.loads(path.read_bytes())["meshes"]), 1)

    def test_import_command(self):
        from gridform.ui.import_dialog import ImportDialog

        self.draw()
        original = self.w.history.state
        path = Path(__file__).resolve().parents[1] / "examples" / "TestCube.gltf"
        with (
            patch(
                "gridform.ui.import_dialog.QFileDialog.getOpenFileName",
                return_value=(str(path), ""),
            ),
            patch.object(ImportDialog, "exec", return_value=1),
        ):
            QTest.keyClick(self.v, Qt.Key_I, Qt.ControlModifier)
        self.assertEqual(len(self.w.history.state.blocks), 2)
        self.assertEqual(len(self.w.history.state.selected), 1)
        self.w.travel(False)
        self.assertEqual(original, self.w.history.state)
        self.w.travel(True)
        self.assertEqual(self.w.history.state.blocks[-1].name, "TestCube")

    def test_preferences(self):
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QComboBox

        from gridform.ui.language import apply_language

        self.draw()
        state = self.w.history.state

        def switch():
            d = QApplication.activeModalWidget()
            d.findChild(QComboBox).setCurrentIndex(1)
            d.accept()

        QTimer.singleShot(40, switch)
        self.w.menus["Edit"].actions()[-1].trigger()
        self.assertEqual(self.w.menus["File"].title(), "Arquivo")
        self.assertEqual(self.w.settings.value("language"), "pt_BR")
        self.assertEqual(self.w.shape.itemText(1), "Cilindro")
        self.w.shape.setCurrentIndex(1)
        self.assertEqual(self.v.parts.kind, "Cylinder")
        self.assertEqual(self.w.history.state, state)
        other = Editor(Path(self.tmp.name))
        self.assertEqual(other.menus["Edit"].title(), "Editar")
        other.close()
        apply_language(self.w, "es")
        self.assertEqual(self.w.menus["File"].title(), "Archivo")
        self.assertEqual(self.w.shape.currentText(), "Cilindro")
        apply_language(self.w, "en")
        self.assertEqual(self.w.shape.currentText(), "Cylinder")
        self.assertEqual(self.w.menus["File"].title(), "File")

    def test_viewport_speed_preference_and_persistence(self):
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QDoubleSpinBox

        def set_speed():
            dialog = QApplication.activeModalWidget()
            dialog.findChild(QDoubleSpinBox, "viewportSpeed").setValue(42.5)
            dialog.accept()

        QTimer.singleShot(40, set_speed)
        self.w.menus["Edit"].actions()[-1].trigger()

        self.assertEqual(self.v.speed, 42.5)
        self.assertEqual(self.w.settings.value("viewport_speed", type=float), 42.5)
        other = Editor(Path(self.tmp.name))
        self.assertEqual(other.view.speed, 42.5)
        other.close()

    def test_viewport_appearance_preference_and_persistence(self):
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QComboBox

        self.assertFalse(self.w.workspace.single)
        self.assertTrue(all(not view.isHidden() for view in self.w.workspace.views))
        top = self.w.workspace.plans[0]
        top.setFocus()
        self.w.workspace.toggle()
        self.assertTrue(self.w.workspace.single)
        self.assertFalse(top.isHidden())

        def show_3d_window():
            dialog = QApplication.activeModalWidget()
            choice = dialog.findChild(QComboBox, "viewportAppearance")
            choice.setCurrentIndex(choice.findData("3d"))
            dialog.accept()

        QTimer.singleShot(40, show_3d_window)
        self.w.menus["Edit"].actions()[-1].trigger()

        self.assertTrue(self.w.workspace.single)
        self.assertFalse(self.v.isHidden())
        self.assertTrue(all(view.isHidden() for view in self.w.workspace.plans))
        self.assertEqual(self.w.settings.value("viewport_appearance"), "3d")
        other = Editor(Path(self.tmp.name))
        self.assertTrue(other.workspace.single)
        self.assertFalse(other.view.isHidden())
        self.assertTrue(all(view.isHidden() for view in other.workspace.plans))

        def show_four_windows():
            dialog = QApplication.activeModalWidget()
            choice = dialog.findChild(QComboBox, "viewportAppearance")
            choice.setCurrentIndex(choice.findData("four"))
            dialog.accept()

        QTimer.singleShot(40, show_four_windows)
        other.menus["Edit"].actions()[-1].trigger()
        self.assertFalse(other.workspace.single)
        self.assertTrue(all(not view.isHidden() for view in other.workspace.views))
        self.assertEqual(other.settings.value("viewport_appearance"), "four")
        other.close()

    def test_length_preference_and_persistence(self):
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QComboBox

        from gridform.core.units import UNITS
        from gridform.exporters.gltf import export_gltf
        from gridform.ui.lengths import apply_unit

        self.draw()
        state = self.w.history.state
        before = self.w.options()
        out = Path(self.tmp.name) / "unchanged.gltf"
        export_gltf(out, state)
        data = out.read_bytes()

        def switch():
            d = QApplication.activeModalWidget()
            box = d.findChild(QComboBox, "lengthUnit")
            box.setCurrentIndex(box.findData("m"))
            d.accept()

        QTimer.singleShot(30, switch)
        self.w.menus["Edit"].actions()[-1].trigger()
        self.assertEqual(self.v.unit.symbol, "m")
        self.assertEqual(self.w.grid.currentText(), "0.28 m")
        self.assertEqual(self.w.height_input.value(), 1.12)
        self.assertEqual(self.w.inspector.fields["size", 1].value(), 1.12)
        other = Editor(Path(self.tmp.name))
        self.assertEqual(other.view.unit.symbol, "m")
        other.close()
        for key in UNITS:
            apply_unit(self.w, key)
            self.w.sync()
            self.w.inspector.edit("size", 1)
            self.assertEqual(state, self.w.history.state)
            self.assertEqual(before, self.w.options())
            self.assertAlmostEqual(self.w.grid.currentData(), self.v.step)
        export_gltf(out, self.w.history.state)
        self.assertEqual(data, out.read_bytes())

    def test_metric_edit_and_snap(self):
        from gridform.ui.lengths import apply_unit

        self.draw()
        apply_unit(self.w, "cm")
        field = self.w.inspector.fields["size", 1]
        field.setValue(280)
        self.w.inspector.edit("size", 1)
        self.assertAlmostEqual(self.w.history.state.blocks[0].size[1], 10)
        self.w.inspector.fields["rot", 2].setValue(30)
        self.w.inspector.edit("rot", 2)
        self.assertEqual(self.w.history.state.blocks[0].rot[2], 30)
        self.w.grid.setCurrentText("50 cm")
        self.w.level.setValue(-28)
        self.w.height_input.setValue(140)
        self.assertAlmostEqual(self.v.level, -1)
        self.assertAlmostEqual(self.v.height_value, 5)
        self.assertAlmostEqual(self.v.step, 0.5 / 0.28)
        self.w.path = Path(self.tmp.name) / "metric.gridform"
        self.assertTrue(self.w.write())
        path = self.w.path
        apply_unit(self.w, "m")
        self.assertFalse(self.w.dirty())
        self.w.reset()
        self.w.read(path)
        self.assertEqual(self.w.grid.currentText(), "0.5 m")
        self.assertAlmostEqual(self.w.height_input.value(), 1.4)
        self.assertAlmostEqual(self.w.level.value(), -0.28)
        self.w.select_all()
        self.assertAlmostEqual(field.value(), 2.8)
        self.assertFalse(self.w.dirty())

    def test_modeling_units(self):
        from gridform.ui.lengths import apply_unit
        from gridform.ui.modeling import run

        self.draw()
        self.w.frame()
        self.w.tool("Face")
        QTest.mouseClick(self.v, Qt.LeftButton, pos=self.v.rect().center())
        apply_unit(self.w, "cm")
        before = sum(self.w.history.state.blocks[0].size)
        with patch(
            "gridform.ui.modeling.QInputDialog.getDouble", return_value=(56.0, True)
        ) as prompt:
            run(self.w, "Extrude")
            self.assertIn("cm", prompt.call_args.args[2])
            self.assertAlmostEqual(prompt.call_args.args[3], 28)
        self.assertAlmostEqual(sum(self.w.history.state.blocks[0].size) - before, 2)

    def test_materials(self):
        from PySide6.QtCore import QTimer

        self.draw()
        a = self.w.inspector.appearance

        def brush():
            return self.w.history.state.chosen()[0]

        a.channels[0].setValue(17)
        self.assertEqual(brush().color[1:3], "11")
        a.hex.selectAll()
        QTest.keyClicks(a.hex, "#20ab35")
        a.hex.editingFinished.emit()
        self.assertEqual(brush().color, "#20ab35")

        def choose():
            a.gallery.search.setText("Brick")
            a.gallery.list.setCurrentItem(
                a.gallery.list.findItems("Gridform/Brick.png", Qt.MatchExactly)[0]
            )
            a.gallery.accept()

        QTimer.singleShot(50, choose)
        a.browse()
        self.assertEqual(brush().texture, "Gridform/Brick.png")
        a.mode.activated.emit(1)
        self.assertEqual(brush().mapping, "stretch")
        a.tint.click()
        self.assertTrue(brush().tint)
        a.remove.click()
        self.assertFalse(brush().texture)
        self.w.history.undo()
        self.assertTrue(brush().texture)

    def test_reference(self):
        ref = self.w.reference
        old = self.w.history.state
        ref.load(Path("textures/Gridform/Brick.png"))
        self.app.processEvents()
        self.assertTrue(ref.isVisible())
        self.assertEqual(len(ref.canvas.scene().items()), 1)
        self.assertTrue(ref.isWindow())
        self.assertIsNone(ref.parentWidget())
        self.assertTrue(ref.windowFlags() & Qt.WindowStaysOnTopHint)
        self.w.showMinimized()
        self.app.processEvents()
        self.assertTrue(ref.isVisible())
        ref.close()
        ref.present()
        self.assertTrue(ref.isVisible())
        ref.canvas.fit()
        ref.clear()
        self.w.close()
        self.assertFalse(ref.isVisible())
        self.assertFalse(ref.canvas.scene().items())
        self.assertIs(old, self.w.history.state)

    def test_session(self):
        from gridform.ui.play import Session, mannequin

        self.draw()
        old = self.w.history.state
        eye = self.v.camera.eye.copy()
        dialog = Session(self.w, mannequin(), 5, 2)
        dialog.show()
        self.app.processEvents()
        view = dialog.screen
        QTest.keyClick(view, Qt.Key_1)
        self.assertEqual(view.mode, 0)
        QTest.keyClick(view, Qt.Key_2)
        self.assertEqual(view.mode, 1)
        QTest.keyClick(view, Qt.Key_3)
        self.assertEqual(view.mode, 2)
        QTest.keyClick(view, Qt.Key_Tab)
        self.assertTrue(view.paused)
        view.resume()
        QTest.keyPress(view, Qt.Key_W)
        view.last -= 0.02
        view.tick()
        self.assertTrue((view.player.pos != view.player.spawn).any())
        QTest.keyClick(view, Qt.Key_R)
        self.assertTrue((view.player.pos == view.player.spawn).all())
        QTest.keyClick(view, Qt.Key_Escape)
        self.assertFalse(view.timer.isActive())
        self.assertIs(self.w.history.state, old)
        self.assertTrue((eye == self.v.camera.eye).all())

    def grouped_pair(self):
        from gridform.core.scene import Block, State
        from gridform.core.spatial import Camera

        a = Block("Left", (0, 0, 0), (2, 2, 2))
        b = Block("Right", (6, 6, 6), (2, 2, 2))
        self.w.reset(State().add(a, b), Camera((0, 0, 15), 0, 0).data())
        self.v.setFocus()
        self.app.processEvents()
        QTest.keyClick(self.v, Qt.Key_G, Qt.ControlModifier)
        pair = self.w.history.state.blocks
        self.assertTrue(pair[0].group)
        self.assertEqual(pair[0].group, pair[1].group)
        return pair

    def test_group_shortcuts_and_views(self):
        a, b = self.grouped_pair()
        for view in self.w.workspace.views:
            self.w.history.select([])
            self.w.refresh()
            point = (
                view.rect().center()
                if view == self.v
                else QPoint(*map(round, view.points(a).mean(0)))
            )
            for modifier, ids in [
                (Qt.NoModifier, {a.id, b.id}),
                (Qt.AltModifier, {a.id}),
                (Qt.NoModifier, {a.id, b.id}),
                (Qt.ControlModifier, set()),
            ]:
                QTest.mouseClick(view, Qt.LeftButton, modifier, point)
                self.assertEqual(self.w.history.state.selected, ids, (view, modifier))
        QTest.mouseClick(self.v, Qt.LeftButton, pos=self.v.rect().center())
        QTest.keyClick(self.v, Qt.Key_G, Qt.ControlModifier | Qt.ShiftModifier)
        self.assertFalse(any(b.group for b in self.w.history.state.blocks))
        self.w.travel(False)
        self.assertEqual(self.w.history.state.blocks, (a, b))
        self.w.travel(True)
        self.assertFalse(any(b.group for b in self.w.history.state.blocks))

    def test_group_tree(self):
        a, b = self.grouped_pair()
        tree = self.w.hierarchy.tree
        self.app.processEvents()
        root = tree.topLevelItem(0)
        self.assertEqual(root.childCount(), 2)
        for item, mods, ids in [
            (root.child(1), Qt.AltModifier, {b.id}),
            (root.child(1), Qt.NoModifier, {a.id, b.id}),
            (root, Qt.ControlModifier, set()),
            (root, Qt.NoModifier, {a.id, b.id}),
        ]:
            QTest.mouseClick(
                tree.viewport(), Qt.LeftButton, mods, tree.visualItemRect(item).center()
            )
            self.assertEqual(self.w.history.state.selected, ids)
        self.w.hierarchy.search.setText("Left")
        row = tree.topLevelItem(0).child(0)
        QTest.mouseClick(
            tree.viewport(),
            Qt.LeftButton,
            Qt.AltModifier,
            tree.visualItemRect(row).center(),
        )
        self.assertEqual(self.w.history.state.selected, {a.id})

    def test_group_duplicate_and_file(self):
        from gridform.core.scene import load

        a, b = self.grouped_pair()
        self.w.duplicate()
        state = self.w.history.state
        c, d = state.chosen()
        self.assertNotEqual(a.group, c.group)
        self.assertEqual(state.clicked(c), {c.id, d.id})
        self.assertEqual(state.clicked(a), {a.id, b.id})
        path = Path(self.tmp.name) / "groups.gridform"
        self.w.persist(path)
        self.assertEqual(load(path)[0].blocks, state.blocks)
        self.w.history.select([a.id])
        self.w.duplicate()
        self.assertFalse(self.w.history.state.chosen()[0].group)
        self.w.history.select([b.id])
        self.w.commit("Delete", self.w.history.state.remove())
        self.assertFalse(self.w.history.state.blocks[0].group)

    def test_group_area_and_transform(self):
        import numpy as np

        from gridform.core.polygons import world
        from gridform.core.spatial import rotate_selection, rotation

        a, b = self.grouped_pair()
        state = self.w.history.state
        turned = rotate_selection(state, 1, 90)
        pivot = np.mean([a.pos, b.pos], axis=0)
        for old, new in zip(state.blocks, turned.blocks):
            np.testing.assert_allclose(
                world(new),
                (world(old) - pivot) @ rotation((0, 90, 0)).T + pivot,
                atol=1e-8,
            )
        plan = self.w.workspace.plans[0]
        points = plan.points(a)
        start = QPoint(*map(int, points.min(0) - 10))
        end = QPoint(*map(int, points.max(0) + 10))
        for mod, expected in [(Qt.AltModifier, {a.id}), (Qt.NoModifier, {a.id, b.id})]:
            QTest.mousePress(plan, Qt.LeftButton, mod, start)
            QTest.mouseMove(plan, end)
            QTest.mouseRelease(plan, Qt.LeftButton, mod, end)
            self.assertEqual(self.w.history.state.selected, expected)
        pos = QPoint(*map(round, points.mean(0)))
        QTest.mousePress(plan, Qt.LeftButton, Qt.AltModifier, pos)
        QTest.mouseMove(plan, pos + QPoint(35, 0))
        QTest.mouseRelease(plan, Qt.LeftButton, Qt.AltModifier, pos + QPoint(35, 0))
        left, right = self.w.history.state.blocks
        self.assertEqual(b, right)
        self.assertNotEqual(a.pos, left.pos)
        self.assertEqual(left.group, right.group)

    def test_flight_speed(self):
        from unittest.mock import Mock

        import numpy as np

        v = self.v
        v.speed = 42.5
        QTest.mousePress(v, Qt.RightButton)
        wheel = Mock()
        wheel.angleDelta.return_value = QPoint(0, -1200)
        v.wheelEvent(wheel)
        self.assertLess(v.flight_speed, v.speed)
        QTest.mouseRelease(v, Qt.RightButton)
        self.assertIsNone(v.flight_speed)
        self.assertEqual(v.speed, 42.5)
        with (
            patch("gridform.ui.viewport.QGuiApplication") as gui,
            patch("gridform.ui.viewport.monotonic", return_value=1.0),
        ):
            for mod, mult in [(Qt.ShiftModifier, 3), (Qt.NoModifier, 1)]:
                gui.queryKeyboardModifiers.return_value = mod
                before = v.camera.eye.copy()
                v.previous = 0.9
                v.keys.add(ord("W"))
                v.tick()
                self.assertAlmostEqual(
                    np.linalg.norm(v.camera.eye - before), 4.25 * mult, places=4
                )
        QTest.keyClick(v, Qt.Key_Home, Qt.ControlModifier)
        self.assertEqual(v.speed, 16)
        self.assertEqual(self.w.settings.value("viewport_speed", type=float), 16)

    def test_plan_cache(self):
        from dataclasses import replace

        from gridform.core.scene import Block, State

        b = Block("A", (0, 0, 0), (3, 3, 3))
        w = self.w
        w.reset(State((b,), frozenset([b.id])))
        plan = w.workspace.plans[0]
        row = w.hierarchy.rows[b.id]
        before = plan.grab().toImage()
        w.commit("Move", State((replace(b, pos=(5, 0, 0)),), frozenset([b.id])))
        self.assertIs(row, w.hierarchy.rows[b.id])
        self.assertNotEqual(before, plan.grab().toImage())
        w.travel(False)
        self.assertEqual(before, plan.grab().toImage())
        w.history.select([])
        w.refresh()
        self.assertNotEqual(before, plan.grab().toImage())

    def test_face_tools(self):
        import numpy as np

        from gridform.core.polygons import world
        from gridform.core.scene import Block, State

        b = Block("cube", (0, 0, 0), (6, 6, 6))
        self.w.reset(State().add(b))
        self.w.frame()
        v = self.v
        QTest.keyClick(v, Qt.Key_3)
        QTest.mouseClick(v, Qt.LeftButton, pos=v.rect().center())
        self.assertTrue(v.parts.active())
        ids = list(v.parts.indices)
        other = sorted(set(range(8)) - set(ids))
        initial = world(b)
        axis = int(np.argmax(np.ptp(initial[ids], axis=0)))
        for key, name in [
            (Qt.Key_E, "Rotate"),
            (Qt.Key_R, "Scale"),
            (Qt.Key_W, "Move"),
        ]:
            QTest.keyClick(v, key)
            self.assertEqual(v.mode, "Face")
            self.assertEqual(v.parts.operation, name)
            _, o, d, _ = next(h for h in v.handles() if h[0] == axis)
            start = QPoint(*map(round, o + d * 44))
            end = QPoint(*map(round, o + d * 69))
            before = world(v.parts.current()).copy()
            QTest.mousePress(v, Qt.LeftButton, pos=start)
            QTest.mouseMove(v, end)
            QTest.mouseRelease(v, Qt.LeftButton, pos=end)
            after = world(v.parts.current())
            self.assertFalse(np.allclose(after, before))
            np.testing.assert_allclose(after[other], initial[other], atol=1e-8)
            if name != "Move":
                np.testing.assert_allclose(
                    after[ids].mean(0), initial[ids].mean(0), atol=1e-8
                )
        QTest.keyClick(v, Qt.Key_1)
        QTest.keyClick(v, Qt.Key_E)
        self.assertEqual(v.mode, "Rotate")

    def test_component_angle(self):
        import numpy as np

        from gridform.core.polygons import faces, world

        self.draw()
        self.w.tool("Face")
        b = self.v.parts.current()
        self.v.parts.choose(b, faces(b)[0], 0)
        with (
            patch(
                "gridform.ui.modeling.QInputDialog.getItem", return_value=("Z", True)
            ),
            patch(
                "gridform.ui.modeling.QInputDialog.getDouble", return_value=(12.5, True)
            ),
        ):
            QTest.keyClick(self.v, Qt.Key_T, Qt.ControlModifier)
        after = self.v.parts.current()
        self.assertFalse(np.allclose(world(b), world(after)))
        self.w.travel(False)
        self.assertEqual(self.v.parts.current(), b)
        self.w.travel(True)
        self.assertEqual(self.v.parts.current(), after)

    def test_plan_component_rotate_scale(self):
        import numpy as np

        from gridform.core.polygons import faces, world
        from gridform.core.scene import Block, State

        b = Block("box", (0, 0, 0), (5, 5, 5))
        self.w.reset(State().add(b))
        self.w.tool("Face")
        plan = self.w.workspace.plans[0]
        face = next(
            i
            for i, f in enumerate(faces(b))
            if np.ptp(world(b)[list(f), plan.depth]) == 0
        )
        ids = list(faces(b)[face])
        self.v.parts.choose(b, ids, face)
        for mode in ["Rotate", "Scale"]:
            self.w.tool(mode)
            before = self.v.parts.current()
            pt = QPoint(*map(round, plan.points(before)[ids].mean(0)))
            end = pt + QPoint(25, 0)
            QTest.mousePress(plan, Qt.LeftButton, pos=pt)
            QTest.mouseMove(plan, end)
            QTest.mouseRelease(plan, Qt.LeftButton, pos=end)
            self.assertEqual(self.v.parts.face, face)
            self.assertNotEqual(self.v.parts.current(), before)
