# Gridform architecture

Python 3.12 is the reference interpreter. main.py owns Qt startup, OpenGL 3.3 core surface settings, per-user storage, a single-session lock and rotating logs.

## Scene and commands

gridform/core/scene.py defines immutable Block and State values. A selection contains stable IDs. Command stores before and after states with structural sharing of unchanged blocks. History keeps 150 entries, invalidates redo on divergent edits and tracks saved content independently of undo depth. Navigation and selection are transient. A drag derives each preview from the committed state and produces one command on release. Escape drops the preview.

Project version 4 adds optional group identifiers, reads versions 1 through 3, saves ungrouped scenes in version 3 and uses UTF-8 JSON and atomic replacement in the destination directory. Fields are version, unit, blocks, camera, grid and snap. Camera includes eye, yaw, pitch and optional brush level and height. Each brush has id, name, pos, size, rot, color, group, texture, mapping, tile, tint, visible, kind, vertices and faces. Mesh coordinates are normalized in local bounds. Empty mesh arrays represent instanced boxes. Faces store polygon loops as vertex indices. Reject incompatible versions before replacing the active scene. Add migrations and fixture tests before changing the schema.

## Coordinates and rendering

Y is up. Distances use studs. Rotations are Rz Ry Rx for column vectors. The camera looks down negative Z at zero yaw and pitch. The same rotation matrices support rendering, transformed bounds and ray intersection in local space. Picking uses vectorized slab tests over visible blocks.

gridform/rendering/renderer.py uses an analytic ground grid as a background pass with depth testing disabled to avoid interference with floors, followed by a polygon batch and an instanced box draw. Immutable transforms and instance records are cached. Changing selection or geometry repacks the instance array. Camera changes reuse it. No continuous redraw while idle. The Qt viewport overlays screen-space controls. Local resize and Euler rotation channels use world-axis screen handles.

## Boundaries

gridform/ui/window.py coordinates documents and Qt actions. panels.py edits through the history boundary. viewport.py owns camera input and temporary previews. Keep mesh algorithms and future exporters independent of Qt. A future Lua bridge should expose immutable scene queries and validated command requests through the editor. Project loading never executes scripts. Defer plugin loading and third-party geometry dependencies until their phases.

The four-view workspace lives in gridform/ui/ortho.py. All projections share the same history and transient preview. Orthographic zoom and pan are local to each view. Keep Y up and retain version 1 import support.

## Polygon editing
core/polygons.py provides profile extrusion, lathe meshes, triangulation, face edits and ray tests. The editor keeps polygon loops until a solid operation returns triangles. core/solids.py uses Manifold3D for boolean operations and plane cuts. Component edits bake world coordinates into fresh axis-aligned local bounds. Geometry changes are immutable commands. rendering/polygon_batch.py shares triangulation with picking and suppresses internal diagonals in shaded mode. ui/components.py manages transient component selection and ui/modeling.py routes geometry commands.

## Static FBX
gridform/exporters/fbx.py writes a binary FBX 7400 node tree using Python and NumPy. It shares the editor triangulation and world coordinates, stores translation on the model and bakes rotation and size into its mesh. One material is shared per color. Output replaces the destination atomically. No external converter, SDK or runtime Blender dependency. Format reference https://code.blender.org/2013/08/fbx-binary-file-format-specification/

## Model import and preferences
The Qt import dialog runs gridform.importers.models under the active interpreter through QProcess. The process traverses Assimp instances, bakes world transforms, compensates for reversed winding and writes a temporary JSON result. A first pass returns transformed bounds per mesh for the R6 preview. importers/sizing.py calculates a shared factor. The second pass applies it to world coordinates before placement. The main process validates Block records and commits the whole import once. Native reader failure does not replace the scene. Imported meshes are static. Editable colors accept six-digit RGB. The editor uses stable English identifiers for actions and geometry and translates their presentation in ui/language.py. The optional Blender path operates on a temporary file and uses the local Blender executable only when explicitly selected.

## Length preferences
core/units.py defines display conversion and grid choices. ui/lengths.py adapts numerical controls at the UI boundary. Projects store the physical grid step as a numeric stud value. The preferred display unit belongs to local settings. Switching units blocks control signals and does not issue a history command.

Viewport fly speed is a local preference stored in QSettings as studs per second, independently of project data. The numeric preference is bounded to the same range as wheel-adjusted camera speed.
Viewport appearance is also local: `four` shows the 3D, top, front and side views, while `3d` shows only the perspective viewport. New settings default to `four`.

TextureCatalog resolves relative keys, with local project overrides. TextureCache owns OpenGL resources. PolygonBatch groups by image, mapping and tint. Repeated coordinates use local dimensions in studs. The GPU adjusts the horizontal scale to the image aspect ratio. Exporters use base colors.
