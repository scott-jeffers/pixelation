import numpy as np,json
from scipy.io import wavfile
from scipy.signal import stft
from scipy.ndimage import gaussian_filter1d as gf
r,x=wavfile.read('m.wav');x=x/32768;f,t,Z=stft(x,r,nperseg=1024,noverlap=1024-128);A=abs(Z);L=np.log1p(60*A);d=np.maximum(np.diff(L,axis=1,prepend=L[:,:1]),0);fr=r/128
on=d.sum(0);on=np.maximum(on-gf(on,40),0);on/=np.percentile(on,99);low=d[f<160].sum(0);low=np.maximum(low-gf(low,40),0);low/=np.percentile(low,99)
# tempo: autocorrelation peaks at beat, 2x, 4x
ac=np.correlate(on,on,'full')[len(on)-1:];ac/=ac[0]
b=np.arange(60,200,.1);s=np.array([sum(np.interp(k*fr*60/q,np.arange(len(ac)),ac) for k in (1,2,4,8)) for q in b]);print('top tempos',[(round(b[i],1),round(s[i],2)) for i in np.argsort(-s)[:400:25]])
# dynamic-programming beat track for the leading tempi
def dp(o,bpm,al=300):
    P=fr*60/bpm;S=o.copy();B=np.full(len(o),-1)
    for i in range(int(2*P),len(o)):
        j=np.arange(i-int(1.6*P),i-int(.6*P));v=S[j]-al/100*np.log((i-j)/P)**2*3;k=v.argmax()
        S[i]=o[i]+v[k];B[i]=j[k]
    i=int(S[-int(2*P):].argmax()+len(S)-int(2*P));q=[]
    while i>=0:q.append(i);i=B[i]
    q=np.array(q[::-1]);return q,o[q].mean(),np.std(np.diff(q))/P
o=gf(on,1.5)
for bpm in(86,115,129,172):
    q,m,j=dp(o,bpm);print(bpm,'mean onset on beat',round(float(m/o.mean()),2),'jitter',round(float(j),3),'n',len(q),'median bpm',round(60*fr/np.median(np.diff(q)),2))
rms=np.sqrt(np.convolve(x**2,np.ones(r)/r,'same'))[::r];print('rms/s',(20*np.log10(rms+1e-6)).round().astype(int).tolist())
np.savez('mus.npz',on=on,low=low,o=o,fr=fr,t=t)
