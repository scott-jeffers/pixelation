import os,sys,subprocess,numpy as np,moderngl,time
from timeline import build,FPS,N
OUTW,OUTH=2560,1440
RAW=bool(os.environ.get('RAW'));DOT=int(os.environ.get('DOT','2'));GX,GY=256*DOT,224*DOT
COMMON='''
#version 330
const vec2 GAME=vec2(1406.,1080.); const ivec2 G=ivec2(@GX,@GY);const int RR=@RR;uniform float ang,push,rad,rr;const vec2 CEN=vec2(-44.,-183.);
vec2 fdir(){return vec2(cos(ang),sin(ang));}
uniform float P,mode,beat,age,loud,edge,Q,V,A,time,knot; uniform ivec2 cam;
float h1(ivec2 p,int s){uint x=uint(p.x+40000)*1597334677u^uint(p.y+40000)*3812015801u^uint(s)*2798796415u;x^=x>>15;x*=2246822519u;x^=x>>13;x*=3266489917u;x^=x>>16;return float(x)/4294967295.;}
float vn(vec2 p){ivec2 i=ivec2(floor(p));vec2 f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h1(i,9),h1(i+ivec2(1,0),9),f.x),mix(h1(i+ivec2(0,1),9),h1(i+ivec2(1,1),9),f.x),f.y);}
vec2 basep(ivec2 c){return vec2((float(c.x)+.5)/float(G.x)-.5,.5-(float(c.y)+.5)/float(G.y))*GAME;}
float keepf(vec2 p){float n=vn(p*.011+7.)*.16+vn(p*.03)*.07;return 1.-smoothstep(-.10,.13,p.x/GAME.x+.5+n-.1-edge);}
float morphq(ivec2 c){return smoothstep(0.,1.,clamp(Q*1.7-h1(c,5)*.7,0.,1.));}
'''
COMMON=COMMON.replace('@GX',str(GX)).replace('@GY',str(GY)).replace('@RR',str(DOT))
STATE=COMMON+'''
uniform sampler2D frame; uniform float moon,phi,cyc;
float fld(float n,vec2 p,ivec2 c){float v,m=mod(n,6.);vec2 q=p/GAME; // where the painting front is, per pass
 if(m<.5)v=q.x+.5+q.y*.25;else if(m<1.5)v=.5-q.y+q.x*.2;else if(m<2.5)v=length(p-vec2(0.,-80.))/900.;else if(m<3.5)v=.5-q.x+q.y*.25;else if(m<4.5)v=(q.x-q.y*.8)*.6+.5;else v=1.-length(p)/880.;
 return clamp(v,0.,1.)*.80+(vn(vec2(c)*.035+n*17.)-.5)*.16+.08;} layout(location=0) out vec4 o0; layout(location=1) out vec4 o1;
float trisk(vec2 p,float R,float rot){float d=1e3;for(int k=0;k<3;k++){float b=float(k)*2.0944-1.5708+rot;vec2 c=.56*R*vec2(cos(b),sin(b));vec2 q=p-c;float r=length(q),a=atan(q.y,q.x);
 float u0=fract((a-b-3.14159)/6.28318);float t=u0/1.45;d=min(d,abs(r-.56*R*(1.-t*.9)));t=(u0+1.)/1.45;if(t<=1.)d=min(d,abs(r-.56*R*(1.-t*.9)));}return d;}
void main(){ivec2 c=ivec2(gl_FragCoord.xy);ivec2 px=c/RR;vec4 f=texelFetch(frame,px,0);vec3 col=f.rgb;float spr=f.a;
 ivec2 w=c+cam*RR; vec2 p=basep(c); float r=length(p)/880.,an=atan(p.y,p.x);
 float ff; if(mode<.5)ff=clamp((p.x/GAME.x+p.y/GAME.y*.6)*.62+.5,0.,1.);else if(mode<1.5)ff=clamp(r,0.,1.);
 else if(mode<2.5)ff=fract(an*3./6.28318+r*2.2)*.55+r*.45;else ff=clamp(abs(fract(p.x/GAME.x*4.+.5*step(.5,fract(p.y/GAME.y*2.)))-.5)*1.1+.45*(.5-p.y/GAME.y),0.,1.);
 ff+=(vn(vec2(c)*.06)-.5)*.16; float pl=smoothstep(0.,.16,P*1.36-ff-.1); if(P>.999)pl=1.;
 vec2 dr=fdir();vec2 wp=p+vec2(cam)*vec2(GAME.x/256.,-GAME.y/224.);float sd=dot(p/GAME,dr)/(abs(dr.x)+abs(dr.y))+(vn(wp*.012)-.5)*.17+(vn(wp*.035+9.)-.5)*.07-.018*beat-.02*sin(time*.9)-push;if(rad>.5)sd=(length(p-CEN)-rr)/900.+.25+(vn(p*.012)-.5)*.22+(vn(p*.035+9.)-.5)*.09;
 float hw=h1(w,4),pr=1.-smoothstep(.10,.40,sd),pf=1.-smoothstep(.17,.52,sd),kk=hw<pr?1.:hw<pf?1.+clamp((hw-pr)/max(pf-pr,.02),.02,1.):0.;if(spr>.5)kk=1.;
 int gen=0;float fresh=smoothstep(-.12,.22,sd);
 float a=h1(w,1+gen*37),b=h1(w,2+gen*37),d=h1(w,3+gen*37),lum=dot(col,vec3(.3,.59,.11));
 bool sky=spr<.5&&distance(col,vec3(0.,.235,.282))<.13, blk=lum<.05, blu=spr<.5&&distance(col,vec3(.07,.36,.85))<.2; vec3 pc=col;
 if(spr<.5&&(sky||blk)&&moon>0.){vec2 m=(vec2(px)-vec2(128.,104.))*vec2(1.143,1.);float s=trisk(m,86.,time*.12);float g=(1.-smoothstep(2.6,3.6,s))*moon;float ring=1.-smoothstep(1.,2.,abs(length(m)-96.));
  col=mix(col,sky?vec3(.05,.42,.47):vec3(.13,.32,.24),max(g,ring*moon)*(.42+.5*beat));}
 pc=col;
 if(sky){pc=a<.34?col*1.05+.02:a<.54?vec3(.05,.36,.48):a<.70?vec3(.16,.24,.52):a<.84?vec3(.02,.46,.47):a<.93?vec3(.35,.33,.62):a<.975?vec3(.55,.78,.80):vec3(.95,.70,.38);pc=mix(pc,col,RR==1?.38:.50);}
 else if(blu){pc=a<.5?col:a<.68?vec3(.32,.73,.96):a<.8?vec3(.22,.3,.72):a<.9?vec3(.62,.63,.84):a<.96?vec3(1.):vec3(.96,.63,.69);}
 else if(blk){pc=a<.5?col+vec3(.05,.045,.12):a<.72?vec3(.15,.09,.31):a<.88?vec3(.05,.19,.23):a<.96?vec3(.09,.12,.36):a<.988?vec3(.36,.24,.60):vec3(.35,.72,.5);pc=mix(pc,col,spr>.5?.85:.45);}
 else{float k=mix(1.,.45,spr);pc=col*(1.+(b-.5)*.34*k);if(a<.10*k)pc=mix(col,col*vec3(1.12,.62,.55)+vec3(.05,0.,.04),.8);else if(a<.19*k)pc=mix(col,vec3(1.,.93,.80),.30);else if(a<.26*k)pc=mix(col,vec3(.27,.17,.52),.42);}
 float hg=2.+5.*d*d+lum*7.+spr*9.; if(blk&&spr<.5)hg=1.5+3.*d; hg*=(RR==1?1.55:1.)*(.75+.5*loud)*(1.+.55*beat)*(1.+1.5*fresh*(1.-spr));
 float rg=exp(-pow((length(p)-age*820.)/70.,2.))*exp(-age*1.3); 
 o0=vec4(mix(col,min(pc*1.10+.012,1.),pl),kk); o1=vec4(hg*pl,pl,spr,rg*pl);}
'''
VPOS='''
uniform sampler2D s0,s1; uniform mat4 mvp; 
mat2 rot(float a){float c=cos(a),s=sin(a);return mat2(c,s,-s,c);}
vec3 target(ivec2 c,out vec3 tc){float t=h1(c,11),u=h1(c,12),v=h1(c,13);float a=6.28318*v,rr=sqrt(u);vec3 pal[5]=vec3[5](vec3(.26,.72,.33),vec3(.98,.74,.24),vec3(.32,.70,.95),vec3(.47,.32,.80),vec3(.93,.33,.20));
 vec3 q; float sp=time*.35;
 if(knot<.5){int k=int(floor(h1(c,14)*3.));float b=float(k)*2.0944+1.5708;float s=1.-sqrt(1.-t*.98);float R=480.;float th=b+3.14159-s*1.45*6.28318;float r=.56*R*(1.-s*.9);vec2 p=.56*R*vec2(cos(b),sin(b))+r*vec2(cos(th),sin(th));q=vec3(p,60.+40.*sin(s*9.+time*2.));q+=vec3(cos(a)*rr,sin(a)*rr,(v-.5)*1.5)*mix(27.,13.,s);tc=mix(pal[k],vec3(1.,.95,.75),.45*step(.62,h1(c,15)));}
 else{float pp=knot<1.5?2.:knot<2.5?3.:4.,qq=knot<1.5?3.:knot<2.5?8.:11.;float f=6.28318*t*1.;float R=knot<1.5?270.:330.,m=knot<1.5?135.:120.;float ph=f*pp;float w=f*qq;
  vec3 e1=vec3(cos(ph),sin(ph),0.);vec3 cen=e1*(R+m*cos(w))+vec3(0.,0.,m*.55*sin(w)+130.);float tube=knot<1.5?46.:knot<2.5?25.:19.;q=cen+(e1*cos(a)+vec3(0,0,1)*sin(a))*tube*mix(rr,1.,.6);
  float band=fract(t*(knot<1.5?3.:knot<2.5?4.:5.));int k=int(floor(t*(knot<1.5?3.:knot<2.5?4.:5.)))%5;tc=mix(pal[k],vec3(1.,.93,.7),.55*step(.72,sin(a)*.5+.5)+.25*step(.8,h1(c,15)));tc*=.72+.28*(sin(w)*.5+.5);}
 q.xy=rot(sp)*q.xy; q*=1.+.045*beat; tc*=.86+.28*h1(c,16); return q;}
bool place(ivec2 c,out vec3 pos,out vec3 size,out vec3 col,out float lift){vec4 a=texelFetch(s0,c,0),b=texelFetch(s1,c,0);float q=morphq(c),k=a.a,h=h1(c,4);
 col=a.rgb;lift=0.;vec2 p=basep(c);float pl=b.y;vec2 cs=GAME/vec2(G);
 if(h1(c,6)>A)return false; if(pl<.004&&q<.001&&V<.001)return false;
 if(h>k&&q<.001)return false;
 float loose=(1.-b.z)*pl;pos=vec3(p+(vec2(h1(c,7),h1(c,8))-.5)*cs*.9*loose,b.w*20.);size=vec3(cs*mix(1.,.90+.28*(h1(c,10)-.4),pl),max(b.x,.4));
 if(k<.5)return false; if(k>1.001){float dr=k-1.;ivec2 wc=c+cam*RR;vec2 fd=rad>.5?normalize(p-CEN+.01):fdir();float far=-log(max(h1(wc,27),.01));pos.z+=dr*(40.+150.*h1(wc,29));pos.xy+=dr*(fd*far*70.+vec2(-fd.y,fd.x)*(h1(wc,28)-.5)*90.+7.*vec2(sin(time*1.3+h1(wc,30)*6.3),cos(time*1.1+h1(wc,31)*6.3)));size.xy*=1.+.12*dr;size.z=max(size.z,3.);lift=pos.z;}
 float g=(1.-k)*(1.-q);if(g>.002){float l=-log(max(h1(c,17),.004));pos.x+=g*g*l*95.;float w=sin(pos.x*.012+time*1.7+h*3.);pos.y+=g*g*l*(34.*w+16.*(h1(c,18)-.35));pos.z+=g*g*l*38.*(.4+h1(c,19));size=mix(size,vec3(cs.y*1.15,cs.y*1.15,2.5),g);lift=pos.z;}
 if(V>.001){float r=length(p);float an=V*(3.4*exp(-r/420.)+.35)*(1.+.25*sin(time*2.));pos.xy=rot(an)*pos.xy*(1.-.12*V);pos.z+=V*(150.*sin(r*.017-time*5.)*exp(-r/900.)+90.*h1(c,20)*h1(c,21)+70.);lift=pos.z;}
 if(q>.001){vec3 tc;vec3 t=target(c,tc);float s=sin(3.14159*q);vec3 m=mix(pos,t,q);m.xy=rot(s*(.9+.8*h1(c,22)))*m.xy;m.z+=s*(60.+260.*h1(c,23));pos=m;size=mix(size,vec3(3.6),q);col=mix(col,tc,smoothstep(.25,.9,q));lift=pos.z;}
 return true;}
'''
CUBE_V=COMMON+'in vec3 ip;in vec3 inn;out vec3 vc;out vec3 vn_;out vec2 vuv;out float vz;'+VPOS+'''
void main(){ivec2 c=ivec2(gl_InstanceID%G.x,gl_InstanceID/G.x);vec3 p,s,col;float l;if(!place(c,p,s,col,l)){gl_Position=vec4(2.,2.,2.,1.);return;}
 gl_Position=mvp*vec4(p+ip*s,1.);vc=col;vn_=inn;vuv=ip.xy;vz=ip.z;}'''
