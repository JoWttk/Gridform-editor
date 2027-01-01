import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PySide6.QtGui import QImage

from gridform.core.scene import Block, State, load, save
from gridform.core.spatial import Camera
from gridform.core.textures import TextureCatalog
from gridform.exporters.gltf import export_gltf
from gridform.rendering.renderer import Renderer, gl


class MaterialTests(unittest.TestCase):
    def setUp(self):
        root = TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.root = Path(root.name)
        self.path = self.root / "walls" / "wide.png"
        self.path.parent.mkdir()
        img = QImage(64, 32, QImage.Format_RGB32)
        img.fill(0xFF0000)
        for y in range(32):
            for x in range(32, 64):
                img.setPixel(x, y, 0x0000FF)
        self.assertTrue(img.save(str(self.path)))
        self.catalog = TextureCatalog(self.root)
        self.wall = Block(
            "wall",
            (0, 0, 0),
            (8, 4, 1),
            color="#00ff00",
            texture="walls/wide.png",
            tile=2,
        )

    def test_catalog(self):
        local = self.root / "map" / "textures"
        (local / "walls").mkdir(parents=True)
        copy = local / "walls" / "wide.png"
        copy.write_bytes(self.path.read_bytes())
        self.catalog.set_project(local.parent / "foo.gridform")
        self.assertEqual(self.catalog.files[self.wall.texture][0], copy)
        self.assertIsNotNone(self.catalog.thumbnail(self.wall.texture))
        copy.unlink()
        self.catalog.scan()
        self.assertEqual(self.catalog.files[self.wall.texture][0], self.path)
        self.assertEqual(self.catalog.add(self.path), self.wall.texture)

    def test_project(self):
        b = replace(self.wall, tint=True, mapping="stretch")
        for key in ["/bad", "../bad", "a/../bad", "C:/bad"]:
            with self.assertRaises(ValueError):
                replace(b, texture=key)
        p = self.root / "demo.gridform"
        save(p, State((b,)), Camera().data(), 1, True)
        self.assertEqual(load(p)[0].blocks, (b,))
        export_gltf(p, State((b,)))
        data = p.read_bytes()
        export_gltf(p, State((replace(b, texture=""),)))
        self.assertEqual(data, p.read_bytes())

    def test_gl(self):
        try:
            ctx = gl.create_standalone_context(backend="egl")
        except Exception as exc:
            self.skipTest(str(exc))
        self.addCleanup(ctx.release)
        f = ctx.simple_framebuffer((256, 256))
        self.addCleanup(f.release)
        r = Renderer(ctx, self.catalog)
        self.addCleanup(r.release)

        def line(b):
            r.draw(f, Camera((0, 0, 10), 0, 0), State((b,)), 1, -3)
            self.assertEqual(ctx.error, "GL_NO_ERROR")
            return np.frombuffer(f.read(), np.uint8).reshape(256, 256, 3)[128]

        def runs(b):
            row = line(b)
            a = row[row.max(1) > 120].argmax(1)
            return a[np.r_[True, a[1:] != a[:-1]]].tolist()

        self.assertEqual(runs(self.wall), [0, 2, 0, 2])
        self.assertEqual(runs(replace(self.wall, mapping="stretch")), [0, 2])
        self.assertLess(line(replace(self.wall, tint=True))[125].max(), 5)
        self.path.unlink()
        self.catalog.scan()
        self.assertGreater(line(self.wall)[125, 1], 140)

    def test_incremental_render(self):
        from gridform.core.polygons import primitive

        try:
            ctx = gl.create_standalone_context(backend="egl")
        except Exception as exc:
            self.skipTest(str(exc))
        self.addCleanup(ctx.release)
        f = ctx.simple_framebuffer((256, 256))
        self.addCleanup(f.release)
        r = Renderer(ctx, self.catalog)
        self.addCleanup(r.release)
        camera = Camera((0, 0, 14), 0, 0)
        box = Block("box", (5, 0, 0), (2, 2, 2))
        mesh = primitive("Cylinder", 12, "mesh")
        walls = tuple(
            replace(self.wall, id=str(i), pos=(500 + i, 0, 0)) for i in range(900)
        )
        base = State((box, mesh, *walls))
        edit = State(
            (
                replace(box, pos=(2, 0, 0)),
                replace(mesh, color="#00ff00"),
                replace(walls[0], pos=(-5, 0, 0)),
                *walls[1:],
            ),
            frozenset(["0", box.id]),
        )
        for state in [base, edit, base, edit, State((box, self.wall)), State(), base]:
            r.draw(f, camera, state, 1, 0)
            image = f.read()
            fresh = Renderer(ctx, self.catalog)
            try:
                fresh.polygons.update(state)
                fresh.polygons.visibility = None
                fresh.draw(f, camera, state, 1, 0)
                self.assertEqual(image == f.read(), True)
                self.assertEqual(ctx.error, "GL_NO_ERROR")
            finally:
                fresh.release()
