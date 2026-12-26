"""One generator over several people on a Colab T4; writes models or pictures and what each one took.

    python gen3d_t4.py MODEL [--people walker,doctor,police,woman] [--seed 1]

MODEL       input                                 what comes out
triposr     front                                 out/triposr/WHO.glb
hunyuan     front                                 out/hunyuan/WHO.glb       (Hunyuan3D-2, shape only, no colour)
hunyuan_mv  front, left, back, right              out/hunyuan_mv/WHO.glb    (Hunyuan3D-2mv, shape only)
hunyuan21   front                                 out/hunyuan21/WHO.glb     (Hunyuan3D-2.1, 8 bit, shape only)
triposg     front                                 out/triposg/WHO.glb       (shape only)
hi3dgen     front                                 out/hi3dgen/WHO.glb       (shape only)
trellis2    front                                 out/trellis2/WHO.glb      (TRELLIS.2, 8 bit, at 512)
zero123     front                                 out/zero123/WHO_0..5.png  six pictures; no 3D
era3d       front                                 out/era3d/WHO_VIEW.png    six pictures and six of the surface's direction; no 3D
trellis     front                                 out/trellis/WHO.glb
trellis8    all eight pictures                    out/trellis8/WHO.glb
zero123_3d  front and the pictures of zero123     out/zero123_3d/WHO.glb    by TRELLIS
era3d_3d    front and the pictures of era3d       out/era3d_3d/WHO.glb      by TRELLIS
qwen        front                                 out/qwen/WHO_VIEW.png     left, back, right by Qwen-Image-Edit 2511 (4 bit); no 3D
qwen_mv     front and the pictures of qwen        out/qwen_mv/WHO.glb       by Hunyuan3D-2mv
qwen_3d     front and the pictures of qwen        out/qwen_3d/WHO.glb       by TRELLIS
qwen21, qwen21_mv, qwen21_3d              the same three with Qwen-Image 2.1 (8 bit) and its camera LoRA
ideogram, ideogram_mv, ideogram_3d        the same three with Ideogram 4.6 dev (4 bit)

trellis, trellis8, trellis2 and the two _3d run in Colab's own Python; triposg, hunyuan21 and hi3dgen in /content/mid/bin/python (setup2.sh), the others in /content/old/bin/python (see setup.sh).
out/MODEL/times.json keeps the seconds for each person (without loading) and the most graphics memory in use.
"""
import argparse, os, json, subprocess, sys, threading, time
from pathlib import Path

C = Path('/content')
SRC, W, IN, OUT = C / 'src', C / 'weights', C / 'in', C / 'out'


class Watch:
    """the most memory in use on the card, asked from the driver, so that it counts for every program the same way"""
    def __init__(self):
        self.top, self.on = 0, True
        self.t = threading.Thread(target=self.look, daemon=True); self.t.start()

    def look(self):
        while self.on:
            s = subprocess.run(['nvidia-smi', '-i', os.environ.get('CUDA_VISIBLE_DEVICES', '0'), '--query-gpu=memory.used', '--format=csv,noheader,nounits'], capture_output=True, text=True).stdout
            self.top = max(self.top, int(s.split()[0])); time.sleep(0.5)


def pic(who, view='front'):
    from PIL import Image
    return Image.open(IN / f'{who}_{view}.png').convert('RGBA')


def framed(im, share, size, back=None):
    """the subject cut to its outline, in the middle of a square, filling `share` of it"""
    from PIL import Image
    im = im.crop(im.getchannel('A').getbbox()); k = share * size / max(im.size)
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    o = Image.new('RGBA', (size, size), (0, 0, 0, 0)); o.paste(im, ((size - im.width) // 2, (size - im.height) // 2))
    if back is None: return o
    b = Image.new('RGBA', o.size, back + (255,)); b.alpha_composite(o); return b.convert('RGB')


def triposr(seed):
    import types, numpy as np, torch
    from skimage.measure import marching_cubes
    # TripoSR's marching cubes library has to be compiled; scikit-image gives the same surface. It lists the axes the other way round.
    def cubes(v, level):
        p, f, _, _ = marching_cubes(v.cpu().numpy(), level); return torch.from_numpy(p[:, ::-1].copy()).float(), torch.from_numpy(f.astype(np.int64))
    sys.modules['torchmcubes'] = types.SimpleNamespace(marching_cubes=cubes)
    sys.path.insert(0, str(SRC / 'triposr'))
    from tsr.system import TSR
    m = TSR.from_pretrained(str(W / 'triposr'), config_name='config.yaml', weight_name='model.ckpt'); m.renderer.set_chunk_size(8192); m.to('cuda')

    def one(who, out):
        im = framed(pic(who), 0.85, 512, (127, 127, 127))                  # as its run.py does
        with torch.no_grad(): code = m([im], device='cuda')
        mesh = m.extract_mesh(code, True, resolution=256)[0]
        import trimesh
        mesh.apply_transform(np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.]]))    # z up to y up
        c = np.asarray(mesh.visual.vertex_colors)[:, :3] / 255.; c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
        mesh.visual = trimesh.visual.ColorVisuals(mesh, vertex_colors=np.c_[np.round(c * 255), np.full(len(c), 255)].astype(np.uint8))
        mesh.export(out / f'{who}.glb'); return {'triangles': len(mesh.faces)}
    return one


