# Fixes: weights for new hole walls, clean closed cut of a leg, remesh with the colours baked over again
import bpy, bmesh, sys, time, math
from mathutils import Vector
src,op,dst=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src,bone_heuristic='BLENDER')
o=max((x for x in bpy.data.objects if x.type=='MESH'),key=lambda x:len(x.data.polygons)); arm=next(x for x in bpy.data.objects if x.type=='ARMATURE')
for x in list(bpy.data.objects):
    if x.type=='MESH' and x is not o: bpy.data.objects.remove(x)
def act(*xs):
    bpy.ops.object.select_all(action='DESELECT'); [x.select_set(True) for x in xs]; bpy.context.view_layer.objects.active=xs[-1]
def stat(x):
    b=bmesh.new(); b.from_mesh(x.data); n=sum(1 for e in b.edges if len(e.link_faces)!=2); v=b.calc_volume(); b.free()
    return f"faces {len(x.data.polygons)} open {n} volume {v*1e6:.0f} noweight {sum(1 for q in x.data.vertices if not any(g.weight>0 for g in q.groups))}"
def edit(f):
    bpy.ops.object.mode_set(mode='EDIT'); f(); bpy.ops.object.mode_set(mode='OBJECT')
def top(x,m):
    while x.modifiers[0]!=m: bpy.ops.object.modifier_move_up(modifier=m.name)
    bpy.ops.object.modifier_apply(modifier=m.name)
def weights(x,ref):
    act(x); m=x.modifiers.new('w','DATA_TRANSFER'); m.object=ref; m.use_vert_data=True; m.data_types_verts={'VGROUP_WEIGHTS'}; m.vert_mapping='POLYINTERP_NEAREST'; m.layers_vgroup_select_src='ALL'; m.layers_vgroup_select_dst='NAME'; top(x,m)
act(o); edit(lambda:(bpy.ops.mesh.select_all(action='SELECT'),bpy.ops.mesh.remove_doubles(threshold=1e-6)))
ref=o.copy(); ref.data=o.data.copy(); bpy.context.collection.objects.link(ref); ref.name='ref'; t=time.time(); print('START',stat(o))
def boolean(x,c,kind):
    act(x); m=x.modifiers.new('b','BOOLEAN'); m.object=c; m.operation=kind; m.solver='MANIFOLD'; top(x,m); bpy.data.objects.remove(c)
if op=='hole':
    bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=.03,depth=.2,location=(-.13,0,.3)); c=bpy.context.object
    m=bpy.data.materials.new('inside'); m.use_nodes=True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.9,.6,.1,1); c.data.materials.append(m)
    boolean(o,c,'DIFFERENCE'); print('CUT',stat(o)); weights(o,ref)
elif op=='leg':
    # a box beyond a flat plane across the leg's root: body = model - box part, leg = model AND box
    b=arm.data.bones['leg1_1_l']; mw=arm.matrix_world; h,e=mw@b.head_local,mw@arm.data.bones['leg1_2_l'].head_local; n=(e-h).normalized(); p=h.lerp(e,.45)
    names={g.index:g.name for g in o.vertex_groups}; pts=[o.matrix_world@v.co for v in o.data.vertices if v.groups and (lambda q:q.startswith('leg1_') and q.endswith('_l'))(names[max(v.groups,key=lambda g:g.weight).group]) and (o.matrix_world@v.co-p).dot(n)>-.002]
    r=max(((q-p)-n*(q-p).dot(n)).length for q in pts)+.004; d=max((q-p).dot(n) for q in pts)+.01
    bm=bmesh.new(); [bm.verts.new(q+n*.0) for q in pts[::7]]; bmesh.ops.convex_hull(bm,input=bm.verts); me=bpy.data.meshes.new('c'); bm.to_mesh(me); bm.free()
    def cutter():
        c=bpy.data.objects.new('c',me.copy()); bpy.context.collection.objects.link(c); act(c)
        m=c.modifiers.new('g','REMESH'); m.mode='VOXEL'; m.voxel_size=.004; s=c.modifiers.new('s','DISPLACE'); s.strength=.006; s.mid_level=0
        for k in ('g','s'): bpy.ops.object.modifier_apply(modifier=k)
        return c
    leg=ref.copy(); leg.data=ref.data.copy(); bpy.context.collection.objects.link(leg); leg.name='leg1_l'
    boolean(o,cutter(),'DIFFERENCE'); boolean(leg,cutter(),'INTERSECT'); weights(o,ref); weights(leg,ref); print('LEG',stat(leg)); leg.location=leg.location+n*.05
    if leg.parent: pass
elif op=='remesh':
    act(o); o.data.remesh_voxel_size=.004; bpy.ops.object.voxel_remesh(); weights(o,ref)
    act(o); edit(lambda:(bpy.ops.mesh.select_all(action='SELECT'),bpy.ops.uv.smart_project(angle_limit=1.15,island_margin=.001,correct_aspect=False)))
    im=bpy.data.images.new('baked',4096,4096); m=bpy.data.materials.new('body'); m.use_nodes=True; nt=m.node_tree; tx=nt.nodes.new('ShaderNodeTexImage'); tx.image=im; nt.links.new(tx.outputs[0],nt.nodes['Principled BSDF'].inputs['Base Color']); nt.nodes.active=tx
    o.data.materials.clear(); o.data.materials.append(m)
    sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=1; sc.cycles.device='CPU'; sc.render.threads_mode='FIXED'; sc.render.threads=4
    import numpy as np; uv=np.zeros(len(o.data.loops)*2); o.data.uv_layers.active.data.foreach_get('uv',uv); uv=uv.reshape(-1,2); q=uv.reshape(-1,4,2) if len(uv)==4*len(o.data.polygons) else None; print('UV',[(u.name,u.active_render) for u in o.data.uv_layers],uv.min(0),uv.max(0),'attrs',[a.name for a in o.data.attributes][:12]); print('REFMAT',[(n.type,getattr(n,'uv_map','')) for n in ref.data.materials[0].node_tree.nodes],[(u.name,u.active_render) for u in ref.data.uv_layers]); act(ref,o); bpy.ops.object.bake(type='DIFFUSE',pass_filter={'COLOR'},use_selected_to_active=True,cage_extrusion=.01,max_ray_distance=.03,margin=8); im.pack(); im.filepath_raw=dst[:-4]+'.png'; im.file_format='PNG'; im.save()
print('DONE',round(time.time()-t,1),'s',stat(o)); bpy.data.objects.remove(ref)
bpy.ops.export_scene.gltf(filepath=dst,export_format='GLB',export_animations=False,export_extras=True); print('WROTE')