CUBE_F='''#version 330
in vec3 vc;in vec3 vn_;in vec2 vuv;in float vz;uniform vec3 L;out vec4 o;
void main(){float d=dot(vn_,L);float s;if(vn_.z>.5){vec2 e=vuv;float rim=smoothstep(.27,.5,max(-e.x,e.y))-smoothstep(.27,.5,max(e.x,-e.y));s=1.0+.23*rim;}else s=.50+.42*max(d,0.)+.12*vz;o=vec4(min(vc*s,1.),1.);}'''
SH_V=COMMON+'in vec2 iq;uniform vec3 L;'+VPOS+'''
void main(){ivec2 c=ivec2(gl_InstanceID%G.x,gl_InstanceID/G.x);vec3 p,s,col;float l;if(!place(c,p,s,col,l)){gl_Position=vec4(2.,2.,2.,1.);return;}
 float z=p.z+s.z;gl_Position=mvp*vec4(p.xy+iq*s.xy*1.15-L.xy/L.z*z*.8,0.,1.);}'''
SH_F='#version 330\nout vec4 o;void main(){o=vec4(1.);}'
PL_V='#version 330\nin vec2 iq;uniform mat4 mvp;uniform vec2 ext;uniform float z;out vec2 p;void main(){p=iq*ext;gl_Position=mvp*vec4(p,z,1.);}'
CAN_F=COMMON+'''in vec2 p;uniform sampler2D shadow,knt;uniform float raw;uniform vec2 res;out vec4 o;
float ht(vec2 q){return texture(knt,q/520.).r;}
void main(){vec2 g=floor(p/1.6);float w=mod(floor(g.x/2.)+floor(g.y/2.),2.)*.5+mod(g.x+g.y,2.)*.5;vec3 c=vec3(.886,.851,.769)*(1.+(w-.5)*.055)*(.95+.10*vn(p*.006)+.04*vn(p*.05));
 float m=smoothstep(712.,735.,abs(p.x))*(1.-smoothstep(945.,957.,abs(p.x)));vec2 q=p+vec2(0.,time*9.);m*=1.-raw;float e=ht(q+vec2(-1.6,1.6))-ht(q-vec2(-1.6,1.6));float k=ht(q);
 c*=1.-m*(e*.34)*(1.+.7*beat);c=mix(c,c*vec3(.90,.93,.86),m*(1.-k)*.75);c=mix(c,c*vec3(1.05,1.02,.90),m*k*beat*.8);
 vec2 s=gl_FragCoord.xy/res;float sh=0.;for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++)sh+=texture(shadow,s+vec2(i,j)*1.6/res).r;c*=1.-.40*sh/9.;
 vec2 b=abs(p)-GAME*.5;float ed=length(max(b,0.));c*=1.-.25*(1.-raw)*exp(-ed/9.)*step(.0001,ed)*step(.9,A)*(1.-Q)*(1.-step(edge,1.2)*step(0.,p.x)); o=vec4(c*(1.-.16*min(dot(p/1100.,p/1100.),1.6)),1.);}'''