def hunyuan(seed, views=('front',), repo='hunyuan', sub='hunyuan3d-dit-v2-0', get=pic):
    import torch
    sys.path.insert(0, str(SRC / 'hunyuan'))
    from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline as P
    # the class's from_pretrained looks into a cache folder of its own; this is what it calls in the end
    d = W / repo / sub
    p = P.from_single_file(str(d / 'model.fp16.safetensors'), str(d / 'config.yaml'), device='cuda', dtype=torch.float16, use_safetensors=True)

    def one(who, out):
        im = {v: get(who, v) for v in views} if len(views) > 1 else pic(who)
        mesh = p(image=im, num_inference_steps=50, octree_resolution=380, num_chunks=20000, generator=torch.manual_seed(seed), output_type='trimesh')[0]
        mesh.export(out / f'{who}.glb'); return {'triangles': len(mesh.faces)}
    return one


def hunyuan_mv(seed): return hunyuan(seed, ('front', 'left', 'back', 'right'), 'hunyuan_mv', 'hunyuan3d-dit-v2-mv')


def hunyuan21(seed):
    """Hunyuan3D-2.1 with the 8-bit weights of Rin247, shape only; its colour step asks for 21 GB"""
    import torch
    sys.path.insert(0, str(SRC / 'hunyuan21/hy3dshape'))
    from hy3dshape.pipelines import Hunyuan3DDiTFlowMatchingPipeline as P
    from hy3dshape.pipelines import instantiate_from_config as make
    import yaml
    from eight_bit import from_safetensors
    from transformers import Dinov2Model
    c = yaml.safe_load((W / 'hunyuan21/hunyuan3d-dit-v2-1/config.yaml').read_text())
    # the 8-bit file also holds the colour step, under other names. It has no picture network: that is DINOv2 large, taken from its makers.
    from accelerate import init_empty_weights
    with init_empty_weights(): model = make(c['model'])            # no room yet: filled with numbers it would take 13 GB of memory
    model = from_safetensors(model, str(W / 'hunyuan21_int8/denoiser/hunyuan3d_2.1_int8.safetensors'), only=lambda k: not k.startswith(('unet', 'learned_')))
    assert not [k for k, v in (*model.named_parameters(), *model.named_buffers()) if v.is_meta]
    vae = make(c['vae']); print('surface decoder:', vae.load_state_dict(torch.load(W / 'hunyuan21/hunyuan3d-vae-v2-1/model.fp16.ckpt', map_location='cpu', weights_only=True), strict=False))
    eye = make(c['conditioner']); print('picture network:', eye.main_image_encoder.model.load_state_dict(Dinov2Model.from_pretrained(str(W / 'dinov2_large')).state_dict()))
    p = P(vae=vae, model=model, scheduler=make(c['scheduler']), conditioner=eye, image_processor=make(c['image_processor']), device='cuda', dtype=torch.float16)

    def one(who, out):
        mesh = p(image=pic(who), num_inference_steps=50, octree_resolution=380, num_chunks=20000, generator=torch.manual_seed(seed), output_type='trimesh')[0]
        mesh.export(out / f'{who}.glb'); return {'triangles': len(mesh.faces)}
    return one


def triposg(seed):
    """as its inference_triposg.py; the pictures are cut out already, so its cutter (RMBG-1.4, not for commercial use) is not loaded"""
    import torch
    sys.path[:0] = [str(SRC / 'triposg'), str(SRC / 'triposg/scripts')]
    from inference_triposg import run_triposg, TripoSGPipeline
    p = TripoSGPipeline.from_pretrained(str(W / 'triposg')).to('cuda', torch.float16)

    def one(who, out):
        mesh = run_triposg(p, str(IN / f'{who}_front.png'), None, seed); mesh.export(out / f'{who}.glb'); return {'triangles': len(mesh.faces)}
    return one


