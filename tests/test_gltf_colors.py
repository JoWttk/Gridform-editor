import base64
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PySide6.QtGui import QImage

from gridform.core.scene import Block, State
from gridform.exporters.gltf import export_gltf
from gridform.importers.models import read_model


class ColorTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "colors.gltf"
        self.colors = ["#010203", "#ff0000", "#80ab73", "#0ad8fc", "#010203", "#ffffff"]
        self.scene = State(
            tuple(
                Block(str(i), (i * 2, 0, 0), (1, 1, 1), color=c)
                for i, c in enumerate(self.colors)
            )
            + (Block("hidden", (0, 0, 0), (1, 1, 1), visible=False),)
        )

    def test_palette(self):
        export_gltf(self.path, self.scene)
        doc = json.loads(self.path.read_bytes())
        self.assertEqual(len(doc["images"]), 1)
        self.assertEqual(len(doc["materials"]), 5)
        binary = base64.b64decode(doc["buffers"][0]["uri"].split(",")[1])

        def payload(index):
            view = doc["bufferViews"][index]
            start = view["byteOffset"]
            return binary[start : start + view["byteLength"]]

        image = QImage.fromData(payload(doc["images"][0]["bufferView"]))
        self.assertFalse(image.isNull())
        for mesh, color in zip(doc["meshes"], self.colors, strict=True):
            prim = mesh["primitives"][0]
            mat = doc["materials"][prim["material"]]["pbrMetallicRoughness"]
            self.assertEqual(mat["baseColorTexture"]["index"], 0)
            self.assertEqual(mat["baseColorFactor"], [1] * 4)
            a = doc["accessors"][prim["attributes"]["TEXCOORD_0"]]
            for u, v in np.frombuffer(payload(a["bufferView"]), dtype="<f4").reshape(
                -1, 2
            ):
                self.assertEqual(
                    image.pixelColor(
                        int(u * image.width()), int(v * image.height())
                    ).name(),
                    color,
                )
        self.assertEqual([b.color for b in read_model(self.path)], self.colors)

    def test_standard(self):
        export_gltf(self.path, self.scene, embedded_colors=False)
        doc = json.loads(self.path.read_bytes())
        self.assertNotIn("images", doc)
        self.assertEqual([b.color for b in read_model(self.path)], self.colors)
