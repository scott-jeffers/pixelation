"""The renderer: every dot is a small lit block of paint, placed and moved on the graphics card."""
import moderngl
import numpy as np

COMMON = """
#version 330
uniform vec2 pic; uniform ivec2 dots; uniform int dot_n; uniform ivec2 cam;
uniform float ang, push, radial, radius, time; uniform vec2 centre;
float h1(ivec2 p,int s){uint x=uint(p.x+400000)*1597334677u^uint(p.y+400000)*3812015801u^uint(s)*2798796415u;
 x^=x>>15;x*=2246822519u;x^=x>>13;x*=3266489917u;x^=x>>16;return float(x)/4294967295.;}
float vn(vec2 p){ivec2 i=ivec2(floor(p));vec2 f=fract(p);f=f*f*(3.-2.*f);
 return mix(mix(h1(i,9),h1(i+ivec2(1,0),9),f.x),mix(h1(i+ivec2(0,1),9),h1(i+ivec2(1,1),9),f.x),f.y);}
vec2 home(ivec2 c){return vec2((float(c.x)+.5)/float(dots.x)-.5,.5-(float(c.y)+.5)/float(dots.y))*pic;}
vec2 heading(){return vec2(cos(ang),sin(ang));}
"""

# Pass 1: decide each dot's color, height, and whether it has landed (1), is in flight (1..2) or is absent (0).
STATE = COMMON + """
uniform sampler2D frame; uniform float relief, color_mix;
layout(location=0) out vec4 o0; layout(location=1) out vec4 o1;
void main(){ivec2 c=ivec2(gl_FragCoord.xy);vec4 f=texelFetch(frame,c/dot_n,0);vec3 col=f.rgb;float solid=f.a;
 ivec2 w=c+cam*dot_n; vec2 p=home(c),g=pic/(vec2(dots)/float(dot_n)); vec2 wp=p+vec2(cam)*vec2(g.x,-g.y);
 vec2 dr=heading();
 float s=dot(p/pic,dr)/(abs(dr.x)+abs(dr.y))+(vn(wp*.012)-.5)*.17+(vn(wp*.035+9.)-.5)*.07-.02*sin(time*.9)-push;
 if(radial>.5){float far=length(pic);s=(length(p-centre)-(-.22+1.4*radius)*far)/(far*.55)+.25+(vn(p*.012)-.5)*.22+(vn(p*.035+9.)-.5)*.09;}
 float hw=h1(w,4),landed=1.-smoothstep(.10,.40,s),flying=1.-smoothstep(.17,.52,s);
 float k=hw<landed?1.:hw<flying?1.+clamp((hw-landed)/max(flying-landed,.02),.02,1.):0.; if(solid>.5&&radial<.5)k=1.;
 float a=h1(w,1),b=h1(w,2),d=h1(w,3),lum=dot(col,vec3(.3,.59,.11)),amt=mix(1.,.45,solid); vec3 pc;
 if(lum<.06){pc=a<.5?col+vec3(.05,.045,.12):a<.72?vec3(.15,.09,.31):a<.88?vec3(.05,.19,.23):a<.96?vec3(.09,.12,.36):vec3(.36,.24,.60);pc=mix(pc,col,solid>.5?.85:.45);}
 else{pc=col*(1.+(b-.5)*.34*amt);
  if(a<.10*amt)pc=mix(col,col*vec3(1.12,.62,.55)+vec3(.05,0.,.04),.8);
  else if(a<.19*amt)pc=mix(col,vec3(1.,.93,.80),.30);
  else if(a<.26*amt)pc=mix(col,vec3(.27,.17,.52),.42);
  else if(a<.33*amt)pc=mix(col,col.gbr,.30);}
 float hg=(lum<.06&&solid<.5?1.5+3.*d:2.+5.*d*d+lum*7.+solid*9.)*1.2*relief*mix(1.,.65,float(dot_n>1))*(1.+1.5*smoothstep(-.12,.22,s)*(1.-solid));
 o0=vec4(mix(col,min(pc*1.10+.012,1.),color_mix),k); o1=vec4(hg,solid,0.,0.);}
"""

PLACE = """
uniform sampler2D s0,s1; uniform mat4 mvp;
bool place(ivec2 c,out vec3 pos,out vec3 size,out vec3 col){
 vec4 a=texelFetch(s0,c,0),b=texelFetch(s1,c,0);float k=a.a;col=a.rgb;if(k<.5)return false;
 vec2 cs=pic/vec2(dots);ivec2 w=c+cam*dot_n;vec2 p=home(c);
 pos=vec3(p+(vec2(h1(w,7),h1(w,8))-.5)*cs*.9*(1.-b.y),0.);size=vec3(cs*(.90+.28*(h1(w,10)-.4)),max(b.x,.4));
 if(k>1.001){float f=k-1.;vec2 d=radial>.5?normalize(p-centre+.01):heading();float far=-log(max(h1(w,27),.01));
  pos.z+=f*(40.+150.*h1(w,29));
  pos.xy+=f*(d*far*70.+vec2(-d.y,d.x)*(h1(w,28)-.5)*90.+7.*vec2(sin(time*1.3+h1(w,30)*6.3),cos(time*1.1+h1(w,31)*6.3)));
  size.xy*=1.+.12*f;size.z=max(size.z,3.);}
 return true;}
ivec2 cell(){return ivec2(gl_InstanceID%dots.x,gl_InstanceID/dots.x);}
"""
BLOCK_V = COMMON + "in vec3 corner;in vec3 normal;out vec3 vc,vn_,vp;" + PLACE + """
void main(){vec3 p,s,c;if(!place(cell(),p,s,c)){gl_Position=vec4(2.,2.,2.,1.);return;}
 gl_Position=mvp*vec4(p+corner*s,1.);vc=c;vn_=normal;vp=corner;}"""
