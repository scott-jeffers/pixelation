import numpy as np
from multiprocessing import Pool
def load(): return np.memmap('nes.rgb',np.uint8,'r').reshape(-1,224,256,3)
C=[(dx,0) for dx in range(-14,15)]+[(0,dy) for dy in range(-16,17) if dy]
def job(r):
    a=load();out=[]
    prev=None
    for f in range(*r):
        g=a[f].astype(np.int16).sum(2)//3
        if f==r[0]: prev=a[f-1].astype(np.int16).sum(2)//3 if f else g
        P,G=prev.copy(),g
        ed=np.zeros((224,256),bool); ed[1:-1,1:-1]=(abs(G[1:-1,2:]-G[1:-1,:-2])+abs(G[2:,1:-1]-G[:-2,1:-1]))[...]>28
        ed[14:76,14:36]=False; ed[200:,228:]=False
        best=[]
        for dx,dy in C:   # world shift: g[y,x]==P[y+dy,x+dx]
            y0,y1=max(0,-dy)+2,min(224,224-dy)-2; x0,x1=max(0,-dx)+3,min(256,256-dx)-3
            m=ed[y0:y1,x0:x1]; d=abs(G[y0:y1,x0:x1]-P[y0+dy:y1+dy,x0+dx:x1+dx])[m]
            n=max(m.sum(),1); best.append((np.minimum(d,60).mean() if d.size else 0,dx,dy,n))
        z=[b for b in best if b[1]==0 and b[2]==0][0]; b=min(best)
        if b[0]>z[0]*.8 or z[3]<60: b=z
        out.append((f,b[1],b[2],b[0],z[0],z[3],G.mean())); prev=g
    return out
if __name__=='__main__':
    n=len(load()); s=list(range(0,n,150))+[n]
    with Pool(20) as p: r=np.array([q for o in p.map(job,list(zip(s[:-1],s[1:]))) for q in o])
    np.save('track.npy',r); X=np.cumsum(r[:,1]);Y=np.cumsum(r[:,2])
    print('range',X.min(),X.max(),Y.min(),Y.max())
    for f in range(0,n,120): print(f,int(X[f]),int(Y[f]),end=' | ')
    print(); bad=np.where(r[:,3]>14)[0]; print('poor matches',len(bad),[int(i) for i in bad[:140]])
    v=np.where(r[:,2]!=0)[0]; print('vertical runs',[(int(q[0]),int(q[-1]),int(r[q,2].sum())) for q in np.split(v,np.where(np.diff(v)>6)[0]+1)])
