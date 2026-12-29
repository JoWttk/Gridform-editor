import logging

import moderngl as gl

from gridform.core.textures import image_at


class TextureCache:
    def __init__(self, ctx, catalog):
        self.ctx = ctx
        self.catalog = catalog
        self.revision = -1
        self.entries = {}

    def release(self):
        for tex in self.entries.values():
            if tex is not None:
                tex.release()
        self.entries.clear()

    def retain(self, active):
        if self.revision != self.catalog.revision:
            self.release()
            self.revision = self.catalog.revision
        for key in self.entries.keys() - active:
            tex = self.entries.pop(key)
            if tex is not None:
                tex.release()

    def get(self, key):
        if not key or key not in self.catalog.files:
            return None
        if key not in self.entries:
            tex = None
            try:
                image = image_at(self.catalog.files[key][0]).mirrored()
                tex = self.ctx.texture(
                    (image.width(), image.height()), 4, image.constBits(), alignment=1
                )
                tex.build_mipmaps()
                tex.filter = (gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR)
                tex.anisotropy = (
                    min(8.0, self.ctx.max_anisotropy)
                    if self.ctx.max_anisotropy >= 1
                    else 1.0
                )
            except Exception:
                logging.exception("Could not load texture %s", key)
                if tex:
                    tex.release()
                tex = None
            self.entries[key] = tex
        return self.entries[key]
