from PySide6.QtWidgets import QComboBox, QInputDialog, QLabel, QSpinBox

from gridform.core.polygons import SHAPES, face_edit, faces
from gridform.core.solids import bevel, combine, hollow

from .components import MODES
from .language import t


def install(editor, bar):
    bar.addSeparator()
    bar.addWidget(QLabel(" Shape "))
    editor.shape = QComboBox()
    editor.shape.addItems(SHAPES)
    bar.addWidget(editor.shape)
    bar.addWidget(QLabel(" Segments "))
    editor.segments = QSpinBox()
    editor.segments.setRange(3, 64)
    editor.segments.setValue(12)
    editor.segments.setToolTip("Sides for round shapes, steps for stairs")
    bar.addWidget(editor.segments)

    def changed(kind):
        editor.view.parts.kind = kind
        editor.tool("Block")

    editor.shape.activated.connect(lambda i: changed(SHAPES[i]))
    editor.shape.currentIndexChanged.connect(lambda i: changed(SHAPES[i]))
    editor.segments.valueChanged.connect(
        lambda n: setattr(editor.view.parts, "segments", n)
    )
    editor.menus["Geometry"].addSeparator()
    editor.action(
        "Geometry", "Rotate component…", "Ctrl+T", lambda: rotate_exact(editor)
    )
    for op, key in [
        ("Extrude", "Ctrl+E"),
        ("Inset", "I"),
        ("Bevel", "Ctrl+B"),
        ("Hollow", "Ctrl+H"),
        ("Carve", ""),
        ("Union", ""),
        ("Intersection", ""),
    ]:
        editor.action("Geometry", op, key, lambda name=op: run(editor, name))
    editor.action(
        "Tools",
        "Cycle components",
        "Tab",
        lambda: editor.tool(
            MODES[(MODES.index(editor.view.mode) + 1) % 3]
            if editor.view.mode in MODES
            else "Vertex"
        ),
    )


def rotate_exact(editor):
    parts = editor.view.parts
    if not parts.active() or len(parts.indices) < 2:
        editor.statusBar().showMessage(t("Select at least two vertices"), 4000)
        return
    axes = ["X", "Y", "Z"]
    if parts.face is not None:
        axes.append(t("Face normal"))
    title = t("Rotate component…")
    axis, ok = QInputDialog.getItem(
        editor, title, t("Axis"), axes, len(axes) - 1, False
    )
    if not ok:
        return
    degrees, ok = QInputDialog.getDouble(
        editor, title, t("Angle (°)"), 15, -360, 360, 3
    )
    if not ok:
        return
    try:
        index = axes.index(axis)
        result = parts.transform(
            editor.history.state, index if index < 3 else None, degrees, "Rotate"
        )
        editor.commit("Rotate", result)
    except ValueError as exc:
        editor.statusBar().showMessage(t(str(exc)), 5000)


def run(editor, op, value=None):
    parts = editor.view.parts
    state = editor.history.state
    try:
        if op in ("Union", "Intersection", "Carve"):
            result = combine(state, op)
        else:
            b = parts.current()
            if not b:
                raise ValueError("Select one visible brush")
            if op in ("Extrude", "Inset") and (
                not parts.active() or parts.face is None
            ):
                raise ValueError("Press 3 and click a face in the camera first")
            if value is None:
                label, default, low, high = {
                    "Inset": ("Inset percentage", 25, 0.1, 99.9),
                    "Extrude": ("Outward distance in studs", 1, 0.001, 10000),
                    "Bevel": ("Cut depth in studs", 0.2, 0.001, 10000),
                    "Hollow": ("Wall thickness in studs", 0.25, 0.001, 10000),
                }[op]
                unit = editor.view.unit
                length = op != "Inset"
                label = t(label)
                if length:
                    label = label.replace("studs", unit.symbol)
                    default, low, high = map(unit.display, (default, low, high))
                value, ok = QInputDialog.getDouble(
                    editor,
                    t(op),
                    label,
                    default,
                    low,
                    high,
                    unit.digits if length else 3,
                )
                if not ok:
                    return
                if length:
                    value = max(0.001, unit.studs(value))
            if op == "Hollow":
                new = hollow(b, value)
            elif op == "Bevel":
                new = bevel(
                    b,
                    value,
                    parts.indices
                    if editor.view.mode == "Edge" and parts.active()
                    else None,
                )
            else:
                new = face_edit(
                    b, parts.face, op, value / 100 if op == "Inset" else value
                )
            result = state.map_selected(lambda _: new)
        parts.clear()
        editor.commit(op, result)
        if op in ("Extrude", "Inset"):
            parts.choose(new, faces(new)[-1], len(faces(new)) - 1)
    except (RuntimeError, ValueError, ArithmeticError) as error:
        editor.log(t(str(error)))
        editor.statusBar().showMessage(t(str(error)), 6000)
        editor.inspector.summary.setText(t(str(error)))
