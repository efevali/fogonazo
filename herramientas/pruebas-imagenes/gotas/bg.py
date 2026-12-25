import numpy as np, cv2, cairocffi as C, random, math
W,H=1920,1080
random.seed(7); np.random.seed(7)
stops=[(0,(44,48,82)),(.28,(92,74,112)),(.47,(176,100,104)),(.62,(236,146,84)),(.72,(255,196,120)),(1,(255,206,140))]
ys=np.linspace(0,1,H); sky=np.stack([np.interp(ys,[s[0] for s in stops],[s[1][c] for s in stops]) for c in range(3)],-1)
sky=np.repeat(sky[:,None],W,1).astype(np.float32)
# nubes alargadas
n=np.zeros((H,W),np.float32)
for i,(a,b) in enumerate([(5,4),(10,9),(20,18),(40,40),(80,80)]):
    n+=cv2.resize(np.random.rand(b*2,a).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC)*.5**i
n=(n-n.min())/(n.max()-n.min()); m=np.clip((n-.48)*3.2,0,1)*np.clip(1.25-ys*1.5,0,1)[:,None]
cl=np.stack([np.interp(ys,[0,.4,.7],v) for v in [(62,150,255),(56,84,150),(84,92,104)]],-1)[:,None]
sky=sky*(1-m[...,None]*.7)+cl*m[...,None]*.7
yy,xx=np.mgrid[0:H,0:W]; g=np.exp(-(((xx-1230)/420.)**2+((yy-740)/190.)**2))
sky+=g[...,None]*np.array([70,60,30]); sky=np.clip(sky,0,255).astype(np.uint8)
s=C.ImageSurface(C.FORMAT_ARGB32,W,H); c=C.Context(s)
lights=[]
def layer(base,var,col,wmin,wmax,win,tank):
    x=-20
    while x<W:
        w=random.randint(wmin,wmax); h=base+random.uniform(-var,var); c.set_source_rgb(*col); c.rectangle(x,H-h,w,h); c.fill()
        if tank and random.random()<.6:
            tx=x+w*random.uniform(.2,.6); c.rectangle(tx,H-h-46,44,34); c.rectangle(tx+5,H-h-14,5,16); c.rectangle(tx+34,H-h-14,5,16); c.fill()
        if tank and random.random()<.6:
            ax=x+w*.8; c.set_line_width(3); c.move_to(ax,H-h); c.line_to(ax,H-h-80); c.stroke()
            for k in range(3): c.move_to(ax-20+k*4,H-h-76+k*14); c.line_to(ax+20-k*4,H-h-76+k*14); c.stroke()
        for wy in range(int(H-h+26),H-20,46):
            for wx in range(int(x+16),int(x+w-26),40):
                if random.random()<win:
                    t=random.choice([(1,.78,.42),(1,.68,.32),(1,.88,.62)]); c.set_source_rgb(*t); c.rectangle(wx,wy,18,24); c.fill(); lights.append((wx+9,wy+12,t,random.uniform(.35,1)))
        x+=w+random.randint(-4,14)
layer(390,70,(.42,.27,.33),110,220,.06,False)
layer(285,75,(.235,.16,.23),150,300,.13,True)
layer(130,45,(.10,.075,.125),220,400,.17,True)
a=np.frombuffer(s.get_data(),np.uint8).reshape(H,W,4).astype(np.float32); al=a[...,3:]/255
img=np.clip(sky*(1-al)+a[...,2::-1],0,255).astype(np.uint8)
def bokeh(im,rad,gain):
    o=cv2.resize(np.zeros_like(im),(W,H)); lay=np.zeros((H,W,3),np.uint8)
    for x,y,t,k in lights+street:
        d=np.zeros_like(lay[:1,:1]); r=int(rad*(.7+.5*k)); one=np.zeros((2*r+5,2*r+5,3),np.uint8)
        cv2.circle(one,(r+2,r+2),r,tuple(int(v*255*gain*k) for v in t),-1,cv2.LINE_AA)
        x0,y0=int(x)-r-2,int(y)-r-2; X0,Y0=max(0,x0),max(0,y0); X1,Y1=min(W,x0+one.shape[1]),min(H,y0+one.shape[0])
        if X1>X0 and Y1>Y0: lay[Y0:Y1,X0:X1]=cv2.add(lay[Y0:Y1,X0:X1],one[Y0-y0:Y1-y0,X0-x0:X1-x0])
    return cv2.add(im,cv2.GaussianBlur(lay,(0,0),1.6))
street=[(random.uniform(0,W),random.uniform(H-120,H-30),random.choice([(1,.6,.22),(1,.72,.4),(.95,.25,.16),(.5,.9,.75)]),random.uniform(.7,1.2)) for _ in range(16)]
def blur(im,sg):
    q=cv2.resize(im,(W//4,H//4),interpolation=cv2.INTER_AREA); return cv2.resize(cv2.GaussianBlur(q,(0,0),sg/4),(W,H),interpolation=cv2.INTER_CUBIC)
clear=bokeh(blur(img,13),17,.42)
lens=cv2.add(cv2.GaussianBlur(img,(0,0),4),0*img); lens=bokeh(lens,8,.8)
fog=blur(clear,46); fog=cv2.addWeighted(fog,.80,np.full_like(fog,(196,178,184)),.17,0)
for k,v in dict(clear=clear,lens=lens,fog=fog).items(): v.tofile(k+'.rgb')
cv2.imwrite('bg.jpg',np.vstack([cv2.resize(v,(960,540)) for v in (img,clear,fog)])[...,::-1])
