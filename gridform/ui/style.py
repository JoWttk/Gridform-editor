from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

PATHS = {
    "Play": "M6 3L21 12L6 21Z M9 8L16 12L9 16Z",
    "Open reference…": "M2 4H22V20H2ZM3 17L9 10L14 16L17 13L21 18M17 8A1 1 0 1 1 15 8A1 1 0 1 1 17 8",
    "Vertex": "M5 5H19V19H5ZM3 3H7V7H3ZM17 17H21V21H17ZM3 17H7V21H3ZM17 3H21V7H17Z",
    "Edge": "M4 6L11 2L20 6V18L12 22L4 18ZM4 6L12 10L20 6M11 10V21M13 10V21",
    "Face": "M3 7L12 2L21 7V17L12 22L3 17ZM3 7L12 12L21 7M12 12V22M4 10L11 14M4 13L11 17M4 16L11 20",
    "Clip": "M4 4H14L4 16ZM20 20H9L20 8ZM3 22L21 2",
    "Select": "M5 3L19 13L13 14L17 20L14 22L10 15L5 19Z",
    "Move": "M12 2V22M2 12H22M9 5L12 2L15 5M9 19L12 22L15 19M5 9L2 12L5 15M19 9L22 12L19 15",
    "Rotate": "M4 10A8 8 0 1 1 6 18M4 4V10H10",
    "Scale": "M4 13H11V20H4ZM5 9V4H20V19H15M11 13L20 4",
    "Block": "M3 7L12 2L21 7V17L12 22L3 17ZM3 7L12 12L21 7M12 12V22",
    "New": "M5 2H14L19 7V22H5ZM12 10V18M8 14H16",
    "Open": "M3 18V5H10L12 8H20V11M3 19L6 11H22L19 19Z",
    "Save": "M4 3H17L21 7V21H4ZM8 3V9H16V3M8 21V14H17V21",
    "Undo": "M4 10H15A5 5 0 0 1 15 20H10M9 5L4 10L9 15",
    "Redo": "M20 10H9A5 5 0 0 0 9 20H14M15 5L20 10L15 15",
    "Focus": "M4 9V4H9M15 4H20V9M4 15V20H9M15 20H20V15M10 10H14V14H10Z",
    "Duplicate": "M8 8H20V20H8ZM4 15V4H15",
    "Delete": "M4 6H20M9 6V3H15V6M6 7L7 21H17L18 7M10 10V17M14 10V17",
}


def icon(name, classic=False):
    if name not in PATHS:
        return QIcon()
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="{PATHS[name]}" fill="none" stroke="#dce4ef" stroke-linejoin="round" stroke-linecap="round" stroke-width="1.7"/></svg>'
    svg = svg.replace(
        "#dce4ef",
        {
            "Select": "#ff7676",
            "Move": "#65c7ff",
            "Rotate": "#8cdd89",
            "Play": "#8cdd89",
            "Scale": "#ffbc68",
            "Block": "#e6ae71",
            "Delete": "#ff9898",
            "Save": "#73b6ff",
            "Open": "#e6c678",
        }.get(name, "#dce4ef"),
    )
    if classic:
        for src, dst in zip(
            [
                "#dce4ef",
                "#ff7676",
                "#65c7ff",
                "#8cdd89",
                "#ffbc68",
                "#e6ae71",
                "#ff9898",
                "#73b6ff",
                "#e6c678",
            ],
            [
                "#233554",
                "#b21524",
                "#075fb7",
                "#13753b",
                "#8f5108",
                "#8d3819",
                "#a51e24",
                "#154f92",
                "#985a00",
            ],
        ):
            svg = svg.replace(src, dst)
    pix = QPixmap(48, 48)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    QSvgRenderer(svg.encode()).render(p)
    p.end()
    return QIcon(pix)


STYLE = """
QWidget {background:#252a32;color:#dfe5ed;font: 12px 'Segoe UI','DejaVu Sans';selection-background-color:#335c92;}
QMainWindow::separator {background:#15191f;width:4px;height:4px}
QMenuBar,QToolBar,QStatusBar {background:#20242b;}
QMenuBar::item {padding:6px 9px;}
QMenu::item {padding:6px 28px}
QMenuBar::item:selected,QMenu::item:selected,QToolButton:hover {background:#384350;}
QToolBar {border:0px;spacing:1px;padding:2px;}
QToolBar::separator {background:#414954;width:1px;height:1px;margin:5px}
QToolButton {border:1px solid transparent;padding:4px;border-radius:1px;}
QToolButton:checked {background:#29558b;border-color:#4b8bdb}
QDockWidget::title {background:#2e3540;padding:5px;font-weight:bold;}
QLineEdit,QAbstractSpinBox,QComboBox,QPlainTextEdit,QTreeWidget {background:#1c2129;border:1px solid #343b46;border-radius:2px;padding:4px;}
QTreeWidget::item {height:27px;}
QTreeWidget::item:selected {background:#304f77;}
QLineEdit:focus,QAbstractSpinBox:focus {border-color:#529bfb}
QLabel {background:transparent}
QPushButton {border:1px solid #414955;background:#323a46;padding:5px;border-radius:2px}
QPushButton:hover {background:#42526a}
QStatusBar::item {border:0}
QToolTip {color:white;background:#252a32;border:1px solid #4c5868}
"""

CLASSIC = """
QWidget {background:#ecebe8;color:#20232a;font:12px 'Segoe UI','DejaVu Sans';selection-background-color:#386ea8;selection-color:white}
QMenuBar::item {padding:4px 8px}
QMenu::item {padding:5px 24px}
QMenuBar::item:selected,QMenu::item:selected,QToolButton:hover {background:#c6ddf4}
QToolBar {border:0px;spacing:1px;padding:2px}
QToolBar::separator {background:#a6a6a4;width:1px;height:1px;margin:4px}
QToolButton,QPushButton {border:1px solid #ababab;border-top-color:#ffffff;border-left-color:#ffffff;background:#e4e3df;padding:3px}
QToolButton:checked {background:#bed7ef;border:1px solid #427cb1}
QDockWidget::title {background:#d8d8d5;padding:4px;font-weight:bold}
QLineEdit,QAbstractSpinBox,QComboBox,QPlainTextEdit,QTreeWidget {background:#fff;border:1px solid #989996;padding:3px}
QTreeWidget::item {height:21px}
QTreeWidget::item:selected {background:#386ea8;color:white}
QMainWindow::separator,QSplitter::handle {background:#cdcecd;width:4px;height:4px}
QLabel {background:transparent}
QStatusBar::item {border:1px solid #bbb}
"""
