import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from PySide6.QtCore import QLockFile, QTimer
from PySide6.QtGui import QSurfaceFormat
from PySide6.QtWidgets import QApplication

from gridform.ui.style import STYLE
from gridform.ui.window import Editor


def main() -> int:
    fmt = QSurfaceFormat()
    fmt.setVersion(3, 3)
    fmt.setProfile(QSurfaceFormat.CoreProfile)
    fmt.setDepthBufferSize(24)
    fmt.setStencilBufferSize(8)
    QSurfaceFormat.setDefaultFormat(fmt)
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    root = Path.home() / ".gridform"
    root.mkdir(exist_ok=True)
    lock = QLockFile(str(root / "session.lock"))
    if not lock.tryLock(100):
        from PySide6.QtWidgets import QMessageBox

        QMessageBox.information(
            None,
            "Gridform",
            "Gridform is already running. Close the other window first.",
        )
        return 1
    logging.basicConfig(
        level=logging.INFO,
        handlers=[
            RotatingFileHandler(
                root / "editor.log", maxBytes=1000000, backupCount=2, encoding="utf8"
            )
        ],
    )
    window = Editor(root)
    window.show()
    window.view.setFocus()
    QTimer.singleShot(0, window.recover)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