def hi3dgen(seed):
    """as its app.py: a picture of the surface's direction first (StableNormal), then the model from that. One network after the other on the card."""
    def every(people, out):
        import gc, os, torch
        os.environ.update(ATTN_BACKEND='xformers', SPARSE_ATTN_BACKEND='xformers', SPCONV_ALGO='native'); os.chdir(SRC / 'hi3dgen'); sys.path.insert(0, '.')
        from hi3dgen.pipelines import Hi3DGenPipeline
        p = Hi3DGenPipeline.from_pretrained(str(W / 'hi3dgen/trellis-normal-v0-1')); rec = {}; ims = {}
        n = torch.hub.load(str(SRC / 'stablenormal'), 'StableNormal_turbo', yoso_version='yoso-normal-v1-8-1', source='local', local_cache_dir=str(W / 'hi3dgen'))
        for w in people:
            t = time.time(); ims[w] = n(p.preprocess_image(pic(w), resolution=1024), resolution=768, match_input_resolution=True, data_type='object')
            ims[w].save(out / f'{w}_normal.png'); rec[w] = {'normal_s': round(time.time() - t, 1)}
        del n; gc.collect(); torch.cuda.empty_cache(); p.cuda()
        for w in people:
            t = time.time()
            m = p.run(ims[w], seed=seed, formats=['mesh'], preprocess_image=False, sparse_structure_sampler_params={'steps': 50, 'cfg_strength': 3},
                      slat_sampler_params={'steps': 6, 'cfg_strength': 3})['mesh'][0].to_trimesh(transform_pose=True)
            m.export(out / f'{w}.glb'); rec[w].update(s=round(time.time() - t + rec[w]['normal_s'], 1), triangles=len(m.faces)); print(w, rec[w], flush=True)
        return rec
    every.all = True
    return every


def trellis2(seed):
    """TRELLIS.2 with 8-bit weights at 512 by trellis2_t4.py, one network at a time"""
    def every(people, out):
        for part in ('sample', 'decode'):
            r = subprocess.run([sys.executable, str(C / 'trellis2_t4.py'), part, str(seed), str(out), *people], capture_output=True, text=True); print(r.stdout[-2500:], flush=True)
            if r.returncode: raise SystemExit(r.stderr[-3500:])
        return json.loads((out / 'seconds.json').read_text())
    every.all = True
    return every


