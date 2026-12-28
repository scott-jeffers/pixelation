import numpy as np
from PIL import Image
a=np.memmap('nes.rgb',np.uint8,'r').reshape(-1,224,256,3); r=np.load('track.npy'); n=len(a)
dx,dy=r[:,1].copy(),r[:,2].copy(); dx[:470]=0;dy[:470]=0;dx[5552:]=0;dy[5552:]=0
X=np.cumsum(dx).astype(int);Y=np.cumsum(dy).astype(int); X-=X[470:5552].min();Y-=Y[470:5552].min(); np.save('cam.npy',np.c_[X,Y])
WW,HH=X[470:5552].max()+256,Y[470:5552].max()+224; print('world',WW,HH)
mv=(dx!=0)|(dy!=0); fr=[f for f in range(472,5552) if (mv[f] and f%2==0) or f%10==0]; print(len(fr),'frames')
ok=np.ones((224,256),bool); ok[14:78,14:38]=False; ok[200:,226:]=False; ok[:,:2]=False; ok[:,-2:]=False
rng=np.random.default_rng(1)
def build(ref=None,K=21):
    B=np.zeros((HH,WW,K,3),np.uint8);N=np.zeros((HH,WW),np.int32);bad=[]
    for f in fr:
        y,x=Y[f],X[f]; g=a[f]; m=ok.copy()
        if ref is not None:
            R,V=ref; d=abs(g.astype(np.int16)-R[y:y+224,x:x+256]).max(2)>40; e=(d&ok&V[y:y+224,x:x+256])
            if e.mean()>.09: bad.append(f); continue
            m&=~e
        c=N[y:y+224,x:x+256]; j=np.where(c<K,c,(rng.random(c.shape)*(c+1)).astype(int)); m2=m&(j<K); yy,xx=np.where(m2)
        B[yy+y,xx+x,j[m2]]=g[m2]; c[m]+=1
    M=np.zeros((HH,WW,3),np.uint8); k=np.minimum(N,K)
    for q in range(1,K+1):
        s=k==q
        if s.any(): M[s]=np.median(B[s][:,:q],axis=1)
    return M,N>0,bad
M,V,_=build(); M,V,bad=build((M,V)); print('menu/odd frames skipped',len(bad))
np.savez('world.npz',M=M,V=V); im=M.copy(); im[~V]=(255,0,255)
Image.fromarray(im[1440:]).save('w_low.png'); Image.fromarray(im[:1500,1950:2300]).save('w_climb.png'); Image.fromarray(im[:224,1950:]).save('w_top.png')
