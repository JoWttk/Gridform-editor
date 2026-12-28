# Gridform contributor context

Build a native multilingual (English, Brazilian Portuguese, Spanish) tactical FPS map editor. The owner uses Windows x64, an RX 550 with 4 GB VRAM and 16 GB RAM. Keep studs, Y-up, switchable classic and dark gray panels and compact controls. Preserve the existing phase 1 workflow and all working functionality.

Read ROADMAP.md and ARCHITECTURE.md before changes. Run python -m unittest discover -v at the project root and smoke-test native OpenGL separately. Maintain atomic saves, backward-compatible fixtures, one command per gesture and camera shortcut priority. Keep UI code out of core. Avoid inactive feature placeholders and dependencies for later phases. Update the roadmap and changelog after verified changes. Never invent Roblox mesh IDs or require Blender for core construction. Keep local .venv, caches and logs out of releases. The wheels directory is the offline Windows CPython 3.12 and 3.13 x64 dependency set.

The four-view workspace lives in gridform/ui/ortho.py. All projections share the same history and transient preview. Orthographic zoom and pan are local to each view. Keep Y up and preserve v1 import and v2 polygon round trips.