def zero123(seed):
    import torch
    from diffusers import DiffusionPipeline, EulerAncestralDiscreteScheduler
    from cut_out import cut
    p = DiffusionPipeline.from_pretrained(str(W / 'zero123plus'), custom_pipeline='sudo-ai/zero123plus-pipeline', torch_dtype=torch.float16)
    p.scheduler = EulerAncestralDiscreteScheduler.from_config(p.scheduler.config, timestep_spacing='trailing')
    p.to('cuda')

    def one(who, out):
        im = p(framed(pic(who), 0.9, 512, (127, 127, 127)), num_inference_steps=75, generator=torch.Generator('cuda').manual_seed(seed)).images[0]      # 75: its advice for faces
        im.save(out / f'{who}_sheet.png')
        for k in range(6): cut(im.crop((k % 2 * 320, k // 2 * 320, k % 2 * 320 + 320, k // 2 * 320 + 320)), 5).save(out / f'{who}_{k}.png')
        return {}
    return one


def era3d(seed):
    """its own script for all people in one go; setup.sh added one line to it, which decodes the 12 pictures one by one (all at once needs 15 GB)"""
    def every(people, out):
        d = OUT / 'era3d_in'; d.mkdir(parents=True, exist_ok=True)
        for f in d.glob('*'): f.unlink()
        for w in people: pic(w).save(d / f'{w}.png')
        r = subprocess.run([sys.executable, 'test_mvdiffusion_unclip.py', '--config', 'configs/test_unclip-512-6view.yaml', f'pretrained_model_name_or_path={W}/era3d',
                            'validation_dataset.crop_size=420', f'validation_dataset.root_dir={d}', f'seed={seed}', f'save_dir={OUT}/era3d_raw', 'save_mode=rgba'],
                           cwd=SRC / 'era3d', capture_output=True, text=True)
        if r.returncode: raise SystemExit(r.stdout[-1500:] + r.stderr[-3500:])
        from shutil import copy
        for w in people:
            for f in (OUT / 'era3d_raw' / w).glob('*_masked.png'): copy(f, out / f'{w}_{f.stem.replace("_masked", "").replace("color_", "").replace("normals_", "n_")}.png')
        return {}
    every.all = True
    return every


def trellis(seed, more=None):
    def one(who, out):
        ims = [IN / f'{who}_front.png'] + (more(who) if more else [])
        r = subprocess.run([sys.executable, str(C / 'trellis_cpu.py'), '--repo', str(SRC / 'trellis'), '--weights', str(W / 'trellis'), '--device', 'cuda', '--seed', str(seed),
                            '--out', str(out / f'{who}.glb'), '--image', *map(str, ims)], capture_output=True, text=True)
        if r.returncode: raise SystemExit(r.stdout[-1500:] + r.stderr[-3500:])
        return {'pictures': len(ims), 'said': r.stdout.strip().splitlines()[-1]}
    return one


def trellis8(seed): return trellis(seed, lambda w: [IN / f'{w}_{v}.png' for v in ('left', 'back', 'right', 'a45', 'a-45', 'a135', 'a-135')])
def zero123_3d(seed): return trellis(seed, lambda w: [OUT / 'zero123' / f'{w}_{k}.png' for k in range(6)])
def era3d_3d(seed): return trellis(seed, lambda w: [OUT / 'era3d' / f'{w}_{v}.png' for v in ('front_right', 'right', 'back', 'left', 'front_left')])


SIDES = {'left': 'left side view', 'back': 'back view', 'right': 'right side view'}
# the camera LoRA of 2511 means the picture's left: its "left side view" shows the person's right side
MIRROR = {'left': 'right side view', 'back': 'back view', 'right': 'left side view'}


def drawn(name, draw):
    """front plus three views that a picture editor drew; brought to the front's height, because the 3D models expect one scale"""
    def every(people, out):
        from PIL import Image
        from cut_out import cut
        d = OUT / f'{name}_job'; d.mkdir(parents=True, exist_ok=True)
        for w in people: framed(pic(w), 0.85, 1024, (255, 255, 255)).save(d / f'{w}.png')
        draw(d, people)
        for w in people:
            f = pic(w); f = f.crop(f.getchannel('A').getbbox())
            for v in SIDES:
                im = cut(Image.open(d / f'{w}_{v}.png').convert('RGB'), 5, 0.1); im = im.crop(im.getchannel('A').getbbox()); k = f.height / im.height
                im = im.resize((max(1, round(im.width * k)), f.height), Image.LANCZOS); s = round(f.height * 1.25); o = Image.new('RGBA', (s, s), (0, 0, 0, 0))
                o.paste(im, ((s - im.width) // 2, (s - im.height) // 2)); o.save(out / f'{w}_{v}.png')
        return {}
    every.all = True
    return every


def tool(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True); print(r.stdout[-1500:], flush=True)
    if r.returncode: raise SystemExit(r.stderr[-3500:])


def qwen(seed):
    """Qwen-Image-Edit 2511 in 4 bit with fal's camera LoRA, by studio/tools/colab_qwen/qwen_t4.py"""
    def draw(d, people):
        import os
        (d / 'jobs.json').write_text(json.dumps({f'{w}_{v}': {'pics': [f'{w}.png'], 'words': f'<sks> {t} eye-level shot medium shot'} for w in people for v, t in MIRROR.items()}))
        os.environ.update(QWEN_BASE=str(C / 'qwen2509'), QWEN_MODEL=str(W / 'qwen2511/nunchaku_qwen_image_edit_2511_ultimate_speed_int4.safetensors'))
        tool(['python3', str(C / 'qwen_t4.py'), 'encode', str(d / 'jobs.json'), str(d / 'job.pt')])
        tool([str(C / 'nk/bin/python'), str(C / 'qwen2511.py'), 'draw', str(d / 'job.pt'), str(d), '--size', '768x1024', '--seed', str(seed),
              '--lora', f'{W}/qwen_lora/Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors=1.0', '--lora', f'{W}/qwen_lora/qwen-image-edit-2511-multiple-angles-lora.safetensors=0.9'])
    return drawn('qwen', draw)


def qwen21(seed):
    """Qwen-Image 2.1 in 8 bit with akhaliq's camera LoRA (v2) and lightx2v's 4 steps. At 768x1024 it draws the front again instead of a side, at 576x768 it turns the
    person. Then its left and its right side view both show the person's right side, so the left one is drawn from a mirrored front and mirrored back."""
    def draw(d, people):
        from PIL import Image, ImageOps
        for w in people: ImageOps.mirror(Image.open(d / f'{w}.png')).save(d / f'{w}_mirrored.png')
        ask = {'left': ('_mirrored', 'left side view'), 'back': ('', 'back view'), 'right': ('', 'left side view')}
        (d / 'jobs.json').write_text(json.dumps({f'{w}_{v}': {'pics': [f'{w}{m}.png'], 'words': f'<mva> {t}, eye-level shot'} for w in people for v, (m, t) in ask.items()}))
        py, sc = str(C / 'ideo/bin/python'), str(C / 'qwen21_t4.py')
        tool([py, sc, 'encode', str(d / 'jobs.json'), str(d / 'job.pt'), '--size', '576x768'])
        tool([py, sc, 'draw', str(d / 'job.pt'), str(d), '--seed', str(seed), '--lora', f'{W}/qwen21/lightning.safetensors=1.0', '--lora', f'{W}/qwen21/angles_v2.safetensors=1.0'])
        for w in people: ImageOps.mirror(Image.open(d / f'{w}_left.png')).save(d / f'{w}_left.png')
    return drawn('qwen21', draw)


TURN = {'left': 'the right one of a mirrored picture', 'back': 'from directly behind, only the back of the head and the body is visible',
        'right': "from the person's own right side, an exact profile"}


def ideogram(seed):
    """Ideogram 4.6 dev in 4 bit; there is no camera LoRA for it, so the words have to do. Asked for the left side it draws the right one
    too, so the left one is drawn from a mirrored front and mirrored back."""
    def draw(d, people):
        from PIL import Image, ImageOps
        for w in people: ImageOps.mirror(Image.open(d / f'{w}.png')).save(d / f'{w}_mirrored.png')
        words = 'Show the same person {}. The camera is level with the middle of the body. The person stands in the same pose, with the same clothes, hair, shoes and proportions, full body from head to feet, on a plain white background.'
        (d / 'jobs.json').write_text(json.dumps({f'{w}_{v}': {'pics': [f'{w}_mirrored.png' if v == 'left' else f'{w}.png'], 'words': words.format(TURN['back' if v == 'back' else 'right'])} for w in people for v in TURN}))
        py, sc = str(C / 'ideo/bin/python'), str(C / 'ideogram_t4.py')
        tool([py, sc, 'encode', str(d / 'jobs.json'), str(d / 'job.pt'), '--size', '768x1024'])
        tool([py, sc, 'draw', str(d / 'job.pt'), str(d), '--seed', str(seed)])
        for w in people: ImageOps.mirror(Image.open(d / f'{w}_left.png')).save(d / f'{w}_left.png')
    return drawn('ideogram', draw)


def from_views(name):
    from PIL import Image
    return lambda who, view='front': pic(who) if view == 'front' else Image.open(OUT / name / f'{who}_{view}.png').convert('RGBA')


def qwen_3d(seed): return trellis(seed, lambda w: [OUT / 'qwen' / f'{w}_{v}.png' for v in SIDES])
def qwen_mv(seed): return hunyuan(seed, ('front', 'left', 'back', 'right'), 'hunyuan_mv', 'hunyuan3d-dit-v2-mv', from_views('qwen'))
def qwen21_3d(seed): return trellis(seed, lambda w: [OUT / 'qwen21' / f'{w}_{v}.png' for v in SIDES])
def qwen21_mv(seed): return hunyuan(seed, ('front', 'left', 'back', 'right'), 'hunyuan_mv', 'hunyuan3d-dit-v2-mv', from_views('qwen21'))
def ideogram_3d(seed): return trellis(seed, lambda w: [OUT / 'ideogram' / f'{w}_{v}.png' for v in SIDES])
def ideogram_mv(seed): return hunyuan(seed, ('front', 'left', 'back', 'right'), 'hunyuan_mv', 'hunyuan3d-dit-v2-mv', from_views('ideogram'))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('model'); ap.add_argument('--people', default='walker,doctor,police,woman'); ap.add_argument('--seed', type=int, default=1)
    a = ap.parse_args(); out = OUT / a.model; out.mkdir(parents=True, exist_ok=True); people = a.people.split(',')
    w = Watch(); t = time.time(); run = globals()[a.model](a.seed); rec = {'model': a.model, 'seed': a.seed, 'load_s': round(time.time() - t, 1), 'people': {}}
    if getattr(run, 'all', False):
        t = time.time(); rec['people'] = run(people, out); rec['all_together_s'] = round(time.time() - t, 1)
    else:
        for who in people:
            t = time.time(); r = run(who, out); rec['people'][who] = {'s': round(time.time() - t, 1), **r}; print(who, rec['people'][who], flush=True)
    w.on = False; rec['gpu_mb_most'] = w.top; f = out / 'times.json'
    if f.exists():                                              # a part of the people, run again
        old = json.loads(f.read_text()); rec['people'] = {**old.get('people', {}), **rec['people']}
    f.write_text(json.dumps(rec, indent=1)); print(json.dumps({k: v for k, v in rec.items() if k != 'people'}))
