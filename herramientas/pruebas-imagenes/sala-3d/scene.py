import bpy, numpy as np, math, random, sys, os
from mathutils import Vector, Matrix
A=dict(a.split('=') for a in sys.argv[1:] if '=' in a)
SC=float(A.get('s','.5')); SPP=int(A.get('spp','48')); OUT=A.get('out','r.png'); BORD=A.get('b')
random.seed(5); rng=np.random.default_rng(5)
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene; col=S.collection; T=os.path.join(os.path.dirname(os.path.abspath(__file__)),'t','')
D0=8.0; F=1877.; EY=1.667
def P(px,py,d): s=F/(D0-d); return Vector(((px-960)/s,-d,EY-(py-354)/s))
def h(x):
    f=lambda v:((v+.055)/1.055)**2.4 if v>.04045 else v/12.92
    return tuple(f(int(x[i:i+2],16)/255) for i in (0,2,4))+(1,)
# ---------- materiales
M={}
def nt(name):
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree; n.nodes.clear(); o=n.nodes.new('ShaderNodeOutputMaterial'); b=n.nodes.new('ShaderNodeBsdfPrincipled'); n.links.new(b.outputs[0],o.inputs[0]); return m,n,b,o
def N(n,t,**k):
    x=n.nodes.new(t)
    for a,v in k.items():
        if hasattr(x,a): setattr(x,a,v)
        else: x.inputs[a].default_value=v
    return x
