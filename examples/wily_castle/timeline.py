import numpy as np
FPS=30000/1001; N=6609
def beats():
    m=np.load('mus.npz');o,low,fr=m['o'],m['low'],float(m['fr']);P=fr*60/86.13;S=o.copy();B=np.full(len(o),-1)
    for i in range(int(2*P),len(o)):
        j=np.arange(i-int(1.6*P),i-int(.6*P));v=S[j]-9*np.log((i-j)/P)**2;k=v.argmax();S[i]=o[i]+v[k];B[i]=j[k]
    i=int(S[-int(2*P):].argmax()+len(S)-int(2*P));q=[]
    while i>=0:q.append(i);i=B[i]
    q=np.array(q[::-1]);e=np.array([low[max(0,i-3):i+4].max() for i in q]);ph=int(np.argmax([e[k::4].mean() for k in range(4)]));print('beats',len(q),'downbeat phase',ph,[round(float(e[k::4].mean()),2) for k in range(4)])
    return q/fr,ph,m['on'],fr
sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
def build():
    bt,ph,on,fr=beats();t=np.arange(N)/FPS;db=bt[ph::4];T={}
    k=np.searchsorted(bt,t+.02)-1;T['beat']=np.where(k>=0,np.exp(-np.maximum(t-bt[np.maximum(k,0)],0)*6.5),0)
    k=np.searchsorted(db,t+.02)-1;T['age']=np.where(k>=0,np.maximum(t-db[np.maximum(k,0)],0),9.)
    loud=np.interp(t,np.arange(len(on))/fr,np.convolve(on,np.ones(int(fr))/int(fr),'same'));T['loud']=loud/np.percentile(loud,95)
    snap=lambda x:db[np.abs(db-x).argmin()]
    P=np.zeros(N);mode=np.zeros(N);edge=np.full(N,1.6);Q=np.zeros(N);V=np.zeros(N);A=np.ones(N);yaw=np.zeros(N);pit=np.zeros(N);zoom=np.ones(N);knot=np.zeros(N)
    def paint(a,b,m,m2=None,up=1.6,dn=1.6,e=False):
        a,b=snap(a),snap(b);w=sm((t-a)/up)*(1-sm((t-b)/dn));P[:]=np.maximum(P,w);s=(t>=a-.1)&(t<b+dn);mode[s]=m;mode[(t>=b)&(t<b+dn)]=m if m2 is None else m2
        if e: edge[:]=np.minimum(edge,1.6-.87*sm((t-a-1)/2.5)*(1-sm((t-b+1.2)/2.2)))
        g=np.where(w>0,w,0);yaw[:]+=g*.10*np.sin((t-a)*.55);pit[:]+=g*.10*np.sin((t-a)*.4)
    # opening: knot of loose paint gathers into the castle
    P[t<9.5]=1;mode[t<12]=2;w=1-sm((t-9.3)/2);P[:]=np.maximum(P,np.where(t<12,w,0));Q[:]=np.where(t<8,1-sm((t-1.6)/3.4),0);A[:]=np.where(t<4,sm(t/2.0),1);knot[t<8]=0;yaw+=np.where(t<9,.45*(1-sm((t-1)/6)),0);pit+=np.where(t<9,-.5*(1-sm((t-1)/6)),0)
    edge[:]=np.where(t<11,np.minimum(edge,.62+1.0*sm((t-5)/5)),edge)
    for a,b,m,m2,e in [(19,28,0,1,1),(33.5,42,1,2,0),(47,56,2,0,1),(64,74,3,1,0),(78,88,0,3,1),(100,110,1,2,1),(122,133,2,0,0),(139,149,3,1,1),(159,171,0,2,1),(177,204,1,1,0)]: paint(a,b,m,m2,e=e)
    # weapon-menu pauses become set pieces
    st=np.load('stat.npy');q=np.where(st[:,2]>.5)[0];M=[(int(x[0]),int(x[-1])) for x in np.split(q,np.where(np.diff(q)>12)[0]+1) if len(x)>12];print('menus',M)
    j=0
    for i,(a,b) in enumerate(M):
        a,b=a/FPS,b/FPS;c=(a+b)/2;h=max((b-a)/2+.45,1.0);w=sm((h-np.abs(t-c))/min(.75,h*.6));P[:]=np.maximum(P,sm((h+.8-np.abs(t-c))/.7));s=np.abs(t-c)<h+.8;mode[s]=1
        if b-a>1.5: k=1 if j%2==0 else 3; j+=1
        else: k=0 if i%2==0 else 2
        if k==0: yaw+=w*.75*(1 if i%8<4 else -1);pit-=w*.55;zoom-=w*.12
        if k==1: Q[:]=np.maximum(Q,w);knot[s]=1+(j//2)%3;yaw+=w*.3*np.sin((t-c)*1.2)
        if k==2: V[:]=np.maximum(V,w);pit-=w*.35
        if k==3: Q[:]=np.maximum(Q,w);knot[s]=0 if j==2 else 3;pit-=w*.45
    # dragon falls -> black wait becomes the big 3-D knot -> castle -> bare canvas
    s=(t>=201);w=sm((t-202.6)/2.2)*(1-sm((t-213.6)/2.4));P[t>202]=1;mode[s]=1;Q[s]=np.maximum(Q[s],w[s]);knot[s]=np.where(t[s]<208.3,2,3)
    g=sm((t-203)/2)*(1-sm((t-213.4)/2.2));yaw+=g*.55*np.sin((t-203)*.6);pit-=g*.42;zoom-=g*.06
    end=sm((t-216.4)/3.9);edge[t>=214]=np.minimum(edge,1.6-2.75*end)[t>=214]
    P[t>=214]=1
    T.update(P=P,mode=mode,edge=edge,Q=np.clip(Q,0,1),V=V,A=A,yaw=yaw,pit=pit,zoom=zoom,knot=knot,t=t)
    import os
    if os.environ.get('RAW'):
        z=np.zeros(N);P=z+1;md=z
        K=np.r_[0.,db[db>1.5][::2]];K=np.r_[K,K[-1]+(K[-1]-K[-2])*np.arange(1,4)];T['phi']=np.interp(t,K,np.arange(len(K)));T['cyc']=np.interp(t,(K[1:]+K[:-1])/2,np.diff(K));print('passes',len(K),'seconds each',round(float(np.median(np.diff(K))),2))
        fr=np.arange(N);up=sm((fr-2600)/80)*(1-sm((fr-5075)/100));T['ang']=up*np.pi/2;fin=sm((t-216.3)/3.5);T['beat']=z;T['loud']=z+.8;T['age']=z+9;T['rad']=(fr<463)*1.;T['rr']=-260+1660*np.clip((t-.2)/8.6,0,1)**1.15;a=sm((fr-466)/95);T['push']=.56*(1-a)+.15*sm((fr-5600)/90)*(1-fin)+.56*fin;T['shift']=-257*(1-up)*(1-fin)*a   # walk: edge at right; climb: edge at top
        T.update(P=P,mode=md,edge=z+3,Q=z,V=z,A=z+1,yaw=z,pit=z,zoom=z+1,knot=z)
    r=np.load('track.npy');cam=np.load('cam.npy').copy();TY=np.cumsum(r[:,2]).astype(int);cam[:463,0]=0;cam[:463,1]=TY[:463];cam[5552:]=0;T['cam']=cam;T['P_share']=(P>.5).mean();return T
