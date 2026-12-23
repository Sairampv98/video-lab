import bpy, bmesh, sys, math, time
from mathutils import Vector, Matrix
src,dst,png=sys.argv[sys.argv.index('--')+1:]; T=time.time()
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src,bone_heuristic='BLENDER')
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
o=max((x for x in bpy.data.objects if x.type=='MESH'),key=lambda x:len(x.data.polygons)); arm=next(x for x in bpy.data.objects if x.type=='ARMATURE')
if arm.animation_data: arm.animation_data_clear()
moved=0
for b in arm.pose.bones:
    moved+=(b.matrix_basis!=Matrix.Identity(4)); b.matrix_basis=Matrix.Identity(4)
print('POSE left over on',moved,'bones, reset')
for x in list(bpy.data.objects):
    if x.type=='MESH' and x is not o and not x.name.startswith('hand_'): bpy.data.objects.remove(x)
def act(*xs):
    bpy.ops.object.select_all(action='DESELECT'); [x.select_set(True) for x in xs]; bpy.context.view_layer.objects.active=xs[-1]
def edit(x,f):
    act(x); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); f(); bpy.ops.object.mode_set(mode='OBJECT')
def opened(x):
    b=bmesh.new(); b.from_mesh(x.data); n=sum(1 for e in b.edges if len(e.link_faces)!=2); b.free(); return n
def mat(name,rgb,rough=.5,alpha=1):
    m=bpy.data.materials.new(name); m.use_nodes=True; p=m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value=(*rgb,1); p.inputs['Roughness'].default_value=rough; p.inputs['Alpha'].default_value=alpha
    if alpha<1: m.surface_render_method='BLENDED'
    return m
def top(x,m):
    act(x)
    while x.modifiers[0]!=m: bpy.ops.object.modifier_move_up(modifier=m.name)
    bpy.ops.object.modifier_apply(modifier=m.name)
edit(o,lambda:bpy.ops.mesh.remove_doubles(threshold=1e-6)); print('START open edges',opened(o))
# 1 headless
edit(o,lambda:bpy.ops.mesh.bisect(plane_co=(0,0,1.2),plane_no=(0,0,1),use_fill=True,clear_outer=True)); print('HEADLESS open edges',opened(o))
ref=o.copy(); ref.data=o.data.copy(); bpy.context.collection.objects.link(ref)
# 2 the cavity in the belly
Z=.93; W=.105; dg=bpy.context.evaluated_depsgraph_get(); hit,loc,_,_=o.ray_cast(o.matrix_world.inverted()@Vector((1,0,Z)),Vector((-1,0,0))); FX=(o.matrix_world@loc).x if hit else .1; print('BELLY front x',round(FX,3))
back=o.ray_cast(o.matrix_world.inverted()@Vector((-1,0,Z)),Vector((1,0,0)))[1]; depth=min(.14,(FX-(o.matrix_world@back).x)*.65)
bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,radius=1,location=(FX-.0,0,Z)); c=bpy.context.object; c.scale=(depth,W,.028); bpy.ops.object.transform_apply(scale=True)
c.data.materials.append(mat('mouth_inside',(.16,.01,.02),.35)); m=o.modifiers.new('b','BOOLEAN'); m.object=c; m.operation='DIFFERENCE'; m.solver='MANIFOLD'; m.material_mode='TRANSFER'; top(o,m); bpy.data.objects.remove(c); print('CAVITY open edges',opened(o),'depth',round(depth,3))
m=o.modifiers.new('w','DATA_TRANSFER'); m.object=ref; m.use_vert_data=True; m.data_types_verts={'VGROUP_WEIGHTS'}; m.vert_mapping='POLYINTERP_NEAREST'; m.layers_vgroup_select_src='ALL'; m.layers_vgroup_select_dst='NAME'; top(o,m); bpy.data.objects.remove(ref)
# 3 bones: a jaw only for this mouth, and four for the tongue
act(arm); bpy.ops.object.mode_set(mode='EDIT'); eb=arm.data.edit_bones; I=arm.matrix_world.inverted()
def bone(n,a,b,parent):
    e=eb.new(n); e.head=I@Vector(a); e.tail=I@Vector(b); e.parent=eb[parent]; e.align_roll(I.to_3x3()@Vector((0,0,1))); return e
