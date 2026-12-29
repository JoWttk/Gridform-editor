import logging
import math

from PySide6.QtWidgets import QDoubleSpinBox

DEFAULT_SPEED = 16.0
MIN_SPEED = 1.0
MAX_SPEED = 512.0


def load_speed(settings):
    try:
        speed = float(settings.value("viewport_speed", DEFAULT_SPEED))
    except (TypeError, ValueError) as error:
        logging.warning("Invalid viewport speed preference; using default: %s", error)
        return DEFAULT_SPEED
    if not math.isfinite(speed):
        logging.warning("Invalid viewport speed preference; using default")
        return DEFAULT_SPEED
    return min(MAX_SPEED, max(MIN_SPEED, speed))


class SpeedSelector:
    def __init__(self, viewport):
        self.viewport = viewport
        self.input = QDoubleSpinBox()
        self.input.setObjectName("viewportSpeed")
        self.input.setRange(MIN_SPEED, MAX_SPEED)
        self.input.setDecimals(1)
        self.input.setSingleStep(1.0)
        self.input.setKeyboardTracking(False)
        self.input.setButtonSymbols(QDoubleSpinBox.NoButtons)
        self.input.setSuffix(" studs/s")
        self.set_speed(viewport.speed)

    def set_speed(self, speed):
        self.input.setValue(speed)

    def get_speed(self):
        return self.input.value()

    def apply(self, settings):
        self.viewport.speed = self.get_speed()
        settings.setValue("viewport_speed", self.viewport.speed)