PIC_F=COMMON+'''in vec2 p;uniform sampler2D s0,s1;out vec4 o;void main(){ivec2 c=ivec2(floor(vec2(p.x/GAME.x+.5,.5-p.y/GAME.y)*vec2(G)));c=clamp(c,ivec2(0),G-1);
 vec4 a=texelFetch(s0,c,0),b=texelFetch(s1,c,0);if(h1(c,6)>A||morphq(c)>.001||a.a<.5||a.a>1.001||V>.02)discard;o=vec4(a.rgb*mix(1.,.62,b.y),1.);}'''
def persp(yaw,pit,zoom,cx=0):
    D=2600.;cy,sy,cp,sp=np.cos(yaw),np.sin(yaw),np.cos(pit),np.sin(pit)
    Ry=np.array([[cy,0,sy,0],[0,1,0,0],[-sy,0,cy,0],[0,0,0,1.]]);Rx=np.array([[1,0,0,0],[0,cp,-sp,0],[0,sp,cp,0],[0,0,0,1.]]);S=np.diag([zoom,zoom,zoom,1.]);T=np.eye(4);T[2,3]=-D;T[0,3]=cx
    n,f=400.,6000.;Pm=np.array([[D/960,0,0,0],[0,D/540,0,0],[0,0,-(f+n)/(f-n),-2*f*n/(f-n)],[0,0,-1,0]]);return (Pm@T@Rx@Ry@S).T.astype('f4').tobytes()
