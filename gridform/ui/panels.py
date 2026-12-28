from dataclasses import replace

from PySide6.QtCore import QSignalBlocker, Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDoubleSpinBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from gridform.core.scene import COLORS

from .language import t
from .lengths import LengthField
from .style import icon


def number(low=-100000, high=100000):
    n = QDoubleSpinBox()
    n.setRange(low, high)
    n.setDecimals(3)
    n.setKeyboardTracking(False)
    n.setButtonSymbols(QDoubleSpinBox.NoButtons)
    n.setMinimumWidth(56)
    return n


class Hierarchy(QWidget):
    def __init__(self, editor):
        super().__init__()
        self.editor = editor
        layout = QVBoxLayout(self)
        self.search = QLineEdit(placeholderText="Filter brushes…")
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setRootIsDecorated(False)
        self.tree.setSelectionMode(QAbstractItemView.ExtendedSelection)
        layout.addWidget(self.search)
        layout.addWidget(self.tree)
        self.search.textChanged.connect(self.refresh)
        self.tree.itemSelectionChanged.connect(self.select)
        self.tree.itemChanged.connect(self.visibility)
        self.tree.itemDoubleClicked.connect(lambda *_: editor.frame())
        self.old = None

    def refresh(self):
        state = self.editor.history.state
        with QSignalBlocker(self.tree):
            query = self.search.text().casefold()
            if self.old != (state.blocks, query):
                scroll = self.tree.verticalScrollBar().value()
                self.tree.clear()
                for b in state.blocks:
                    if query not in b.name.casefold():
                        continue
                    row = QTreeWidgetItem(self.tree, [b.name])
                    row.setIcon(0, icon("Block", self.editor.theme_action.isChecked()))
                    row.setData(0, Qt.UserRole, b.id)
                    row.setCheckState(0, Qt.Checked if b.visible else Qt.Unchecked)
                self.tree.verticalScrollBar().setValue(scroll)
                self.old = (state.blocks, query)
            for i in range(self.tree.topLevelItemCount()):
                item = self.tree.topLevelItem(i)
                item.setSelected(item.data(0, Qt.UserRole) in state.selected)

    def select(self):
        self.editor.history.select(
            [row.data(0, Qt.UserRole) for row in self.tree.selectedItems()]
        )
        self.editor.refresh()

    def visibility(self, item, column):
        state = self.editor.history.state
        key = item.data(0, Qt.UserRole)
        visible = item.checkState(0) == Qt.Checked
        self.editor.commit(
            "Visibility",
            replace(
                state,
                blocks=tuple(
                    replace(b, visible=visible) if b.id == key else b
                    for b in state.blocks
                ),
            ),
        )


class Inspector(QWidget):
    def __init__(self, editor):
        super().__init__()
        self.editor = editor
        layout = QVBoxLayout(self)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        self.name = QLineEdit()
        self.name.setMaxLength(128)
        layout.addWidget(self.name)
        self.name.editingFinished.connect(self.rename)
        self.fields = {}
        form = QGridLayout()
        layout.addLayout(form)
        for i, color in enumerate(("#ff8079", "#7ad899", "#72adff")):
            axis = QLabel("XYZ"[i])
            axis.setStyleSheet("color:" + color)
            form.addWidget(axis, 0, i + 1)
        for row, (attr, title) in enumerate(
            [("pos", "Position"), ("rot", "Rotation °"), ("size", "Size")], 1
        ):
            form.addWidget(QLabel(title), row, 0)
            for i in range(3):
                n = (
                    number()
                    if attr == "rot"
                    else LengthField(0.001 if attr == "size" else -100000)
                )
                n.editingFinished.connect(lambda a=attr, j=i: self.edit(a, j))
                form.addWidget(n, row, i + 1)
                self.fields[attr, i] = n
        layout.addWidget(QLabel("Brush color"))
        palette = QHBoxLayout()
        layout.addLayout(palette)
        self.swatches = {}
        for color in COLORS:
            btn = QPushButton()
            btn.setFixedSize(24, 22)
            btn.setToolTip(color)
            btn.clicked.connect(lambda checked=False, c=color: self.apply("color", c))
            palette.addWidget(btn)
            self.swatches[color] = btn
        from .modeling import run

        layout.addWidget(QLabel("Geometry"))
        actions = QGridLayout()
        layout.addLayout(actions)
        for i, op in enumerate(
            ("Extrude", "Inset", "Bevel", "Hollow", "Carve", "Union")
        ):
            button = QPushButton(op)
            button.clicked.connect(lambda checked=False, op=op: run(editor, op))
            actions.addWidget(button, i // 3, i % 3)
        layout.addStretch()

    def refresh(self):
        items = self.editor.history.state.chosen()
        single = len(items) == 1
        self.name.setEnabled(single)
        self.summary.setText(
            f"{t(items[0].kind).upper()}    /    {len(items[0].vertices) or 8} {t('vertices')}    /    {len(items[0].faces) or 6} {t('faces')}    /    {self.editor.view.unit.symbol}"
            if single
            else f"{len(items)} {t('selected')}   ·   {t('Select one to edit transforms')}"
        )
        self.name.setText(items[0].name if single else "")
        for (attr, i), n in self.fields.items():
            n.setEnabled(single)
            if attr == "rot":
                n.setSingleStep(15)
            else:
                n.configure(self.editor.view.unit, self.editor.view.step)
            if single:
                if attr == "rot":
                    n.setValue(items[0].rot[i])
                else:
                    n.show_studs(getattr(items[0], attr)[i])
            else:
                n.clear()
        for color, btn in self.swatches.items():
            btn.setEnabled(bool(items))
            border = "2px solid white" if single and items[0].color == color else "none"
            btn.setStyleSheet(f"background:{color};border:{border}")

    def apply(self, key, value):
        state = self.editor.history.state
        self.editor.commit(
            key.title(), state.map_selected(lambda b: replace(b, **{key: value}))
        )

    def rename(self):
        if self.name.text().strip() and self.name.isModified():
            self.apply("name", self.name.text().strip())
        else:
            self.refresh()

    def edit(self, attr, i):
        items = self.editor.history.state.chosen()
        if len(items) != 1:
            return
        values = list(getattr(items[0], attr))
        field = self.fields[attr, i]
        if attr == "rot":
            if round(values[i], 3) == field.value():
                return
            values[i] = field.value()
        else:
            new = field.read_studs(values[i])
            if new == values[i]:
                return
            values[i] = new
        self.apply(attr, tuple(values))
