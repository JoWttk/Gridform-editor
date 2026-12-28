from PySide6.QtCore import QSignalBlocker
from PySide6.QtWidgets import QDoubleSpinBox

from gridform.core.units import UNITS, steps


class LengthField(QDoubleSpinBox):
    def __init__(self, minimum):
        super().__init__()
        self.minimum_studs = minimum
        self.unit = UNITS["studs"]
        self.setKeyboardTracking(False)
        self.setButtonSymbols(QDoubleSpinBox.NoButtons)
        self.setMinimumWidth(60)
        self.configure(self.unit, 1.0)

    def textFromValue(self, value):
        raw = super().textFromValue(value)
        sep = self.locale().decimalPoint()
        return raw.rstrip("0").rstrip(sep) if sep in raw else raw

    def configure(self, unit, step):
        self.unit = unit
        self.setDecimals(unit.digits)
        self.setRange(unit.display(self.minimum_studs), unit.display(100000))
        self.setSingleStep(unit.display(step))
        self.setToolTip(unit.symbol)

    def show_studs(self, value):
        self.setValue(self.unit.display(value))

    def read_studs(self, original):
        # Preserve the original precision if a rounded field was left untouched.
        if abs(self.unit.display(original) - self.value()) <= 0.500001 * 10 ** (
            -self.decimals()
        ):
            return original
        return min(100000, max(self.minimum_studs, self.unit.studs(self.value())))


def show_lengths(editor, level, height, step):
    unit = editor.view.unit
    with QSignalBlocker(editor.grid):
        editor.grid.clear()
        for value in steps(unit, step):
            editor.grid.addItem(f"{unit.text(value)} {unit.symbol}", value)
        editor.grid.setCurrentIndex(editor.grid.findData(step))
    for field, value in ((editor.level, level), (editor.height_input, height)):
        with QSignalBlocker(field):
            field.configure(unit, step)
            field.show_studs(value)
            field.setFixedWidth(92)
    editor.view.level = level
    editor.view.height_value = height
    editor.view.step = step


def apply_unit(editor, symbol):
    view = editor.view
    view.unit = UNITS.get(symbol, UNITS["studs"])
    show_lengths(editor, view.level, view.height_value, view.step)
    editor.settings.setValue("length_unit", view.unit.symbol)
    editor.settings.sync()
    editor.statusBar().clearMessage()
    editor.refresh()
