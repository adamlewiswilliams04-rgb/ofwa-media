import sys,json,re,numpy as np,soundfile as sf
sys.path.insert(0,'..')
from kokoro_onnx import Kokoro
K=Kokoro('k.onnx','v.bin')
C=[('Tokyo',3140),('Hong Kong',3750),('New York',2700),('Paris',2040),('Geneva',2830),('Sydney',1910),('Singapore',1850),('London',1960),('Milan',1780),('Seoul',1950)]
o='zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split();T='x x twenty thirty forty fifty sixty seventy eighty ninety'.split()
def w(n):
    if n<20:return o[n]
    if n<100:return T[n//10]+('' if n%10==0 else ' '+o[n%10])
    return o[n//100]+' hundred'+('' if n%100==0 else ' and '+w(n%100))
J={}
def mk(k,t):
    a,sr=K.create(t,voice='bm_george',speed=1.12,lang='en-gb'); i=np.where(np.abs(a)>.012)[0]; a=a[max(0,i[0]-400):i[-1]+1600]; a=a/np.abs(a).max()*.85
    x=np.interp(np.arange(int(len(a)*48000/sr))*sr/48000,np.arange(len(a)),a); sf.write(f'{k}.wav',x.astype(np.float32),48000,subtype='PCM_16'); J[k]=dict(text=t,dur=round(len(x)/48000,3))
mk('d1','Now, the same money in Dubai.')
mk('d2',f'{w(862).capitalize()}.')
for i,(c,p) in enumerate(C):
    n=round(1e6/p); r=f'{p/1160:.1f}'.split('.')
    mk(f'{i}a',f'A million dollars buys you this in {c}.')
    mk(f'{i}b',('Just ' if n<400 else 'About ')+w(n)+' square feet.')
    mk(f'{i}c',f"That's {o[int(r[0])]} point {o[int(r[1])]} times the space.")
    mk(f'{i}e',f'Send this to someone paying {c} prices.')
json.dump(J,open('voice.json','w'),indent=1)
for k in ('d1','d2','0a','0b','0c','0e','1a','9a'): print(k,J[k])
