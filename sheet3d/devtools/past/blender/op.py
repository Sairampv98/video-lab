import bpy, bmesh, sys, time, math
from mathutils import Vector
src,op,dst=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src,bone_heuristic='BLENDER')
o=max((x for x in bpy.data.objects if x.type=='MESH'),key=lambda x:len(x.data.polygons)); arm=next(x for x in bpy.data.objects if x.type=='ARMATURE')
for x in list(bpy.data.objects):
    if x.type=='MESH' and x is not o: bpy.data.objects.remove(x)
def act(x):
    bpy.ops.object.select_all(action='DESELECT'); x.select_set(True); bpy.context.view_layer.objects.active=x
def openedges(x):
    b=bmesh.new(); b.from_mesh(x.data); n=sum(1 for e in b.edges if len(e.link_faces)!=2); v=len(b.verts); b.free(); return v,n
def weld(x):
    act(x); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=1e-6); bpy.ops.object.mode_set(mode='OBJECT')
print('RAW verts,open edges',openedges(o),'world box',[tuple(round(c,2) for c in (o.matrix_world@Vector(q))) for q in (o.bound_box[0],o.bound_box[6])])
if op!='hole_noweld': weld(o); print('WELDED verts,open edges',openedges(o))
def close():
    if not fix: bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.fill_holes(sides=0)
    else:
        bpy.ops.mesh.select_mode(type='VERT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.mesh.select_non_manifold(extend=False,use_wire=False,use_boundary=True,use_multi_face=False,use_non_contiguous=False,use_verts=False)
        bpy.ops.mesh.fill(use_beauty=True)
        bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT')
def material(name,rgb):
    m=bpy.data.materials.new(name); m.use_nodes=True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(*rgb,1); return m
def boolean(x,t,kind,solver):
    act(x); m=x.modifiers.new('b','BOOLEAN'); m.object=t; m.operation=kind; m.solver=solver
    try: m.material_mode='TRANSFER'
    except Exception as e: print('no material_mode',e)
    while x.modifiers[0]!=m: bpy.ops.object.modifier_move_up(modifier=m.name)
    s=time.time(); bpy.ops.object.modifier_apply(modifier=m.name); print('BOOL',kind,solver,round(time.time()-s,2),'s'); bpy.data.objects.remove(t)
t0=time.time(); fix=op.endswith("_fix"); op=op[:-4] if fix else op
if op.startswith('hole'):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=.03,depth=1,location=(-.11,0,.215),rotation=(math.pi/2,0,0)); c=bpy.context.object; c.data.materials.append(material('inside',(.9,.6,.1)))
    if fix: g=c.vertex_groups.new(name='abdomen'); g.add(range(len(c.data.vertices)),1,'REPLACE')
    boolean(o,c,'DIFFERENCE','EXACT' if op=='hole_exact' else 'MANIFOLD')
elif op in('union','join'):
    top=max((o.matrix_world@v.co for v in o.data.vertices if (o.matrix_world@v.co).x>.08),key=lambda p:p.z)
    bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=.075,depth=.012,location=(top.x,0,top.z-.012)); a=bpy.context.object
    bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=.045,depth=.08,location=(top.x,0,top.z+.03)); b=bpy.context.object
    a.data.materials.append(material('hat',(.08,.08,.1))); b.data.materials.append(a.data.materials[0]); boolean(a,b,'UNION','MANIFOLD')
    g=a.vertex_groups.new(name='head'); g.add(range(len(a.data.vertices)),1,'REPLACE')
    if op=='union': boolean(o,a,'UNION','MANIFOLD')
    else: act(o); a.select_set(True); bpy.ops.object.join()
elif op=='segment':
    names={g.index:g.name for g in o.vertex_groups}
    dom=[(names[max(v.groups,key=lambda g:g.weight).group].split('_') if v.groups else ['none']) for v in o.data.vertices]
    part=[(d[0]+'_'+d[-1]) if d[0].startswith('leg') else 'body' for d in dom]
    for p in sorted(set(part)-{'body'}):
        o.data.materials.append(None)
    parts=sorted(set(part)-{'body'})
    for p in parts:
        # faces most of whose corners follow this leg
        w={g.index for g in o.vertex_groups if g.name.startswith(p[:4]+'_') and g.name.endswith(p[-2:])}
        lead=[bool(v.groups) and max(v.groups,key=lambda g:g.weight).group in w for v in o.data.vertices]
        act(o); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.mesh.select_mode(type='FACE'); bpy.ops.object.mode_set(mode='OBJECT')
        for f in o.data.polygons: f.select=sum(lead[i] for i in f.vertices)>=2
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT')
        n=[x for x in bpy.context.selected_objects if x is not o][0]; n.name=p
    for x in [x for x in bpy.data.objects if x.type=='MESH']:
        before=openedges(x)[1]; act(x); bpy.ops.object.mode_set(mode='EDIT'); close(); print('PART',x.name,len(x.data.polygons),'faces, open edges',before,'then',openedges(x)[1])
elif op=='plane':
    b=arm.data.bones['leg1_1_l']; mw=arm.matrix_world; h,t=mw@b.head_local,mw@b.tail_local; n=(t-h).normalized(); p=h.lerp(t,.5)
    act(o); d=o.copy(); d.data=o.data.copy(); bpy.context.collection.objects.link(d); d.name='leg1_l'
    names={g.index:g.name for g in o.vertex_groups}
    def leg(v): return bool(v.groups) and (lambda q:q.startswith('leg1_') and q.endswith('_l'))(names[max(v.groups,key=lambda g:g.weight).group])
    for x,keep in ((o,False),(d,True)):
        act(x); s=[leg(v) for v in x.data.vertices]; near=[s[v.index] or ((x.matrix_world@v.co)-p).length<.06 for v in x.data.vertices]
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type='FACE'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
        for f in x.data.polygons: f.select=all(near[i] for i in f.vertices)
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.bisect(plane_co=p,plane_no=n,use_fill=True); bpy.ops.object.mode_set(mode='OBJECT')
        print('CUT',x.name,openedges(x))
elif op=='bisect':
    act(o); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.bisect(plane_co=(-.03,0,.2),plane_no=(1,0,0),use_fill=True,clear_inner=True); bpy.ops.object.mode_set(mode='OBJECT')
elif op=='remesh':
    act(o); o.data.remesh_voxel_size=.005; bpy.ops.object.voxel_remesh()
elif op=='decimate':
    act(o); m=o.modifiers.new('d','DECIMATE'); m.ratio=.1
    while o.modifiers[0]!=m: bpy.ops.object.modifier_move_up(modifier='d')
    bpy.ops.object.modifier_apply(modifier='d')
elif op=='shape':
    c=Vector((-.13,0,.2))
    for v in o.data.vertices:
        d=(o.matrix_world@v.co-c).length; v.co+=(o.matrix_world.inverted().to_3x3()@Vector((0,0,.06)))*max(0,1-(d/.16)**2)**2
print('TIME',round(time.time()-t0,1))
for x in [x for x in bpy.data.objects if x.type=='MESH']:
    if op!='segment': print('END',x.name,len(x.data.polygons),'faces, open edges',openedges(x)[1],'uv',len(x.data.uv_layers),'groups',len(x.vertex_groups),'no weight',sum(1 for v in x.data.vertices if not any(g.weight>0 for g in v.groups)),'mods',[m.type for m in x.modifiers],'materials',[m.name for m in x.data.materials if m])
bpy.ops.export_scene.gltf(filepath=dst,export_format='GLB',export_animations=False,export_extras=True); print('WROTE')
