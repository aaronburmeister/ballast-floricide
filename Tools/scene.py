"""Models the sprites in 3D and renders them with Blender. Needs: pip install bpy pillow

  PCT=50 SPP=64 python scene.py 0 1 2 3 4 5    the device, with this many tablets
  PCT=100 SPP=64 python scene.py ti tw         the tube, for the inventory and for the ground
  python sheet.py                              puts the renders together as Art/Sprites.png
"""
import bpy,math,sys,os
from mathutils import Vector
from PIL import Image,ImageDraw
A=os.path.join(os.path.dirname(os.path.abspath(__file__)),''); R=A+'renders/'; os.makedirs(R,exist_ok=True)
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene
    s.render.engine='CYCLES'; s.cycles.samples=int(os.environ.get('SPP','48')); s.cycles.use_denoising=True; s.cycles.device='CPU'
    s.render.film_transparent=True; s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGBA'
    s.view_settings.view_transform='Standard'; s.view_settings.look='None'
    w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; nt=w.node_tree; bg=nt.nodes['Background']
    # banded surroundings, so metal has something to reflect
    tc=nt.nodes.new('ShaderNodeTexCoord'); sep=nt.nodes.new('ShaderNodeSeparateXYZ'); r=nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(tc.outputs['Generated'],sep.inputs[0]); 
    m=nt.nodes.new('ShaderNodeMath'); m.operation='MULTIPLY_ADD'; m.inputs[1].default_value=.5; m.inputs[2].default_value=.5; nt.links.new(sep.outputs['Z'],m.inputs[0]); nt.links.new(m.outputs[0],r.inputs[0]); nt.links.new(r.outputs[0],bg.inputs[0])
    e=r.color_ramp.elements; e[0].position=.25; e[0].color=(.02,.022,.025,1); e[1].position=.8; e[1].color=(.42,.44,.45,1); bg.inputs[1].default_value=.75
    def area(loc,size,en,col=(1,1,1)):
        l=bpy.data.lights.new('a','AREA'); l.size=size; l.energy=en; l.color=col; o=bpy.data.objects.new('a',l); s.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector((0,0,0))-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    area((-6,-9,9),3,1500,(1,.97,.92)); area((8,-7,1),4,260,(.75,.87,1)); area((-9,-3,-2),2,160)
def cam(w,h,ow,loc=(0,-30,0)):
    s=bpy.context.scene; c=bpy.data.cameras.new('c'); c.type='ORTHO'; c.ortho_scale=ow; o=bpy.data.objects.new('c',c); s.collection.objects.link(o); o.location=loc; o.rotation_euler=(math.pi/2,0,0); s.camera=o; s.render.resolution_x=w; s.render.resolution_y=h; s.render.resolution_percentage=int(os.environ.get('PCT','50'))