BLOCK_F = """
#version 330
in vec3 vc,vn_,vp;uniform vec3 lamp;out vec4 o;
void main(){float s;if(vn_.z>.5)s=1.+.23*(smoothstep(.27,.5,max(-vp.x,vp.y))-smoothstep(.27,.5,max(vp.x,-vp.y)));
 else s=.50+.42*max(dot(vn_,lamp),0.)+.12*vp.z;o=vec4(min(vc*s,1.),1.);}"""
SHADOW_V = COMMON + "in vec2 quad;uniform vec3 lamp;" + PLACE + """
void main(){vec3 p,s,c;if(!place(cell(),p,s,c)){gl_Position=vec4(2.,2.,2.,1.);return;}
 gl_Position=mvp*vec4(p.xy+quad*s.xy*1.15-lamp.xy/lamp.z*(p.z+s.z)*.8,0.,1.);}"""
SHADOW_F = "#version 330\nout vec4 o;void main(){o=vec4(1.);}"
PLANE_V = "#version 330\nin vec2 quad;uniform mat4 mvp;uniform vec2 extent;uniform float depth;out vec2 p;void main(){p=quad*extent;gl_Position=mvp*vec4(p,depth,1.);}"
CANVAS_F = COMMON + """
in vec2 p;uniform sampler2D shadow;uniform vec2 res;uniform vec3 canvas;out vec4 o;
void main(){vec2 g=floor(p/1.6);float w=mod(floor(g.x/2.)+floor(g.y/2.),2.)*.5+mod(g.x+g.y,2.)*.5;
 vec3 c=canvas*(1.+(w-.5)*.055)*(.95+.10*vn(p*.006)+.04*vn(p*.05));
 vec2 s=gl_FragCoord.xy/res;float sh=0.;for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++)sh+=texture(shadow,s+vec2(i,j)*1.6/res).r;
 o=vec4(c*(1.-.40*sh/9.)*(1.-.16*min(dot(p/1100.,p/1100.),1.6)),1.);}"""
UNDER_F = COMMON + """
in vec2 p;uniform sampler2D s0;out vec4 o;
void main(){ivec2 c=clamp(ivec2(floor(vec2(p.x/pic.x+.5,.5-p.y/pic.y)*vec2(dots))),ivec2(0),dots-1);
 vec4 a=texelFetch(s0,c,0);if(a.a<.5||a.a>1.001)discard;o=vec4(a.rgb*.62,1.);}"""
QUAD_V = "#version 330\nin vec2 quad;void main(){gl_Position=vec4(quad*2.,0.,1.);}"