par=min(('spine_1','spine_2'),key=lambda n:abs((arm.matrix_world@eb[n].head).z-Z)); bone('belly_jaw',(FX-depth*.9,0,Z),(FX,0,Z-.01),par)
tx=[FX-depth*.8+i*(depth*.8+.0)/4 for i in range(5)]
for i in range(4): bone(f'belly_tongue_{i+1}',(tx[i],0,Z-.012),(tx[i+1],0,Z-.012),'belly_jaw' if i==0 else f'belly_tongue_{i}')
bpy.ops.object.mode_set(mode='OBJECT'); print('BONES parent',par)
# lower lip and floor of the mouth follow the jaw, fading out below and to the sides
g=o.vertex_groups.new(name='belly_jaw'); MW=o.matrix_world; n=0
for v in o.data.vertices:
    p=MW@v.co
    if p.x<FX-depth*1.05: continue
    side=max(0,1-(abs(p.y)/(W*1.12))**4); down=Z-p.z
    if down<=0.0005: continue
    s=side*max(0,min(1,(.13-down)/.10)); s=s*s*(3-2*s)
    if s<.01: continue
    for q in v.groups: q.weight*=1-s
    g.add([v.index],s,'REPLACE'); n+=1
print('LOWER LIP points',n)
# 4 teeth, tongue, saliva: own meshes with their own weights, then joined
def finish(x,groups):
    for name,w in groups.items():
        q=x.vertex_groups.new(name=name); [q.add([i],k,'REPLACE') for i,k in w if k>0]
    return x
parts=[]; tooth=mat('teeth',(.93,.88,.74),.25)
for row,(sgn,bn,num) in enumerate(((1,par,9),(-1,'belly_jaw',8))):
    for i in range(num):
        u=(i-(num-1)/2)/((num-1)/2)*.86; y=u*W; r=math.sqrt(1-u*u); L=.026*(1.25 if i in (1,num-2) else .85)
        hit,loc,_,_=o.ray_cast(MW.inverted()@Vector((1,y,Z+sgn*(.028*r+.004))),Vector((-1,0,0))); x0=(MW@loc).x-.014 if hit else FX-.02
        bpy.ops.mesh.primitive_cone_add(vertices=16,radius1=.0095,radius2=.0012,depth=L,location=(x0,y,Z+sgn*(.028*r+.004-L/2)),rotation=(math.pi if sgn>0 else 0,0,0)); t=bpy.context.object; t.data.materials.append(tooth); act(t); bpy.ops.object.transform_apply(rotation=True); 
        near=min(o.data.vertices,key=lambda v:(MW@v.co-Vector((x0+.012,y,Z+sgn*(.028*r+.003)))).length+(1 if (MW@v.co).z*sgn<Z*sgn else 0)); w={o.vertex_groups[q.group].name:q.weight for q in near.groups}
        parts.append(finish(t,{k:[(j,x) for j in range(len(t.data.vertices))] for k,x in w.items()}))
bm=bmesh.new(); seg,ring=40,24; rows=[]; L0,L1=tx[0]-.01,tx[4]+.012
for i in range(seg+1):
    f=i/seg; x=L0+(L1-L0)*f; w=.05*math.sqrt(max(0,1-max(0,(f-.55)/.45)**2))*(.75+.25*f)+.0005; h=.0095*math.sqrt(max(0,1-max(0,(f-.7)/.3)**2))+.0004
    rows.append([bm.verts.new((x,w*math.cos(a),Z-.013+h*math.sin(a)-(.003*math.exp(-(w*math.cos(a)/.008)**2) if math.sin(a)>0 else 0))) for a in [2*math.pi*k/ring for k in range(ring)]])
for i in range(seg):
    for k in range(ring): bm.faces.new((rows[i][k],rows[i+1][k],rows[i+1][(k+1)%ring],rows[i][(k+1)%ring]))
bm.faces.new(rows[0]); bm.faces.new(rows[-1][::-1]); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); me=bpy.data.meshes.new('tongue'); bm.to_mesh(me); bm.free(); t=bpy.data.objects.new('tongue',me); bpy.context.collection.objects.link(t); me.materials.append(mat('tongue',(.62,.13,.16),.22)); [setattr(p,'use_smooth',True) for p in me.polygons]
G={f'belly_tongue_{i+1}':[] for i in range(4)}
for v in me.vertices:
    f=max(0,min(3.999,(v.co.x-tx[0])/(tx[4]-tx[0])*4)); c0=f-.5; a=int(max(0,math.floor(c0))); b=min(3,a+1); k=max(0,min(1,c0-a))
    G[f'belly_tongue_{a+1}'].append((v.index,1-k if b!=a else 1)); 
    if b!=a and k>0: G[f'belly_tongue_{b+1}'].append((v.index,k))
