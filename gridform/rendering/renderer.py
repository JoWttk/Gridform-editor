from functools import lru_cache

import moderngl as gl
import numpy as np

from gridform.core.scene import State
from gridform.core.spatial import Camera, rotation
from gridform.core.textures import TextureCatalog

from .polygon_batch import PolygonBatch

VERTEX = """#version 330
uniform mat4 vp;
in vec3 vertex, normal, tint;
in mat4 model;
in float selected;
out vec3 color;
out vec3 local;
flat out vec3 axis;
flat out float chosen;
void main(){
    gl_Position=vp*model*vec4(vertex,1.);
    vec3 n=normalize(mat3(model)*normal);
    float light=.66+.31*dot(n,normalize(vec3(.55,1.,.32)));
    color=tint*light;
    chosen=selected;
    local=vertex;
    axis=abs(normal);
}"""
FRAGMENT = """#version 330
in vec3 color,local;
flat in vec3 axis;
flat in float chosen;
out vec4 pixel;
void main(){
    vec3 dist=(vec3(.5)-abs(local))/max(fwidth(local),vec3(.00001))+axis*100.;
    float edge=min(min(dist.x,dist.y),dist.z);
    vec3 border=mix(vec3(.12,.15,.19),vec3(1.,.61,.19),chosen);
    pixel=vec4(mix(border,color,smoothstep(.05,.95+chosen,edge)),1.);
}"""
SCREEN = """#version 330
out vec2 uv;
void main(){
    uv=vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.);
    gl_Position=vec4(uv,0.,1.);
}"""
GRID = """#version 330
uniform mat4 inverseVP,vp;
uniform vec3 eye;
uniform float spacing,level;
in vec2 uv;
out vec4 pixel;
float lines(vec2 p,vec2 d){
    vec2 q=abs(fract(p-.5)-.5)/max(d,vec2(.000001));
    return 1.-smoothstep(.05,.95,min(q.x,q.y));
}
void main(){
    vec4 v=inverseVP*vec4(uv,0.,1.);
    vec3 ray=v.xyz/v.w-eye;
    float t=(level-eye.y)/ray.y;
    if(t<=0.)discard;
    vec3 p=eye+t*ray;
    vec4 clip=vp*vec4(p,1.);
    if(clip.w<.05||clip.w>9999.)discard;
    gl_FragDepth=.5+.5*clip.z/clip.w;
    vec2 d=fwidth(p.xz);
    float width=max(d.x,d.y)/spacing;
    float minor=lines(p.xz/spacing,d/spacing)*(1.-smoothstep(.07,.45,width));
    float major=lines(p.xz/(spacing*8.),d/(spacing*8.))*(1.-smoothstep(.7,3.,width));
    vec3 base=vec3(.115,.133,.16);
    vec3 c=base+vec3(.07,.08,.09)*minor+vec3(.09,.10,.11)*major;
    if(abs(p.z)<d.y*.8)c=vec3(.68,.27,.27);
    if(abs(p.x)<d.x*.8)c=vec3(.23,.43,.78);
    pixel=vec4(mix(c,base,smoothstep(60.,700.+spacing*40.,length(p-eye))),1.);
}"""


def cube():
    rows = []
    for k in range(3):
        for sign in (-1, 1):
            n = np.eye(3)[k] * sign
            for a, b in [(-1, -1), (1, -1), (1, 1), (-1, -1), (1, 1), (-1, 1)]:
                rows.append([*(np.roll([sign, a, b], k) * 0.5), *n])
    return np.array(rows, "f4")


@lru_cache(8192)
def instance(b, selected):
    m = np.eye(4)
    m[:3, :3] = rotation(b.rot) * b.size
    m[:3, 3] = b.pos
    return (
        *m.T.flatten(),
        *(n / 255 for n in bytes.fromhex(b.color[1:])),
        float(selected),
    )


class Renderer:
    def __init__(self, ctx: gl.Context, catalog=None):
        self.ctx = ctx
        self.grid = ctx.program(vertex_shader=SCREEN, fragment_shader=GRID)
        self.box = ctx.program(vertex_shader=VERTEX, fragment_shader=FRAGMENT)
        self.quad = ctx.vertex_array(self.grid, [])
        self.mesh = ctx.buffer(cube())
        self.instances = ctx.buffer(reserve=80, dynamic=True)
        self.vao = ctx.vertex_array(
            self.box,
            [
                (self.mesh, "3f 3f", "vertex", "normal"),
                (self.instances, "16f 3f 1f /i", "model", "tint", "selected"),
            ],
        )
        self.last = None
        self.box_rows = []
        self.count = 0
        self.polygons = PolygonBatch(ctx, catalog or TextureCatalog())

    def draw(
        self,
        target,
        camera: Camera,
        state: State,
        step: float,
        level: float,
        wire=False,
        overlay=False,
        show_grid=True,
    ):
        ctx = self.ctx
        target.use()
        w, h = target.size
        ctx.viewport = (0, 0, w, h)
        ctx.enable_only(0)
        ctx.depth_func = "<="
        if not overlay:
            target.clear(0.115, 0.133, 0.16, 1.0)
        vp = camera.matrix(w, h)
        self.grid["inverseVP"].write(np.linalg.inv(vp).T.astype("f4").tobytes())
        self.grid["vp"].write(vp.T.astype("f4").tobytes())
        self.grid["eye"].value = tuple(camera.eye)
        self.grid["spacing"].value = step
        self.grid["level"].value = level
        if not overlay and show_grid:
            self.quad.render(vertices=3)
        ctx.enable(gl.DEPTH_TEST)
        if state is not self.last:
            self.polygons.update(state)
            rows = [
                (b, b.id in state.selected)
                for b in state.blocks
                if b.visible and not b.vertices and not b.texture
            ]
            changes = None
            if len(rows) == self.count:
                changes = [
                    i
                    for i, ((b, sel), (old, was)) in enumerate(zip(rows, self.box_rows))
                    if b is not old or sel != was
                ]
            if changes is not None and len(changes) <= 128:
                for i in changes:
                    self.instances.write(
                        np.asarray(instance(*rows[i]), "f4"), offset=i * 80
                    )
            elif rows:
                data = np.asarray([instance(*row) for row in rows], "f4")
                if self.instances.size < data.nbytes:
                    self.instances.orphan(data.nbytes * 2)
                self.instances.write(data)
            self.box_rows = rows
            self.count = len(rows)
            self.last = state
        ctx.wireframe = wire
        self.polygons.draw(vp)
        ctx.wireframe = False
        if self.count:
            self.box["vp"].write(vp.T.astype("f4").tobytes())
            ctx.wireframe = wire
            self.vao.render(instances=self.count)
            ctx.wireframe = False

    def release(self):
        for obj in (
            self.polygons,
            self.vao,
            self.quad,
            self.instances,
            self.mesh,
            self.grid,
            self.box,
        ):
            obj.release()