def main(frames,out,still=False):
    TL=build();ctx=moderngl.create_standalone_context();O=np.memmap('comp.rgba',np.uint8,'r',shape=(N,224,256,4))
    prog=lambda v,f:ctx.program(vertex_shader=v,fragment_shader=f)
    QV='#version 330\nin vec2 iq;void main(){gl_Position=vec4(iq*2.,0.,1.);}'
    pS,pC,pH,pK,pI=prog(QV,STATE),prog(CUBE_V,CUBE_F),prog(SH_V,SH_F),prog(PL_V,CAN_F),prog(PL_V,PIC_F)
    q=ctx.buffer(np.array([-.5,-.5,.5,-.5,-.5,.5,.5,.5],'f4').tobytes());cv=[]
    def face(n,a,b,o):
        for u,v in((0,0),(1,0),(1,1),(0,0),(1,1),(0,1)): cv.append(np.r_[np.array(o)+u*np.array(a)+v*np.array(b),n])
    face((0,0,1),(1,0,0),(0,1,0),(-.5,-.5,1));face((1,0,0),(0,1,0),(0,0,1),(.5,-.5,0));face((-1,0,0),(0,1,0),(0,0,1),(-.5,-.5,0));face((0,1,0),(1,0,0),(0,0,1),(-.5,.5,0));face((0,-1,0),(1,0,0),(0,0,1),(-.5,-.5,0))
    cb=ctx.buffer(np.array(cv,'f4').tobytes());va=lambda p:ctx.vertex_array(p,[(q,'2f','iq')])
    vS,vH,vK,vI=va(pS),va(pH),va(pK),va(pI);vC=ctx.vertex_array(pC,[(cb,'3f 3f','ip','inn')])
    tf=ctx.texture((256,224),4);tf.filter=(moderngl.NEAREST,)*2;s0=ctx.texture((GX,GY),4,dtype='f2');s1=ctx.texture((GX,GY),4,dtype='f2')
    for s in(s0,s1):s.filter=(moderngl.NEAREST,)*2
    fS=ctx.framebuffer([s0,s1]);sh=ctx.texture((OUTW//2,OUTH//2),1);fH=ctx.framebuffer([sh])
    import carve_knot;kt=ctx.texture((256,256),1,carve_knot.tex());kt.build_mipmaps();kt.repeat_x=kt.repeat_y=True
    fM=ctx.framebuffer([ctx.renderbuffer((OUTW,OUTH),3,samples=4)],ctx.depth_renderbuffer((OUTW,OUTH),samples=4));fO=ctx.simple_framebuffer((OUTW,OUTH),3)
    def put(p,**k):
        for n,v in k.items():
            if n in p:
                if isinstance(v,bytes):p[n].write(v)
                else:p[n].value=v
    pipe=None if still else subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{OUTW}x{OUTH}','-r','30000/1001','-i','-','-vf','vflip,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','medium','-crf','23','-maxrate','70M','-bufsize','140M','-threads','8','-g','60','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',out],stdin=subprocess.PIPE)
    t0=time.time()
    for f in frames:
        g=lambda k:float(TL[k][f]);cm=TL['cam'][f];a=.8+.35*np.sin(g('t')*.5);L=np.array([-np.cos(a)*.62,np.sin(a)*.62,.78]);L/=np.linalg.norm(L)
        cx=g('shift')
        mvp=persp(g('yaw'),g('pit'),g('zoom')*(1+.006*g('beat')),cx)
        moon=min(1,max(0,(f-5560)/60))*(f<6440) if f>5552 else (.75 if 480<f else 0)
        if RAW: moon=0
        u=dict(raw=float(RAW),phi=g('phi'),cyc=g('cyc'),P=g('P'),mode=g('mode'),beat=g('beat'),age=g('age'),loud=min(1.3,g('loud')),edge=g('edge'),Q=g('Q'),V=g('V'),A=g('A'),time=g('t'),knot=g('knot'),cam=(int(cm[0]),int(cm[1])),ang=g('ang'),push=g('push'),rad=g('rad'),rr=g('rr'),moon=float(moon),mvp=mvp,L=tuple(L),res=(OUTW,OUTH))
        for p in(pS,pC,pH,pK,pI):put(p,**u)
        put(pS,frame=0);put(pC,s0=1,s1=2);put(pH,s0=1,s1=2);put(pI,s0=1,s1=2,ext=(1406.,1080.),z=.0);put(pK,shadow=3,knt=4,ext=(9000.,7000.),z=-.6)
        tf.write(np.ascontiguousarray(O[max(f,300)]).tobytes());tf.use(0);ctx.disable(moderngl.DEPTH_TEST);fS.use();vS.render(moderngl.TRIANGLE_STRIP)
        s0.use(1);s1.use(2);fH.use();fH.clear()
        busy=g('P')>.001 or g('Q')>.001
        if busy:vH.render(moderngl.TRIANGLE_STRIP,instances=GX*GY)
        sh.use(3);kt.use(4);fM.use();fM.clear(.8,.77,.7);ctx.enable(moderngl.DEPTH_TEST);vK.render(moderngl.TRIANGLE_STRIP);vI.render(moderngl.TRIANGLE_STRIP)
        if busy:vC.render(moderngl.TRIANGLES,instances=GX*GY)
        ctx.copy_framebuffer(fO,fM);d=fO.read(components=3,alignment=1)
        if still:
            from PIL import Image;Image.frombytes('RGB',(OUTW,OUTH),d).transpose(Image.FLIP_TOP_BOTTOM).save(out%f)
        else:pipe.stdin.write(d)
    if pipe:pipe.stdin.close();assert pipe.wait()==0
    print(out,len(frames),'frames',round(len(frames)/(time.time()-t0),1),'fps',flush=True)
if __name__=='__main__':
    if sys.argv[1]=='still':main([int(x) for x in sys.argv[2].split(',')],'st_%05d.png',True)
    else:main(range(int(sys.argv[1]),int(sys.argv[2])),sys.argv[3])
