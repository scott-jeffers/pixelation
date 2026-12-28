import numpy as np
from PIL import Image
from multiprocessing import Pool
from scipy.ndimage import uniform_filter
load=lambda:np.memmap('nes.rgb',np.uint8,'r').reshape(-1,224,256,3)
def title():
    a=load(); ref=a[300].astype(int); o=np.array(Image.open('original.png').convert('RGB'))[2::4,2::4]; c=np.array(Image.open('celtic-castle-8bit.png').convert('RGB'))[2::4,2::4]
    om=(o.sum(2)>0)[:104]; g=ref.sum(2)>120; best=(-1,)
    lum=o[:104].sum(2).astype(float); lum-=lum.mean()
    for dy in range(20,110):
        for dx in range(-10,14):
            R=np.zeros((104,252)); x0,x1=max(0,dx),min(256,dx+252); y1=min(224,dy+104); R[:y1-dy,x0-dx:x1-dx]=ref[dy:y1,x0:x1].sum(2); R=R-R.mean(); s=(R*lum).sum()/np.sqrt((R**2).sum()+1); best=max(best,(s,dx,dy))
    _,dx,dy=best; print('castle offset',dx,dy)
    C=ref.copy(); ys,xs=np.mgrid[0:144,0:252]; Y,X=ys+dy,xs+dx; ins=(Y>=0)&(Y<224)&(X>=0)&(X<256); pal={}
    for col in np.unique(o.reshape(-1,3),axis=0):
        m=(o==col).all(2)&ins; pal[tuple(col)]=np.median(ref[Y[m],X[m]],axis=0)
    print({tuple(int(v) for v in k):v.astype(int).tolist() for k,v in pal.items()})
    d=(o!=c).any(2)&ins; new=np.array([pal[tuple(p)] for p in c[d]]); C[Y[d],X[d]]=new
    return ref,C
def classes():   # which palette entry of the original sprite sits at each pixel of the resting castle shot
    o=np.array(Image.open('original.png').convert('RGB'))[2::4,2::4]; c=np.array(Image.open('celtic-castle-8bit.png').convert('RGB'))[2::4,2::4]
    u=np.unique(o.reshape(-1,3),axis=0); K=np.zeros((224,256),int); idx=lambda q:(q[:,:,None,:]==u[None,None]).all(3).argmax(2)
    K[64:208,0:252]=idx(o)[:144]; Kc=K.copy(); Kc[64:208,0:252]=idx(c)[:144]; return K,Kc
def job(a):
    f0,f1,ref,TC,cam=a; LG=np.zeros((224,256),bool)   # mark any overlay you need rebuilt from the map; K,Kc=classes(); F=load(); z=np.load('celtic_world.npz');C,M,V=z['C'],z['M'],z['V']; H,W=V.shape
    C=C.copy(); V0=V
    for k in range(1,5):      # corner of the map only ever seen under the icon: continue the ground pattern
        bad=~V0; src=np.roll(C,32*k,1); sv=np.roll(V,32*k,1); fill=bad&sv&(C.max(2)==0); C[fill]=src[fill]
    O=np.memmap('comp.rgba',np.uint8,'r+',shape=(len(F),224,256,4)); st=[]
    for f in range(f0,f1):
        g=F[f].astype(int); mm=np.full((224,256),True); Cx=g.copy(); inmap=False
        if f<463 or f>=6440:
            s=(TY[f]-TY[300]) if f<463 else 0; R=np.full((224,256,3),-999);D=R.copy(); y=np.arange(224)+s; k=(y>=0)&(y<224); R[k]=ref[y[k]];D[k]=TC[y[k]]
        elif f<5552:
            x,y=cam[f]; R=M[y:y+224,x:x+256].astype(int);D=C[y:y+224,x:x+256].astype(int); R=np.where(V[y:y+224,x:x+256,None],R,-999)
        else: R=np.zeros((224,256,3),int);D=R
        dif=np.abs(g-R).max(2)>44; cnt=uniform_filter(dif.astype(float),3)*9; mm=(dif&(cnt>=2.9))|(cnt>=6.5)
        if f>=5552 and f<6440: mm=g.max(2)>40
        pane=False
        if 463<f<5552:            # weapon menu: keep the whole pane clean
            t=(g.min(2)>150); xs=np.where(t[60:140].mean(0)>.45)[0]; xs=xs[(xs>100)&(xs<225)]
            if len(xs) and xs.max()-xs.min()>70:
                x0,x1=xs.min()-2,xs.max()+3; ys=np.where(t[:,x0+8:x1-8].mean(1)>.45)[0]; ys=ys[(ys<205)]
                if len(ys) and ys.max()-ys.min()>110 and (np.abs(g[ys.min()+6:ys.max()-6,x0+8:x1-8]-[0,60,72]).max(2)<32).mean()>.45: mm[ys.min()-2:ys.max()+3,x0:x1]=True; pane=True
        o=np.where(mm[...,None],g,D)
        if (f<463 or f>=6440) and mm.mean()>.12: o=g; mm[:]=False   # palette fades: leave the shot alone
        if f<463 or f>=6440:
            s=(TY[f]-TY[300]) if f<463 else 0
            for y,x in zip(*np.where(LG)):
                wy=y+s
                if 0<=wy<196: o[y,x]=TC[wy,x]
                elif 0<=wy<224:
                    if Kc[wy,x]==K[0,0]: o[y,x]=np.median(g[212:222,40:200].reshape(-1,3),axis=0)
                    else:
                        m=(K==Kc[wy,x])&~LG; ys,xs=np.where(m); ys=ys-s; q=(ys>=0)&(ys<224); o[y,x]=np.median(g[ys[q],xs[q]],axis=0) if q.any() else 0
        else: o[LG]=D[LG]
        mm[LG]=False
        O[f,...,:3]=np.clip(o,0,255); O[f,...,3]=np.where(mm&((R.min(2)>-900)|(463>f)|(f>=5552)),255,0)
        st.append((f,mm.mean(),float(pane)))
    return st
r=np.load('track.npy'); TY=np.cumsum(r[:,2]).astype(int)
if __name__=='__main__':
    n=len(load()); np.memmap('comp.rgba',np.uint8,'w+',shape=(n,224,256,4)).flush(); ref,TC=title(); cam=np.load('cam.npy'); s=list(range(0,n,120))+[n]
    with Pool(12) as p: st=np.array([q for w in p.imap(job,[(a,b,ref,TC,cam) for a,b in zip(s[:-1],s[1:])]) for q in w])
    np.save('stat.npy',st); q=np.where((st[:,2]>.5)&(st[:,0]>463)&(st[:,0]<5500))[0]; print('menus',[(int(k[0]),int(k[-1])) for k in np.split(q,np.where(np.diff(q)>8)[0]+1)])
    O=np.memmap('comp.rgba',np.uint8,'r',shape=(n,224,256,4)); im=Image.new('RGB',(5*386,4*338))
    for i,f in enumerate([100,300,600,708,1300,1500,1798,1826,2242,2478,2714,2773,3009,3363,4189,4720,4956,5251,5723,6540]): im.paste(Image.fromarray(np.array(O[f,...,:3])).resize((384,336),0),(i%5*386,i//5*338))
    im.save('comp.png')
