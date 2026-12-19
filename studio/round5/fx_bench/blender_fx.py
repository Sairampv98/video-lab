"""Round 5 FX bench (Blender side): one 1920x1080 EEVEE scene + effect switches, frames rendered to PNG.

Usage:
  blender -b --factory-startup -P blender_fx.py -- --fx clouds --frames 12 --out DIR [--engine eevee|cycles]
Effects: clouds, fog, water, grade, bloom, ssr, dof, motionblur  (comma list; "none" = base scene)
The driver (run_bench.py) times it with tools/measure.py. Scene layout matches godot/main.gd:
camera at (0, 2.2, 7.5) in Godot terms = (0, -7.5, 2.2) here; up is +Z in Blender, +Y in Godot.
"""
import argparse
import math
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Vector


def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    return m, nt.nodes, nt.links, nt.nodes['Principled BSDF']


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument('--fx', default='none')
    ap.add_argument('--frames', type=int, default=12)
    ap.add_argument('--out', required=True)
    ap.add_argument('--res', default='1920x1080')
    ap.add_argument('--samples', type=int, default=32)
    ap.add_argument('--engine', default='eevee', choices=['eevee', 'cycles'])
    a = ap.parse_args(argv)
    fx = {x.strip() for x in a.fx.split(',') if x.strip() and x.strip() != 'none'}
    w, h = (int(x) for x in a.res.lower().split('x'))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE' if a.engine == 'eevee' else 'CYCLES'
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.frame_start = 1
    scene.frame_end = a.frames
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.compression = 15
    if a.engine == 'eevee':
        scene.eevee.taa_render_samples = a.samples
    else:
        scene.cycles.samples = a.samples
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'None'

    # ---------------- world: gradient sky, or noise clouds
    world = bpy.data.worlds.new('FXWorld')
    scene.world = world
    world.use_nodes = True
    wn = world.node_tree.nodes
    wl = world.node_tree.links
    bg = wn['Background']
    if 'clouds' in fx:
        tc = wn.new('ShaderNodeTexCoord')
        mp = wn.new('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (3.0, 3.0, 6.0)
        wl.new(tc.outputs['Generated'], mp.inputs['Vector'])
        no = wn.new('ShaderNodeTexNoise')
        no.inputs['Scale'].default_value = 1.2
        no.inputs['Detail'].default_value = 6.0
        no.inputs['Roughness'].default_value = 0.55
        wl.new(mp.outputs['Vector'], no.inputs['Vector'])
        ramp = wn.new('ShaderNodeValToRGB')
        el = ramp.color_ramp.elements
        el[0].position = 0.38
        el[0].color = (0.05, 0.10, 0.22, 1.0)
        el[1].position = 0.80
        el[1].color = (0.55, 0.57, 0.62, 1.0)
        e = el.new(0.60)
        e.color = (0.92, 0.88, 0.82, 1.0)
        wl.new(no.outputs['Fac'], ramp.inputs['Fac'])
        wl.new(ramp.outputs['Color'], bg.inputs['Color'])
        bg.inputs['Strength'].default_value = 0.7
    else:
        tc = wn.new('ShaderNodeTexCoord')
        sep = wn.new('ShaderNodeSeparateXYZ')
        wl.new(tc.outputs['Generated'], sep.inputs['Vector'])
        ramp = wn.new('ShaderNodeValToRGB')
        el = ramp.color_ramp.elements
        el[0].position = 0.0
        el[0].color = (0.70, 0.36, 0.18, 1.0)
        el[1].position = 0.75
        el[1].color = (0.008, 0.018, 0.055, 1.0)
        e = el.new(0.28)
        e.color = (0.03, 0.06, 0.14, 1.0)
        wl.new(sep.outputs['Z'], ramp.inputs['Fac'])
        wl.new(ramp.outputs['Color'], bg.inputs['Color'])
        bg.inputs['Strength'].default_value = 0.55

    # ---------------- sun
    sun_data = bpy.data.lights.new('Sun', 'SUN')
    sun_data.energy = 4.0
    sun_data.color = (1.0, 0.92, 0.82)
    sun_data.angle = math.radians(1.5)
    sun = bpy.data.objects.new('Sun', sun_data)
    scene.collection.objects.link(sun)
    sun.rotation_euler = (-Vector((-6.0, -6.0, 9.0))).to_track_quat('-Z', 'Y').to_euler()

    # ---------------- camera
    cam_data = bpy.data.cameras.new('Cam')
    cam_data.lens = 28.0
    cam_data.sensor_width = 36.0
    cam = bpy.data.objects.new('Cam', cam_data)
    scene.collection.objects.link(cam)
    cam.location = (0.0, -7.5, 2.2)
    target = Vector((0.0, 0.5, 1.0))
    cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam

    # ---------------- ground
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0.0, 0.0, 0.0))
    ground = bpy.context.object
    gmat, _, _, gb = new_mat('Ground')
    gb.inputs['Base Color'].default_value = (0.011, 0.013, 0.019, 1.0)
    gb.inputs['Roughness'].default_value = 0.78
    ground.data.materials.append(gmat)

    # ---------------- objects (one rotating group)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=64, ring_count=32, location=(-2.6, -0.2, 1.0))
    sphere = bpy.context.object
    smat, _, _, sb = new_mat('SphereMat')
    sb.inputs['Base Color'].default_value = (0.72, 0.26, 0.07, 1.0)
    sb.inputs['Metallic'].default_value = 0.6
    sb.inputs['Roughness'].default_value = 0.35
    sphere.data.materials.append(smat)
    bpy.ops.object.shade_smooth()

    bpy.ops.mesh.primitive_cube_add(size=1.4, location=(-0.2, 0.3, 0.75))
    box = bpy.context.object
    box.rotation_euler = Euler((math.radians(26), math.radians(37), math.radians(12)), 'XYZ')
    bmat, _, _, bb = new_mat('BoxMat')
    bb.inputs['Base Color'].default_value = (0.10, 0.22, 1.0, 1.0)
    bb.inputs['Roughness'].default_value = 0.4
    box.data.materials.append(bmat)

    bpy.ops.mesh.primitive_torus_add(major_radius=0.65, minor_radius=0.15, major_segments=64, minor_segments=32,
                                     location=(2.4, 0.0, 1.3))
    torus = bpy.context.object
    torus.rotation_euler = Euler((math.radians(80), math.radians(15), math.radians(25)), 'XYZ')
    tmat, _, _, tb = new_mat('TorusMat')
    tb.inputs['Base Color'].default_value = (0.01, 0.35, 0.55, 1.0)
    tb.inputs['Emission Color'].default_value = (0.02, 0.45, 1.0, 1.0)
    tb.inputs['Emission Strength'].default_value = 4.0
    torus.data.materials.append(tmat)

    grp = bpy.data.objects.new('Group', None)
    scene.collection.objects.link(grp)
    for ob in (sphere, box, torus):
        ob.parent = grp
    grp.rotation_euler = (0.0, 0.0, 0.0)
    grp.keyframe_insert(data_path='rotation_euler', frame=1)
    grp.rotation_euler = (0.0, 0.0, 0.8 * (a.frames / 24.0))
    grp.keyframe_insert(data_path='rotation_euler', frame=a.frames + 1)

    # ---------------- effect switches
    if 'fog' in fx:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 8.0))
        vol = bpy.context.object
        vol.name = 'FogVolume'
        vol.scale = (40.0, 40.0, 16.0)
        vmat = bpy.data.materials.new('FogMat')
        vmat.use_nodes = True
        vn = vmat.node_tree.nodes
        vl = vmat.node_tree.links
        for n in list(vn):
            vn.remove(n)
        pv = vn.new('ShaderNodeVolumePrincipled')
        pv.inputs['Color'].default_value = (0.85, 0.87, 0.95, 1.0)
        pv.inputs['Density'].default_value = 0.03
        pv.inputs['Anisotropy'].default_value = 0.55
        vo = vn.new('ShaderNodeOutputMaterial')
        vl.new(pv.outputs['Volume'], vo.inputs['Volume'])
        vol.data.materials.append(vmat)
        spot_data = bpy.data.lights.new('Shaft', 'SPOT')
        spot_data.energy = 40000.0
        spot_data.color = (0.55, 0.78, 1.0)
        spot_data.spot_size = math.radians(52.0)
        spot_data.spot_blend = 0.35
        spot_data.shadow_soft_size = 0.3
        spot = bpy.data.objects.new('Shaft', spot_data)
        scene.collection.objects.link(spot)
        spot.location = (-5.5, -4.0, 6.5)
        spot.rotation_euler = (Vector((0.0, 0.0, 0.4)) - spot.location).to_track_quat('-Z', 'Y').to_euler()
        scene.eevee.use_volumetric_shadows = True
        scene.eevee.volumetric_samples = 64
        scene.eevee.use_volume_custom_range = True
        scene.eevee.volumetric_start = 0.5
        scene.eevee.volumetric_end = 45.0

    if 'water' in fx:
        scene.eevee.use_raytracing = True
        scene.eevee.ray_tracing_method = 'SCREEN'
        bpy.ops.mesh.primitive_plane_add(size=80, location=(0.0, 0.0, 0.02))
        water = bpy.context.object
        water.name = 'Water'
        wmat, wnodes, wlinks, wb = new_mat('WaterMat')
        wb.inputs['Base Color'].default_value = (0.006, 0.03, 0.045, 1.0)
        wb.inputs['Roughness'].default_value = 0.03
        wb.inputs['IOR'].default_value = 1.33
        wb.inputs['Transmission Weight'].default_value = 0.55
        wmat.use_raytrace_refraction = True
        wmat.use_screen_refraction = True
        wtc = wnodes.new('ShaderNodeTexCoord')
        wno = wnodes.new('ShaderNodeTexNoise')
        wno.inputs['Scale'].default_value = 0.9
        wno.inputs['Detail'].default_value = 6.0
        wno.inputs['Roughness'].default_value = 0.55
        wlinks.new(wtc.outputs['Object'], wno.inputs['Vector'])
        wbump = wnodes.new('ShaderNodeBump')
        wbump.inputs['Strength'].default_value = 0.35
        wbump.inputs['Distance'].default_value = 0.25
        wlinks.new(wno.outputs['Fac'], wbump.inputs['Height'])
        wlinks.new(wbump.outputs['Normal'], wb.inputs['Normal'])
        water.data.materials.append(wmat)

    if 'ssr' in fx:
        scene.eevee.use_raytracing = True
        scene.eevee.ray_tracing_method = 'SCREEN'
        gb.inputs['Roughness'].default_value = 0.12

    if 'grade' in fx:
        scene.view_settings.look = 'AgX - High Contrast'
        scene.view_settings.exposure = 0.25

    if 'bloom' in fx:
        ng = bpy.data.node_groups.new('fxcomp', 'CompositorNodeTree')
        ng.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
        rl = ng.nodes.new('CompositorNodeRLayers')
        gl = ng.nodes.new('CompositorNodeGlare')
        gl.inputs['Type'].default_value = 'Bloom'
        gl.inputs['Threshold'].default_value = 0.9
        gl.inputs['Strength'].default_value = 1.0
        gl.inputs['Size'].default_value = 0.6
        outn = ng.nodes.new('NodeGroupOutput')
        ng.links.new(rl.outputs['Image'], gl.inputs['Image'])
        ng.links.new(gl.outputs[0], outn.inputs['Image'])
        scene.compositing_node_group = ng

    if 'dof' in fx:
        cam_data.dof.use_dof = True
        cam_data.dof.focus_distance = 7.8
        cam_data.dof.aperture_fstop = 1.2

    if 'motionblur' in fx:
        scene.render.use_motion_blur = True
        scene.eevee.motion_blur_steps = 8
        scene.render.motion_blur_shutter = 1.0

    name = '_'.join(sorted(fx)) if fx else 'none'
    out = Path(a.out) / f'blender_{name}'
    out.mkdir(parents=True, exist_ok=True)
    scene.render.filepath = str(out / 'frame_')
    print('BENCH blender fx=%s frames=%d engine=%s out=%s' % (name, a.frames, scene.render.engine, out), flush=True)
    bpy.ops.render.render(animation=True)


main()
