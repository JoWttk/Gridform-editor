import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from gridform.core.polygons import (
    SHAPES,
    face_edit,
    faces,
    move_component,
    primitive,
    triangles,
    world,
)
from gridform.core.scene import Block, State, load, save
from gridform.core.solids import bevel, clip, combine, hollow, solid
from gridform.core.spatial import Camera, pick


class Geometry(unittest.TestCase):
    def setUp(self):
        self.b = Block("Box", (0, 0, 0), (4, 4, 4))

    def test_primitives(self):
        for kind in SHAPES:
            for count in (3, 8, 13, 24):
                obj = primitive(kind, count, kind)
                self.assertGreater(len(triangles(obj)[0]), 0)
                if kind != "Plane":
                    self.assertGreater(solid(obj).volume(), 0)

    def test_plane_extrusion(self):
        p = primitive("Plane", 6, "floor")
        self.assertAlmostEqual(solid(face_edit(p, 0, "Extrude", 3)).volume(), 3)

    def test_cap(self):
        inset = face_edit(self.b, 1, "Inset", 0.25)
        result = face_edit(inset, len(faces(inset)) - 1, "Extrude", 2)
        self.assertAlmostEqual(solid(result).volume(), 82)

    def test_ramp(self):
        b = move_component(self.b, [3, 7], [0, -4, 0])
        self.assertEqual(len(world(b)), 6)
        self.assertAlmostEqual(solid(b).volume(), 32)
        self.assertIsNone(pick((b,), np.array([-1, 1, 8]), np.array([0.0, 0, -1])))

    def test_split(self):
        parts = clip(State().add(self.b), [0, 1], np.array([-2, -2]), np.array([2, 2]))
        self.assertEqual(len(parts.blocks), 2)
        self.assertAlmostEqual(sum(solid(b).volume() for b in parts.blocks), 64)

    def test_booleans(self):
        s = State().add(self.b, Block("Cutter", (2, 0, 0), (4, 4, 4)))
        for op, volume in [("Union", 96), ("Intersection", 32), ("Carve", 32)]:
            self.assertAlmostEqual(solid(combine(s, op).blocks[0]).volume(), volume)

    def test_bevel_hollow(self):
        self.assertAlmostEqual(solid(hollow(self.b, 0.5)).volume(), 37)
        self.assertLess(
            solid(bevel(self.b, 0.15)).volume(),
            solid(bevel(self.b, 0.15, (0, 1))).volume(),
        )
        with self.assertRaises(ValueError):
            hollow(self.b, 3)

    def test_roundtrip(self):
        s = State().add(*[primitive(k, 8, k) for k in SHAPES], hollow(self.b, 0.4))
        with TemporaryDirectory() as root:
            p = Path(root) / "test.gridform"
            save(p, s, Camera().data(), 1, True)
            self.assertEqual(load(p)[0].blocks, s.blocks)
        self.assertEqual(
            len(
                load(
                    Path(__file__).resolve().parents[1] / "examples/Courtyard.gridform"
                )[0].blocks
            ),
            39,
        )

    def test_component_transform(self):
        import numpy as np

        from gridform.core.polygons import faces, normal, transform_component, world
        from gridform.core.scene import Block

        b = Block("A", (5, 7, 4), (4, 4, 4), (12, 9, 8))
        a = world(b)
        for ids in [list(faces(b)[0]), list(faces(b)[0][:2]), [0, 2, 5]]:
            p = a[ids]
            center = p.mean(0)
            fixed = list(set(range(8)) - set(ids))
            for op, axis, value in [("Rotate", 1, 15), ("Scale", None, 1.1)]:
                out = transform_component(b, ids, op, axis, value)
                q = world(out)[ids]
                np.testing.assert_allclose(world(out)[fixed], a[fixed], atol=1e-8)
                np.testing.assert_allclose(q.mean(0), center, atol=1e-8)
                np.testing.assert_allclose(
                    np.linalg.norm(q - center, axis=1),
                    np.linalg.norm(p - center, axis=1)
                    * (1 if op == "Rotate" else value),
                )
        ids = list(faces(b)[0])
        q = world(transform_component(b, ids, "Rotate", None, 20))[ids]
        np.testing.assert_allclose(normal(q), normal(a[ids]))
        with self.assertRaises(ValueError):
            transform_component(b, [0], "Rotate", 1, 15)
