import numpy as np, math
from PIL import Image
from scipy.ndimage import label,binary_erosion,binary_dilation,find_objects
z=np.load('world.npz');M,V=z['M'].astype(int),z['V'];H,W=V.shape;out=M.copy();carved=np.zeros((H,W),bool)
OY=9
def knot(P,q,t,breaks=()):
    """periodic interlace, P px square, cell q. returns 0 ground 1 outline 2 strand 3 light 4 shade"""
    n=P//q; S=3; yy,xx=(np.mgrid[0:P*S,0:P*S]+.5)/S
    br=dict(breaks); lab=np.zeros((P*S,P*S),int)
    def end(i,j,ci,cj):       # endpoint of the strand of cell (ci,cj) at lattice point (i,j)
        b=br.get((i%n,j%n)); x,y=i*q,j*q
        if b=='v': x+=(1 if ci>=i else -1)*q*.36
        if b=='h': y+=(1 if cj>=j else -1)*q*.36
        return x,y
    def paint(poly,ta,v,shade=False):
        for ox in(-P,0,P):
            for oy in(-P,0,P):
                best=np.full(xx.shape,1e9);sd=np.zeros(xx.shape)
                for (x0,y0),(x1,y1) in zip(poly[:-1],poly[1:]):
                    x0,x1,y0,y1=x0+ox,x1+ox,y0+oy,y1+oy
                    if max(x0,x1)<-t*2 or min(x0,x1)>P+t*2 or max(y0,y1)<-t*2 or min(y0,y1)>P+t*2: continue
                    L=(x1-x0)**2+(y1-y0)**2;u=np.clip(((xx-x0)*(x1-x0)+(yy-y0)*(y1-y0))/L,0,1)
                    ex,ey=xx-x0-u*(x1-x0),yy-y0-u*(y1-y0);d=np.hypot(ex,ey);m=d<best;best[m]=d[m];sd[m]=ey[m]
                m=best<=ta
                if shade: lab[m]=np.where(sd[m]<-ta*.35,3,np.where(sd[m]>ta*.45,4,2))
                else: lab[m]=v
    cells=[]
    for cj in range(n):
        for ci in range(n):
            if (ci+cj)%2: a,b=(ci,cj),(ci+1,cj+1)
            else: a,b=(ci,cj+1),(ci+1,cj)
            pa,pb=end(*a,ci,cj),end(*b,ci,cj); mid=((ci+.5)*q,(cj+.5)*q); cells.append([pa,mid,pb])
    for c in cells: paint(c,t+1,1)
    for c in cells: paint(c,t,2,True)
    for j in range(n):
        for i in range(n):
            if (i+j)%2 and (i,j) not in br:
                s=1 if j%2 else -1; r=q*.5; seg=[(i*q-r,j*q-s*r),(i*q+r,j*q+s*r)]
                paint([(i*q-r*.75,j*q-s*r*.75),(i*q+r*.75,j*q+s*r*.75)],t+1,1); paint(seg,t,2,True)
    k=lab.reshape(P,S,P,S).transpose(0,2,1,3).reshape(P,P,-1); return np.array([[np.bincount(k[y,x],minlength=5).argmax() for x in range(P)] for y in range(P)])
big=knot(64,8,2.1,[((1,2),'v'),((5,2),'v'),((3,0),'h'),((3,4),'h'),((7,4),'v'),((1,6),'h'),((5,6),'h'),((7,0),'v')])
fen=knot(32,8,1.2); band=knot(16,4,1.35)
# ---- classify 16px tiles
nx,ny=W//16,(H-OY)//16; T=M[OY:OY+ny*16,:nx*16].reshape(ny,16,nx,16,3).transpose(0,2,1,3,4)
mean=T.mean((2,3)); R,G,B=mean[...,0],mean[...,1],mean[...,2]; row=T.mean(3).mean(3); vstripe=np.abs(np.diff(row,axis=2)).mean(2)
sat=mean.max(2)-mean.min(2); dark=(T.max(4)<60).mean((2,3)); vis=V[OY:OY+ny*16,:nx*16].reshape(ny,16,nx,16).all((1,3))
orange=(R>150)&(B<115)&(R-B>75); brown=((T[...,0]<150)&(T[...,0]>60)&(T[...,1]<90)).mean((2,3))
lowlev=np.arange(ny)*16+OY>=1440
ground=orange&lowlev[:,None]&((T[...,0]>200)&(T[...,1]>200)&(T[...,2]<190)).mean((2,3)).__gt__(.10)
rows=np.arange(ny)[:,None]; cols=np.arange(nx)[None]
below=np.maximum.accumulate(ground&(rows>=99)&(rows>=99),0)
ground=orange&((rows>=101)|(below&(cols<130)))&lowlev[:,None]
brick=orange&~ground
white=(T.min(4)>215).mean((2,3))
grey=(sat<42)&(mean.mean(2)>95)&(vstripe>14)&(white<.45)&(dark<.2)&~(lowlev[:,None]&(np.arange(ny)[:,None]<95))
fence=(G>R+18)&(G<100)&(R<45)&(dark>.25)&lowlev[:,None]&(np.arange(nx)<130)[None]&(np.arange(ny)[:,None]>=97)
print({k:int(v.sum()) for k,v in dict(ground=ground,brick=brick,grey=grey,fence=fence).items()})
px=lambda m:np.pad(np.kron(m,np.ones((16,16),bool)),((OY,H-OY-ny*16),(0,W-nx*16)))
Y,X=np.mgrid[0:H,0:W]
def apply(mask,tile,pal,oy=OY,ox=0):
    P=len(tile);l=tile[(Y-oy)%P,(X-ox)%P];c=np.array(pal)[l];out[mask]=c[mask];carved[mask]=True
