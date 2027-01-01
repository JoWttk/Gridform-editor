from collections import defaultdict
from functools import lru_cache

import numpy as np

from gridform.core.polygons import BOX, edges, faces, triangles, world
from gridform.core.spatial import rotation

from .texture_cache import TextureCache
from .visibility import Visibility

VS = """#version 330
uniform mat4 vp;
in vec3 point,shade,bary;
in float selected;
in vec3 coords,weights;
in float brightness;
out vec3 uvw;
flat out vec3 blendWeights;
flat out float lighting;
out vec3 tint,bc;
flat out float chosen;
void main(){
 gl_Position=vp*vec4(point,1);
 uvw=coords;blendWeights=weights;lighting=brightness;
 tint=shade;bc=bary;chosen=selected;
}"""
FS = """#version 330
in vec3 tint,bc;
flat in float chosen;
out vec4 pixel;
uniform sampler2D surface;
uniform bool textured;
uniform bool stretch;
uniform bool tinted;
in vec3 uvw;
flat in vec3 blendWeights;
flat in float lighting;
void main(){
 vec3 dist=bc/max(fwidth(bc),vec3(.000001));
 float edge=min(min(dist.x,dist.y),dist.z);
 vec3 border=mix(vec3(.13,.15,.19),vec3(1.,.61,.19),chosen);
 vec3 result=tint;
 if(textured){
    vec2 size=vec2(textureSize(surface,0));
    vec2 scale=stretch?vec2(1.):vec2(size.y/size.x,1.);
    vec4 s=texture(surface,uvw.zy*scale)*blendWeights.x
          +texture(surface,uvw.xz*scale)*blendWeights.y
          +texture(surface,uvw.xy*scale)*blendWeights.z;
    result=mix(tint,s.rgb*(tinted?tint:vec3(lighting)),s.a);
 }
 pixel=vec4(mix(border,result,smoothstep(.05,.85+chosen,edge)),1.);
}"""


def batch(b, selected):
    # Avoid pinning hundreds of dense meshes from the undo history.
    if len(b.faces) > 2048:
        return make_batch(b, selected)
    return cached_batch(b, selected)


def make_batch(b, selected):
    tri, _ = triangles(b)
    p = world(b)[tri]
    normals = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
    lighting = 0.67 + 0.3 * (normals @ np.array([0.46, 0.84, 0.27]))
    shade = lighting[:, None] * np.array(list(bytes.fromhex(b.color[1:]))) / 255
    local = np.asarray(b.vertices or BOX) + 0.5
    if b.mapping == "repeat":
        local = local * b.size / b.tile
    # Object-local projection keeps the texture attached while moving and rotating.
    weights = abs(normals @ rotation(b.rot)) ** 8
    weights /= np.maximum(weights.sum(1, keepdims=True), 1e-12)
    coords = np.tile(np.eye(3), (len(p), 1, 1))
    if len(tri) != len(faces(b)):
        borders = set(edges(b))
        for i, f in enumerate(tri):
            for j in range(3):
                if tuple(sorted((f[j - 1], f[j - 2]))) not in borders:
                    coords[i, :, j] = 1
    return np.column_stack(
        (
            p.reshape(-1, 3),
            shade.repeat(3, axis=0),
            coords.reshape(-1, 3),
            np.full(len(p) * 3, selected),
            local[tri].reshape(-1, 3),
            weights.repeat(3, axis=0),
            lighting.repeat(3),
        )
    ).astype("f4")


cached_batch = lru_cache(512)(make_batch)


class PolygonBatch:
    def __init__(self, ctx, catalog):
        self.cache = TextureCache(ctx, catalog)
        self.groups = []
        self.program = ctx.program(vertex_shader=VS, fragment_shader=FS)
        self.buffer = ctx.buffer(reserve=120, dynamic=True)
        self.array = ctx.vertex_array(
            self.program,
            [
                (
                    self.buffer,
                    "3f 3f 3f 1f 3f 3f 1f",
                    "point",
                    "shade",
                    "bary",
                    "selected",
                    "coords",
                    "weights",
                    "brightness",
                )
            ],
        )
        self.count = 0
        self.slots = []
        self.visibility = None

    def update(self, state):
        # Reuse the vertex ranges of unchanged meshes. Changing materials,
        # visibility or topology can shift ranges and requires a new layout.
        entries = [
            (b, b.id in state.selected)
            for b in state.blocks
            if b.visible and (b.vertices or b.texture)
        ]
        if len(entries) == len(self.slots):
            changed = []
            for (b, sel), (old, was, offset, length) in zip(entries, self.slots):
                if b is old and sel == was:
                    continue
                if (b.texture, b.mapping, b.tint) != (
                    old.texture,
                    old.mapping,
                    old.tint,
                ):
                    break
                if len(changed) >= 128:
                    break
                data = batch(b, sel)
                if data.nbytes != length:
                    break
                changed.append((data, offset))
            else:
                for data, offset in changed:
                    self.buffer.write(data, offset=offset)
                    if self.visibility is not None:
                        self.visibility.extend(offset // data.strides[0], data)
                if changed:
                    self.slots = [
                        (b, sel, slot[2], slot[3])
                        for (b, sel), slot in zip(entries, self.slots)
                    ]
                return
        self.rebuild(entries)

    def rebuild(self, entries):
        groups = defaultdict(list)
        for i, (b, sel) in enumerate(entries):
            groups[(b.texture, b.mapping, b.tint)].append(i)
        self.slots = [None] * len(entries)
        self.groups = []
        self.count = 0
        offset = 0
        chunks = []
        for key, indices in groups.items():
            start = self.count
            for i in indices:
                b, sel = entries[i]
                data = batch(b, sel)
                self.slots[i] = (b, sel, offset, data.nbytes)
                offset += data.nbytes
                self.count += len(data)
                chunks.append(data)
            self.groups.append((key, start, self.count - start))
        self.visibility = None
        if chunks:
            data = np.concatenate(chunks)
            if len(data) >= 30000:
                self.visibility = Visibility(data)
            if data.nbytes > self.buffer.size:
                self.buffer.orphan(data.nbytes * 2)
            self.buffer.write(data)

    def draw(self, vp):
        self.cache.retain({key[0] for key, _, _ in self.groups})
        if not self.count:
            return
        self.program["vp"].write(vp.T.astype("f4").tobytes())
        self.program["surface"].value = 0
        mask = self.visibility.visible(vp) if self.visibility is not None else None
        for (key, mapping, tinted), first, n in self.groups:
            spans = (
                list(self.visibility.ranges(mask, first, n))
                if mask is not None
                else [(first, n)]
            )
            if not spans:
                continue
            tex = self.cache.get(key)
            stretch = mapping == "stretch"
            self.program["textured"].value = tex is not None
            self.program["stretch"].value = stretch
            self.program["tinted"].value = tinted
            if tex is not None:
                tex.repeat_x = tex.repeat_y = not stretch
                tex.use(0)
            for start, count in spans:
                self.array.render(vertices=count, first=start)

    def release(self):
        self.cache.release()
        for obj in (self.array, self.buffer, self.program):
            obj.release()
