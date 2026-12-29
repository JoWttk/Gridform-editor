import logging

from PySide6.QtWidgets import QComboBox

FOUR_WINDOWS = "four"
THREE_D_WINDOW = "3d"
DEFAULT_APPEARANCE = FOUR_WINDOWS


def load(settings):
    appearance = settings.value(
        "viewport_appearance", DEFAULT_APPEARANCE, type=str
    )
    if appearance not in (FOUR_WINDOWS, THREE_D_WINDOW):
        logging.warning("Invalid viewport appearance preference: %s", appearance)
        return DEFAULT_APPEARANCE
    return appearance


def selector(settings, translate):
    choice = QComboBox()
    choice.setObjectName("viewportAppearance")
    choice.addItem(translate("4 windows"), FOUR_WINDOWS)
    choice.addItem(translate("3D Window"), THREE_D_WINDOW)
    choice.setCurrentIndex(choice.findData(load(settings)))
    return choice


def apply(editor, appearance):
    if appearance not in (FOUR_WINDOWS, THREE_D_WINDOW):
        raise ValueError(f"Unknown viewport appearance: {appearance}")
    editor.workspace.set_appearance(appearance)
    editor.settings.setValue("viewport_appearance", appearance)