from pathlib import Path

from PySide6.QtCore import QProcess, Qt
from PySide6.QtWidgets import QProgressDialog

from .language import t


def run_job(parent, program, args, title, message):
    process = QProcess()
    process.setWorkingDirectory(str(Path(__file__).resolve().parents[2]))
    progress = QProgressDialog(t(message), t("Cancel"), 0, 0, parent)
    progress.setWindowTitle(t(title))
    progress.setWindowModality(Qt.WindowModal)
    progress.setMinimumDuration(0)
    process.finished.connect(lambda *_: progress.accept())
    try:
        process.start(str(program), args)
        if not process.waitForStarted(5000):
            raise RuntimeError(process.errorString())
        if process.state() != QProcess.NotRunning:
            progress.exec()
        if progress.wasCanceled() or process.state() != QProcess.NotRunning:
            process.kill()
            process.waitForFinished(3000)
            return False
        if process.exitStatus() != QProcess.NormalExit or process.exitCode() != 0:
            detail = bytes(process.readAllStandardError()).decode("utf8", "replace")[
                -600:
            ]
            raise RuntimeError(t("Model processing failed.") + " " + detail)
        return True
    finally:
        progress.deleteLater()
