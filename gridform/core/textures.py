"""Local texture library. Project files hold relative texture keys only."""

import logging
import os
from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QImage, QImageReader

DEFAULT_FOLDER = Path(__file__).resolve().parents[2] / "textures"
EXTENSIONS = {
    ".png",
    ".jpeg",
    ".jpg",
    ".bmp",
    ".webp",
    ".tif",
    ".tiff",
    ".tga",
    ".gif",
    ".ppm",
    ".pgm",
    ".ico",
    ".avif",
}


def image_at(path, limit=2048):
    reader = QImageReader(str(path))
    reader.setAutoTransform(True)
    size = reader.size()
    if size.isValid() and max(size.width(), size.height()) > limit:
        reader.setScaledSize(size.scaled(QSize(limit, limit), Qt.KeepAspectRatio))
    image = reader.read()
    if image.isNull():
        raise ValueError(reader.errorString())
    if max(image.width(), image.height()) > limit:
        image = image.scaled(limit, limit, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    return image.convertToFormat(QImage.Format_RGBA8888)


class TextureCatalog:
    def __init__(self, folder=DEFAULT_FOLDER):
        self.folder = Path(folder).resolve()
        self.local = None
        self.files = {}
        self.revision = 0
        self.folders = []
        self.thumbs = {}
        self.scan()

    def set_project(self, path):
        self.local = Path(path).resolve().parent / "textures" if path else None
        self.scan()

    def scan(self, force=False):
        result = {}
        self.folders = []
        for root in dict.fromkeys((self.folder, self.local)):
            if not root or not root.is_dir() or root.is_symlink():
                continue
            for base, dirs, files in os.walk(root):
                here = Path(base)
                dirs[:] = [d for d in dirs if not (here / d).is_symlink()]
                self.folders.append(str(here))
                for name in files:
                    p = here / name
                    if p.suffix.lower() not in EXTENSIONS or p.is_symlink():
                        continue
                    try:
                        stat = p.stat()
                        if not p.is_file() or not p.resolve().is_relative_to(root):
                            continue
                        result[p.relative_to(root).as_posix()] = (
                            p,
                            stat.st_mtime_ns,
                            stat.st_size,
                        )
                    except OSError:
                        continue
        changed = force or self.files != result
        if changed:
            self.revision += 1
            self.thumbs = {
                key: v
                for key, v in self.thumbs.items()
                if not force and key in result and result[key] == self.files.get(key)
            }
            self.files = result
        return changed

    def thumbnail(self, key):
        if key not in self.files:
            return None
        if key not in self.thumbs:
            try:
                self.thumbs[key] = image_at(self.files[key][0], 112)
            except (OSError, ValueError):
                logging.warning("Unreadable texture %s", key)
                self.thumbs[key] = None
        return self.thumbs[key]

    def add(self, path):
        path = Path(path).resolve()
        if path.suffix.lower() not in EXTENSIONS:
            raise ValueError("Unsupported image")
        image_at(path, 112)
        for key, (existing, *_) in self.files.items():
            if existing == path:
                return key
        self.folder.mkdir(exist_ok=True, parents=True)
        target = self.folder / path.name
        n = 1
        while target.exists() or target.name in self.files:
            n += 1
            target = self.folder / f"{path.stem}_{n}{path.suffix}"
        with path.open("rb") as source, target.open("xb") as dest:
            import shutil

            shutil.copyfileobj(source, dest)
        self.scan()
        return target.name
