"""Scales down the renders from scene.py, adds some grime, and puts them together. Needs: pip install numpy pillow"""
from PIL import Image,ImageFilter,ImageDraw
import numpy as np,os
os.chdir(os.path.dirname(os.path.abspath(__file__)))
rng=np.random.default_rng(3)
def load(n): return np.array(Image.open(f'renders/{n}.png').convert('RGBA')).astype(float)
def noise(h,w,s): return np.array(Image.fromarray((rng.random((h//s+2,w//s+2))*255).astype('uint8')).resize((w,h),3))/255
def grime(a,k,hole=False):
    h,w=a.shape[:2]; n=.5*noise(h,w,60)+.3*noise(h,w,18)+.2*noise(h,w,5); st=np.clip((n-.52)*4,0,1)[...,None]*k
    if hole: st[100:456,104:408]=0
    a[...,:3]=a[...,:3]*(1-st)+a[...,:3]*np.array([.62,.47,.34])*st
    x=a[...,:3]/255; a[...,:3]=np.clip(x+.22*(x-.42)*(1-abs(2*x-1)),0,1)*255; return a
def small(a,w,h):
    al=a[...,3:]/255; p=np.dstack([a[...,:3]*al,a[...,3:]]); q=np.dstack([np.array(Image.fromarray(p[...,i].astype('float32')).resize((w,h),Image.LANCZOS)) for i in range(4)]); q=np.clip(q,0,255)
    o=Image.fromarray(np.dstack([np.clip(q[...,:3]/np.maximum(q[...,3:]/255,1/255),0,255),q[...,3:]]).astype('uint8')); al=o.getchannel('A'); o=o.convert('RGB').filter(ImageFilter.UnsharpMask(.8,35,0)); o.putalpha(al); return o

def up(a): return np.array(Image.fromarray(a.astype('uint8')).resize((512,768),Image.LANCZOS)).astype(float) if a.shape[0]!=768 else a
S=Image.new('RGBA',(448,168),(0,0,0,0)); base=grime(up(load('d0')),.32,True); S.paste(small(base,64,96),(0,0))
m=Image.new('L',(512,768),0); ImageDraw.Draw(m).rectangle([116,112,400,446],fill=255); m=np.array(m.filter(ImageFilter.GaussianBlur(3))).astype(float)
for i,n in enumerate('12345'):
    a=up(load('d'+n)); x=a[...,:3]/255; a[...,:3]=(x*.80-.02).clip(0,1)*255; a[...,3]=np.minimum(a[...,3],m); S.paste(small(a,64,96),(64*(i+1),0))
g=Image.new('RGBA',(512,768),(200,215,220,0)); ImageDraw.Draw(g).rectangle([298,106,316,448],fill=(200,215,220,70)); S.paste(small(np.array(g).astype(float),64,96),(384,0))
sq=np.zeros((768,768,4)); sq[:,128:640]=base; S.paste(small(sq,64,64),(0,96)); S.paste(small(grime(load('ti'),.3),64,64),(64,96)); S.paste(small(grime(load('tw'),.3),32,72),(128,96)); 
# The rims and the glare go in front of the chlorine jar, which is a sprite from the game.
dev=S.crop((0,0,64,96)); front=S.crop((384,0,448,96))
for r in((13,8,51,13),(13,56,51,61)): front.paste(dev.crop(r),r[:2])
S.paste(front,(384,0)); S.save('../Art/Sprites.png')
