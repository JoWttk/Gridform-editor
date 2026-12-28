import tempfile
import unittest
from pathlib import Path

from gridform.core.scene import Block, State
from gridform.exporters.fbx import export_fbx


class ExportTests(unittest.TestCase):
    def test_scope(self):
        s = State(
            (
                Block("Hidden", (0, 0, 0), (2, 2, 2), visible=False),
                Block("Other", (0, 0, 0), (1, 1, 1)),
            )
        ).add(Block("Chão", (3, 4, 5), (4, 4, 1)))
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "model.fbx"
            self.assertEqual(export_fbx(path, s, selected=True), 1)
            data = path.read_bytes()
            self.assertTrue(data.startswith(b"Kaydara FBX Binary"))
            self.assertIn("Chão".encode(), data)
            self.assertNotIn(b"Hidden", data)
            self.assertNotIn(b"Other", data)
            self.assertEqual(export_fbx(path, s), 2)
            self.assertIn(b"Other", path.read_bytes())

    def test_empty_keeps_original(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "model.fbx"
            path.write_bytes(b"original")
            with self.assertRaises(ValueError):
                export_fbx(path, State())
            self.assertEqual(path.read_bytes(), b"original")

    def test_footer_alignment(self):
        from gridform.exporters.fbx import binary, validate_fbx

        for i in range(1, 18):
            data = binary([Block("Brush" + "a" * i, (0, 0, 0), (4, 4, 4))], 1)
            self.assertIn(b"CreationTimeStamp", data)
            self.assertIn(b"Edges", data)
            self.assertEqual((len(data) - 140) % 16, 0)
            validate_fbx(data)
            with self.assertRaises(ValueError):
                validate_fbx(data[:-1])

    def test_gltf(self):
        import base64
        import json

        from gridform.exporters.gltf import export_gltf

        s = (
            State()
            .add(Block("One", (0, 0, 0), (4, 4, 4)))
            .add(Block("Two", (2, 3, 4), (1, 1, 1)))
        )
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "two.gltf"
            self.assertEqual(export_gltf(path, s, True, 2), 1)
            d = json.loads(path.read_bytes())
            self.assertEqual(d["nodes"][0]["translation"], [4, 6, 8])
            self.assertEqual(d["accessors"][0]["count"], 36)
            buf = d["buffers"][0]
            self.assertEqual(
                len(base64.b64decode(buf["uri"].split(",")[1])), buf["byteLength"]
            )
            for view in d["bufferViews"]:
                self.assertEqual(view["byteOffset"] % 4, 0)
                self.assertLessEqual(
                    view["byteOffset"] + view["byteLength"], buf["byteLength"]
                )
