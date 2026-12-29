# Gridform roadmap

## Phase 1 — Implemented, awaiting native Windows verification

- [x] Modular desktop application, dark theme, dockable panels, persistent layout.
- [x] Perspective, free flight, pan, grid, axes, wireframe and instanced boxes.
- [x] Oriented box picking, multi-selection, drawing preview, move, rotate, resize, numerical edits and grid snapping.
- [x] Flat searchable scene hierarchy, names, colors, visibility, duplicate, delete.
- [x] Command history, versioned projects, atomic writes, recovery and diagnostics.
- [x] Windows offline dependency set, launcher, sample project and automated tests.
- [ ] Run run.bat on a clean Windows 10/11 x64 machine. Check resizing, DPI, mouse capture, native GL composition, opening Courtyard, editing, save/reopen and recovery after forced termination.
- [ ] Benchmark 1k and 10k brushes on RX 550. Track frame time, selection latency and hierarchy refresh separately.

## Phase 2 — Level design

- [x] Static rig playtest, camera modes and dockable reference viewer.

- [x] Selection groups and direct member selection.
- [x] Length preferences and grid steps in seven units.
- [x] Persistent numeric preference for viewport fly speed.

- [x] Share one scene across top, front, side and perspective cameras. Add viewport maximize, orthographic drawing and marquee selection.
- [x] Choose between the four-view workspace and the perspective-only viewport in Preferences.
- [x] Keep transform tools visible when restoring the four-view workspace layout.
- [x] Add nine shapes, shared polygon projections, component editing, auto-weld, clip, CSG, convex hollow and bevel, inset and extrusion.
- [ ] Extend mesh validation to self-intersections, improve non-planar face editing, support concave bevels, subdivide, alignment, array and mirror.
- [ ] Add editable stairs, arches and remaining architectural generators, measurement, surface/vertex snapping, folders, locks, layers and clipboard.

## Phase 3 — Materials and interchange

- [x] Single-file glTF export with embedded mesh data, normals, UVs and basic materials.
- [x] Static import for OBJ, FBX, glTF, GLB, PLY, STL and DAE with scale, axis and placement options.
- [x] Live preferences for English, Brazilian Portuguese and Spanish.
- [x] User confirmed glTF import into Roblox Studio.
- [x] Native FBX material field fix and optional Blender export path.
- [ ] Verify both new FBX variants in Studio on Windows. The earlier native FBX failed there.

- [x] Local texture gallery, image import, RGB, repeat, stretch and tint.
- [ ] Per-face assignments, UV tools and embedded texture storage.
- [ ] Prioritize OBJ/MTL, GLB and RBXMX, and retain single-file glTF. Test studs, axis conversion, grouping, selected objects, collisions and SpawnLocations. Export custom meshes separately without fabricated asset IDs.

## Phase 4 — Advanced workflows

- [ ] Add FPS play mode, R6 scale, collision, navigation analysis, spawns, lighting, prefabs and shared instances.
- [x] Static FBX 7400 export, all visible or selected, native Python and NumPy implementation without an SDK dependency. Blender round trip checked.
- [ ] Verify FBX scale in Studio on Windows and investigate binary RBXM interoperability.
- [ ] Profile culling, spatial indices, asynchronous jobs and partial GPU updates.

## Phase 5 — Distribution

- [ ] Custom shortcuts, Lua plugin API, packaging with PyInstaller, installer, dependency license review, signing and clean machine tests.
