import re,numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
def tex():
    s=open('carve.py').read();ns={'np':np};exec(s[s.index('def knot('):s.index('big=knot')],ns)
    k=ns['knot'](64,8,2.1,[((1,2),'v'),((5,2),'v'),((3,0),'h'),((3,4),'h'),((7,4),'v'),((1,6),'h'),((5,6),'h'),((7,0),'v')])
    return gaussian_filter(np.kron(k>=2,np.ones((4,4))).astype(float)*255,1.2,mode='wrap').astype(np.uint8).tobytes()
