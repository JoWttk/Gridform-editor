# Changelog

## 0.6.5

- Embed a shared RGB palette in glTF exports by default. Keep projected UVs and material factors available in standard mode.
- Recover RGB values from Gridform palette materials on import. Add a five-color test scene.

## 0.6.4

- Keep the active face, edge or vertex selection when switching between move, rotation and scale.
- Rotate or scale components around their centroid in the camera and orthographic views.
- Enter precise angles with Ctrl+T, including rotation around the selected face normal.

## 0.6.3

- Cache orthographic layers separately for the selection and the rest of the map.
- Filter picking candidates by projected bounds and skip off-screen component markers.
- Reuse hierarchy rows and icons when transforms change.
- Update changed GPU buffer ranges and cull off-screen triangle chunks in large polygon batches.
- Reduce mesh processing during the import preview and serialize immutable project data directly.

## 0.6.2

- Limit wheel speed changes to the current flight. Shift accelerates while held. Ctrl+Home restores the default speed.
- Maintain playtest movement during frame times up to 200 ms.
- Compare scene bounds with an R6 and scale uniformly from a detected rig, known measurement or unit.
- Add 12 editable primitives and a separate always-on-top reference window.

- Keep the transform toolbar visible when restoring a saved window layout.
- Set and persist viewport fly speed from Preferences.
- Choose four-view or perspective-only viewport appearance in Preferences.

## 0.6.1 — Selection groups

- Group and ungroup from Object, with Ctrl+G and Ctrl+Shift+G. Alt-click isolates a member.
- Collapsible groups in the hierarchy, shared rotation pivot and independent duplicates.
- Version 4 stores group identifiers. Ungrouped maps still save as version 3.

## 0.6.0 — Playtest and reference panel

- F5 starts a separate session with a six-part mannequin or imported static model, movement, jump, respawn and three camera modes.
- Dockable reference viewer with local image loading, zoom, pan and fit.
- No scene format or dependency changes.

## 0.5.0 — RGB and textures

- RGB, HEX and color picker with multiple selection and undo.
- Searchable local textures, live updates, repeat height, stretch and tint. Four original samples and a Surfaces project.
- Project format 3. Base colors remain independent of the local preview images.

## 0.4.1 — Length preferences

- Persistent units for metric, imperial, Roblox and Hammer editing. All geometry and export coordinates remain in studs.
- Added unit-aware grid steps and dimension inputs, with 46 passing offscreen tests.

## 0.4.0 — Model import and language preferences

- Added File > Import and Ctrl+I with an isolated Assimp reader and a single undo step. Extended brush colors to RGB.
- Added Edit > Preferences and Ctrl+, for instant language changes and persistence.
- Updated the native FBX MultiLayer field to integer encoding. Assimp now preserves the example colors. Added optional Blender FBX output.
- 43 automated tests passed with Linux offscreen Qt. Windows and Roblox Studio testing remain open.

## 0.3.3 — Studio import compatibility

- Revised FBX timestamps, document metadata, edge indices, empty scopes and footer alignment. Validate header and trailer on export.
- Added single-file glTF 2.0 export and test cubes in both formats.
- 36 tests passed on Linux. The reported Studio error could not be reproduced in the available environment. Re-export existing projects to apply changes.

## 0.3.2 — Explicit FBX destination

- Replaced the two-step save dialog with an editable folder, Qt directory picker, filename, path preview and overwrite confirmation.
- Added file header and size checks, Open folder, Copy path and Last FBX export with legacy log lookup.
- 33 tests passed using Qt offscreen on Linux. Windows shell integration is pending verification.

## 0.3.1 — FBX export

- Added File > Export FBX with visible or selected brushes and scale.
- Included Foundry and Courtyard FBX samples. Checked both with Blender 4.3.2. 31 automated tests pass.

## 0.3.0 — Polygon brushes

- Added Block, Wedge, Cylinder, Sphere, Cone, Prism, Plane, Arch and Stairs to the drawing workflow.
- Added vertex, edge and face editing, inset, extrusion, bevel, hollow, clipping and boolean tools.
- Included Foundry, Manifold3D wheels and format 2 serialization with format 1 import.
- 28 tests pass in the Linux offscreen environment. Native Windows testing remains open.

## 0.2.0 — Four-view workspace

- Added synchronized top, front and side views, live brush previews, edge grips, box selection, zoom, pan, splitters and maximization.
- Added switchable classic and graphite themes and Windows CPython 3.13 x64 offline wheels. Version 1 projects remain compatible.
- 16 tests passed in Linux offscreen mode. Windows native integration still pending.

## 0.1.0 — Phase 1 preview

- Introduced brush construction, editing, navigation, inspector, hierarchy and project recovery.
- Added instanced OpenGL renderer, Windows offline wheels, Courtyard and regression tests.
- Corrected matrix buffer layout, conversion of drag coordinates and grid depth interference found during testing.
- Native Windows validation remains open.
