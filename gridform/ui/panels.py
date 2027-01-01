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
    QStyle,
    QStyleOptionViewItem,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from gridform.core.scene import COLORS

from .appearance import Appearance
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


class BrushTree(QTreeWidget):
    def __init__(self, editor):
        super().__init__()
        self.editor = editor
        self.handled = False

    def mousePressEvent(self, event):
        self.handled = False
        pos = event.position().toPoint()
        item = self.itemAt(pos)
        if (
            item
            and event.button() == Qt.LeftButton
            and not event.modifiers() & Qt.ShiftModifier
        ):
            rect = self.visualItemRect(item)
            opt = QStyleOptionViewItem()
            self.initViewItemOption(opt)
            opt.rect = rect
            self.itemDelegate().initStyleOption(opt, self.indexFromItem(item))
            check = self.style().subElementRect(
                QStyle.SE_ItemViewItemCheckIndicator, opt, self
            )
            if rect.contains(pos) and not check.contains(pos):
                state = self.editor.history.state
                key = item.data(0, Qt.UserRole)
                group = item.data(0, Qt.UserRole + 1)
                hit = next(
                    (
                        b
                        for b in state.blocks
                        if b.id == key or (group and b.group == group)
                    ),
                    None,
                )
                if hit and (hit.group or any(b.group for b in state.chosen())):
                    self.handled = True
                    with QSignalBlocker(self):
                        self.setCurrentItem(item)
                    self.editor.history.select(
                        state.clicked(
                            hit,
                            alt=not group and bool(event.modifiers() & Qt.AltModifier),
                            ctrl=bool(event.modifiers() & Qt.ControlModifier),
                        )
                    )
                    self.editor.refresh()
                    return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if self.handled:
            self.handled = False
            return
        super().mouseReleaseEvent(event)


class Hierarchy(QWidget):
    def __init__(self, editor):
        super().__init__()
        self.editor = editor
        layout = QVBoxLayout(self)
        self.search = QLineEdit(placeholderText="Filter brushes…")
        self.tree = BrushTree(editor)
        self.tree.setHeaderHidden(True)
        self.tree.setUniformRowHeights(True)
        self.tree.setRootIsDecorated(False)
        self.tree.setSelectionMode(QAbstractItemView.ExtendedSelection)
        layout.addWidget(self.search)
        layout.addWidget(self.tree)
        self.search.textChanged.connect(self.refresh)
        self.tree.itemSelectionChanged.connect(self.select)
        self.tree.itemChanged.connect(self.visibility)
        self.tree.itemDoubleClicked.connect(lambda *_: editor.frame())
        self.old = None
        self.groups = {}
        self.rows = {}

    def refresh(self):
        state = self.editor.history.state
        with QSignalBlocker(self.tree):
            query = self.search.text().casefold()
            if (
                self.old is not None
                and self.old[1] == query
                and self.old[0] is not state.blocks
            ):
                previous = self.old[0]
                if len(previous) == len(state.blocks) and all(
                    a is b
                    or (a.id, a.name, a.visible, a.group)
                    == (b.id, b.name, b.visible, b.group)
                    for a, b in zip(previous, state.blocks)
                ):
                    self.old = (state.blocks, query)
            if self.old != (state.blocks, query):
                scroll = self.tree.verticalScrollBar().value()
                collapsed = {
                    key for key, row in self.groups.items() if not row.isExpanded()
                }
                self.groups = {}
                self.rows = {}
                self.tree.clear()
                labels = {}
                brush_icon = icon("Block", self.editor.theme_action.isChecked())
                self.members = {}
                for b in state.blocks:
                    if b.group:
                        if b.group not in labels:
                            labels[b.group] = t("Group {n}").format(n=len(labels) + 1)
                        self.members.setdefault(b.group, set()).add(b.id)
                self.tree.setRootIsDecorated(bool(labels))
                for b in state.blocks:
                    if (
                        query not in b.name.casefold()
                        and query not in labels.get(b.group, "").casefold()
                    ):
                        continue
                    if b.group and b.group not in self.groups:
                        root = QTreeWidgetItem(
                            self.tree,
                            [
                                labels[b.group]
                                + "  ("
                                + str(len(self.members[b.group]))
                                + ")"
                            ],
                        )
                        root.setData(0, Qt.UserRole + 1, b.group)
                        self.groups[b.group] = root
                    row = QTreeWidgetItem(self.groups.get(b.group, self.tree), [b.name])
                    row.setIcon(0, brush_icon)
                    row.setData(0, Qt.UserRole, b.id)
                    row.setCheckState(0, Qt.Checked if b.visible else Qt.Unchecked)
                    self.rows[b.id] = row
                for key, row in self.groups.items():
                    row.setExpanded(bool(query) or key not in collapsed)
                self.tree.verticalScrollBar().setValue(scroll)
                self.old = (state.blocks, query)
            for key, row in self.rows.items():
                row.setSelected(key in state.selected)
            for key, row in self.groups.items():
                row.setSelected(self.members[key] <= state.selected)

    def select(self):
        ids = set()
        for row in self.tree.selectedItems():
            key = row.data(0, Qt.UserRole)
            if key:
                ids.add(key)
            else:
                ids.update(self.members.get(row.data(0, Qt.UserRole + 1), ()))
        self.editor.history.select(self.editor.history.state.expand(ids))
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
        layout.setSpacing(4)
        layout.setContentsMargins(6, 5, 6, 5)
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
        self.appearance = Appearance(self)
        layout.addWidget(self.appearance)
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
        self.appearance.refresh(items)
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
