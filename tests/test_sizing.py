import unittest
from pathlib import Path

import numpy as np

from gridform.core.play import mannequin
from gridform.core.polygons import world
from gridform.importers.models import read_model
from gridform.importers.sizing import Measurements, default_mode, measure


class ScaleTests(unittest.TestCase):
    def test_map(self):
        file = Path("examples/Foundry.gltf")
        source = Measurements(**read_model(file, probe=True))
        self.assertEqual(default_mode(file, source), "source")
        f = source.factor("reference", index=1, target=7.5)
        items = read_model(file, scale=f)
        self.assertAlmostEqual(np.ptp(world(items[1])[:, 1]), 7.5)
        for b, lo, hi in zip(items, source.lo, source.hi, strict=True):
            np.testing.assert_allclose(world(b).min(0), lo * f, atol=0.00001)
            np.testing.assert_allclose(world(b).max(0), hi * f, atol=0.00001)

    def test_rig(self):
        chunks = [(b.name, world(b) * 100, None, None) for b in mannequin().blocks]
        chunks.append(("map", np.array([[0, -100, 0], [3000, 2500, 900]]), None, None))
        m = Measurements(**measure(chunks))
        self.assertEqual(default_mode(Path("test.fbx"), m), "rig")
        self.assertAlmostEqual(m.factor("rig"), 0.01)
        self.assertAlmostEqual(m.size()[0] * m.factor("rig"), 32)
        self.assertFalse(Measurements(**measure(chunks + chunks)).rig)

    def test_axes(self):
        m = Measurements(["wall"], [[0, 0, 0]], [[4, 0, 20]])
        self.assertIsNone(m.factor("model"))
        self.assertEqual(m.factor("model", True), 0.25)
        self.assertEqual(m.factor("manual", manual=3), 3)
        self.assertAlmostEqual(m.factor("meters") * 0.28, 1)
        self.assertAlmostEqual(m.factor("cm") * 28, 1)
