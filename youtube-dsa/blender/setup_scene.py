"""Set up a Blender scene for one episode.

How to use: open Blender, go to the Scripting tab, open this file, set GLB_PATH below,
and press Run Script. It imports the episode's 3D file, adds a camera, a sun and a soft
background, and sets 1920x1080 at 30 fps. For Episode 1 it can also keyframe the
"find 63" walk-through so you can see how the named objects animate.
"""
import math
import bpy

GLB_PATH = "/path/to/ep01_binary_search.glb"   # change this to where you saved the file
ANIMATE_EP01_EXAMPLE = True                     # only used when the Episode 1 file is loaded
FPS = 30


def import_episode(path):
    bpy.ops.import_scene.gltf(filepath=path)


def setup_render():
    scene = bpy.context.scene
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    scene.render.fps = FPS
    world = scene.world or bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.93, 0.93, 0.95, 1.0)
    bg.inputs[1].default_value = 0.8

    sun_data = bpy.data.lights.new("Key_Sun", "SUN")
    sun_data.energy = 3.0
    sun = bpy.data.objects.new("Key_Sun", sun_data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(30))

    cam_data = bpy.data.cameras.new("Main_Camera")
    cam_data.lens = 35
    cam = bpy.data.objects.new("Main_Camera", cam_data)
    scene.collection.objects.link(cam)
    cam.location = (0.0, -16.0, 7.0)
    cam.rotation_euler = (math.radians(68), 0.0, 0.0)
    scene.camera = cam


def key_x(obj, frame, x):
    obj.location.x = x
    obj.keyframe_insert(data_path="location", index=0, frame=frame)


def animate_ep01_find_63():
    """Low, mid and high walk through the search for 63, one step per second."""
    cell_x = lambda i: -7.5 + i          # cell i sits at x = -7.5 + i
    low, mid, high = (bpy.data.objects.get(n) for n in ("Ptr_Low", "Ptr_Mid", "Ptr_High"))
    if not (low and mid and high):
        return
    steps = [  # (low, mid, high) index at each step of the search for 63
        (0, 7, 15),
        (8, 11, 15),
        (12, 13, 15),
        (12, 12, 12),
    ]
    for n, (lo, mi, hi) in enumerate(steps):
        frame = 1 + n * FPS
        key_x(low, frame, cell_x(lo))
        key_x(mid, frame, cell_x(mi))
        key_x(high, frame, cell_x(hi))
    bpy.context.scene.frame_end = 1 + len(steps) * FPS


import_episode(GLB_PATH)
setup_render()
if ANIMATE_EP01_EXAMPLE and "ep01" in GLB_PATH:
    animate_ep01_find_63()
