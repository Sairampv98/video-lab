"""Render a quick 3/4 preview PNG of every GLB in a folder (Blender, no window).

Usage:
  blender -b --factory-startup --python tools/glb_preview.py -- IN_DIR OUT_DIR [SIZE]

Each GLB is imported into an empty scene and framed from a three-quarter view above. It is then rendered with
EEVEE at SIZE x SIZE pixels (default 512), on a light grey world, to OUT_DIR/<name>.png. Mesh, vertex and face
counts are written to OUT_DIR/stats.json. Made for checking round-4 DUST output.
"""
import bpy, sys, os, json, math, glob
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
src, out = argv[0], argv[1]
size = int(argv[2]) if len(argv) > 2 else 512
os.makedirs(out, exist_ok=True)
stats = {}

for path in sorted(glob.glob(os.path.join(src, "*.glb"))):
    name = os.path.splitext(os.path.basename(path))[0]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    verts = sum(len(o.data.vertices) for o in meshes)
    faces = sum(len(o.data.polygons) for o in meshes)
    stats[name] = {"meshes": len(meshes), "vertices": verts, "faces": faces}
    if not meshes:
        print("EMPTY", name); continue
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    centre, radius = (lo + hi) / 2, max((hi - lo).length / 2, 1e-3)
    stats[name]["size_m"] = [round(v, 3) for v in (hi - lo)]
    scene = bpy.context.scene
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(cam); scene.camera = cam
    cam.data.lens = 50
    d = radius / math.tan(cam.data.angle / 2) * 1.15
    direction = Vector((1.0, -1.2, 0.9)).normalized()
    cam.location = centre + direction * d
    cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.clip_end = d * 10
    for loc, energy in (((1, -1, 2), 4.0), ((-2, -0.5, 1), 1.5)):
        sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        sun.data.energy = energy; scene.collection.objects.link(sun)
        sun.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    world = bpy.data.worlds.new("w"); scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.82, 0.82, 0.84, 1); bg.inputs[1].default_value = 0.8
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.filepath = os.path.join(out, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("OK", name, stats[name])

json.dump(stats, open(os.path.join(out, "stats.json"), "w"), indent=1)