def mat(name,col,metal=0,rough=.5,dirt=.6,wear=0,noise=.25,scale=1.6,spec=None):
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; L=m.node_tree.links.new; p=n['Principled BSDF']
    p.inputs['Metallic'].default_value=metal
    tc=n.new('ShaderNodeTexCoord'); 
    def nz(sc,det=8,ro=.65):
        x=n.new('ShaderNodeTexNoise'); x.inputs['Scale'].default_value=sc; x.inputs['Detail'].default_value=det; x.inputs['Roughness'].default_value=ro; L(tc.outputs['Object'],x.inputs['Vector']); return x.outputs[0]
    def ramp(i,a,b,ca,cb):
        r=n.new('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].position=a; e[1].position=b; e[0].color=(*ca,1); e[1].color=(*cb,1); L(i,r.inputs[0]); return r.outputs[0]
    def mix(f,a,b,mode='MIX'):
        x=n.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type=mode
        for i,v in((0,f),(6,a),(7,b)):
            if hasattr(v,'node'): L(v,x.inputs[i])
            else: x.inputs[i].default_value=v if i==0 else (*v,1)
        return x.outputs[2]
    base=mix(ramp(nz(scale),.3,.72,(0,0,0),(1,1,1)),tuple(c*(1-noise) for c in col),tuple(min(1,c*(1+noise)) for c in col))
    if wear:
        g=n.new('ShaderNodeNewGeometry'); w_=ramp(g.outputs['Pointiness'],.52,.58,(0,0,0),(1,1,1)); base=mix(w_,base,(.62,.61,.58))
    ao=n.new('ShaderNodeAmbientOcclusion'); ao.inputs['Distance'].default_value=.55; ao.samples=8
    occ=ramp(ao.outputs['AO'],.35,.95,(1,1,1),(0,0,0)); base=mix(occ,base,tuple(c*(1-dirt)*.6 for c in col))
    if dirt: base=mix(ramp(nz(scale*2.3,12,.75),.56,.72,(0,0,0),(dirt*.8,)*3),base,(.06,.038,.022))
    L(base,p.inputs['Base Color'])
    L(ramp(nz(scale*3),.3,.7,(max(.05,rough-.14),)*3,(min(1,rough+.16),)*3),p.inputs['Roughness'])
    b=n.new('ShaderNodeBump'); b.inputs['Strength'].default_value=.06; b.inputs['Distance'].default_value=.05; L(nz(scale*9,6),b.inputs['Height']); L(b.outputs[0],p.inputs['Normal'])
    return m
def fin(o,m,bev=.06,seg=3):
    o.data.materials.append(m)
    if bev: b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=seg; b.limit_method='ANGLE'; b.angle_limit=.6
    for f in o.data.polygons: f.use_smooth=True
    e=o.modifiers.new('n','WEIGHTED_NORMAL'); e.keep_sharp=True; return o
def box(x0,x1,z0,z1,y0,y1,m,bev=.08):
    bpy.ops.mesh.primitive_cube_add(size=1,location=((x0+x1)/2,(y0+y1)/2,(z0+z1)/2)); o=bpy.context.object; o.scale=(x1-x0,y1-y0,z1-z0); bpy.ops.object.transform_apply(location=False,scale=True,rotation=False); return fin(o,m,bev)
def cyl(x,y,z,r,h,m,axis='Z',bev=.05,v=64):
    bpy.ops.mesh.primitive_cylinder_add(radius=r,depth=h,vertices=v,location=(x,y,z),rotation={'Z':(0,0,0),'Y':(math.pi/2,0,0),'X':(0,math.pi/2,0)}[axis]); bpy.ops.object.transform_apply(location=False,rotation=True,scale=False); return fin(bpy.context.object,m,bev)
def tube(pts,r,m):
    c=bpy.data.curves.new('t','CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=6; s=c.splines.new('BEZIER'); s.bezier_points.add(len(pts)-1)
    for p,q in zip(s.bezier_points,pts): p.co=q; p.handle_left_type=p.handle_right_type='AUTO'
    o=bpy.data.objects.new('t',c); bpy.context.scene.collection.objects.link(o); c.materials.append(m)
def img(path,rough=.5,name='i',grime=True):
    m=mat(name,(1,1,1),0,rough,.0); n=m.node_tree.nodes; t=n.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(path); L=m.node_tree.links.new
    x=n.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=.75; p=n['Principled BSDF']; old=p.inputs['Base Color'].links[0].from_socket; L(t.outputs[0],x.inputs[6]); L(old,x.inputs[7]); L(x.outputs[2],p.inputs['Base Color']); return m
def glass(a=.03):
    m=bpy.data.materials.new('g'); m.use_nodes=True; n=m.node_tree.nodes; L=m.node_tree.links.new; o=n['Material Output']; t=n.new('ShaderNodeBsdfTransparent'); g=n.new('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value=.12; x=n.new('ShaderNodeMixShader'); f=n.new('ShaderNodeLayerWeight'); f.inputs[0].default_value=.35
    k=n.new('ShaderNodeMath'); k.operation='MULTIPLY_ADD'; k.inputs[1].default_value=.4; k.inputs[2].default_value=a; L(f.outputs['Facing'],k.inputs[0]); L(k.outputs[0],x.inputs[0]); t.inputs[0].default_value=(.86,.95,.93,1); L(t.outputs[0],x.inputs[1]); L(g.outputs[0],x.inputs[2]); L(x.outputs[0],o.inputs[0]); return m
def tabmat(): return mat('tab',(.30,.66,.57),0,.85,.12,0,.25,6)
def shot(name): bpy.context.scene.render.filepath=R+name+'.png'; bpy.ops.render.render(write_still=True)
def curved(r,z0,z1,ang,m,y,x=0,off=0):
    N=48; v=[];f=[];uv=[]
    for i in range(N+1):
        a=off-ang/2+ang*i/N
        for z in(z0,z1): v.append((x+r*math.sin(a),y-r*math.cos(a),z))
    for i in range(N): f.append((2*i,2*i+2,2*i+3,2*i+1))
    me=bpy.data.meshes.new('l'); me.from_pydata(v,[],f); u=me.uv_layers.new()
    for p in me.polygons:
        p.use_smooth=True
        for li in p.loop_indices: k=me.loops[li].vertex_index; u.data[li].uv=((k//2)/N,k%2)
    o=bpy.data.objects.new('l',me); bpy.context.scene.collection.objects.link(o); me.materials.append(m); return o
def device(load):
    reset(); cam(512,768,9.6)
    st=mat('steel',(.31,.32,.325),.82,.42,.85,1,.32); dk=mat('dark',(.12,.125,.13),.8,.45,.5,1); lt=mat('light',(.5,.51,.5),.92,.32,.7,1); br=mat('brass',(.42,.33,.2),.9,.4,.5); rub=mat('rub',(.03,.03,.032),0,.6,.2); blk=mat('blk',(.02,.024,.024),0,.8,.1,0)
    box(-2.75,2.75,-3.25,4.1,.6,1.0,st,.12)                       # back plate
    box(-2.45,2.45,-2.95,3.8,.5,.62,dk,.05)
    for x in(-2.35,2.35):
        for z in(-2.85,3.7): cyl(x,.42,z,.27,.3,lt,'Y',.05,6)
    box(-1.4,1.4,-1.0,3.5,.35,.5,blk,.02)
    cyl(0,-.1,3.72,1.95,.42,st,'Z',.09); cyl(0,-.1,4.12,1.6,.5,lt,'Z',.12); cyl(0,-.1,4.5,.55,.35,dk,'Z',.06,8)
    for k in range(6): a=math.pi*(k/5-.5)*.9; cyl(1.62*math.sin(a),-.1-1.62*math.cos(a),4.12,.1,.44,dk,'Z',.02,12)
    cyl(0,-.1,-1.05,1.95,.42,st,'Z',.09)
    box(-2.1,2.1,-2.95,-1.2,-1.5,.6,st,.16)                       # detector
    box(-1.8,1.8,-2.72,-1.48,-1.58,-1.4,dk,.05)
    for z in(-2.46,-2.1,-1.74): o=box(-1.55,1.55,z-.09,z+.09,-1.72,-1.5,lt,.03); o.rotation_euler=(.5,0,0)
    cyl(0,-.45,-3.3,.95,.3,lt,'Z',.06); cyl(0,-.45,-3.95,.62,1.2,st,'Z',.05); cyl(0,-.45,-4.5,.8,.3,dk,'Z',.06)
    tube([(1.7,-.3,3.95),(2.65,-.6,3.3),(2.5,-.7,.6),(2.55,-.7,-1.1),(1.9,-.5,-1.75)],.13,rub)
    for n in range(load): t=cyl(0.03*((n*7)%3-1),-.1,-.42+.82*n,1.12,.74,tabmat(),'Z',.13)
    g=curved(1.44,-.9,3.55,math.pi*.98,glass(),-.1); g.visible_shadow=False
    l=bpy.data.lights.new('in','AREA'); l.shape='RECTANGLE'; l.size=2.4; l.size_y=4; l.energy=95; l.color=(1,.98,.92); o=bpy.data.objects.new('in',l); bpy.context.scene.collection.objects.link(o); o.location=(-.9,-3.2,1.6); o.rotation_euler=(Vector((0,0,1.3))-o.location).to_track_quat('-Z','Y').to_euler(); o.visible_glossy=False
def label():
    W,H=900,1000; im=Image.new('RGB',(W,H),(30,104,100)); d=ImageDraw.Draw(im); w=(228,232,220); d.rectangle([0,0,W,60],fill=w); d.rectangle([0,H-60,W,H],fill=w); d.rectangle([0,72,W,92],fill=(176,96,46)); d.rectangle([0,H-92,W,H-72],fill=(176,96,46))
    c=W//2; d.line([c,760,c,430],fill=w,width=52)
    d.polygon([(c,600),(c-90,585),(c-160,510),(c-185,390),(c-80,405),(c-18,480)],fill=w); d.polygon([(c,520),(c+90,500),(c+165,420),(c+190,290),(c+80,310),(c+15,400)],fill=w)
    d.line([c-215,765,c+215,265],fill=(20,60,58),width=100); d.line([c-215,765,c+215,265],fill=(186,42,32),width=66); im.save(A+'label.png')
def tubeobj(z=0):
    label(); o0=set(bpy.data.objects)
    pl=mat('pl',(.72,.72,.66),0,.4,.35,0,.12); cu=mat('cu',(.56,.26,.12),.75,.36,.45,1,.25)
    cyl(0,0,-.4,1.18,5.7,pl,'Z',.12); cyl(0,0,2.72,1.42,1.25,cu,'Z',.12); cyl(0,0,2.0,1.46,.2,cu,'Z',.05)
    for k in range(30): a=k*2*math.pi/30; cyl(1.42*math.sin(a),1.42*math.cos(a),2.76,.06,.95,cu,'Z',.02,8)
    curved(1.2,-2.75,1.45,2.9,img(A+'label.png',.45,'lb'),0); return [o for o in bpy.data.objects if o not in o0]
def tubeworld(): reset(); cam(256,576,7.2); tubeobj()
def tubeicon():
    reset(); cam(512,512,8.5); obs=tubeobj(); e=bpy.data.objects.new('e',None); bpy.context.scene.collection.objects.link(e)
    for o in obs: o.parent=e
    e.rotation_euler=(math.radians(8),math.radians(38),0); e.location=(-.55,1.5,.35)
    # one lies flat, and the other leans on its edge
    g=bpy.data.objects.new('g',None); bpy.context.scene.collection.objects.link(g); th=math.radians(27); r,h=1.08,.62
    gx=r+h/math.tan(th); bx,bz=gx-r*math.cos(th)+h/2*math.sin(th),r*math.sin(th)+h/2*math.cos(th)
    for x,z,ry in((0,h/2,0),(bx+.02,bz+.02,th)):
        t=cyl(0,0,0,r,h,tabmat(),'Z',.1); t.parent=g; t.location=(x,0,z); t.rotation_euler=(0,ry,0)
    g.rotation_euler=(.42,0,0); g.location=(.45,-2.5,-3.35)
if __name__=='__main__':
    for j in sys.argv[1:]:
        if j=='tw': tubeworld()
        elif j=='ti': tubeicon()
        else: device(int(j))
        shot('d'+j if j not in('tw','ti') else j)
