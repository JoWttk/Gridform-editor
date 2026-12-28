"""Run only under Blender's bundled Python."""

import sys

import bpy

source, destination = sys.argv[sys.argv.index("--") + 1 :]
bpy.ops.wm.read_factory_settings(use_empty=True)
if "FINISHED" not in bpy.ops.import_scene.fbx(filepath=source):
    raise RuntimeError("Could not read temporary FBX")
if not any(o.type == "MESH" for o in bpy.context.scene.objects):
    raise RuntimeError("No mesh imported")
result = bpy.ops.export_scene.fbx(
    filepath=destination,
    object_types={"MESH"},
    bake_anim=False,
    add_leaf_bones=False,
    axis_forward="-Z",
    axis_up="Y",
    apply_unit_scale=True,
    apply_scale_options="FBX_SCALE_NONE",
)
if "FINISHED" not in result:
    raise RuntimeError("Blender export failed")
