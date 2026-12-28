import tempfile
import unittest
from pathlib import Path

import numpy as np

from gridform.core.scene import Block, History, State, load, replace, save
from gridform.core.spatial import Camera, ground, pick
from gridform.rendering.renderer import Renderer, gl


class Core(unittest.TestCase):
    def setUp(self):
        self.box = Block("A", (0, 0, 0), (8, 2, 1), (0, 90, 0))
        self.s = State().add(self.box)

    def test_rays(self):
        z = np.array([0, 0, -1])
        for x, hit in [(0, self.box), (2, None)]:
            self.assertEqual(pick(self.s.blocks, np.array([x, 0, 8]), z), hit)
        front = Block("B", (0, 0, 6), (1, 1, 1))
        self.assertEqual(pick(self.s.add(front).blocks, np.array([0, 0, 8]), z), front)
        self.assertEqual(
            pick(
                self.s.add(replace(front, visible=False)).blocks, np.array([0, 0, 8]), z
            ),
            self.box,
        )

    def test_commands(self):
        h = History(self.s)
        h.commit("Duplicate", self.s.duplicate(2))
        self.assertEqual(len(h.state.blocks), 2)
        self.assertNotEqual(h.state.blocks[1].id, self.box.id)
        h.undo()
        self.assertEqual(h.state, self.s)
        h.redo()
        h.commit("Delete", h.state.remove())
        self.assertEqual(h.state.blocks, self.s.blocks)
        h.undo()
        h.commit("Color", h.state.map_selected(lambda b: replace(b, name="New")))
        self.assertFalse(h.future)

    def test_grid(self):
        np.testing.assert_allclose(
            ground(np.array([1.1, 10, 3.7]), np.array([0, -1, 0]), 2, 2), [2, 2, 4]
        )
        self.assertIsNone(ground(np.ones(3), np.ones(3), 0, 1))

    def test_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.gridform"
            save(path, self.s, Camera().data(), 0.125, False)
            state, c, step, snap = load(path)
            self.assertEqual(
                (state.blocks, c, step, snap),
                (self.s.blocks, Camera().data(), 0.125, False),
            )
            path.write_text(path.read_text().replace('"version": 2', '"version": 8'))
            with self.assertRaises(ValueError):
                load(path)
            with self.assertRaises(ValueError):
                replace(self.box, size=(-1, 1, 1))

    def test_camera(self):
        camera = Camera()
        camera.focus(self.s.blocks)
        self.assertEqual(
            pick(self.s.blocks, camera.eye, camera.ray(320, 240, 640, 480)), self.box
        )

    def test_gpu(self):
        import sys

        ctx = gl.create_standalone_context(
            **({"backend": "egl"} if sys.platform == "linux" else {})
        )
        r = Renderer(ctx)
        f = ctx.simple_framebuffer((640, 480))
        images = []
        for state in (State(), self.s, State(self.s.blocks)):
            r.draw(f, Camera(), state, 1, 0)
            images.append(f.read())
        self.assertEqual(len(set(images)), 3)
        r.draw(f, Camera(), self.s, 1, 0, True)
        self.assertEqual(ctx.error, "GL_NO_ERROR")
        from gridform.core.scene import load

        scene, camera, step, _ = load(
            Path(__file__).resolve().parents[1] / "examples/Foundry.gridform"
        )
        r.draw(f, Camera(**camera), scene, step, 0)
        self.assertGreater(r.polygons.count, 300)
        self.assertEqual(ctx.error, "GL_NO_ERROR")
        r.release()
        f.release()
        ctx.release()