class Painter:
    """Renders frames on a virtual 1080-unit-high canvas, whatever the output size."""

    def __init__(self, cfg, aspect):
        self.cfg = cfg
        self.size = tuple(cfg["output"]["size"])
        gw, gh = cfg["input"]["grid"]
        self.dots = (gw * cfg["paint"]["dot"], gh * cfg["paint"]["dot"])
        self.view = (1080 * self.size[0] / self.size[1], 1080.0)
        ph = min(1080.0, self.view[0] / aspect)
        self.pic = (ph * aspect, ph)
        ctx = self.ctx = moderngl.create_standalone_context(require=330)
        program = lambda v, f: ctx.program(vertex_shader=v.strip(), fragment_shader=f.strip())
        self.p_state, self.p_block, self.p_shadow = program(QUAD_V, STATE), program(BLOCK_V, BLOCK_F), program(SHADOW_V, SHADOW_F)
        self.p_canvas, self.p_under = program(PLANE_V, CANVAS_F), program(PLANE_V, UNDER_F)
        quad = ctx.buffer(np.array([-.5, -.5, .5, -.5, -.5, .5, .5, .5], "f4").tobytes())
        verts = []
        for n, a, b, o in (((0, 0, 1), (1, 0, 0), (0, 1, 0), (-.5, -.5, 1)), ((1, 0, 0), (0, 1, 0), (0, 0, 1), (.5, -.5, 0)),
                           ((-1, 0, 0), (0, 1, 0), (0, 0, 1), (-.5, -.5, 0)), ((0, 1, 0), (1, 0, 0), (0, 0, 1), (-.5, .5, 0)),
                           ((0, -1, 0), (1, 0, 0), (0, 0, 1), (-.5, -.5, 0))):
            for u, v in ((0, 0), (1, 0), (1, 1), (0, 0), (1, 1), (0, 1)):
                verts.append(np.r_[np.array(o) + u * np.array(a) + v * np.array(b), n])
        flat = lambda p: ctx.vertex_array(p, [(quad, "2f", "quad")])
        self.v_state, self.v_shadow, self.v_canvas, self.v_under = map(flat, (self.p_state, self.p_shadow, self.p_canvas, self.p_under))
        self.v_block = ctx.vertex_array(self.p_block, [(ctx.buffer(np.array(verts, "f4").tobytes()), "3f 3f", "corner", "normal")])
        self.t_frame = ctx.texture((gw, gh), 4)
        self.s0, self.s1 = (ctx.texture(self.dots, 4, dtype="f2") for _ in range(2))
        for tex in (self.t_frame, self.s0, self.s1):
            tex.filter = (moderngl.NEAREST, moderngl.NEAREST)
        self.f_state = ctx.framebuffer([self.s0, self.s1])
        self.t_shadow = ctx.texture((self.size[0] // 2, self.size[1] // 2), 1)
        self.f_shadow = ctx.framebuffer([self.t_shadow])
        samples = min(cfg["output"]["samples"], ctx.max_samples)
        self.f_main = ctx.framebuffer([ctx.renderbuffer(self.size, 3, samples=samples)], ctx.depth_renderbuffer(self.size, samples=samples))
        self.f_out = ctx.simple_framebuffer(self.size, 3)

    def _camera(self, shift):
        d, n, f = 2600.0, 400.0, 6000.0
        view = np.eye(4)
        view[0, 3], view[1, 3], view[2, 3] = shift[0], shift[1], -d
        lens = np.array([[2 * d / self.view[0], 0, 0, 0], [0, 2 * d / self.view[1], 0, 0],
                         [0, 0, -(f + n) / (f - n), -2 * f * n / (f - n)], [0, 0, -1, 0]])
        return (lens @ view).T.astype("f4").tobytes()

    def render(self, rgb, solid, cam, moment):
        """One frame as bottom-up RGB bytes. moment holds this frame's timeline values."""
        ctx, paint, opening = self.ctx, self.cfg["paint"], self.cfg["opening"]
        room = [max(0.0, (self.view[i] - self.pic[i]) / 2) for i in (0, 1)]
        shift = (-np.cos(moment["angle"]) * room[0] * moment["slide"], -np.sin(moment["angle"]) * room[1] * moment["slide"])
        a = .8 + .35 * np.sin(moment["t"] * .5)
        lamp = np.array([-np.cos(a) * .62, np.sin(a) * .62, .78])
        values = dict(pic=self.pic, dots=self.dots, dot_n=paint["dot"], cam=(int(cam[0]), int(cam[1])), ang=float(moment["angle"]),
                      push=float(moment["push"]), radial=float(moment["radial"]), radius=float(moment["radius"]), time=float(moment["t"]),
                      centre=((opening["center"][0] - .5) * self.pic[0], (.5 - opening["center"][1]) * self.pic[1]),
                      relief=float(paint["relief"]), color_mix=float(paint["color_mix"]), res=self.size,
                      canvas=tuple(v / 255 for v in paint["canvas"]), lamp=tuple(lamp / np.linalg.norm(lamp)),
                      frame=0, s0=1, s1=2, shadow=3)
        mvp = self._camera(shift)
        for p in (self.p_state, self.p_block, self.p_shadow, self.p_canvas, self.p_under):
            for name, value in values.items():
                if name in p:
                    p[name].value = value
            if "mvp" in p:
                p["mvp"].write(mvp)
        self.p_canvas["extent"].value, self.p_canvas["depth"].value = (9000., 7000.), -.6
        self.p_under["extent"].value, self.p_under["depth"].value = self.pic, 0.
        rgba = np.dstack([rgb, np.where(solid, 255, 0).astype(np.uint8)])
        self.t_frame.write(np.ascontiguousarray(rgba).tobytes())
        for unit, tex in enumerate((self.t_frame, self.s0, self.s1, self.t_shadow)):
            tex.use(unit)
        count = self.dots[0] * self.dots[1]
        ctx.disable(moderngl.DEPTH_TEST)
        self.f_state.use()
        self.v_state.render(moderngl.TRIANGLE_STRIP)
        self.f_shadow.use()
        self.f_shadow.clear()
        self.v_shadow.render(moderngl.TRIANGLE_STRIP, instances=count)
        self.f_main.use()
        self.f_main.clear()
        ctx.enable(moderngl.DEPTH_TEST)
        self.v_canvas.render(moderngl.TRIANGLE_STRIP)
        self.v_under.render(moderngl.TRIANGLE_STRIP)
        self.v_block.render(moderngl.TRIANGLES, instances=count)
        ctx.copy_framebuffer(self.f_out, self.f_main)
        return self.f_out.read(components=3, alignment=1)