parts.append(finish(t,G)); print('TONGUE open edges',opened(t))
wet=mat('saliva',(.85,.93,.95),.03,.45)
for y,x1 in ((-.05,.012),(.022,.008),(.066,.016)):
    r=math.sqrt(1-(y/W)**2)*.028; a=Vector((FX-x1,y,Z+r)); b=Vector((FX-x1,y*.94,Z-r)); bm=bmesh.new(); rows=[]
    for i in range(17):
        f=i/16; p=a.lerp(b,f); rad=.0011+.0022*abs(2*f-1)**3; rows.append([bm.verts.new((p.x+rad*math.cos(q),p.y+rad*math.sin(q),p.z)) for q in [2*math.pi*k/8 for k in range(8)]])
    for i in range(16):
        for k in range(8): bm.faces.new((rows[i][k],rows[i+1][k],rows[i+1][(k+1)%8],rows[i][(k+1)%8]))
    bm.faces.new(rows[0]); bm.faces.new(rows[-1]); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); me=bpy.data.meshes.new('s'); bm.to_mesh(me); bm.free(); s=bpy.data.objects.new('saliva',me); bpy.context.collection.objects.link(s); me.materials.append(wet)
    parts.append(finish(s,{par:[(v.index,1-(v.index//8)/16) for v in me.vertices],'belly_jaw':[(v.index,(v.index//8)/16) for v in me.vertices]}))
for q in parts:
    if not q.data.uv_layers: q.data.uv_layers.new(name=o.data.uv_layers[0].name)
hands=[x for x in bpy.data.objects if x.type=='MESH' and x.name.startswith('hand_')]; [edit(x,lambda:bpy.ops.mesh.remove_doubles(threshold=1e-6)) for x in hands]; print('HANDS kept',[x.name for x in hands]); act(*parts,*hands,o); bpy.ops.object.join(); print('JOINED faces',len(o.data.polygons),'open edges',opened(o),'no weight',sum(1 for v in o.data.vertices if not any(g.weight>0 for g in v.groups)),'groups',len(o.vertex_groups))
# 5 a clip: shut, opens, the tongue comes out and curls
act(arm); bpy.ops.object.mode_set(mode='POSE'); pb=arm.pose.bones
def key(n,deg,f,axis=(0,1,0),slide=0):
    b=pb[n]; rest=(arm.matrix_world@b.bone.matrix_local).to_3x3(); ax=rest.inverted()@Vector(axis); b.rotation_mode='QUATERNION'; b.rotation_quaternion=Matrix.Rotation(math.radians(deg),3,ax).to_quaternion(); b.location=rest.inverted()@Vector((slide,0,0)); b.keyframe_insert('rotation_quaternion',frame=f); b.keyframe_insert('location',frame=f)
for f,j,t,s in ((1,-9,(0,0,0,0),0),(15,30,(-6,0,0,0),0),(28,34,(-10,14,30,38),.055),(40,34,(-14,-12,-26,-34),.05)):
    key('belly_jaw',j,f)
    for i in range(4): key(f'belly_tongue_{i+1}',t[i],f,slide=s if i==0 else 0)
bpy.ops.object.mode_set(mode='OBJECT'); bpy.context.scene.frame_start,bpy.context.scene.frame_end=1,40
bpy.ops.export_scene.gltf(filepath=dst,export_format='GLB',export_animations=True,export_extras=True); print('WROTE',round(time.time()-T,1),'s')
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=24; sc.cycles.use_denoising=False; sc.cycles.device='CPU'; sc.render.threads_mode='FIXED'; sc.render.threads=5; w=bpy.data.worlds.new('w'); w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.8,.83,.88,1); w.node_tree.nodes['Background'].inputs[1].default_value=.7; sc.world=w; sc.view_settings.view_transform='Standard'
l=bpy.data.lights.new('l','AREA'); l.energy=25; l.size=1; lo=bpy.data.objects.new('l',l); lo.location=(1.6,-.9,1.9); lo.rotation_euler=(Vector((0,0,.95))-lo.location).to_track_quat('-Z','Y').to_euler(); bpy.context.collection.objects.link(lo)
cd=bpy.data.cameras.new('c'); ca=bpy.data.objects.new('c',cd); bpy.context.collection.objects.link(ca); sc.camera=ca
for name,f,pos,at,lens,size in (('full',28,(2.6,-1.5,1.05),(0,0,.62),40,(420,560)),('shut',1,(.95,-.45,1.02),(FX,0,Z),60,(520,400)),('open',15,(.95,-.45,1.02),(FX,0,Z-.02),60,(520,400)),('tongue',28,(.95,-.45,1.02),(FX,0,Z-.02),60,(520,400)),('curl',40,(.95,-.45,1.02),(FX,0,Z-.02),60,(520,400))):
    sc.frame_set(f); ca.location=pos; ca.rotation_euler=(Vector(at)-Vector(pos)).to_track_quat('-Z','Y').to_euler(); cd.lens=lens; sc.render.resolution_x,sc.render.resolution_y=size; sc.render.filepath=f'{png}_{name}.png'; bpy.ops.render.render(write_still=True)
print('DONE',round(time.time()-T,1),'s')
