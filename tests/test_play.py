import unittest
from pathlib import Path

import numpy as np

from gridform.core.play import Player, custom, mannequin
from gridform.core.polygons import world
from gridform.core.scene import Block, State
from gridform.core.spatial import Camera
from gridform.importers.models import read_model
from gridform.rendering.renderer import Renderer, gl

floor = Block("base", (0, -0.5, 0), (50, 1, 50))


def player(*blocks):
    return Player(State((floor, *blocks), (floor.id,)), Camera(yaw=0, pitch=0))


class PlayTests(unittest.TestCase):
    def test_slow_frame(self):
        p = player()
        before = p.pos.copy()
        p.tick(0.15, 0, 1, False, False)
        self.assertAlmostEqual(np.linalg.norm(p.pos - before), 2.4)

    def test_jump_and_landing(self):
        p = player()
        p.tick(0.016, 0, 0, True, False)
        self.assertGreater(p.pos[1], 0)
        for i in range(45):
            p.tick(0.016, 0, 0, False, False)
        self.assertTrue(p.grounded)
        self.assertAlmostEqual(p.pos[1], 0)
        p = player(Block("roof", (0, 6.5, 0), (8, 1, 8)))
        p.tick(0.08, 0, 0, True, False)
        self.assertLessEqual(p.pos[1], 1)

    def test_walls_and_steps(self):
        p = player(Block("wall", (0, 4, -5), (20, 8, 0.01)))
        for i in range(30):
            p.tick(0.02, 0, 1, False, False)
        self.assertAlmostEqual(p.pos[2], -4.1, delta=0.18)
        p = player(Block("curb", (0, 0.35, -5), (6, 0.7, 4)))
        for i in range(12):
            p.tick(0.02, 0, 1, False, False)
        self.assertAlmostEqual(p.pos[1], 0.7)

    def test_drop(self):
        p = player()
        for i in range(200):
            p.tick(0.02, 0, 1 if i < 90 else 0, False, True)
        np.testing.assert_allclose(p.pos, p.spawn)

    def test_camera(self):
        p = player(Block("wall", (0, 4, 5), (20, 8, 1)))
        self.assertIsNone(p.cameras(0)[1])
        self.assertLess(p.cameras(1)[0].eye[2], 4.5)
        p.distance = 0.5
        self.assertIsNone(p.cameras(2)[1])
        p.distance = 10
        p.yaw = 40
        p.tick(0.01, 1, 0, False, True)
        cam, local = p.cameras(2)
        self.assertAlmostEqual(local.yaw, -90)

    def test_custom(self):
        for ext in ("fbx", "gltf"):
            items = read_model(Path("examples/TestCube." + ext))
            rig = custom(items, 6, 180)
            points = np.concatenate([world(b) for b in rig.blocks])
            self.assertAlmostEqual(points[:, 1].min(), 0)
            self.assertAlmostEqual(points[:, 1].max(), 6)

    def test_avatar_overlay(self):
        try:
            ctx = gl.create_standalone_context(backend="egl")
        except Exception as exc:
            self.skipTest(str(exc))
        self.addCleanup(ctx.release)
        f = ctx.simple_framebuffer((320, 200))
        self.addCleanup(f.release)
        a, b = Renderer(ctx), Renderer(ctx)
        self.addCleanup(a.release)
        self.addCleanup(b.release)
        cam, local = player().cameras(1)
        a.draw(f, cam, State((floor,)), 1, -1)
        base = np.frombuffer(f.read(), np.uint8).reshape(200, 320, 3)
        b.draw(f, local, mannequin(), 1, 0, overlay=True)
        result = np.frombuffer(f.read(), np.uint8).reshape(200, 320, 3)
        self.assertTrue(np.all(base[:, :65] == result[:, :65]))
        self.assertGreater(np.count_nonzero(base != result), 1000)
        self.assertEqual(ctx.error, "GL_NO_ERROR")

    def test_ramp_and_stairs(self):
        from dataclasses import replace

        from gridform.core.polygons import primitive

        for shape in ("Wedge", "Stairs"):
            p = player(
                replace(primitive(shape, 8, shape), pos=(8, 2, 0), size=(10, 4, 6))
            )
            for _ in range(44):
                p.tick(0.016, 1, 0, False, True)
            self.assertGreater(p.pos[1], 3.5)
            self.assertTrue(p.grounded)

    def test_empty_map(self):
        p = Player(State(), Camera(), 3)
        self.assertAlmostEqual(p.pos[1], 3)
        p.tick(0.016, 0, 1, False, False)
        self.assertTrue(p.grounded)
