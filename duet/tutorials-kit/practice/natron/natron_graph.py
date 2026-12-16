# Runs INSIDE NatronRenderer:  NatronRenderer -t natron_graph.py   (config path in the env var COMP_JSON)
# Builds the flagship comp graph from a JSON config, saves it as a Natron project (.ntp) and, if asked, renders it.
#   plate (Godot beauty PNG) -> Grade (lift/gain/gamma) -> glow -> Merge over (overlay PNGs with alpha)
#   -> light leak (Radial, screen, keyed) -> Grade through an inverted Radial mask (vignette) -> LensDistortion
#   -> SeGrain (film grain) -> Grade keyed (fade in/out) -> WritePNG
# Every look value comes from the config, so the look is swappable without touching this file.
# Phase 2 (ideas from the owner's natron/build_comp.py): "glow": "brights" keeps only the bright parts, blurs them and
# screens them back (look keys glow_black_point, glow_size, glow_mix); "grade_black"/"grade_white" lift shadows and tint
# highlights; overlay PNGs from Chrome are read as straight (unpremultiplied) alpha so soft edges stay clean;
# "leak" (light leak sweep) and "fade" ([[frame, multiply], ...]) are keyframed.
import json, os, sys
import NatronEngine

cfg = json.load(open(os.environ['COMP_JSON'], encoding='utf-8'))
app = app1


def setp(node, name, value):
    p = node.getParam(name)
    if p is None:
        raise RuntimeError('%s has no parameter %s' % (node.getScriptName(), name))
    if isinstance(value, (list, tuple)):
        for i, v in enumerate(value):
            p.setValue(v, i)
    else:
        p.setValue(value)


def choose(node, name, option):
    p = node.getParam(name)
    opts = [p.getOption(i) for i in range(p.getNumOptions())]
    if option in opts:
        p.setValue(opts.index(option))
    else:
        print('WARNING %s.%s has no option %s (%s)' % (node.getScriptName(), name, option, opts))


def keys(node, name, pairs):
    """pairs = [[frame, value or [v0, v1, ...]], ...]"""
    p = node.getParam(name)
    for f, v in pairs:
        vs = v if isinstance(v, (list, tuple)) else [v] * p.getNumDimensions()
        for i, x in enumerate(vs):
            p.setValueAtTime(x, f, i)


_row = [0]


def make(plugin, name, inputs=(), **params):
    n = app.createNode(plugin)
    n.setScriptName(name)
    n.setPosition(0, _row[0] * 110)           # one column, top to bottom: the graph is readable when opened in the Natron window
    _row[0] += 1
    for i, src in inputs:
        if not n.connectInput(i, src):
            raise RuntimeError('cannot connect %s input %d' % (name, i))
    for k, v in params.items():
        setp(n, k, v)
    return n


look = cfg['look']
first, last = cfg['first'], cfg['last']
plate = make('fr.inria.openfx.ReadPNG', 'Plate', filename=cfg['plate'])
choose(plate, 'filePremult', 'opaque')
g = dict(multiply=look['grade_multiply'], gamma=look['grade_gamma'])
if 'grade_black' in look: g['black'] = look['grade_black']
if 'grade_white' in look: g['white'] = look['grade_white']
node = make('net.sf.openfx.GradePlugin', 'Warm', [(0, plate)], **g)
if look.get('glow') == 'brights':
    hi = make('net.sf.openfx.GradePlugin', 'GlowBrights', [(0, node)], blackPoint=[look.get('glow_black_point', 0.6)] * 3 + [0.0])
    bl = make('net.sf.cimg.CImgBlur', 'GlowBlur', [(0, hi)], size=[look.get('glow_size', 60.0)] * 2)
    m = make('net.sf.openfx.MergePlugin', 'GlowScreen', [(0, node), (1, bl)], mix=look.get('glow_mix', 0.4))
    choose(m, 'operation', 'screen')
    node = m
elif look.get('bloom_mix', 0) > 0:
    node = make('net.sf.cimg.CImgBloom', 'Glow', [(0, node)], size=look['bloom_size'], mix=look['bloom_mix'])
for k, ov in enumerate(cfg.get('overlays', [])):
    r = make('fr.inria.openfx.ReadPNG', 'Overlay%d' % k, filename=ov)
    if cfg.get('overlay_straight_alpha', True):
        choose(r, 'filePremult', 'unpremult')
    node = make('net.sf.openfx.MergePlugin', 'Over%d' % k, [(0, node), (1, r)])   # input 0 = B (back), 1 = A (front): A over B
leak = cfg.get('leak')
if leak:   # a warm soft ellipse that sweeps across the frame, screened on top (a light leak)
    rad = make('net.sf.openfx.Radial', 'LeakShape', size=leak.get('size', [1400, 900]), softness=1.0,
               color1=leak.get('color', [1.0, 0.62, 0.32, 1.0]), color0=[0, 0, 0, 0])
    keys(rad, 'bottomLeft', [[leak['from'], [leak.get('x0', -1500), leak.get('y', 120)]], [leak['to'], [leak.get('x1', 2100), leak.get('y', 120)]]])
    lm = make('net.sf.openfx.MergePlugin', 'LeakScreen', [(0, node), (1, rad)])
    choose(lm, 'operation', 'screen')
    mid = (leak['from'] + leak['to']) // 2
    keys(lm, 'mix', [[leak['from'], 0.0], [mid, leak.get('strength', 0.4)], [leak['to'], 0.0]])
    node = lm
if look.get('vignette', 0) > 0:
    rad = make('net.sf.openfx.Radial', 'VignetteShape', bottomLeft=[-160, -260], size=[2240, 1600], softness=1.0)
    node = make('net.sf.openfx.GradePlugin', 'Vignette', [(0, node), (1, rad)], multiply=[1 - look['vignette']] * 3 + [1.0],
                maskInvert=True)
if look.get('lens_k1', 0) != 0:
    node = make('net.sf.openfx.LensDistortion', 'Lens', [(0, node)], k1=look['lens_k1'])
if look.get('grain', 0) > 0:
    node = make('net.sf.openfx.SeGrain', 'Grain', [(0, node)], mix=look['grain'])   # SeGrain defaults, scaled by mix
if cfg.get('fade'):
    fd = make('net.sf.openfx.GradePlugin', 'Fade', [(0, node)])
    keys(fd, 'multiply', [[f, [v, v, v, 1.0]] for f, v in cfg['fade']])
    node = fd
write = make('fr.inria.openfx.WritePNG', 'Write1', [(0, node)], filename=cfg['out'])
app.getProjectParam('frameRange').setValue(first, 0)
app.getProjectParam('frameRange').setValue(last, 1)
app.saveProjectAs(cfg['ntp'])
print('SAVED', cfg['ntp'])
if cfg.get('render'):
    app.render(write, first, last)
    print('RENDERED', first, last)
quit()
