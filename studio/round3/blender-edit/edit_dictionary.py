"""Round 3: a hand edit of a sculta GLB in Blender, used as a tool, done by script so it can be repeated and timed.

The same steps by hand are in catalogue/blender-glb-edit/NOTES.md. What a person would do in the Blender window:
  1. File > Import > glTF 2.0: D:/video-studio-out/round3/models/dictionary.glb
  2. Select Book_Cover_Front and Book_Cover_Back; in Edit Mode run Mesh > Clean Up > Merge by Distance (the glTF
     importer splits vertices at sharp edges); back in Object Mode add a Bevel modifier (0.002 m, 2 segments), Apply it.
  3. Right-click > Shade Auto Smooth (30 degrees) on both covers.
  4. Add a thin title plate on the front cover (a new object Book_Title_Plate, material 'paper_edge').
  5. File > Export > glTF 2.0 (.glb), +Y Up on, Apply Modifiers on: dictionary_blender.glb
Run (GUI, so the window can be captured). A private config folder keeps the user's own Blender settings untouched
and turns the splash screen off (BLENDER_USER_CONFIG):
  BLENDER_USER_CONFIG=D:/video-studio-out/round3/blender-edit/config blender -b --factory-startup \
      --python-expr "import bpy; bpy.context.preferences.view.show_splash = False; bpy.ops.wm.save_userpref()"
  BLENDER_USER_CONFIG=D:/video-studio-out/round3/blender-edit/config blender --window-fullscreen \
      --python edit_dictionary.py -- IN.glb OUT.glb SHOT_DIR
Run (no window, for the timing only): blender -b --factory-startup --python edit_dictionary.py -- IN.glb OUT.glb
"""
import sys, os, time, math, json
import bpy, bmesh

argv = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = argv[0], argv[1]
SHOTS = argv[2] if len(argv) > 2 else ''
LOG = []
t0 = time.time()


def log(s):
    LOG.append(f'{time.time() - t0:6.2f} {s}')
    print('EDIT', s, flush=True)


def shot(name):
    if not SHOTS or bpy.app.background:
        return
    path = os.path.join(SHOTS, name + '.png')
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == 'VIEW_3D')
    with bpy.context.temp_override(window=win, area=area):
        bpy.ops.screen.screenshot(filepath=path)
    log('screenshot ' + path)


def frame_all():
    if bpy.app.background:
        return
    win = bpy.context.window_manager.windows[0]
    for area in win.screen.areas:
        if area.type == 'VIEW_3D':
            region = next(r for r in area.regions if r.type == 'WINDOW')
            space = area.spaces.active
            space.shading.type = 'SOLID'
            space.shading.color_type = 'MATERIAL'
            space.overlay.show_wireframes = True
            with bpy.context.temp_override(window=win, area=area, region=region):
                bpy.ops.view3d.view_axis(type='FRONT')
                r3d = space.region_3d
                r3d.view_rotation = __import__('mathutils').Euler((math.radians(62), 0, math.radians(32))).to_quaternion()
                r3d.view_perspective = 'PERSP'
                bpy.ops.view3d.view_selected()
                r3d.view_distance *= 1.5


def step_import():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    bpy.ops.import_scene.gltf(filepath=SRC)
    names = sorted(o.name for o in bpy.context.scene.objects)
    log(f'imported {len(names)} objects: {", ".join(names)}')
    json.dump({'before': {o.name: [round(v, 5) for v in o.location] for o in bpy.context.scene.objects}},
              open(OUT + '.pivots_before.json', 'w'))
    bpy.ops.object.select_all(action='SELECT')
    frame_all()


def step_edit():
    covers = [bpy.data.objects[n] for n in ('Book_Cover_Front', 'Book_Cover_Back')]
    for o in covers:
        before = len(o.data.polygons)
        # glTF import splits every vertex where the normals are sharp, so a box arrives as loose faces with no shared
        # edges and a Bevel finds nothing to bevel. By hand: Edit Mode > Mesh > Clean Up > Merge by Distance.
        bm = bmesh.new(); bm.from_mesh(o.data)
        nv = len(bm.verts)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        merged = nv - len(bm.verts)
        bm.to_mesh(o.data); bm.free()
        log(f'{o.name}: merge by distance removed {merged} split vertices')
        m = o.modifiers.new('Bevel', 'BEVEL')
        m.width = 0.002
        m.segments = 2
        m.limit_method = 'ANGLE'
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.select_all(action='DESELECT')
        o.select_set(True)
        bpy.ops.object.modifier_apply(modifier=m.name)
        bpy.ops.object.shade_auto_smooth(angle=math.radians(30))
        log(f'{o.name}: bevel 2 mm x2 + auto smooth: faces {before} -> {len(o.data.polygons)}')
    # a raised title plate on the front cover, parented so it flips with the cover
    front = bpy.data.objects['Book_Cover_Front']
    bb = [front.matrix_world @ __import__('mathutils').Vector(c) for c in front.bound_box]
    xs = [v.x for v in bb]; ys = [v.y for v in bb]; zs = [v.z for v in bb]
    cx, cy, top = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(zs)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(cx + 0.012, cy, top + 0.0006))
    plate = bpy.context.active_object
    plate.name = 'Book_Title_Plate'
    plate.scale = ((max(xs) - min(xs)) * 0.62, (max(ys) - min(ys)) * 0.22, 0.0012)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    plate.data.materials.append(bpy.data.materials.get('paper_edge'))
    plate.parent = front
    plate.matrix_parent_inverse = front.matrix_world.inverted()
    log(f'added Book_Title_Plate ({len(plate.data.polygons)} faces) parented to Book_Cover_Front')
    bpy.ops.object.select_all(action='DESELECT')
    for o in covers + [plate]:
        o.select_set(True)
    frame_all()


def step_export():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True,
                              use_selection=False, export_animations=False, export_cameras=False, export_lights=False)
    after = {o.name: [round(v, 5) for v in o.location] for o in bpy.context.scene.objects}
    d = json.load(open(OUT + '.pivots_before.json'))
    d['after'] = after
    json.dump(d, open(OUT + '.pivots_before.json', 'w'), indent=1)
    moved = [n for n, p in d['before'].items() if after.get(n) != p]
    log(f'exported {OUT} ({os.path.getsize(OUT)} bytes); pivots moved: {moved or "none"}')
    open(OUT + '.log.txt', 'w').write('\n'.join(LOG) + '\n')


STEPS = [step_import, lambda: shot('01_imported'), step_edit, lambda: shot('02_edited'), step_export]

if bpy.app.background:
    for s in STEPS:
        s()
else:
    it = iter(STEPS)

    def tick():
        try:
            next(it)()
            return 1.2
        except StopIteration:
            bpy.ops.wm.quit_blender()
            return None
    bpy.app.timers.register(tick, first_interval=3.0)