def panels(tiles,edge,tile,pal,rim,minarea=0):
    m=px(tiles); inner=binary_erosion(m,np.ones((2*edge+1,)*2)); lb,n=label(inner)
    for i,s in enumerate(find_objects(lb),1):
        h,w=s[0].stop-s[0].start,s[1].stop-s[1].start
        if h<16 or w<16: inner[lb==i]=False
    apply(inner,tile,pal); r=inner&~binary_erosion(inner); out[r]=rim
panels(brick,8,big,[(150,78,14),(70,30,4),(236,164,52),(255,214,120),(204,122,26)],(70,30,4))
panels(grey,8,big,[(92,104,112),(30,46,56),(188,194,200),(250,252,255),(140,150,158)],(30,46,56))
fm=px(fence); apply(fm,fen,[(0,22,20),(0,8,8),(24,140,108),(96,214,170),(12,96,76)])
# ground: braid just under the grass, rocks deepened below it
gm=px(ground)|px(orange&lowlev[:,None]&ground); 
top=ground&~np.roll(ground,1,0); 
b2=knot(16,4,1.35); 
for ty,tx in zip(*np.where(top)):
    y0=OY+ty*16+6; l=b2[(np.arange(9))[:,None]%16,np.arange(16)[None]]; pal=np.array([(120,52,8),(48,16,0),(250,170,60),(255,232,150),(214,120,30)])
    out[y0:y0+9,tx*16:tx*16+16]=pal[l]; out[y0-1,tx*16:tx*16+16]=(48,16,0); out[y0+9:y0+10,tx*16:tx*16+16]=(48,16,0); carved[y0-1:y0+10,tx*16:tx*16+16]=True
deep=px(ground)&~carved&~px(top); out[deep]=(out[deep]*np.array([.80,.74,.74])).astype(int); carved|=deep
# clouds: pairs of running spirals
sky=np.array([0,60,72]); cl=(np.abs(M-np.array([0,122,142])).max(2)<34); 
def spiral(cx,cy,r,d,ph,c,wd=.62):
    t=np.linspace(0,1,260);th=ph+d*t*2.1*2*np.pi;rr=r*(1-t*.88);PX,PY=cx+rr*np.cos(th)*1.25,cy+rr*np.sin(th)
    for y in range(int(cy-r-2),int(cy+r+3)):
        for x in range(int(cx-r*1.25-2),int(cx+r*1.25+3)):
            if 0<=y<H and 0<=x<W and cl[y,x] and np.hypot(PX-x,PY-y).min()<wd: out[y,x]=c;carved[y,x]=True
for y0 in range(OY,H-16,16):
    lb,n=label(binary_dilation(cl[y0:y0+16],iterations=1))
    for q in find_objects(lb):
        h,w=q[0].stop-q[0].start,q[1].stop-q[1].start
        if h<10 or w<26: continue
        k=max(1,round((w-14)/18))
        for a in range(k): spiral(q[1].start+w*(a+.5)/k,y0+7.5,6.0,1 if a%2 else -1,0 if a%2 else np.pi,(150,232,232))
# the two wall plaques: green triple spiral instead of the letter
pl=(np.abs(M-np.array([0,60,72])).max(2)<30)
for x0 in (1150+50,1150+786):
    y0=1440+120; out[y0:y0+32,x0:x0+32]=(0,44,52); carved[y0:y0+32,x0:x0+32]=True
    out[y0:y0+32,[x0,x0+31]]=(210,216,220); out[[y0,y0+31],x0:x0+32]=(210,216,220)
    for k in range(3):
        b=k*2*np.pi/3-np.pi/2;r=13.5;t=np.linspace(0,1,300);th=b+np.pi+t*1.2*2*np.pi;rr=.56*r*(1-t*.88);PX=x0+15.5+.56*r*np.cos(b)+rr*np.cos(th);PY=y0+17+.56*r*np.sin(b)+rr*np.sin(th)
        for y in range(y0+1,y0+31):
            for x in range(x0+1,x0+31):
                if np.hypot(PX-x,PY-y).min()<.95: out[y,x]=(96,226,110)
np.savez('celtic_world.npz',C=out.astype(np.uint8),M=M.astype(np.uint8),V=V,carved=carved)
im=out.astype(np.uint8).copy(); s=im[1440:1664]
Image.fromarray(np.concatenate([s[:,:1150],s[:,1150:2300]])).resize((2300,896),0).save('v1.png')
c=im[0:1500,2040:2304]; Image.fromarray(np.concatenate([c[:750],c[750:]],1)).resize((1056,1500),0).save('v2.png')
