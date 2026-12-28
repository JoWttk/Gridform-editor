from functools import lru_cache

import numpy as np

from gridform.core.polygons import edges, triangles, world

VS = """#version 330
uniform mat4 vp;
in vec3 point,shade,bary;
in float selected;
out vec3 tint,bc;
flat out float chosen;
void main(){
 gl_Position=vp*vec4(point,1);
 tint=shade;bc=bary;chosen=selected;
}"""
FS = """#version 330
in vec3 tint,bc;
flat in float chosen;
out vec4 pixel;
void main(){
 vec3 dist=bc/max(fwidth(bc),vec3(.000001));
 float edge=min(min(dist.x,dist.y),dist.z);
 vec3 border=mix(vec3(.13,.15,.19),vec3(1.,.61,.19),chosen);
 pixel=vec4(mix(border,tint,smoothstep(.05,.85+chosen,edge)),1.);
}"""


@lru_cache(512)
def batch(b, selected):
    tri, _ = triangles(b)
    p = world(b)[tri]
    normals = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
    shade = (
        (0.67 + 0.3 * (normals @ np.array([0.46, 0.84, 0.27])))[:, None]
        * np.array(list(bytes.fromhex(b.color[1:])))
        / 255
    )
    borders = set(edges(b))
    coords = np.tile(np.eye(3), (len(p), 1, 1))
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
        )
    ).astype("f4")


class PolygonBatch:
    def __init__(self, ctx):
        self.program = ctx.program(vertex_shader=VS, fragment_shader=FS)
        self.buffer = ctx.buffer(reserve=120, dynamic=True)
        self.array = ctx.vertex_array(
            self.program,
            [(self.buffer, "3f 3f 3f 1f", "point", "shade", "bary", "selected")],
        )
        self.count = 0

    def update(self, state):
        rows = [
            batch(b, b.id in state.selected)
            for b in state.blocks
            if b.visible and b.vertices
        ]
        self.count = 0
        if rows:
            data = np.concatenate(rows)
            if data.nbytes > self.buffer.size:
                self.buffer.orphan(data.nbytes * 2)
            self.buffer.write(data)
            self.count = len(data)

    def draw(self, vp):
        if self.count:
            self.program["vp"].write(vp.T.astype("f4").tobytes())
            self.array.render(vertices=self.count)

    def release(self):
        for obj in (self.array, self.buffer, self.program):
            obj.release()