def flat(c,rough=.5,metal=0,spec=.5,coat=0,sheen=0,var=.12,bump=0,bs=60,emit=None,es=0,sub=0):
    k=('f',c,rough,metal,spec,coat,sheen,var,bump,bs,emit,es,sub)
    if k in M: return M[k]
    m,n,b,o=nt('f'+c); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal; b.inputs['Specular IOR Level'].default_value=spec; b.inputs['Coat Weight'].default_value=coat; b.inputs['Sheen Weight'].default_value=sheen
    tc=N(n,'ShaderNodeTexCoord'); no=N(n,'ShaderNodeTexNoise'); no.inputs['Scale'].default_value=7; no.inputs['Detail'].default_value=6; n.links.new(tc.outputs['Object'],no.inputs['Vector'])
    mr=N(n,'ShaderNodeMapRange'); mr.inputs['From Min'].default_value=.25; mr.inputs['From Max'].default_value=.75; mr.inputs['To Min'].default_value=1-var; mr.inputs['To Max'].default_value=1+var; n.links.new(no.outputs[0],mr.inputs[0])
    hs=N(n,'ShaderNodeHueSaturation'); hs.inputs['Color'].default_value=h(c); n.links.new(mr.outputs[0],hs.inputs['Value']); n.links.new(hs.outputs[0],b.inputs['Base Color'])
    if bump:
        n2=N(n,'ShaderNodeTexNoise'); n2.inputs['Scale'].default_value=bs; n2.inputs['Detail'].default_value=3; n.links.new(tc.outputs['Object'],n2.inputs['Vector']); bp=N(n,'ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.004; n.links.new(n2.outputs[0],bp.inputs['Height']); n.links.new(bp.outputs[0],b.inputs['Normal'])
    if emit: b.inputs['Emission Color'].default_value=h(emit); b.inputs['Emission Strength'].default_value=es
    if sub: b.inputs['Subsurface Weight'].default_value=sub; b.inputs['Subsurface Radius'].default_value=(.05,.02,.01)
    M[k]=m; return m
def wood(c1,c2,ax='x',rough=.42,sc=1.,coat=.15):
    k=('w',c1,c2,ax,rough,random.randint(0,3))
    if k in M: return M[k]
    m,n,b,o=nt('w'+c1+ax); b.inputs['Roughness'].default_value=rough; b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.3
    tc=N(n,'ShaderNodeTexCoord'); mp=N(n,'ShaderNodeMapping'); s={'x':(1.1,16,16),'y':(16,1.1,16),'z':(16,16,1.1)}[ax]; mp.inputs['Scale'].default_value=[v*sc for v in s]; mp.inputs['Location'].default_value=[random.uniform(0,50) for _ in range(3)]
    n.links.new(tc.outputs['Object'],mp.inputs[0]); no=N(n,'ShaderNodeTexNoise'); no.inputs['Scale'].default_value=1.5; no.inputs['Detail'].default_value=9; no.inputs['Roughness'].default_value=.62; no.inputs['Distortion'].default_value=.9; n.links.new(mp.outputs[0],no.inputs['Vector'])
    cr=N(n,'ShaderNodeValToRGB'); e=cr.color_ramp.elements; e[0].position=.32; e[0].color=h(c1); e[1].position=.68; e[1].color=h(c2); n.links.new(no.outputs[0],cr.inputs[0]); n.links.new(cr.outputs[0],b.inputs['Base Color'])
    bp=N(n,'ShaderNodeBump'); bp.inputs['Strength'].default_value=.12; bp.inputs['Distance'].default_value=.002; n.links.new(no.outputs[0],bp.inputs['Height']); n.links.new(bp.outputs[0],b.inputs['Normal']); M[k]=m; return m
def img(f,emit=0,rough=.5,alpha=False,bumpf=None,metal=0,trans=0):
    k=('i',f,emit,rough,alpha)
    if k in M: return M[k]
    m,n,b,o=nt('i'+f); t=N(n,'ShaderNodeTexImage'); t.image=bpy.data.images.load(T+f); n.links.new(t.outputs[0],b.inputs['Base Color']); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    if emit: n.links.new(t.outputs[0],b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=emit
    if alpha:
        n.links.new(t.outputs[1],b.inputs['Alpha'])
    if trans:
        b.inputs['Coat Weight'].default_value=.25; tr=N(n,'ShaderNodeBsdfTranslucent'); n.links.new(t.outputs[0],tr.inputs[0]); mx=N(n,'ShaderNodeMixShader'); mx.inputs[0].default_value=trans; tp=N(n,'ShaderNodeBsdfTransparent'); m2=N(n,'ShaderNodeMixShader'); b.inputs['Alpha'].default_value=1
        for l in list(b.inputs['Alpha'].links): n.links.remove(l)
        n.links.new(b.outputs[0],mx.inputs[1]); n.links.new(tr.outputs[0],mx.inputs[2]); n.links.new(t.outputs[1],m2.inputs[0]); n.links.new(tp.outputs[0],m2.inputs[1]); n.links.new(mx.outputs[0],m2.inputs[2]); n.links.new(m2.outputs[0],o.inputs[0])
    if bumpf:
        t2=N(n,'ShaderNodeTexImage'); t2.image=bpy.data.images.load(T+bumpf); t2.image.colorspace_settings.name='Non-Color'; bp=N(n,'ShaderNodeBump'); bp.inputs['Strength'].default_value=.35; bp.inputs['Distance'].default_value=.004; n.links.new(t2.outputs[0],bp.inputs['Height']); n.links.new(bp.outputs[0],b.inputs['Normal'])
        b.inputs['Coat Weight'].default_value=.12; b.inputs['Coat Roughness'].default_value=.22
    M[k]=m; return m
def fabric(c1,c2,sc=260,bump=.35,sheen=.35,rough=.85):
    k=('fab',c1,c2,sc)
    if k in M: return M[k]
    m,n,b,o=nt('fab'+c1); b.inputs['Roughness'].default_value=rough; b.inputs['Sheen Weight'].default_value=sheen; b.inputs['Sheen Roughness'].default_value=.4; b.inputs['Specular IOR Level'].default_value=.2
    tc=N(n,'ShaderNodeTexCoord'); no=N(n,'ShaderNodeTexNoise'); no.inputs['Scale'].default_value=5; no.inputs['Detail'].default_value=8; n.links.new(tc.outputs['Object'],no.inputs['Vector']); cr=N(n,'ShaderNodeValToRGB'); e=cr.color_ramp.elements; e[0].position=.3; e[0].color=h(c1); e[1].position=.7; e[1].color=h(c2); n.links.new(no.outputs[0],cr.inputs[0]); n.links.new(cr.outputs[0],b.inputs['Base Color'])
    v=N(n,'ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value=sc; n.links.new(tc.outputs['Object'],v.inputs['Vector']); bp=N(n,'ShaderNodeBump'); bp.inputs['Strength'].default_value=bump; bp.inputs['Distance'].default_value=.003; n.links.new(v.outputs[0],bp.inputs['Height']); n.links.new(bp.outputs[0],b.inputs['Normal']); M[k]=m; return m
def glass(tint='ffffff',rough=0,a=.12):
    m,n,b,o=nt('g'); tp=N(n,'ShaderNodeBsdfTransparent'); gl=N(n,'ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value=.05; mx=N(n,'ShaderNodeMixShader'); mx.inputs[0].default_value=a; tp.inputs[0].default_value=h(tint); n.links.new(tp.outputs[0],mx.inputs[1]); n.links.new(gl.outputs[0],mx.inputs[2]); n.links.new(mx.outputs[0],o.inputs[0]); return m
# ---------- geometría
def mesh(v,f,mat,uv=None,smooth=False,name='m'):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(x) for x in v],[],f); 
    if uv is not None:
        l=me.uv_layers.new(); 
        for p in me.polygons:
            for li in p.loop_indices: l.data[li].uv=uv[me.loops[li].vertex_index]
    if smooth: me.shade_smooth()
    me.materials.append(mat); ob=bpy.data.objects.new(name,me); col.objects.link(ob); return ob
def box(x0,x1,d0,d1,z0,z1,mat,bev=.004,seg=2):
    v=[(x,-d,z) for z in (z0,z1) for d in (d0,d1) for x in (x0,x1)]
    f=[(0,2,3,1)[::-1],(4,5,7,6)[::-1],(2,6,7,3)[::-1],(0,1,5,4)[::-1],(0,4,6,2)[::-1],(1,3,7,5)[::-1]]
    ob=mesh(v,f,mat); ob.data.validate(); 
    import bmesh; b=bmesh.new(); b.from_mesh(ob.data); bmesh.ops.recalc_face_normals(b,faces=b.faces); b.to_mesh(ob.data); b.free()
    if bev:
        m=ob.modifiers.new('b','BEVEL'); m.width=min(bev,.45*min(abs(x1-x0),abs(d1-d0),abs(z1-z0))); m.segments=seg; ob.data.shade_smooth(); ob.modifiers.new('w','WEIGHTED_NORMAL')
    return ob
def rot(ob,ang,piv,ax='Z'):
    p=Vector(piv); ob.data.transform(Matrix.Translation(p)@Matrix.Rotation(ang,4,ax)@Matrix.Translation(-p)); return ob
def quad(a,b,c,d,mat): return mesh([a,b,c,d],[(0,1,2,3)],mat,[(0,0),(1,0),(1,1),(0,1)])
def face(x0,x1,z0,z1,d,mat): return quad((x0,-d,z0),(x1,-d,z0),(x1,-d,z1),(x0,-d,z1),mat)
def grid(fn,nu,nv,mat,smooth=True):
    v=[];uv=[]
    for j in range(nv+1):
        for i in range(nu+1): v.append(fn(i/nu,j/nv)); uv.append((i/nu,j/nv))
    f=[(j*(nu+1)+i,j*(nu+1)+i+1,(j+1)*(nu+1)+i+1,(j+1)*(nu+1)+i) for j in range(nv) for i in range(nu)]
    return mesh(v,f,mat,uv,smooth)
def lathe(prof,c,mat,seg=64,sx=1,sy=1,ax='z'):
    v=[];f=[];c=Vector(c)
    for r,z in prof:
        for i in range(seg):
            a=2*math.pi*i/seg; q=Vector((r*math.cos(a)*sx,r*math.sin(a)*sy,z))
            if ax=='y': q=Vector((q.x,-q.z,q.y))
            v.append(c+q)
    for j in range(len(prof)-1):
        for i in range(seg): f.append((j*seg+i,j*seg+(i+1)%seg,(j+1)*seg+(i+1)%seg,(j+1)*seg+i))
    return mesh(v,f,mat,smooth=True)
def cyl(c,r,z0,z1,mat,seg=48,b=.003,ax='z',r1=None):
    r1=r if r1 is None else r1; b=min(b,r*.3); ob=lathe([(0,z0),(r-b,z0),(r-.3*b,z0+.3*b),(r,z0+b),(r1,z1-b),(r1-.3*b,z1-.3*b),(r1-b,z1),(0,z1)],c,mat,seg,ax=ax); m=ob.modifiers.new('e','EDGE_SPLIT'); m.split_angle=.9; return ob
def tube(pts,r,mat,smooth=True,taper=None):
    cu=bpy.data.curves.new('c','CURVE'); cu.dimensions='3D'; cu.bevel_depth=r; cu.bevel_resolution=5; cu.use_fill_caps=True
    if smooth and len(pts)>2:
        p=[Vector(q) for q in pts]; p=[p[0]*2-p[1]]+p+[p[-1]*2-p[-2]]; o=[]
        for i in range(1,len(p)-2):
            for k in range(12):
                t=k/12; a,b,c,d=p[i-1:i+3]; o.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
        o.append(p[-2]); pts=o
    s=cu.splines.new('POLY'); s.points.add(len(pts)-1)
    for i,q in enumerate(pts): s.points[i].co=(*q,1); s.points[i].radius=1 if taper is None else 1+(taper-1)*i/(len(pts)-1)
    s.use_smooth=True; cu.materials.append(mat); ob=bpy.data.objects.new('c',cu); col.objects.link(ob); return ob
def leg(x,d,x2,d2,z1,r1,r0,mat):  # pata cónica de (x,d,z1) a (x2,d2,0)
    return tube([(x,-d,z1),(x2,-d2,0.002)],r1,mat,False,r0/r1)
def soft(x0,x1,d0,d1,z0,z1,r,mat,puff=(0,0,0),n=22,wr=0,dim=None):
    v=[];f=[];idx={}; c=Vector(((x0+x1)/2,-(d0+d1)/2,(z0+z1)/2)); H=Vector(((x1-x0)/2,(d1-d0)/2,(z1-z0)/2)); I=Vector([max(a-r,.0001) for a in H]); ph=[random.uniform(0,9) for _ in range(6)]
    # muestreo más denso en los bordes
    g=[math.sin(math.pi/2*(2*i/n-1))**1 for i in range(n+1)]
    def vid(p):
        k=tuple(round(a,5) for a in p)
        if k in idx: return idx[k]
        q=Vector((p[0]*H.x,p[1]*H.y,p[2]*H.z)); cc=Vector([max(-I[a],min(I[a],q[a])) for a in range(3)]); dd=q-cc
        if dd.length>1e-9: q=cc+dd.normalized()*r
        u=[p[0],p[1],p[2]]
        for a in range(3):
            b1,b2=(a+1)%3,(a+2)%3
            if puff[a]: q[a]+=puff[a]*u[a]*(1-u[b1]**2)*(1-u[b2]**2)
        if wr:
            w=wr*(math.sin(q.x*31+ph[0])*math.sin(q.z*27+ph[1])+.6*math.sin(q.x*57+q.z*43+ph[2])); q+=Vector((0,-w,w*.5))
        idx[k]=len(v); v.append(c+q); return idx[k]
    for a in range(3):
        for sg in (-1,1):
            for i in range(n):
                for j in range(n):
                    q=[]
                    for ii,jj in ((i,j),(i+1,j),(i+1,j+1),(i,j+1)):
                        p=[0,0,0]; p[a]=sg; p[(a+1)%3]=g[ii]; p[(a+2)%3]=g[jj]; q.append(vid(p))
                    f.append(tuple(q) if sg>0 else tuple(q[::-1]))
    return mesh(v,f,mat,smooth=True)
def light(kind,loc,e,colr,size=.1,**k):
    l=bpy.data.lights.new('l',kind); l.energy=e; l.color=h(colr)[:3]
    if kind=='AREA': l.shape='RECTANGLE'; l.size=size; l.size_y=k.get('sy',size)
    else: l.shadow_soft_size=size
    if kind=='SPOT': l.spot_size=k.get('ang',2); l.spot_blend=k.get('blend',.5)
    ob=bpy.data.objects.new('l',l); ob.location=loc; col.objects.link(ob)
    if 'to' in k: ob.rotation_euler=(Vector(k['to'])-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    ob.visible_camera=False; ob.visible_glossy=k.get('gl',True); return ob
WAL=('41210f','7a4522'); TEAK=('5f3417','9a6032'); DRK=('2a1509','4d2913'); OAK=('9a6d3e','c79a62')
brass=flat('d9a94e',.3,.85,var=.05); chrome=flat('d6d6d4',.16,1,var=.02); black=flat('16151a',.38,var=.1); steel=flat('a9a8a4',.35,.9,var=.05); blackg=flat('0f0f12',.2)
# ================= habitación
RX=3.487
wallm=flat('dcc6a2',.75,var=.07,bump=.12,bs=140); 
x=-RX
while x<RX-.001: box(x+.0012,min(x+.1525,RX)-.0012,-.03,0,0,2.6,wallm,.006); x+=.1525
d=0
while d<8:
    for sx in (-1,1): 
        a=sx*RX; b=sx*(RX+.03); box(min(a,b),max(a,b),d+.0012,d+.1512,0,2.6,wallm,.006)
    d+=.1525
box(-4,4,-.06,-.031,0,2.7,flat('4a3a28',.9),0)
for sx in (-1,1): box(min(sx*(RX+.031),sx*(RX+.06)),max(sx*(RX+.031),sx*(RX+.06)),0,8,0,2.7,flat('4a3a28',.9),0)
ceil=flat('9c9aa2',.9,var=.03); box(-4,4,-.1,8.2,2.6,2.7,ceil,0)
mol=flat('cdbfb2',.6,var=.02); box(-RX,RX,0,.035,2.545,2.6,mol,.01,3); box(-RX,RX,0,.05,2.575,2.6,mol,.008,3)
for sx in (-1,1): box(min(sx*RX,sx*(RX-.04)),max(sx*RX,sx*(RX-.04)),0,8,2.555,2.6,mol,.01,3)
bas=wood(*DRK); box(-RX,RX,0,.018,0,.095,bas,.005)
for sx in (-1,1): box(min(sx*RX,sx*(RX-.018)),max(sx*RX,sx*(RX-.018)),0,8,0,.095,wood(*DRK,'y'),.005)
quad((-3.5,-6,0),(3.5,-6,0),(3.5,0,0),(-3.5,0,0),img('floor.jpg',rough=.5,bumpf='floor_h.jpg'))
# ================= ventana
wx0,wx1=P(612,0,0).x,P(1030,0,0).x; wz0,wz1=P(0,562,0).z,P(0,198,0).z; wd=wood(*DRK,'z'); wh=wood(*DRK)
face(wx0+.03,wx1-.03,wz0+.03,wz1-.03,.006,img('win.jpg',emit=.95,rough=.9))
m,n,b,o=nt('gl'); 
face(wx0+.03,wx1-.03,wz0+.03,wz1-.03,.014,glass(a=.006))
for a,b in ((wx0,wx0+.055),(wx1-.055,wx1),(P(820,0,0).x-.024,P(820,0,0).x+.024)): box(a,b,0,.06,wz0,wz1,wd,.006)
for a,b in ((wz0,wz0+.06),(wz1-.05,wz1),(P(0,378,0).z-.02,P(0,378,0).z+.02)): box(wx0,wx1,0,.064,a,b,wh,.006)
box(wx0-.05,wx1+.05,0,.12,wz0-.03,wz0+.005,wh,.006)
# cortinas
cur=fabric('a88226','d2aa3a',420,.2,.6,.8)
def curtain(x0,x1,seed):
    r=random.Random(seed); K=7.5; ph=[r.uniform(0,6) for _ in range(4)]; zt,zb=2.385,.12
    def fn(u,v):
        z=zt+(zb-zt)*v; amp=.034+.018*v; w=2*math.pi*K; uu=u+.012*math.sin(3*v+ph[0])*v+.012*math.sin(9*u+ph[2])
        s=math.sin(w*uu); y=.125+amp*(math.copysign(abs(s)**.75,s))+.012*math.sin(w*.5*uu+ph[1])*v; x=x0+(x1-x0)*(u+.016*math.sin(2*w*uu)*.5)+(.02*v*(u-.5)); return (x,-y,z)
    ob=grid(fn,220,40,cur); so=ob.modifiers.new('s','SOLIDIFY'); so.thickness=.004
c0,c1=P(531,0,.12).x,P(622,0,.12).x; c2,c3=P(1019,0,.12).x,P(1111,0,.12).x; curtain(c0,c1,1); curtain(c2,c3,2)
rz=P(0,173,.13).z; xa,xb=P(518,0,.13).x,P(1122,0,.13).x; tube([(xa,-.13,rz),(xb,-.13,rz)],.013,brass,False)
for x in (xa,xb): lathe([(0,-.03),(.02,-.024),(.029,0),(.02,.024),(0,.03)],(x,-.13,rz),brass,32)
for a,b in ((c0,c1),(c2,c3)):
    for i in range(8):
        x=a+(b-a)*(i+.5)/8; bpy.ops.mesh.primitive_torus_add(location=(x,-.13,rz-.012),rotation=(0,math.pi/2+.15,0),major_radius=.026,minor_radius=.0035); bpy.context.object.data.materials.append(brass); bpy.context.object.data.shade_smooth()
for x in (xa+.1,xb-.1): box(x-.01,x+.01,0,.13,rz-.012,rz+.004,brass)
# ================= sillón
so1=fabric('7f3f25','965230',330,.3,.3); 
X0,X1=-1.771,.569; ar=.285
soft(X0+.05,X1-.05,.06,.93,.09,.27,.03,so1)
soft(X0+.06,X1-.06,.05,.26,.1,.74,.05,so1)
for a in (X0,X1-ar): soft(a,a+ar,.10,.985,.09,.535,.055,so1,(.012,.004,.018),28)
w=(X1-X0-2*ar)/3; sx=[X0+ar+i*w for i in range(4)]
so2=fabric('8b4829','a45c37',330,.3,.3)
for i in range(3):
    soft(sx[i]+.004,sx[i+1]-.004,.33,.965,.245,.392,.045,so2,(.004,.012,.022),28,.0009)
    ob=soft(sx[i]+.002-(.05 if i==0 else 0),sx[i+1]-.002+(.05 if i==2 else 0),.16,.40,.37,.80,.06,so2,(.004,.035,.016),28,.0012); rot(ob,-.10,(0,-.3,.37),'X')
for x in (X0+.09,X1-.09):
    for d in (.18,.90): leg(x,d,x,d,.1,.026,.019,wood(*DRK,'z'))
# manta
prof=[(1.012,.135),(1.012,.30),(1.004,.385),(.95,.425),(.80,.432),(.55,.425),(.475,.44),(.462,.52),(.445,.62),(.415,.74),(.375,.822),(.30,.862),(.20,.862),(.12,.84),(.075,.72)]
pp=[Vector((0,-a,b)) for a,b in prof]; L=[0]
for i in range(1,len(pp)): L.append(L[-1]+(pp[i]-pp[i-1]).length)
def along(t):
    t*=L[-1]; i=max(1,min(len(L)-1,next((k for k in range(1,len(L)) if L[k]>=t),len(L)-1))); f=(t-L[i-1])/(L[i]-L[i-1]); g=lambda k:pp[max(0,min(len(pp)-1,k))]; a,b,c,d=g(i-2),g(i-1),g(i),g(i+1); return .5*((2*b)+(c-a)*f+(2*a-5*b+4*c-d)*f*f+(3*b-a-3*c+d)*f**3)
def qf(u,v):
    q=along(v); x=-1.505+.60*u-.03*v*(1 if v>.3 else v/.3)+.008*math.sin(v*23+2)*(1 if u in(0,1) else .5); w=.005*math.sin(u*19+v*9)+.004*math.sin(u*31-v*21); return (x,q.y-abs(w)*1.2-.002,q.z+abs(w)+.002)
ob=grid(qf,60,170,img('quilt.png',rough=.9)); s=ob.modifiers.new('s','SOLIDIFY'); s.thickness=.014; s.offset=1
def pillow(px,py,d,w,hh,mat,tilt,roll,T=.075,seed=0):
    c=P(px,py,d); r=random.Random(seed); a,b=r.uniform(0,6),r.uniform(0,6); R=Matrix.Rotation(tilt,4,'X')@Matrix.Rotation(roll,4,'Y')
    for sg in (-1,1):
        def fn(u,v):
            p,q=2*u-1,2*v-1; e=(1-p**4)*(1-q**4); t=T*max(0,e)**.55*(1+.10*math.sin(5*p+a)*math.sin(4*q+b)+.05*math.sin(11*p*q+a)); x=p*w/2*(1-.07*(1-q*q)); z=q*hh/2*(1-.07*(1-p*p)); return c+R@Vector((x,sg*t,z))
        grid(fn,48,48,mat)
    bd=[]
    for i in range(121):
        t=i/30; k=int(t)%4; f=2*(t-int(t))-1; p,q=[(f,-1),(1,f),(-f,1),(-1,-f)][k]; bd.append(c+R@Vector((p*w/2*(1-.07*(1-q*q)),0,q*hh/2*(1-.07*(1-p*p)))))
    tube(bd,.0045,mat,False)
pillow(610,642,.66,.335,.30,fabric('c08a10','dda820',500,.15,.5),-.22,.05,seed=1)
pillow(1011,642,.62,.31,.30,fabric('565c2c','6f7538',500,.15,.5),-.22,-.06,seed=4)
# ================= lámpara de arco
mar=flat('d3cfca',.25,var=.22); bx=(P(446,0,.52).x+P(486,0,.52).x)/2; box(bx-.082,bx+.082,.34,.52,0,.145,mar,.008,3)
pole=flat('d4d5d6',.28,.7,var=.02); px=P(475,0,.42).x; tube([(px,-.42,.14),(px,-.42,P(0,545,.42).z)],.0155,pole,False); cyl((px,-.42,0),.021,P(0,552,.42).z,P(0,543,.42).z+.012,chrome)
arc=[(474,548,.42),(474,490,.44),(484,430,.48),(508,372,.54),(545,330,.61),(592,306,.68),(640,299,.74),(690,307,.80),(738,337,.85),(778,387,.88),(805,440,.9),(821,487,.9)]
tube([P(*a) for a in arc],.0100,pole)
sc=P(822,543,.9); R=.199
pr=[(R*1.0,0),(R*1.005,.006)]+[(R*math.cos(a),R*.98*math.sin(a)+.004) for a in np.linspace(.04,1.42,26)]+[(.022,R*1.0),(.02,R*1.08),(.012,R*1.13),(0,R*1.13)]
lathe(pr,sc,flat('dca844',.3,.6,var=.06),96); lathe([(R*.985,.001)]+[(R*.97*math.cos(a),R*.95*math.sin(a)) for a in np.linspace(.04,1.5,20)],sc,flat('f3dfb4',.5,var=0),64)
lathe([(0,.0),(.03,.012),(.042,.045),(.03,.08),(0,.09)],sc+Vector((0,0,.035)),flat('fff0cc',.5,emit='ffd899',es=14,var=0),24)
col.objects[-1].visible_shadow=False; light('POINT',sc+Vector((0,0,.045)),43,'ffdcae',.045)
# ================= mesa ratona
tw=wood('341c10','5a3520'); tx0,tx1=-1.0,.134; 
box(tx0,tx1,1.56,2.4,.285,.327,tw,.007,3); box(tx0+.05,tx1-.05,1.62,2.34,.245,.287,tw,.003); box(tx0+.05,tx1-.05,1.64,2.32,.095,.115,tw,.004)
for x in (tx0+.055,tx1-.055):
    for d in (1.62,2.345): leg(x,d,x,d,.29,.026,.016,wood('26130a','4a2815','z'))
def book(c,w,dd,t,mat,ang,z): 
    a=box(c[0]-w/2,c[0]+w/2,c[1]-dd/2,c[1]+dd/2,z,z+t,mat,.002); b=box(c[0]-w/2+.004,c[0]+w/2+.0-.004,c[1]-dd/2+.004,c[1]+dd/2+.002,z+.004,z+t-.004,flat('e6dcc4',.9),0); rot(a,ang,(c[0],-c[1],0)); rot(b,ang,(c[0],-c[1],0))
book((-.66,2.12),.29,.24,.028,flat('a81f1c',.45),.06,.115); book((-.30,2.10),.24,.21,.024,flat('1d5c8c',.45),-.05,.115)
# mahjong
iv=flat('f0e6cb',.28,coat=.4,var=.03); gr=flat('25804c',.3,coat=.4,var=.06); tz=.327
TW,TH,TD=.0582,.076,.036; gap=.0605
x0=P(661,0,2.27).x; ti=img('tiles.png',rough=.3)
for i in range(11):
    x=x0+i*gap; box(x,x+TW,2.235,2.262,tz,tz+TH,iv,.006,3); box(x,x+TW,2.222,2.236,tz,tz+TH,gr,.004,2)
    q=face(x+.004,x+TW-.004,tz+.005,tz+TH-.005,2.2625,ti); 
    for l,u in zip(q.data.uv_layers[0].data,((i+.06)/11,(i+.94)/11,(i+.94)/11,(i+.06)/11)): l.uv=(u,l.uv[1])
def stack(x,d,n=2,al='x'):
    a,b=(TW,TH) if al=='x' else (TH,TW)
    for k in range(n): j=random.uniform(-.0012,.0012); box(x+j,x+a+j,d,d+b,tz+k*TD,tz+k*TD+.012,iv,.003,2); box(x+j,x+a+j,d,d+b,tz+k*TD+.0115,tz+k*TD+TD-.001,gr,.005,2)
for i in range(6): stack(-.86+i*.0595,1.72)
for i in range(3): stack(-.985,1.76+i*.0595,al='y')
for i in range(6): stack(-.86+i*.0595,1.97)
for i in range(3): stack(-.495,1.76+i*.0595,al='y')
# estuche
ca=wood('4a2412','7a4222'); vel=flat('7c1a22',.95,sheen=.6); cx0,cx1=P(832,0,2.12).x,P(932,0,2.12).x; cd0,cd1=1.86,2.10
box(cx0,cx1,cd0,cd1,tz,tz+.012,ca,.002)
for a in ((cx0,cx1,cd1-.012,cd1),(cx0,cx1,cd0,cd0+.012),(cx0,cx0+.012,cd0,cd1),(cx1-.012,cx1,cd0,cd1)): box(*a,tz,tz+.07,ca,.002)
box(cx0+.012,cx1-.012,cd0+.012,cd1-.012,tz+.012,tz+.03,vel,0)
for i in range(9):
    for j in range(3): 
        u=cx0+.018+i*(cx1-cx0-.036)/9; v_=cd0+.02+j*.068; box(u,u+.029,v_,v_+.062,tz+.03,tz+.064+.004*j*0,iv,.004,2); k=random.randrange(11); q=quad((u+.002,-(v_+.059),tz+.0645),(u+.027,-(v_+.059),tz+.0645),(u+.027,-(v_+.003),tz+.0645),(u+.002,-(v_+.003),tz+.0645),ti)
        for l,uu in zip(q.data.uv_layers[0].data,((k+.06)/11,(k+.94)/11,(k+.94)/11,(k+.06)/11)): l.uv=(uu,l.uv[1])
lid=[]
for a in ((cx0,cx1,cd0-.03,cd0-.02,tz+.07,tz+.285,ca),(cx0+.012,cx1-.012,cd0-.019,cd0-.016,tz+.082,tz+.273,vel),(cx0,cx0+.012,cd0-.02,cd0+.012,tz+.07,tz+.285,ca),(cx1-.012,cx1,cd0-.02,cd0+.012,tz+.07,tz+.285,ca),(cx0,cx1,cd0-.02,cd0+.012,tz+.273,tz+.285,ca),(cx0,cx1,cd0-.02,cd0+.012,tz+.07,tz+.082,ca)): rot(box(*a[:6],a[6],.002),.16,(0,-cd0,tz+.07),'X')
for x in (cx0+.06,cx1-.06): box(x-.011,x+.011,cd1,cd1+.004,tz+.042,tz+.066,brass,.002)
# tetera y dados
cer=flat('4b3222',.28,coat=.5,var=.25); tc=P(957,790,2.13); tc.z=tz
lathe([(0,0),(.034,0),(.05,.012),(.0625,.038),(.06,.062),(.045,.082),(.028,.09),(.030,.094),(.022,.102),(.008,.107),(.0075,.113),(.012,.12),(.009,.129),(0,.131)],tc,cer,56)
tube([tc+Vector(a) for a in ((-.052,0,.03),(-.075,-.004,.045),(-.084,-.005,.068),(-.097,-.006,.08))],.013,cer,taper=.55)
tube([tc+Vector(a) for a in ((.05,0,.068),(.078,0,.074),(.09,0,.05),(.078,0,.026),(.056,0,.024))],.0065,cer)
for px,py in ((916,793),(983,795)):
    c=P(px,py,2.26); c.z=tz; lathe([(0,0),(.014,0),(.021,.012),(.0235,.03),(.021,.03),(.018,.014),(0,.008)],c,flat('efe9dc',.25,coat=.5),32); cyl(c,.0195,.018,.0215,flat('6a4a1a',.1),24)
# ================= alfombra
rx=[(-1.45,1.28),(.66,1.28),(.58,3.115),(-1.36,3.115)]
quad(*[(a,-b,.012) for a,b in rx[::-1]],flat('d2b88c',1,var=.1))
NB=230000
u,v=rng.random(NB),rng.random(NB); e=rng.random(NB)<.05; v[e]=np.where(rng.random(e.sum())<.7,1,0); e2=rng.random(NB)<.02; u[e2]=rng.integers(0,2,e2.sum())
q=np.array(rx); b0=(q[0]*(1-u)[:,None]+q[1]*u[:,None])*(1-v)[:,None]+(q[3]*(1-u)[:,None]+q[2]*u[:,None])*v[:,None]
an=-1.4+.55*np.sin(b0[:,0]*23+2*np.sin(b0[:,1]*17))+.5*np.sin(b0[:,1]*29+b0[:,0]*13)+rng.normal(0,.8,NB); ln=rng.uniform(.028,.05,NB); le=rng.uniform(.35,.95,NB)
dx,dy=np.cos(an)*le,np.sin(an)*le; w_=rng.uniform(.0016,.0032,NB); wa=rng.uniform(0,np.pi,NB); wx,wy=np.cos(wa)*w_,np.sin(wa)*w_
V=np.zeros((NB,5,3)); B=np.stack([b0[:,0],-b0[:,1],np.full(NB,.01)],1); mid=B+np.stack([dx*ln*.35,dy*ln*.35,ln*.62],1); tip=B+np.stack([dx*ln,dy*ln,ln*.85],1); W_=np.stack([wx,wy,0*wx],1)
V[:,0]=B-W_;V[:,1]=B+W_;V[:,2]=mid-W_*.8;V[:,3]=mid+W_*.8;V[:,4]=tip
i0=np.arange(NB)*5; q4=np.stack([i0,i0+1,i0+3,i0+2],1); t3=np.stack([i0+2,i0+3,i0+4],1)
me=bpy.data.meshes.new('fur'); me.vertices.add(NB*5); me.vertices.foreach_set('co',V.ravel()); me.loops.add(NB*7); me.loops.foreach_set('vertex_index',np.concatenate([q4.ravel(),t3.ravel()]).astype(np.int32)); me.polygons.add(NB*2); me.polygons.foreach_set('loop_start',np.concatenate([np.arange(NB)*4,NB*4+np.arange(NB)*3]).astype(np.int32)); me.update(calc_edges=True)
fm=flat('fbeccb',.8,var=.06,sheen=.3,spec=.2); me.materials.append(fm); col.objects.link(bpy.data.objects.new('fur',me))
# ================= puf
le_=flat('6e2f18',.42,var=.2,bump=.25,bs=90,coat=.1); pc=Vector((1.285,-2.45,0)); 
lathe([(0,0),(.158,0),(.172,.014),(.182,.06),(.184,.12),(.180,.18),(.172,.208),(.160,.224),(.10,.236),(.03,.238),(0,.237)],pc,le_,72)
st=flat('d8bd8a',.8); 
for z,r in ((.209,.1725),(.016,.1735)): tube([pc+Vector((r*math.cos(a),r*math.sin(a),z)) for a in np.linspace(0,2*math.pi,60)],.0032,flat('4a1d0e',.5),False)
for k in range(8):
    a=k*math.pi/4+.2; tube([pc+Vector((r*math.cos(a),r*math.sin(a),z)) for r,z in ((.022,.2395),(.10,.2375),(.158,.226))],.0013,st)
    tube([pc+Vector((.184*math.cos(a)*q,.184*math.sin(a)*q,z)) for q,z in ((.945,.205),(.99,.17),(1.004,.12),(.995,.06),(.95,.018))],.0016,flat('4a1d0e',.5))
tube([pc+Vector((.055*(1+.25*math.cos(8*a))*math.cos(a),.055*(1+.25*math.cos(8*a))*math.sin(a),.2395)) for a in np.linspace(0,2*math.pi,90)],.0013,st,False)
# ================= escritorio
dw=wood('5a3420','8d5a34'); dz=wood('4a2a18','70452a','z'); ex0,ex1=-3.19,-2.095
box(ex0,ex1,.08,.82,.625,.665,dw,.006,3); box(ex0+.04,ex1-.04,.76,.785,.53,.626,dw,.003); box(ex1-.065,ex1-.045,.12,.78,.53,.626,wood('4a2814','7d4a26','y'),.002); box(ex0+.045,ex0+.065,.12,.78,.53,.626,dw,.002)
box(-2.87,-2.44,.785,.795,.54,.618,wood('5a3219','8a5630'),.004); tube([P(248,636,.81),P(251,639,.825),P(278,639,.825),P(281,636,.81)],.005,brass)
for x in (ex0+.055,ex1-.055):
    for d in (.14,.77): box(x-.026,x+.026,d-.026,d+.026,0,.626,dz,.004)
box(ex0+.05,ex1-.05,.13,.77,.14,.165,dw,.004)
# cajas bajo el escritorio
def cbox(x0,x1,d0,d1,z0,z1,c): box(x0,x1,d0,d1,z0,z1-.02,flat(c,.55,var=.1),.004); box(x0-.004,x1+.004,d0-.004,d1+.004,z1-.028,z1,flat(c,.5,var=.1),.004)
cbox(-2.98,-2.66,.25,.6,.165,.33,'97201c')
for i,c in enumerate(('c07f28','1f4f86','1f6b46')): cbox(-2.62+.004*i,-2.345,.25,.62,.165+i*.066,.165+(i+1)*.066,c); box(-2.51,-2.455,.624,.628,.19+i*.066,.203+i*.066,steel,.001)
x=-2.32
for w_,hh,c in ((.028,.2,'d8d4ca'),(.026,.215,'2a4a86'),(.03,.2,'d8d4ca'),(.024,.21,'a32a26'),(.028,.19,'24406e'),(.024,.2,'7c3a1e')): rot(box(x,x+w_,.36,.6,.165,.165+hh,flat(c,.5),.002),0.0,(0,0,0)); x+=w_+.002
# osciloscopio
os_=flat('b9b4a6',.45,var=.05); ox0,ox1,oz=-3.10,-2.745,.68; box(ox0,ox1,.2,.60,oz,oz+.265,os_,.012,3); fd=.603
box(ox0+.012,ox1-.012,.59,fd,oz+.014,oz+.25,flat('2c2f30',.5),.004); box(ox0+.022,ox0+.205,fd,fd+.006,oz+.04,oz+.225,black,.012,3); face(ox0+.034,ox0+.193,oz+.052,oz+.212,fd+.0075,img('scope.png',emit=2.2,rough=.2))
for i in range(2):
    for j in range(4): cyl((ox0+.245+i*.055,-fd,oz+.055+j*.05),.0135 if (i+j)%3 else .018,0,.016,black if j%2 else steel,20,ax='y')
for x in (ox0+.03,ox1-.03): box(x-.015,x+.015,.5,.57,.665,.681,black,.003)
tube([(ox0+.09,-.30,oz+.262),(ox0+.10,-.30,oz+.29),(ox1-.10,-.30,oz+.29),(ox1-.09,-.30,oz+.262)],.008,black)
# lámpara de escritorio
lb=P(368,0,.42).x; cyl((lb,-.42,0),.052,.665,.685,blackg,40); e=P(359,464,.40); hd=P(303,484,.46); tube([(lb,-.42,.68),e],.0075,blackg,False); tube([e,hd],.0065,blackg,False); lathe([(0,-.016),(.013,-.01),(.016,0),(.013,.01),(0,.016)],e,blackg,20)
hc=P(297,511,.48); lathe([(.077,0),(.079,.003),(.066,.028),(.040,.052),(.033,.062),(.032,.098),(.026,.112),(.010,.118),(0,.118)],hc,flat('17161a',.3,coat=.4,var=.02),56); lathe([(.075,.001),(.062,.026),(.034,.05),(0,.055)],hc,flat('f2e4c4',.5,var=0),40)
lathe([(0,.005),(.02,.012),(.024,.028),(0,.045)],hc,flat('fff0cc',.5,emit='ffdc9c',es=22,var=0),20); col.objects[-1].visible_shadow=False; light('POINT',hc+Vector((0,0,.012)),11,'ffdcae',.022)
# gavetero
gx0,gx1=-2.41,-2.15; box(gx0,gx1,.12,.36,.665,1.01,wood('3a2012','5e361c','z'),.005)
for i in range(4):
    for j in range(6): a=gx0+.018+i*.0575; z=.683+j*.0535; box(a,a+.051,.355,.366,z,z+.046,flat('d9cdb4',.4,var=.08),.003); box(a+.015,a+.036,.366,.373,z+.018,z+.026,steel,.001)
# estación, frascos, placa, vaso
gx,gd=-2.29,.62; rot(box(gx-.11,gx+.11,gd-.09,gd+.09,.668,.745,flat('24252a',.4),.008,3),0,(0,0,0)); face(gx-.035,gx+.045,.69,.72,gd+.0905,img('led.png',emit=3))
cyl((gx+.08,-(gd+.09),.705),.012,0,.012,steel,20,ax='y'); 
q=quad((-2.77,-.68,.6675),(-2.46,-.68,.6675),(-2.46,-.53,.6675),(-2.77,-.53,.6675),img('bread.png',rough=.5)); box(-2.775,-2.455,.525,.685,.6655,.667,flat('ece8dc',.5),0)
for i in range(9): c=Vector((-2.74+i*.032,-.6+.03*math.sin(i*2.3),.667)); box(c.x-.007,c.x+.007,-c.y-.004,-c.y+.004,.672,.688,flat(['c0392b','2d6a9f','d9a520','1f1f22'][i%4],.35),.003)
for px in (314,335): 
    c=P(px,585,.36); c.z=.666; lathe([(.026,0),(.027,.05),(.024,.056)],c,glass('dfe9e4',a=.16),28); cyl(c,.022,.003,.034,flat(['c8a368','a9a49a'][px>320],.6,bump=.8,bs=300),20); cyl(c,.026,.056,.064,steel,28)
c=P(253,611,.70); c.z=.665; lathe([(0,0),(.034,0),(.036,.085),(.032,.085),(.031,.004)],c,flat('2b2c30',.5),30)
for i,(cc,a,b) in enumerate((('c23a28',-.028,.01),('d9d2c4',.012,.02),('2a5b8c',.028,0),('c23a28',0,-.018),('1c1c1f',-.012,-.01))): tube([c+Vector((a*.4,b*.4,.02)),c+Vector((a,b,.15-.008*i))],.0055,flat(cc,.4),False)
# cables
cb=flat('141316',.5)
for pts in ([(250,600,.72),(215,612,.83),(170,618,.86),(163,660,.86),(172,712,.85),(186,745,.84)],[(255,606,.74),(225,618,.84),(196,622,.86),(184,665,.86),(176,715,.85)],[(400,598,.70),(428,602,.55),(428,660,.4),(418,720,.4),(425,757,.45),(446,768,.44)],[(402,602,.66),(414,606,.55),(415,660,.45),(412,715,.45),(425,764,.5),(448,770,.52)]): tube([P(*a) for a in pts],.0052,cb)
tube([P(372,575,.45),P(362,566,.5),P(378,560,.48),P(385,578,.5),P(380,590,.55)],.0035,flat('b8261c',.4))
# banqueta
sw=wood('3a1d0e','6a3a1c'); sc_=Vector((-2.57,-1.45,0)); lathe([(0,.465),(.112,.465),(.125,.474),(.128,.486),(.122,.497),(.105,.499),(.06,.495),(0,.494)],sc_,wood('5a3018','8a5228'),56)
for k in range(4):
    a=k*math.pi/2+.55; tube([sc_+Vector((.075*math.cos(a),.075*math.sin(a),.468)),sc_+Vector((.155*math.cos(a),.155*math.sin(a),.002))],.0125,sw,False,.8)
tube([sc_+Vector((.128*math.cos(a),.128*math.sin(a),.17)) for a in np.linspace(0,2*math.pi,50)],.0052,steel,False)
# estante, libros, radio
box(-3.18,-2.16,0,.24,1.637,1.672,wood('3d2010','6a3c1e'),.004); x=-3.12
for w_,hh,c in ((.05,.165,'1f4f62'),(.026,.20,'9b2620'),(.03,.20,'8c221d'),(.05,.205,'2a1a16'),(.045,.185,'cfc4ae'),(.055,.155,'1f5a3e'),(.05,.21,'9b2620'),(.05,.21,'a32c22'),(.05,.212,'8c221d'),(.03,.175,'1f5a3e'),(.032,.195,'236645'),(.03,.2,'1f5a3e'),(.045,.17,'4a261a'),(.04,.17,'3a1d15')):
    box(x,x+w_-.0015,.04,.20,1.672,1.672+hh,flat(c,.5,var=.12),.005,2)
    for z in (.16,.80): box(x+.001,x+w_-.0025,.2,.2012,1.672+hh*z,1.672+hh*z+.006,flat('c9a24a',.4,.6),0)
    x+=w_
ra0,ra1=-2.575,-2.2; box(ra0,ra1,.03,.20,1.674,1.85,wood('42220f','6f3f1e'),.022,4); box(ra0+.02,ra0+.19,.2,.206,1.70,1.825,flat('6b5638',.9,bump=1,bs=700),.008); 
for i in range(9): box(ra0+.026,ra0+.184,.206,.209,1.71+i*.0128,1.713+i*.0128,flat('8a734c',.7),0)
face(ra0+.215,ra1-.03,1.785,1.822,.2035,img('dial.png',emit=.0,rough=.3)); box(ra0+.208,ra1-.023,.2,.202,1.778,1.829,brass,.002); face(ra0+.215,ra1-.03,1.785,1.822,.2045,flat('f2cf8a',.4,emit='ffcf80',es=.6,var=0))
for x in (ra0+.245,ra0+.315): cyl((x,-.2,1.735),.019,0,.018,flat('e2d3b0',.35),28,ax='y')
# tablero perforado
g0,g1,gz0,gz1=-3.142,-2.276,.89,1.569
m,n,b,o=nt('peg'); tcn=N(n,'ShaderNodeTexCoord'); sx_=N(n,'ShaderNodeVectorMath'); sx_.operation='SCALE'; sx_.inputs['Scale'].default_value=1/.034; n.links.new(tcn.outputs['Object'],sx_.inputs[0]); fr=N(n,'ShaderNodeVectorMath'); fr.operation='FRACTION'; n.links.new(sx_.outputs[0],fr.inputs[0]); sp=N(n,'ShaderNodeSeparateXYZ'); n.links.new(fr.outputs[0],sp.inputs[0]); cm=N(n,'ShaderNodeCombineXYZ'); n.links.new(sp.outputs[0],cm.inputs[0]); n.links.new(sp.outputs[2],cm.inputs[1]); ds=N(n,'ShaderNodeVectorMath'); ds.operation='DISTANCE'; ds.inputs[1].default_value=(.5,.5,0); n.links.new(cm.outputs[0],ds.inputs[0]); lt=N(n,'ShaderNodeMath'); lt.operation='LESS_THAN'; lt.inputs[1].default_value=.15; n.links.new(ds.outputs['Value'],lt.inputs[0]); mx=N(n,'ShaderNodeMixRGB'); mx.inputs[1].default_value=h('b98a54'); mx.inputs[2].default_value=h('3a2412'); n.links.new(lt.outputs[0],mx.inputs[0]); n.links.new(mx.outputs[0],b.inputs['Base Color']); b.inputs['Roughness'].default_value=.8
box(g0,g1,.012,.024,gz0,gz1,m,.003)
for a in ((g0-.012,g0,gz0-.012,gz1+.012),(g1,g1+.012,gz0-.012,gz1+.012)): box(a[0],a[1],0,.03,a[2],a[3],wood(*TEAK,'z'),.002)
for a in ((gz0-.012,gz0),(gz1,gz1+.012)): box(g0,g1,0,.03,a[0],a[1],wood(*TEAK),.002)
Q=lambda px,py:P(px,py,.045)
for px,c in ((238,'b3231d'),(251,'d8941f'),(264,'1c6f7e'),(277,'2a7a43'),(290,'1b1b1e')):
    t=Q(px,396); lathe([(0,.0),(.012,.0),(.0165,.008),(.0165,.05),(.019,.06),(.019,.095),(.013,.108),(0,.108)],t+Vector((0,0,-.105)),flat(c,.3,coat=.3),20); tube([t+Vector((0,0,-.105)),t+Vector((0,0,-.285))],.0042,chrome,False); box(t.x-.022,t.x+.022,.024,.05,t.z-.112,t.z-.104,steel,.002)
def pliers(px,py,sc,open_,c):
    t=Q(px,py); 
    for sg in (-1,1): tube([t+Vector((sg*.004,0,0)),t+Vector((sg*(.012+open_*.4),0,-.05*sc)),t+Vector((sg*(.02+open_),0,-.11*sc)),t+Vector((sg*(.013+open_*.7),0,-.17*sc))],.0085,flat(c,.35,coat=.3)); tube([t+Vector((sg*.006,0,-.005)),t+Vector((sg*.008,0,.035)),t+Vector((sg*.002,0,.085*sc))],.0085,steel,taper=.35)
    cyl(t+Vector((0,0,-.004)),.013,-.008,.014,steel,20,ax='y')
pliers(322,421,.85,.002,'b3231d'); pliers(237,489,.8,.014,'b3231d')
for px,py,c in ((357,414,'a3201c'),(391,414,'1b1b1e'),(357,452,'c98a24'),(391,452,'1f6b43')):
    t=Q(px,py); cyl(t,.055,-.02,.006,flat('ece4d2',.4),48,ax='y'); cyl(t,.040,.004,.012,flat(c,.4,bump=.6,bs=250),40,ax='y'); cyl(t,.014,.01,.016,flat('ece4d2',.4),24,ax='y'); cyl(t,.007,.012,.018,black,16,ax='y')
bpy.ops.mesh.primitive_torus_add(location=Q(268,506),rotation=(math.pi/2,0,0),major_radius=.062,minor_radius=.008); bpy.context.object.data.materials.append(black); bpy.context.object.data.shade_smooth()
a,b=Q(340,512),Q(410,495); w3=Vector((0,0,.028)); mesh([a-w3*1.0,b-w3*1.6,b+w3*.7,a+w3*.2]+[q+Vector((0,.004,0)) for q in (a-w3*1.0,b-w3*1.6,b+w3*.7,a+w3*.2)],[(0,1,2,3),(0,3,7,4),(3,2,6,7)],steel)
# cajas a la izquierda
cd=flat('a87a4a',.85,var=.1,bump=.3,bs=40); cdd=flat('8f6438',.9,var=.1)
rot(box(-3.42,-2.87,1.55,1.86,0,.19,flat('b59a72',.85,var=.1),.005),0,(0,0,0)); box(-3.425,-2.862,1.545,1.866,.15,.195,flat('7c7a78',.6),.004)
for i in range(3): box(-3.40+.01*i,-2.96-.02*i,1.58,1.83,.197+i*.034,.229+i*.034,flat(['4a5a62','55656c','3f4f58'][i],.5),.004); box(-3.38,-2.98,1.829,1.832,.207+i*.034,.216+i*.034,flat('cfc8b8',.8),0)
box(-3.44,-2.865,1.02,1.42,0,.245,cd,.004); box(-3.2,-3.05,1.4205,1.422,.0,.245,flat('c79f68',.4),0); box(-2.99,-2.93,1.4205,1.4225,.11,.135,flat('3a2412',.9),.003)
bx0,bx1,b0_,b1_,z0,z1=-3.45,-2.98,1.0,1.36,.247,.42
for a in ((bx0,bx1,b1_-.006,b1_),(bx0,bx1,b0_,b0_+.006),(bx0,bx0+.006,b0_,b1_),(bx1-.006,bx1,b0_,b1_)): box(*a,z0,z1,cd,.001)
box(bx0,bx1,b0_,b1_,z0,z0+.006,cdd,0)
for i,c in enumerate(('6b7d3e','9c7a48','2d5c5a','8a4a2a','c9b48a','2f6a58','55402c')): rot(box(-3.42+i*.058,-3.42+i*.058+.04,1.05,1.32,.27,.42+random.uniform(.0,.045),flat(c,.6),.003),random.uniform(.05,.22),(-3.4+i*.058,-1.2,.27),'Y')
mesh([(bx1,-b1_,z1),(bx1,-b0_,z1),(bx1+.09,-b0_,z1-.05),(bx1+.09,-b1_,z1-.05)],[(0,1,2,3)],cd); mesh([(bx0,-b1_,z1),(bx1,-b1_,z1),(bx1+.01,-b1_-.08,z1-.075),(bx0,-b1_-.08,z1-.075)],[(0,1,2,3)],cd)
cr=flat('46586a',.45); 
for a in ((-3.42,-3.09,.84,.86),(-3.42,-3.09,.45,.47),(-3.42,-3.40,.45,.86),(-3.11,-3.09,.45,.86)): box(*a,0,.34,cr,.004)
box(-3.44,-3.07,.43,.88,.325,.352,cr,.004)
for i in range(4): tube([(-3.38+i*.07,-.6,.33),(-3.36+i*.07,-.7,.40+.02*(i%2)),(-3.30+i*.05,-.8,.36),(-3.28+i*.05,-.9,.30)],.008,cb)
# ================= parlantes
sp1=wood('5f3a22','8a5c36','z'); clo=fabric('80664a','9c8160',520,.5,.2,.95)
def speaker(x0,x1):
    d0,d1=.08,.51; box(x0+.0015,x1-.0015,d0,d1-.022,.042,1.0435,sp1,.003); box(x0+.02,x1-.02,d0+.02,d1-.04,0,.045,black,0)
    for a in ((x0,x0+.024,.04,1.045),(x1-.024,x1,.04,1.045)): box(a[0],a[1],d1-.03,d1,a[2],a[3],sp1,.003)
    for a in ((.041,.075),(1.01,1.044)): box(x0+.023,x1-.023,d1-.03,d1-.0012,a[0],a[1],wood('5a3118','8a5229'),.003)
    box(x0+.022,x1-.022,d1-.03,d1-.010,.07,1.015,clo,.004); c=(x0+x1)/2; box(c-.022,c+.022,d1-.011,d1-.006,.125,.142,brass,.002)
speaker(.645,.985); speaker(2.55,2.90)
# plantita colgante
c=P(1165,500,.33); c.z=1.045; lathe([(0,0),(.034,0),(.050,.016),(.056,.042),(.05,.064),(.045,.062),(.045,.05),(0,.048)],c,flat('e3dccc',.4,var=.06),40)
lg=flat('4f8a4c',.5,var=.25,sub=.1); lg2=flat('6fa865',.5,var=.2)
def leaflet(p,dr,l,w,mt):
    dr=Vector(dr).normalized(); up=Vector((0,-.5,1)); sd=dr.cross(up).normalized(); nn=sd.cross(dr); v=[p]
    for t,wd in ((.25,.8),(.55,1),(.82,.55)): v+= [p+dr*l*t+sd*w*wd/2+nn*.12*l,p+dr*l*t-nn*.02*l,p+dr*l*t-sd*w*wd/2+nn*.12*l]
    v.append(p+dr*l); mesh(v,[(0,1,2),(0,2,3),(1,4,5,2),(2,5,6,3),(4,7,8,5),(5,8,9,6),(7,10,8),(8,10,9)],mt,smooth=True)
for i in range(26):
    a=random.uniform(0,6.28); e=random.uniform(.3,1.3); leaflet(c+Vector((.02*math.cos(a),.02*math.sin(a),.055)),(math.cos(a)*math.cos(e),math.sin(a)*math.cos(e),math.sin(e)),random.uniform(.055,.10),.026,random.choice((lg,lg2)))
for pts in ([(1158,493,.40),(1155,500,.53),(1157,520,.53),(1161,545,.53),(1158,572,.53),(1162,592,.53),(1158,608,.53)],[(1170,493,.40),(1171,503,.53),(1168,525,.53),(1170,548,.53),(1167,562,.53)]):
    pp_=[P(*a) for a in pts]; tube(pp_,.0022,lg)
    for i in range(1,len(pp_)):
        for k in (0,.5): p=pp_[i-1].lerp(pp_[i],k); leaflet(p,((1 if (i*2+int(k*2))%2 else -1),-.4,-.45),.038,.024,random.choice((lg,lg2)))
# ================= mueble de audio
cw=wood('56301a','8a5530'); cwz=wood('4e2a14','85502b','z'); k0,k1=.996,2.528; kd=.60
box(k0-.01,k1+.01,.07,kd+.012,.648,.682,cw,.004,3); box(k0,k1,.08,kd,.165,.195,cw,.004); box(k0,k1,.08,.092,.19,.65,wood('3a1f10','5c3419'),0)
for x in (k0,k1-.024): box(x,x+.024,.08,kd,.19,.65,cwz,.003)
for x in (1.515,1.905): box(x,x+.022,.09,kd-.01,.19,.65,cwz,.002)
dm=wood('5e3519','9a6236','z'); box(1.539,1.720,kd-.03,kd-.008,.197,.647,dm,.003); box(1.723,1.904,kd-.03,kd-.008,.197,.647,dm,.003)
for x in (1.695,1.748): box(x-.008,x+.008,kd-.010,kd-.0065,.395,.465,black,.007,3)
for x,s_ in ((k0+.14,-1),(k1-.14,1)):
    for d in (.16,.52): leg(x,d,x+s_*.035,d+(.03 if d>.3 else -.03),.166,.021,.012,cwz)
# reel
r0,r1=1.085,1.49; rd=.56; box(r0,r1,.15,rd,.2,.645,steel,.006); box(r0+.004,r1-.004,rd,rd+.004,.405,.641,flat('b5b3ad',.3,.7,var=.03),.003); box(r0+.004,r1-.004,rd,rd+.006,.204,.402,flat('1a1a1d',.4),.003)
rl=img('reel.png',rough=.3)
for x in (r0+.105,r1-.105):
    c=(x,-rd-.004,.542); cyl(c,.092,.004,.012,flat('9e9b94',.3,.8),56,ax='y'); y=-rd-.0168
    v=[(x,y,.542)]+[(x+.09*math.cos(a),y,.542+.09*math.sin(a)) for a in np.linspace(0,2*math.pi,49)]; mesh(v,[(0,i+1,i+2) for i in range(48)],rl,[(.5,.5)]+[(.5+.488*math.cos(a+x),.5+.488*math.sin(a+x)) for a in np.linspace(0,2*math.pi,49)])
box((r0+r1)/2-.036,(r0+r1)/2+.036,rd+.004,rd+.022,.418,.455,flat('46464a',.35),.008,3)
for x in (r0+.032,r0+.165): box(x-.005,x+.103,rd+.006,rd+.008,.315,.383,black,.002); face(x,x+.098,.32,.378,rd+.0088,img('vu.png',emit=.75,rough=.3))
box(r1-.075,r1-.035,rd+.006,rd+.012,.335,.365,flat('b3231d',.35,emit='ff2a1a',es=.5),.003)
for i in range(6): cyl((r0+.045+i*.063,-rd-.006,.25),.0125,0,.018,steel,24,ax='y')
# deck y discos
box(1.93,2.505,.1,kd-.02,.428,.446,cw,.002); e0,e1=1.96,2.475; box(e0,e1,.16,.555,.448,.632,steel,.006); box(e0+.003,e1-.003,.555,.56,.451,.629,flat('b0aea8',.32,.7,var=.03),.003)
box(e0+.04,e0+.225,.56,.566,.488,.60,black,.004); box(e0+.075,e0+.19,.566,.5665,.525,.578,flat('3a2a24',.3),.004); box(e0+.09,e0+.175,.5665,.567,.54,.555,flat('d8c8a8',.5),0)
for x in (e0+.105,e0+.16): cyl((x,-.567,.547),.009,0,.002,flat('ece4d2',.5),16,ax='y')
for x in (e0+.265,e0+.375): box(x-.005,x+.099,.56,.562,.535,.597,black,.002); face(x,x+.094,.54,.592,.5628,img('vu.png',emit=.75,rough=.3))
for i in range(5): box(e0+.05+i*.036,e0+.08+i*.036,.56,.572,.462,.478,flat('d5d3cd',.3,.6),.002)
box(e0+.29,e0+.33,.56,.570,.475,.505,flat('b3231d',.35),.003); cyl((e0+.42,-.56,.495),.02,0,.018,steel,28,ax='y')
x=1.935; pal=['5a2f7a','4a2a6a','7c2622','2a2018','a8782c','c9a24a','cfc4ae','36562e','6d7f35','b5672a','8a241f','1f3f5e','d8c79c','3a2a20','a2402a','244a3a']
i=0
while x<2.49: w_=random.uniform(.007,.017); hh=random.uniform(.198,.212); c='4d2a72' if i<6 else random.choice(pal); box(x,x+w_-.0008,.2,.50+random.uniform(0,.02),.196,.196+hh,flat(c,.5,var=.15),.0015,1); x+=w_; i+=1
# bandeja
b0x,b1x=1.115,1.64; tzz=.682; box(b0x,b1x,.16,.56,tzz+.012,tzz+.085,wood('5a3420','8d5a34'),.006,3)
for x in (b0x+.05,b1x-.05):
    for d in (.2,.52): cyl((x,-d,tzz),.018,0,.013,black,20)
tcx,tcd=1.345,.355; cyl((tcx,-tcd,tzz+.085),.152,0,.018,steel,72); cyl((tcx,-tcd,tzz+.103),.148,0,.004,black,72)
v=[(tcx,-tcd,tzz+.1078)]+[(tcx+.146*math.cos(a),-tcd+.146*math.sin(a),tzz+.1078) for a in np.linspace(0,2*math.pi,73)]; mesh(v,[(0,i+1,i+2) for i in range(72)],img('lp.png',rough=.25),[(.5,.5)]+[(.5+.49*math.cos(a),.5+.49*math.sin(a)) for a in np.linspace(0,2*math.pi,73)]); cyl((tcx,-tcd,tzz+.107),.004,0,.012,chrome,12)
ax_=1.575; cyl((ax_,-.25,tzz+.085),.026,0,.022,steel,28); cyl((ax_,-.25,tzz+.105),.011,0,.045,chrome,20); tube([(ax_,-.22,tzz+.143),(ax_,-.27,tzz+.143),(ax_-.012,-.40,tzz+.136),(ax_-.075,-.455,tzz+.118)],.0045,chrome); cyl((ax_,-.205,tzz+.143),.017,-.012,.012,steel,20,ax='y')
for i in range(3): cyl((b0x+.05+i*.04 if i<2 else b1x-.05,-.56,tzz+.047),.011,0,.012,steel,20,ax='y')
gls=glass('eef2f4',a=.10); eg=flat('dfe6ea',.2,emit='cfd8de',es=.10,var=0); zt=tzz+.09
lidp=[box(b0x+.005,b1x-.005,.13,.136,zt,zt+.365,gls,0),box(b0x+.005,b0x+.010,.136,.21,zt,zt+.365,gls,0),box(b1x-.010,b1x-.005,.136,.21,zt,zt+.365,gls,0),box(b0x+.005,b1x-.005,.136,.21,zt+.36,zt+.365,gls,0)]
for a in ([(b0x+.005,-.21,zt),(b0x+.005,-.21,zt+.365),(b1x-.005,-.21,zt+.365),(b1x-.005,-.21,zt)],[(b0x+.005,-.13,zt+.365),(b1x-.005,-.13,zt+.365)]): lidp.append(tube(a,.0022,eg,False))
# receptor
q0,q1=1.668,2.425; box(q0,q1,.14,.545,.69,.862,wood('5e3519','8e5830'),.006,3); box(q0+.018,q1-.018,.53,.55,.704,.848,flat('b9b6ae',.28,.75,var=.03),.003); fd=.5508
box(q0+.055,q0+.52,.55,.5535,.785,.838,black,.002); face(q0+.062,q0+.513,.79,.833,.5543,img('dial.png',emit=.9,rough=.2))
for x in (q0+.545,q0+.632): box(x-.004,x+.078,.55,.553,.787,.838,black,.002); face(x,x+.074,.791,.834,.5538,img('vu.png',emit=.75,rough=.3))
for i in range(6): cyl((q0+.065+i*.076,-.55,.742),.015,0,.022,steel,28,ax='y')
for i in range(3): box(q0+.55+i*.024,q0+.566+i*.024,.55,.556,.733,.75,steel,.002)
cyl((q1-.075,-.55,.752),.029,0,.026,chrome,40,ax='y')
for x in (q0+.06,q1-.06): cyl((x,-.5,.682),.017,0,.009,black,20)
# ================= cuadro
p0,p1,pz0,pz1=1.223,2.378,.99,1.688; fw=.034; face(p0+.02,p1-.02,pz0+.02,pz1-.02,.02,img('art.jpg',rough=.75)); fz=wood('2e170a','4d2a14','z'); fx_=wood('2e170a','4d2a14')
for a in ((p0,p0+fw),(p1-fw,p1)): box(*a,0,.042,pz0,pz1,fz,.005)
for a in ((pz0,pz0+fw),(pz1-fw,pz1)): box(p0,p1,0,.0425,*a,fx_,.005)
lx=(1.64+1.97)/2; lz=1.768; lathe([(0,-.17),(.021,-.17),(.023,-.165),(.023,.165),(.021,.17),(0,.17)],(0,0,0),brass,28); o_=bpy.context.scene.objects[-1] if False else col.objects[-1]; o_.data.transform(Matrix.Translation((lx,-.17,lz))@Matrix.Rotation(math.pi/2,4,'Y')); tube([(lx,-.02,1.70),(lx,-.05,1.735),(lx,-.17,lz)],.006,brass); box(lx-.025,lx+.025,0,.02,1.69,1.725,brass,.003)
light('AREA',(lx,-.20,lz-.026),7.5,'ffe2b4',.32,sy=.02,to=(lx,-.0,1.28)); 
# ================= lámpara de lava
c=P(1629,497,.33); c.z=1.045; cyl(c,.040,0,.05,brass,40,r1=.028); lathe([(.028,.05),(.041,.085),(.045,.12),(.039,.18),(.026,.245),(.022,.262)],c,None or glass('ff9a3a',a=.10),40); cyl(c,.024,.258,.292,brass,32,r1=.013)
lathe([(0,.052),(.026,.052),(.038,.085),(.042,.12),(.036,.18),(.023,.245),(0,.255)],c,flat('e8590c',.4,emit='f0700c',es=1.1,var=0),40)
for a,b,r in ((-.008,.09,.022),(.012,.128,.017),(-.006,.165,.014),(.006,.2,.011),(-.002,.228,.008)): lathe([(0,-r),(r*.7,-r*.7),(r,0),(r*.7,r*.7),(0,r)],c+Vector((a,-.030,b)),flat('ffc04a',.4,emit='ffb838',es=2.6,var=0),20)
light('POINT',c+Vector((0,.10,.17)),5,'ff8a38',.05)
# ================= monstera
pt=Vector((3.05,-.50,0)); lathe([(0,0),(.095,0),(.115,.015),(.138,.10),(.148,.20),(.150,.30),(.153,.335),(.146,.338),(.140,.325),(.136,.30),(0,.30)],pt,flat('cdbfa8',.55,var=.1,bump=.15,bs=60),64); lathe([(0,.312),(.08,.31),(.139,.302)],pt,flat('2c1b10',.95,bump=2,bs=120),32)
stem=flat('4f7f3a',.45,var=.15); LM=img('mon.png',rough=.38,trans=.28); LB=img('ban.png',rough=.38,trans=.28)
def leaf(px,py,d,tipx,tipy,L_,Wd,mt,face_=(-.25,-1,.35),curl=.22,fold=.18):
    b=P(px,py,d); dr=(P(tipx,tipy,d-.02)-b); dr=dr.normalized(); nn=Vector(face_).normalized(); nn=(nn-dr*nn.dot(dr)).normalized(); sd=dr.cross(nn).normalized(); s_=random.uniform(0,6)
    def fn(u,v):
        t=1-v; p=(u-.5)*2; y=(t-.10)*L_*1.12; return b+dr*y+sd*(p*Wd*.68)+nn*(-curl*L_*t*t*.9-fold*Wd*abs(p)**1.4+.018*math.sin(9*t+4*p+s_)*abs(p))
    grid(fn,26,26,mt)
    q0=pt+Vector((random.uniform(-.05,.05),random.uniform(-.05,.04),.30)); m1=q0.lerp(b,.5); m1.x=q0.x+(b.x-q0.x)*.32; m1.z+=.06; tube([q0,m1,b+Vector((0,.012,0))],.0095,stem,taper=.6)
MONS=[(1692,512,.80,1628,592,.40,.40,LM),(1697,398,.42,1672,455,.27,.24,LB),(1733,428,.30,1722,345,.36,.27,LB),(1762,450,.36,1822,412,.32,.27,LB),(1822,432,.42,1890,470,.36,.34,LM),(1812,470,.66,1852,540,.40,.38,LM),(1738,540,.55,1733,472,.31,.27,LB),(1722,612,.86,1690,680,.33,.34,LM),(1752,628,.72,1812,632,.28,.24,LM),(1812,572,.62,1895,548,.32,.22,LB),(1770,520,.5,1800,470,.26,.22,LB)]
for a in MONS: leaf(*a)
# ================= biblioteca baja
ow=wood('8f6236','bf905a','y'); owz=wood('8f6236','bf905a','z'); owx=wood('8f6236','bf905a'); y0,y1=.88,1.63; bx_0,bx_1=3.115,3.47; H_=.57
box(bx_0,bx_1,y0,y1,H_-.024,H_,ow,.003); box(bx_0+.0015,bx_1,y0+.023,y1-.023,.001,.03,ow,.003); box(bx_0,bx_1,y1-.024,y1,.0,H_-.024,owz,.003); box(bx_0,bx_1,y0,y0+.024,.0,H_-.024,owz,.003); mid=(y0+y1)/2; box(bx_0+.004,bx_1,mid-.011,mid+.011,.03,H_-.024,owz,.002); box(bx_0+.004,bx_1,y0+.02,y1-.02,.285,.305,ow,.002); box(bx_1-.01,bx_1-.001,y0+.01,y1-.01,.01,H_-.01,ow,0)
def row(d0,d1,z,hs,cols):
    d=d0
    while d<d1: w_=random.uniform(.012,.024); box(bx_0+.02+random.uniform(0,.015),bx_1-.05,d,d+w_-.001,z,z+random.uniform(*hs),flat(random.choice(cols),.5,var=.12),.002,1); d+=w_
row(mid+.05,y1-.07,.306,(.18,.215),['23366e','4a2a6a','8a2a22','2c4a8a','b5642a','d8c79c','6a3a7a']); row(y0+.03,mid-.07,.031,(.19,.225),['5a2a74','7a2a5e','2f3f7a','9a2a30','3a2a5e','a8488a']); 
for i,c in enumerate(('b5642a','8a3a22','2a6a48')): box(bx_0+.03,bx_1-.06,y0+.05,mid-.05,.306+i*.03,.334+i*.03,flat(c,.5),.003)
box(bx_0+.03,bx_1-.03,mid+.05,y1-.06,.031,.21,flat('6a5030',.8),.006)
# lámpara hongo
c=Vector((3.262,-1.2,H_)); om=flat('d4581a',.28,coat=.5,var=.04); lathe([(0,0),(.066,0),(.07,.006),(.066,.018),(.03,.028),(.021,.04),(.021,.14),(0,.14)],c,om,48)
m,n,b,o=nt('hongo'); b.inputs['Base Color'].default_value=h('d85a0e'); b.inputs['Roughness'].default_value=.25; b.inputs['Coat Weight'].default_value=.4; tr=N(n,'ShaderNodeBsdfTranslucent'); tr.inputs[0].default_value=h('f0852a'); mx=N(n,'ShaderNodeMixShader'); mx.inputs[0].default_value=.09; n.links.new(b.outputs[0],mx.inputs[1]); n.links.new(tr.outputs[0],mx.inputs[2]); n.links.new(mx.outputs[0],o.inputs[0]); b.inputs['Emission Color'].default_value=h('ee6a12'); b.inputs['Emission Strength'].default_value=.38
lathe([(.150,.140),(.160,.139),(.163,.146),(.158,.168),(.138,.200),(.105,.226),(.06,.242),(0,.247)],c,m,72); light('POINT',c+Vector((0,0,.165)),5,'ffcc84',.03)
# ================= luces generales
light('AREA',(-.2,-3.2,2.5),float(A.get('key','82')),'ffeedd',4.6,sy=2.6,to=(-.2,-2.2,0),gl=False)
light('AREA',(0,-7.4,2.2),float(A.get('fill','105')),'fff3e6',5,sy=1.6,to=(0,0,.9),gl=False)
light('AREA',(-.2,-.10,1.55),3.5,'7a86d8',1.6,sy=1.3,to=(-.2,-2,1.2),gl=False)
W_=bpy.data.worlds.new('w'); S.world=W_; W_.use_nodes=True; W_.node_tree.nodes['Background'].inputs[0].default_value=(.62,.54,.46,1); W_.node_tree.nodes['Background'].inputs[1].default_value=.10
# ================= cámara y render
cam=bpy.data.cameras.new('c'); cam.sensor_width=36; cam.lens=36*F/1920; cam.shift_y=-(536-354)/1920; cam.clip_start=.01; co=bpy.data.objects.new('c',cam); co.location=(0,-D0,EY); co.rotation_euler=(math.pi/2,0,0); col.objects.link(co); S.camera=co
R=S.render; R.engine='CYCLES'; C=S.cycles; C.device='CPU'; C.samples=SPP; C.use_adaptive_sampling=True; C.adaptive_threshold=float(A.get('th','.03')); C.use_denoising=True; C.denoiser='OPENIMAGEDENOISE'; C.max_bounces=7; C.diffuse_bounces=4; C.glossy_bounces=3; C.transparent_max_bounces=16; C.sample_clamp_indirect=4; C.caustics_reflective=False; C.caustics_refractive=False
R.threads_mode='AUTO'; R.resolution_x=int(A.get('w','1920')); R.resolution_y=int(A.get('h','1072')); R.resolution_percentage=int(SC*100); R.filepath=os.path.abspath(OUT); R.image_settings.file_format='OPEN_EXR'; R.image_settings.color_depth='16'; R.use_persistent_data=False
S.view_settings.view_transform=A.get('vt','AgX'); 
try: S.view_settings.look=''+A.get('look','AgX - Base Contrast')
except Exception as e: print(e)
S.view_settings.exposure=float(A.get('ev','.55'))
if BORD: a=[float(v) for v in BORD.split(',')]; R.use_border=True; R.use_crop_to_border=True; R.border_min_x,R.border_max_x=a[0]/1920,a[2]/1920; R.border_min_y,R.border_max_y=1-a[3]/1072,1-a[1]/1072
import time; t=time.time(); bpy.ops.render.render(write_still=True); print('SEG',round(time.time()-t,1))
