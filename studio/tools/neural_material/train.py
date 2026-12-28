"""Stores one material (colour, normal, roughness) in two small 8 bit grids and a network of about 2,000 weights.
python train.py check                                      a one minute test on a made-up material; must end with CHECK OK
python train.py COLOR.png NORMAL.png ROUGH.png OUTDIR [STEPS]
Needs torch, numpy, pillow. decode.py must lie beside it. Prints a RESULT line and saves result.json."""
import json, math, sys, time
from pathlib import Path
import numpy as np
import torch
from PIL import Image
from decode import decode

DEV = 'cuda' if torch.cuda.is_available() else 'cpu'
N, A, B, F, W = 1024, 256, 64, 8, 32                       # picture, fine grid, coarse grid, values a cell, width of the network
PARTS = (('color', 0, 3), ('normal', 3, 6), ('rough', 6, 7))


def load(files, n=N):
    im = [Image.open(f).convert(m).resize((n, n), Image.LANCZOS) for f, m in zip(files, ('RGB', 'RGB', 'L'))]
    return np.concatenate([np.asarray(i, np.float32).reshape(n, n, -1) / 255 for i in im], 2)


def look(g, uv):
    n = g.shape[0]; p = uv * n - .5; i = torch.floor(p).long(); f = p - i
    x0, y0, x1, y1 = i[:, 0] % n, i[:, 1] % n, (i[:, 0] + 1) % n, (i[:, 1] + 1) % n; fx, fy = f[:, :1], f[:, 1:]
    return (g[y0, x0] * (1 - fx) + g[y0, x1] * fx) * (1 - fy) + (g[y1, x0] * (1 - fx) + g[y1, x1] * fx) * fy


def bits(g):
    """0..1 in 256 steps; the gradient passes straight through."""
    g = g.clamp(0, 1); return g + ((g * 255).round() / 255 - g).detach()


def psnr(x, y): return {n: round(-10 * math.log10(max(float(((x[..., a:b] - y[..., a:b]) ** 2).mean()), 1e-10)), 2) for n, a, b in PARTS}


def train(want, out, steps, a_n=A, b_n=B):
    torch.manual_seed(1); out = Path(out); out.mkdir(parents=True, exist_ok=True); n = want.shape[0]
    y = torch.tensor(want, device=DEV).reshape(-1, 7)
    a = torch.nn.Parameter(.5 + .1 * torch.randn(a_n, a_n, F, device=DEV)); b = torch.nn.Parameter(.5 + .1 * torch.randn(b_n, b_n, F, device=DEV))
    net = torch.nn.Sequential(torch.nn.Linear(2 * F + 4, W), torch.nn.ReLU(), torch.nn.Linear(W, W), torch.nn.ReLU(), torch.nn.Linear(W, 7)).to(DEV)
    opt = torch.optim.Adam([{'params': [a, b], 'lr': .01}, {'params': net.parameters(), 'lr': .003}])
    plan = torch.optim.lr_scheduler.CosineAnnealingLR(opt, steps, eta_min=1e-5); t0 = time.time()
    for s in range(steps):
        i = torch.randint(0, n * n, (32768,), device=DEV)
        uv = torch.stack([(i % n + .5) / n, (torch.div(i, n, rounding_mode='floor') + .5) / n], 1); t = 2 * math.pi * uv * a_n
        x = torch.cat([look(bits(a), uv) * 2 - 1, look(bits(b), uv) * 2 - 1, torch.sin(t), torch.cos(t)], 1)
        loss = ((torch.sigmoid(net(x)) - y[i]) ** 2).mean()
        opt.zero_grad(); loss.backward(); opt.step(); plan.step()
        if s % max(1, steps // 10) == 0: print(f'step {s} loss {loss.item():.6f} {time.time() - t0:.0f} s', flush=True)
    for name, g in (('a', a), ('b', b)):
        p = (g.detach().clamp(0, 1) * 255).round().byte().cpu().numpy()
        for k in (0, 1): Image.fromarray(p[..., 4 * k:4 * k + 4], 'RGBA').save(out / f'{name}{k}.png')
    layers = [{'w': m.weight.tolist(), 'b': m.bias.tolist()} for m in net if isinstance(m, torch.nn.Linear)]
    (out / 'net.json').write_text(json.dumps({'layers': layers, 'inputs': '8 of grid A, 8 of grid B (each *2-1), sin(u) sin(v) cos(u) cos(v) of 2 pi uv * size of A'}))
    secs = time.time() - t0; got = decode(out, n)         # judged from the saved files, not from the memory of the training
    weights = sum(p.numel() for p in net.parameters()); size = F * (a_n ** 2 + b_n ** 2) + 2 * weights
    bc = 3 * n * n; r = max(1, round(math.sqrt(size / 3)))  # BC7 for three maps: 1 byte a pixel each. r: ordinary maps in the same bytes
    small = [Image.fromarray((want[..., a:b] * 255).round().astype(np.uint8).squeeze()).resize((r, r), Image.BOX).resize((n, n), Image.BILINEAR) for _, a, b in PARTS]
    plain = np.concatenate([np.asarray(s, np.float32).reshape(n, n, -1) / 255 for s in small], 2)
    res = {'psnr': psnr(got, want), 'psnr_plain_same_size': psnr(plain, want), 'plain_size_px': r, 'bytes': size, 'bytes_bc7': bc,
           'times_smaller': round(bc / size, 2), 'weights': weights, 'seconds': round(secs), 'steps': steps, 'device': torch.cuda.get_device_name() if DEV == 'cuda' else 'cpu'}
    (out / 'result.json').write_text(json.dumps(res, indent=1)); print('RESULT', json.dumps(res)); return res


def made_up(n):
    c = (np.arange(n) + .5) / n; u, v = np.meshgrid(c, c); w = .5 + .5 * np.sin(2 * np.pi * 8 * u) * np.sin(2 * np.pi * 8 * v)
    return np.stack([.2 + .5 * w, .3 + .2 * w, .5 - .3 * w, .5 + .2 * np.cos(2 * np.pi * 8 * u), .5 + .2 * np.cos(2 * np.pi * 8 * v), .9 + 0 * u, .4 + .4 * w], -1).astype(np.float32)


if __name__ == '__main__':
    if sys.argv[1] == 'check':
        r = train(made_up(256), 'check', 1500, 64, 16); ok = min(r['psnr'].values()) > 30; print('CHECK OK' if ok else 'CHECK FAILED'); sys.exit(not ok)
    out = Path(sys.argv[4]); want = load(sys.argv[1:4]); out.mkdir(parents=True, exist_ok=True)
    for n, a, b in PARTS: Image.fromarray((want[..., a:b] * 255).round().astype(np.uint8).squeeze()).save(out / f'source_{n}.png')
    train(want, out, int(sys.argv[5]) if len(sys.argv) > 5 else 20000)
