import os; os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'
import cv2,numpy as np,sys
src,out=sys.argv[1:3]; k=dict(a.split('=') for a in sys.argv[3:]); g=lambda n,d:float(k.get(n,d))
a=np.load(src).astype(np.float32); a=np.maximum(np.nan_to_num(a),0); H,W=a.shape[:2]; u=W/1920
q=cv2.resize(np.minimum(a,9),(W//4,H//4),interpolation=cv2.INTER_AREA); b=np.maximum(q-.75,0)
bl=sum(w*cv2.GaussianBlur(b,(0,0),s*u/4) for s,w in ((7,.10),(28,.10),(90,.09))); a+=cv2.resize(bl,(W,H),interpolation=cv2.INTER_LINEAR)*g('bloom',1)
a*=2**g('ev',.35)*np.array([g('r',.97),1,g('b',1.10)],np.float32)
L=(a@np.array([.2126,.7152,.0722],np.float32))[...,None]; a=np.maximum(L+(a-L)*g('sat',.93),0)
# curva fílmica por canal
A,B,C_,D,E=2.51,.03,2.43,.59,.14; x=a*g('x',.72); y=np.clip((x*(A*x+B))/(x*(C_*x+D)+E),0,1)
y=np.where(y<=.0031308,12.92*y,1.055*np.power(np.maximum(y,1e-6),1/2.4)-.055)
y=y+g('lift',.03)*(1-y)**3*np.array([1.05,.92,1.0])
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); r2=((xx-W/2)/W)**2*1.1+((yy-H*.55)/H)**2*1.5; y=y*(1-g('vig',.62)*np.clip(r2-.05,0,1))[...,None]
s=cv2.GaussianBlur(y.astype(np.float32),(0,0),1.1*u); y=y+(y-s)*g('sharp',.35)
y+=(cv2.GaussianBlur(np.random.default_rng(1).normal(0,1,(H,W)).astype(np.float32),(0,0),.7*u)*g('grain',.008))[...,None]
cv2.imwrite(out,(np.clip(y,0,1)*255+.5).astype(np.uint8)[...,::-1],[cv2.IMWRITE_JPEG_QUALITY,94])
