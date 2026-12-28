import tempfile
import unittest
from pathlib import Path

import numpy as np

from gridform.core.polygons import world
from gridform.core.scene import State, load, save
from gridform.core.spatial import Camera
from gridform.importers.models import read_model

EX = Path(__file__).resolve().parents[1] / "examples"


class ImportTests(unittest.TestCase):
    def test_external_cube(self):
        for fmt in ("fbx", "glb", "obj", "stl", "ply"):
            with self.subTest(fmt=fmt):
                items = read_model(
                    EX / "import" / ("example." + fmt), z_up=fmt in ("stl", "ply")
                )
                self.assertEqual(len(items), 1)
                b = items[0]
                self.assertEqual((len(b.vertices), len(b.faces)), (8, 12))
                np.testing.assert_allclose(b.size, (4, 4, 4), atol=0.001)
                np.testing.assert_allclose(b.pos, (1, 3, -2), atol=0.001)

    def test_dae(self):
        b = read_model(EX / "import" / "example.dae")[0]
        self.assertEqual(len(b.faces), 2)
        self.assertAlmostEqual(b.size[0], 8)

    def test_gltf_fbx_geometry_colors(self):
        expected = load(EX / "Foundry.gridform")[0]
        for fmt in ("fbx", "gltf"):
            items = read_model(EX / ("Foundry." + fmt))
            self.assertEqual(len(items), 18)
            for b in items:
                src = next(x for x in expected.blocks if x.name == b.name)
                self.assertEqual(b.color, src.color)
                np.testing.assert_allclose(src.pos, b.pos, atol=0.001)
                np.testing.assert_allclose(src.size, b.size, atol=0.001)

    def test_center_scale_roundtrip(self):
        items = read_model(EX / "Foundry.gltf", scale=0.5, place=True, level=9)
        points = np.vstack([world(b) for b in items])
        self.assertAlmostEqual(points.min(0)[1], 9)
        self.assertAlmostEqual(np.ptp(points[:, 0]), 17)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.gridform"
            save(path, State().add(*items), Camera().data(), 1, True)
            self.assertEqual(load(path)[0].blocks, tuple(items))

    def test_invalid(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bad.obj"
            path.write_text("not a mesh")
            with self.assertRaises(Exception):
                read_model(path)
