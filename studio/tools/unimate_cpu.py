"""UniMate on the CPU: a motion for any skeleton from a line of text, with numpy and ONNX Runtime (no torch, no GPU).

    python -I tools/unimate_cpu.py build                 make the two ONNX files from the weight pack (once)
    python -I tools/unimate_cpu.py check                 run a published clip's prompt and seed, compare the joints
    python -I tools/unimate_cpu.py bench --joints 28     seconds for one step on this computer
    python -I tools/unimate_cpu.py make MODEL.glb --out MODEL_ANIM.glb --clip "flap=An eagle flaps its wings." [--loop flap]
        [--clip ...] [--seed 1]                          2-second clips for a sheet3d character, added to its GLB
    python -I tools/unimate_cpu.py human FOLDER          make the human model ready from the authors' files (once)

The authors publish several models. Two are used here, and `make` picks one by the character's bones (--weights overrides):
  * general, unimate_uniml3d_f60_v3: any skeleton. Used for animals, dragons, birds. On people it often barely moves.
  * human, unimate_mixamo_f60_v2: people only, on one fixed skeleton of 22 joints. Its clips are carried over to the
    character by tools/retarget_clips.py, which also plants the feet. Used for a character with two arms, two legs and
    no tail or wings, when it is there (<UNIMATE_DIR>/human); FOLDER holds checkpoint_step_120000.pt and
    dataset_stats.npy of Linzhan/UniMate, and cond.npy of the dataset Linzhan/UniML3D (features/mixamo).

UniMate (Mou et al., SIGGRAPH Asia 2026, https://github.com/Friedrich-M/UniMate, code MIT) is a flow-matching transformer
of 74.5 million parameters. The weights come from https://huggingface.co/BasinShapers/unimate-webgpu, which repacks
Linzhan/UniMate and google/flan-t5-base (Apache-2.0) as plain tensors. UNIMATE'S WEIGHTS ARE CC BY-NC 4.0: NOT FOR
COMMERCIAL USE. The files stay outside the repo, in UNIMATE_DIR (default <STUDIO_OUT>/models/unimate).

How the work is arranged for a CPU:
  * everything that depends only on the skeleton (rest pose, joint names, depths, graph bias, spectral rope) is worked out
    once per skeleton in numpy, and everything that depends only on the text once per prompt;
  * only the transformer runs in ONNX Runtime at each step, with no padding: a 20-joint fox costs 20 joints, not 71;
  * the guided and the unguided pass differ only in one conditioning vector, so they run as one batch of two, and guidance
    can stop early (`guide_until`), after which a step costs half;
  * a fixed-step solver (midpoint, 12 steps = 24 evaluations) replaces the adaptive one (about 80 evaluations); `check`
    says how far apart they end.
The model's own frame: Y up, facing +Z, the skeleton's longest path 2 units long, the lowest joint on the floor, 60 frames
at 30 a second. `make` puts the motion on a sheet3d model.
"""
import argparse, base64, json, math, os, re, sys, time, unicodedata
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
D, HEADS, HD, FRAMES, FEAT, MAX_JOINTS, LAYERS = 512, 8, 64, 60, 12, 71, 10
FPS = 30


def model_dir():
    if os.environ.get('UNIMATE_DIR'):
        return Path(os.environ['UNIMATE_DIR'])
    try:
        from paths import P
        return Path(P('STUDIO_OUT')) / 'models' / 'unimate'
    except Exception:
        return Path('models/unimate')


# ---------------------------------------------------------------- the weight packs
class Pack:
    """tensors of one manifest, read on demand (float16 on disk, float32 in memory)"""

    def __init__(self, manifest):
        self.m = json.loads(Path(manifest).read_text(encoding='utf-8'))
        self.t = {t['name']: t for t in self.m['tensors']}
        self.mm = np.memmap(Path(manifest).parent / self.m['file'], np.uint8, 'r')

    def raw(self, name):
        t = self.t[name]
        return np.frombuffer(self.mm[t['offset']:t['offset'] + t['byteLength']].tobytes(), t['dtype']).reshape(t['shape'])

    def __call__(self, name):
        return self.raw(name).astype(np.float32)

    def __contains__(self, name):
        return name in self.t


# ---------------------------------------------------------------- the ONNX graphs
class Graph:
    """a small ONNX writer: every call adds a node and returns its output's name"""

    def __init__(self, pack):
        import onnx
        self.o, self.pack, self.nodes, self.inits, self.n, self.known = onnx, pack, [], [], 0, {}

    def op(self, kind, *args, outs=1, domain='', **attrs):
        names = [f't{self.n + i}' for i in range(outs)]
        self.n += outs
        self.nodes.append(self.o.helper.make_node(kind, list(args), names, domain=domain, **attrs))
        return names[0] if outs == 1 else names

    def const(self, v, dt=np.float32):
        v = np.asarray(v, dt)
        key = (v.tobytes(), v.shape, str(v.dtype))
        if key not in self.known:
            self.known[key] = f'c{len(self.inits)}'
            self.inits.append(self.o.numpy_helper.from_array(v, self.known[key]))
        return self.known[key]

    def ints(self, *v):
        return self.const(v, np.int64)

    def weight(self, name, transpose=False):
        """stored as it is in the pack; ONNX Runtime widens float16 once, when it loads"""
        key = (name, transpose)
        if key not in self.known:
            v = self.pack.raw(name)
            nm = f'w{len(self.inits)}'
            self.inits.append(self.o.numpy_helper.from_array(np.ascontiguousarray(v.T if transpose else v), nm))
            self.known[key] = self.op('Cast', nm, to=1) if v.dtype == np.float16 else nm
        return self.known[key]

    def linear(self, x, name, bias=True):
        y = self.op('MatMul', x, self.weight(name + '.weight' if name + '.weight' in self.pack else name, True))
        return self.op('Add', y, self.weight(name + '.bias')) if bias else y

    def rms(self, x, name):
        w = self.weight(name + '.weight' if name + '.weight' in self.pack else name)
        return self.op('SimplifiedLayerNormalization', x, w, axis=-1, epsilon=1e-6, stash_type=1)

    def silu(self, x):
        return self.op('QuickGelu', x, domain='com.microsoft', alpha=1.0)

    def save(self, path, inputs, outputs):
        h = self.o.helper
        vi = lambda n, s, t=1: h.make_tensor_value_info(n, t, s)
        g = h.make_graph(self.nodes, 'unimate', [vi(*i) for i in inputs], [vi(*o) for o in outputs], self.inits)
        m = h.make_model(g, opset_imports=[h.make_opsetid('', 17), h.make_opsetid('com.microsoft', 1)])
        m.ir_version = 9
        self.o.save(m, str(path))


def build_denoiser(pack, path, layers=LAYERS):
    """x (1, F, J, 12), tpos_emb (J, 512), tokens (J, 512), cos/sin (J, 64), bias (layers, heads, J, J), mods -> v (B, F, J, 12)"""
    g = Graph(pack)
    F1 = FRAMES + 1
    # RoPE over the frames: base as RopeND's auto rule, 8 L / pi rounded up to a hundred
    base = (int(8 * F1 / math.pi) // 100 + 1) * 100
    a = np.outer(np.arange(F1), 1.0 / base ** (np.arange(0, HD, 2) / HD))
    a = np.concatenate([a, a], 1)
    tcos, tsin = g.const(np.cos(a)), g.const(np.sin(a))
    ax = lambda *v: g.ints(*v)
    cut = lambda x, s, e, axis: g.op('Slice', x, ax(s), ax(e), ax(axis))
    BIG = 2 ** 31

    def rope(x, cos, sin):
        lo, hi = g.op('Split', x, outs=2, axis=-1)
        half = g.op('Concat', g.op('Neg', hi), lo, axis=-1)
        return g.op('Add', g.op('Mul', x, cos), g.op('Mul', half, sin))

    def attention(x, name, cos, sin, bias=None):
        """x (N, L, 512)"""
        qkv = g.op('Reshape', g.linear(x, name + '.qkv'), ax(0, 0, 3 * HEADS, HD))
        q, k, v = g.op('Split', g.op('Transpose', qkv, perm=[0, 2, 1, 3]), outs=3, axis=1)
        q, k = rope(g.rms(q, name + '.q_norm'), cos, sin), rope(g.rms(k, name + '.k_norm'), cos, sin)
        w = g.op('MatMul', g.op('Mul', q, g.const(HD ** -0.5)), g.op('Transpose', k, perm=[0, 1, 3, 2]))
        if bias:
            w = g.op('Add', w, bias)
        y = g.op('MatMul', g.op('Softmax', w, axis=-1), v)
        return g.linear(g.op('Reshape', g.op('Transpose', y, perm=[0, 2, 1, 3]), ax(0, 0, D)), name + '.proj')

    def mlp2(x, name):
        return g.linear(g.silu(g.linear(x, name + '.0')), name + '.2')

    x = g.op('Concat', mlp2(cut('x', 0, 1, 2), 'input_layer.root_x_embedder'),
             mlp2(cut('x', 1, BIG, 2), 'input_layer.joint_x_embedder'), axis=2)
    x = g.op('Add', g.op('Concat', g.op('Unsqueeze', 'tpos_emb', ax(0, 1)), x, axis=1), 'tokens')     # (1, F+1, J, D)
    B = g.op('Shape', 'mods', start=0, end=1)
    J = g.op('Shape', 'x', start=2, end=3)
    x = g.op('Expand', x, g.op('Concat', B, ax(1, 1, 1), axis=0))
    flat_s = g.op('Concat', ax(-1), J, ax(D), axis=0)
    full = g.op('Concat', B, ax(F1), J, ax(D), axis=0)
    turned = g.op('Concat', B, J, ax(F1, D), axis=0)
    flat_t = ax(-1, F1, D)
    for i in range(layers):
        b = f'transformer_blocks.{i}.'
        m = g.op('Split', g.op('Unsqueeze', g.op('Gather', 'mods', g.const(i, np.int64), axis=1), ax(1, 2)), outs=9, axis=-1)
        mod = lambda h, sh, sc: g.op('Add', g.op('Mul', h, sc), sh)              # mods holds 1 + scale
        h = mod(g.rms(x, b + 'norm_s'), m[0], m[1])
        h = attention(g.op('Reshape', h, flat_s), b + 's_attn', 'cos', 'sin', g.op('Gather', 'bias', g.const(i, np.int64), axis=0))
        x = g.op('Add', x, g.op('Mul', g.op('Reshape', h, full), m[2]))
        h = g.op('Transpose', mod(g.rms(x, b + 'norm_t'), m[3], m[4]), perm=[0, 2, 1, 3])
        h = g.op('Reshape', attention(g.op('Reshape', h, flat_t), b + 't_attn', tcos, tsin), turned)
        x = g.op('Add', x, g.op('Mul', g.op('Transpose', h, perm=[0, 2, 1, 3]), m[5]))
        h = mod(g.rms(x, b + 'norm_mlp'), m[6], m[7])
        u, v = g.op('Split', g.linear(h, b + 'mlp.w12'), outs=2, axis=-1)
        x = g.op('Add', x, g.op('Mul', g.linear(g.op('Mul', g.silu(u), v), b + 'mlp.w3'), m[8]))
    # the output layer: the root looks at every joint of its frame first; the rest-pose frame is dropped here
    x = cut(x, 1, BIG, 1)
    sh, sc = g.op('Split', g.op('Unsqueeze', 'final_mods', ax(1, 2)), outs=2, axis=-1)
    x = g.op('Add', g.op('Mul', g.rms(x, 'final_layer.norm_final'), sc), sh)
    root, rest = cut(x, 0, 1, 2), cut(x, 1, BIG, 2)
    n = 'final_layer.root_cross_attn.'
    wq, wk, wv = np.split(pack(n + 'in_proj_weight'), 3)
    bq, bk, bv = np.split(pack(n + 'in_proj_bias'), 3)
    heads = lambda t, w, b: g.op('Transpose', g.op('Reshape', g.op('Add', g.op('MatMul', t, g.const(w.T)), g.const(b)),
                                                   ax(0, 0, -1, 4, D // 4)), perm=[0, 1, 3, 2, 4])
    q = heads(g.rms(root, 'final_layer.root_cross_norm_q'), wq, bq)
    k = heads(g.rms(rest, 'final_layer.root_cross_norm_kv'), wk, bk)
    w = g.op('Softmax', g.op('MatMul', g.op('Mul', q, g.const((D // 4) ** -0.5)), g.op('Transpose', k, perm=[0, 1, 2, 4, 3])), axis=-1)
    y = g.op('Reshape', g.op('Transpose', g.op('MatMul', w, heads(rest, wv, bv)), perm=[0, 1, 3, 2, 4]), ax(0, 0, 1, D))
    root = g.op('Add', root, g.linear(y, n + 'out_proj'))
    out = g.op('Concat', mlp2(root, 'final_layer.root_out'), mlp2(rest, 'final_layer.joint_out'), axis=2)
    g.nodes.append(g.o.helper.make_node('Identity', [out], ['v']))
    g.save(path, [('x', [1, FRAMES, 'J', FEAT]), ('tpos_emb', ['J', D]), ('tokens', ['J', D]), ('cos', ['J', HD]), ('sin', ['J', HD]),
                  ('bias', [layers, HEADS, 'J', 'J']), ('mods', ['B', layers, 9 * D]), ('final_mods', ['B', 2 * D])],
           [('v', ['B', FRAMES, 'J', FEAT])])


def build_t5(pack, path):
    """ids (L) and the position bias (heads, L, L) -> the mean of the last hidden states (768)"""
    c = pack.m['config']
    g = Graph(pack)
    dm, h, dk = c['d_model'], c['num_heads'], c['d_kv']
    x = g.op('Gather', g.weight('shared'), 'ids', axis=0)
    has = lambda n: n + '.bias' in pack
    for i in range(c['num_layers']):
        b = f'block{i}.'
        qkv = g.op('Reshape', g.linear(g.rms(x, b + 'ln_attn'), b + 'qkv', has(b + 'qkv')), g.ints(0, 3 * h, dk))
        q, k, v = g.op('Split', g.op('Transpose', qkv, perm=[1, 0, 2]), outs=3, axis=0)
        w = g.op('Softmax', g.op('Add', g.op('MatMul', q, g.op('Transpose', k, perm=[0, 2, 1])), 'bias'), axis=-1)
        y = g.op('Reshape', g.op('Transpose', g.op('MatMul', w, v), perm=[1, 0, 2]), g.ints(0, h * dk))
        x = g.op('Add', x, g.linear(y, b + 'o', has(b + 'o')))
        u, v = g.op('Split', g.linear(g.rms(x, b + 'ln_ff'), b + 'wi', has(b + 'wi')), outs=2, axis=-1)
        # the tanh form of GELU
        c3 = g.op('Mul', g.op('Mul', u, u), g.op('Mul', u, g.const(0.044715)))
        t = g.op('Tanh', g.op('Mul', g.op('Add', u, c3), g.const(math.sqrt(2 / math.pi))))
        u = g.op('Mul', g.op('Mul', u, g.const(0.5)), g.op('Add', t, g.const(1.0)))
        x = g.op('Add', x, g.linear(g.op('Mul', u, v), b + 'wo', has(b + 'wo')))
    out = g.op('ReduceMean', g.rms(x, 'final_layer_norm'), axes=[0], keepdims=0)
    g.nodes.append(g.o.helper.make_node('Identity', [out], ['emb']))
    g.save(path, [('ids', ['L'], 7), ('bias', [h, 'L', 'L'])], [('emb', [dm])])


class Tokenizer:
    """SentencePiece's unigram split for Flan-T5: the pieces whose scores add up highest, then </s>"""

    def __init__(self, path):
        t = json.loads(Path(path).read_text(encoding='utf-8'))
        self.score, self.unk = t['scores'], t['unk_id']
        self.id = {p: i for i, p in enumerate(t['pieces']) if i > 2}
        self.longest = max(map(len, t['pieces']))

    def __call__(self, text):
        s = ' '.join(unicodedata.normalize('NFKC', text).split())
        s = '\u2581' + s.replace(' ', '\u2581') if s else ''
        best, back = [0.0] + [-math.inf] * len(s), [None] * (len(s) + 1)
        for i in range(len(s)):
            for j in range(i + 1, min(len(s), i + self.longest) + 1):
                k = self.id.get(s[i:j])
                sc = best[i] + (self.score[k] if k is not None else min(self.score) - 10 if j == i + 1 else -math.inf)
                if sc > best[j]:
                    best[j], back[j] = sc, (i, self.unk if k is None else k)
        ids, j = [], len(s)
        while j:
            j, k = back[j]
            if not (ids and k == ids[-1] == self.unk):
                ids.append(k)
        return ids[::-1] + [1]


def session(path, threads=0):
    import onnxruntime as ort
    so = ort.SessionOptions()
    so.intra_op_num_threads = threads or max(1, min(6, (os.cpu_count() or 2) // 2))      # real cores, not threads
    so.log_severity_level = 3
    return ort.InferenceSession(str(path), so, providers=['CPUExecutionProvider'])


# ---------------------------------------------------------------- the skeleton, as the model wants it
# dataset_stats.npy of unimate_uniml3d_f60_v3 (row 0 is the root, the other joints share one row)
MEAN = np.array([[0.0, 0.6336892247200012, 0.0, 0.8751117587089539, 0.0, 0.019100574776530266, 0.0, 1.0, 0.0,
                  -2.965589374070987e-05, -0.0002424663252895698, 0.00199503218755126],
                 [0.005389598663896322, 0.6580477356910706, 0.11634606868028641, 0.8839133977890015, 3.766495137824677e-05,
                  -0.0040334551595151424, -0.002283016685396433, 0.8641964793205261, 0.01581546664237976,
                  7.011938691903197e-07, -0.00021781495888717473, 0.0017208107747137547]], np.float32)
STD = np.array([[1e-8, 0.2575699985027313, 1e-8, 0.34596070647239685, 1e-8, 0.3378250002861023, 1e-8, 1e-8, 1e-8,
                 0.008597022853791714, 0.012492304667830467, 0.016221370548009872],
                [0.21756397187709808, 0.4045361578464508, 0.2280835509300232, 0.24027802050113678, 0.2976488173007965,
                 0.26898419857025146, 0.3014633059501648, 0.2475081980228424, 0.31744083762168884, 0.019386809319257736,
                 0.023225940763950348, 0.026975031942129135]], np.float32)


def children_of(parents):
    c = [[] for _ in parents]
    for j, p in enumerate(parents):
        if p >= 0:
            c[p].append(j)
    return c


def bfs_order(parents, rest):
    """breadth first from the root; children by size of what hangs off them (largest first), then bone length"""
    ch, size = children_of(parents), [1] * len(parents)
    root = [j for j, p in enumerate(parents) if p < 0]
    if len(root) != 1:
        raise ValueError(f'the skeleton needs one root joint, it has {len(root)}')
    post, todo = [], [root[0]]
    while todo:
        j = todo.pop(); post.append(j); todo += ch[j]
    for j in reversed(post):
        if parents[j] >= 0:
            size[parents[j]] += size[j]
    order, k = [root[0]], 0
    while k < len(order):
        j = order[k]; k += 1
        order += sorted(ch[j], key=lambda c: (-size[c], float(np.linalg.norm(rest[c] - rest[j])), c))
    new = {j: i for i, j in enumerate(order)}
    return order, [new.get(parents[j], -1) for j in order]


def tree_diameter(pos, parents):
    ch, best, down = children_of(parents), 0.0, [0.0] * len(parents)
    for j in reversed(range(len(parents))):                     # children come after their parent
        d = sorted((down[c] + float(np.linalg.norm(pos[c] - pos[j])) for c in ch[j]), reverse=True)
        down[j] = d[0] if d else 0.0
        best = max(best, sum(d[:2]))
    return best


def topology(parents):
    J, ch = len(parents), children_of(parents)
    depth = np.zeros(J, np.int64)
    rel, dist = np.full((J, J), 4), np.full((J, J), 5)
    for j, p in enumerate(parents):
        depth[j] = 0 if p < 0 else depth[p] + 1
    for i in range(J):
        for j in range(J):
            if i == j:
                rel[i, j] = 0 if ch[i] else 5
            elif parents[j] == i:
                rel[i, j] = 2
            elif parents[i] == j:
                rel[i, j] = 1
            elif parents[i] >= 0 and parents[i] == parents[j]:
                rel[i, j] = 3
        near, seen = [i], {i: 0}
        for u in near:
            if seen[u] < 5:
                for v in ch[u] + ([parents[u]] if parents[u] >= 0 else []):
                    if v not in seen:
                        seen[v] = seen[u] + 1; near.append(v)
        for v, d in seen.items():
            dist[i, v] = min(d, 5)
    return depth, rel, dist


def spectral(parents):
    J = len(parents)
    A = np.zeros((J, J))
    for j, p in enumerate(parents):
        if p >= 0:
            A[j, p] = A[p, j] = 1
    d = 1 / np.sqrt(A.sum(1))
    vec = np.linalg.eigh(np.eye(J) - d[:, None] * A * d[None])[1][:, 1:9]
    return np.pad(vec, ((0, 0), (0, 8 - vec.shape[1]))).astype(np.float32)


def rest_features(rest, parents, mean=MEAN, std=STD):
    """the rest pose as normalised motion features, and each joint's parent's"""
    J = len(parents)
    raw = np.zeros((J, FEAT), np.float32)
    raw[:, :3] = rest; raw[:, 1] -= rest[:, 1].min()
    raw[:, 3] = raw[:, 7] = 1
    row = np.minimum(np.arange(J), 1)
    t = (raw - mean[row]) / std[row]
    return t, t[[p if p >= 0 else j for j, p in enumerate(parents)]]


def rms(x, w):
    return x / np.sqrt((x * x).mean(-1, keepdims=True) + 1e-6) * w


def silu(x):
    return x / (1 + np.exp(-np.maximum(x, -80)))


class UniMate:
    def __init__(self, folder=None, threads=0, weights='general'):
        self.dir = Path(folder or model_dir())
        human = weights == 'human'
        man = self.dir / ('human' if human else 'unimate-fp16') / 'manifest.json'
        if not man.exists():
            raise FileNotFoundError(f'no UniMate weights in {self.dir} (see references/huggingface/unimate-webgpu.md)')
        self.w = Pack(man)
        self.layers = self.w.m.get('layers', LAYERS)
        self.mean, self.std = (np.array(self.w.m[k], np.float32) if human else v for k, v in (('mean', MEAN), ('std', STD)))
        net = man.with_name('denoiser.onnx') if human else self.dir / 'denoiser.onnx'
        if not net.exists() or not (self.dir / 't5.onnx').exists():
            build(self.dir, weights)
        self.net = session(net, threads)
        self.threads, self._t5, self._emb = threads, None, {}
        self.mod = [(self.w(f'transformer_blocks.{i}.adaLN_modulation.1.weight'), self.w(f'transformer_blocks.{i}.adaLN_modulation.1.bias'))
                    for i in range(self.layers)] + [(self.w('final_layer.adaLN_modulation.1.weight'), self.w('final_layer.adaLN_modulation.1.bias'))]
        self.evals = 0

    def lin(self, x, name):
        return x @ self.w(name + '.weight').T + self.w(name + '.bias')

    def mlp2(self, x, name):
        return self.lin(silu(self.lin(x, name + '.0')), name + '.2')

    # -- text
    def text(self, s):
        """the pooled Flan-T5 vector of a prompt or a joint's name"""
        if s not in self._emb:
            if self._t5 is None:
                pack = Pack(self.dir / 't5-fp16' / 't5-manifest.json')
                b = pack.m['relative_buckets']
                self._t5 = (session(self.dir / 't5.onnx', self.threads), Tokenizer(self.dir / 't5-fp16' / 't5-tokenizer.json'),
                            pack('relative_attention_bias'), b['min_distance'], np.array(b['buckets']))
            net, tok, table, lo, buckets = self._t5
            ids = np.array(tok(s), np.int64)
            d = np.arange(len(ids))[None] - np.arange(len(ids))[:, None]
            self._emb[s] = net.run(None, {'ids': ids, 'bias': table[buckets[d - lo]].transpose(2, 0, 1)})[0]
        return self._emb[s]

    # -- skeleton
    def skeleton(self, rest, parents, name_embs):
        """conditioning for joints in breadth-first order, rest in the model's frame"""
        from scipy.special import erf
        J = len(parents)
        if not 5 <= J <= MAX_JOINTS:
            raise ValueError(f'UniMate animates skeletons of 5 to {MAX_JOINTS} joints, this one has {J}')
        t, tp = rest_features(np.asarray(rest, np.float32), parents, self.mean, self.std)
        i = 'input_layer.'
        joints = self.mlp2(np.concatenate([self.mlp2(t[1:], i + 'joint_tpos_embedder'), self.mlp2(tp[1:], i + 'parent_tpos_embedder')], 1), i + 'tpos_fuse')
        emb = np.concatenate([self.mlp2(t[:1], i + 'root_tpos_embedder'), joints])
        # the rest pose pooled to one vector (4 learned queries, 4 heads)
        n = 'tpos_pool.pool.'
        q0 = self.w(n + 'queries')[0]
        kv = rms(emb, self.w(n + 'norm_kv.weight'))
        W, b = np.split(self.w(n + 'cross_attn.in_proj_weight'), 3), np.split(self.w(n + 'cross_attn.in_proj_bias'), 3)
        hd = lambda x, k: (x @ W[k].T + b[k]).reshape(len(x), 4, D // 4).transpose(1, 0, 2)
        a = hd(rms(q0, self.w(n + 'norm_q.weight')), 0) @ hd(kv, 1).transpose(0, 2, 1) / math.sqrt(D // 4)
        a = np.exp(a - a.max(-1, keepdims=True)); a /= a.sum(-1, keepdims=True)
        q = q0 + self.lin((a @ hd(kv, 2)).transpose(1, 0, 2).reshape(4, D), n + 'cross_attn.out_proj')
        u, v = np.split(self.lin(rms(q, self.w(n + 'norm_ff.weight')), n + 'ffn.w12'), 2, -1)
        q = q + self.lin(silu(u) * v, n + 'ffn.w3')
        pooled = self.lin(rms(q.mean(0), self.w(n + 'norm_out.weight')), n + 'out_proj')
        depth, rel, dist = topology(parents)
        tokens = self.w('depth_embedding.weight')[np.minimum(depth, 20)] + self.lin(np.asarray(name_embs, np.float32), 'joint_name_embedder')
        # spectral rope: the same angles whichever way an eigenvector points
        r = next(k for k in self.w.t if k.endswith('spectral_encoder.phi.0.weight'))[:-len('phi.0.weight')]
        gelu = lambda x: 0.5 * x * (1 + erf(x / math.sqrt(2)))
        phi = lambda x: self.lin(gelu(self.lin(x, r + 'phi.0')), r + 'phi.2')
        s = spectral(parents)[..., None]
        ang = self.lin(gelu(self.lin((phi(s) + phi(-s)).reshape(J, -1), r + 'rho.0')), r + 'rho.2')
        ang = np.concatenate([ang, ang], 1)
        bias = []
        for k in range(self.layers):
            g = f'transformer_blocks.{k}.s_attn.graph_'
            bias.append(sum(self.lin(self.w(g + f'{e}_embedding.weight')[ix], g + f'{e}_proj') * self.w(g + f'{e}_scale')
                            for e, ix in (('dist', dist), ('rel', rel))).transpose(2, 0, 1))
        f = lambda x: np.ascontiguousarray(x, np.float32)
        return {'J': J, 'parents': list(parents), 'rest': np.asarray(rest, float), 'pooled': f(pooled),
                'feeds': {'tpos_emb': f(emb), 'tokens': f(tokens), 'cos': f(np.cos(ang)), 'sin': f(np.sin(ang)), 'bias': f(np.stack(bias))}}

    # -- one evaluation of the flow, and the solvers
    def flow(self, sk, text, scale=3.0, guide_until=1.0):
        c0, c1 = self.w('cond_embedder.bias'), self.w('cond_embedder.weight') @ text
        freq = np.exp(-math.log(10000) * np.arange(128) / 128)

        def v(t, x):
            self.evals += 1
            guided = scale != 1.0 and t <= guide_until
            e = self.mlp2(np.concatenate([np.cos(t * freq), np.sin(t * freq)]).astype(np.float32), 'time_embedder.mlp') + sk['pooled'] + c0
            y = silu(np.stack([e + c1, e]) if guided else (e + c1)[None])
            m = np.stack([y @ w.T + b for w, b in self.mod[:-1]], 1).reshape(len(y), self.layers, 9, D)
            m[:, :, [1, 4, 7]] += 1
            fm = (y @ self.mod[-1][0].T + self.mod[-1][1]).reshape(len(y), 2, D)
            fm[:, 1] += 1
            out = self.net.run(None, {**sk['feeds'], 'x': x[None].astype(np.float32), 'mods': m.reshape(len(y), self.layers, -1).astype(np.float32),
                                      'final_mods': fm.reshape(len(y), -1).astype(np.float32)})[0]
            return out[1] + scale * (out[0] - out[1]) if guided else out[0]
        return v

    def sample(self, sk, text, noise, steps=8, scale=3.0, guide_until=1.0, solver='midpoint'):
        """features (60, J, 12), denormalised, from noise of that shape"""
        v = self.flow(sk, self.text(text) if isinstance(text, str) else text, scale, guide_until)
        x = np.asarray(noise, np.float32)
        if solver == 'dopri5':
            x = dopri5(v, x)
        else:
            h = 1.0 / steps
            for k in range(steps):
                t, k1 = k * h, None
                k1 = v(t, x)
                x = x + h * (k1 if solver == 'euler' else v(t + h / 2, x + h / 2 * k1))
        row = np.minimum(np.arange(sk['J']), 1)
        return x * self.std[row] + self.mean[row]


def dopri5(v, y, rtol=1e-3, atol=1e-6):
    """the adaptive solver the authors sample with (Dormand-Prince 5(4))"""
    A = [[1 / 5], [3 / 40, 9 / 40], [44 / 45, -56 / 15, 32 / 9], [19372 / 6561, -25360 / 2187, 64448 / 6561, -212 / 729],
         [9017 / 3168, -355 / 33, 46732 / 5247, 49 / 176, -5103 / 18656], [35 / 384, 0, 500 / 1113, 125 / 192, -2187 / 6784, 11 / 84]]
    C = [1 / 5, 3 / 10, 4 / 5, 8 / 9, 1, 1]
    E = [71 / 57600, 0, -71 / 16695, 71 / 1920, -17253 / 339200, 22 / 525, -1 / 40]
    t, h, k1 = 0.0, 0.02, v(0.0, y)
    while t < 1 - 1e-9:
        h = min(h, 1 - t)
        k = [k1]
        for a, c in zip(A, C):
            y1 = y + h * sum(q * z for q, z in zip(a, k) if q)
            k.append(v(t + c * h, y1))
        err = h * sum(q * z for q, z in zip(E, k) if q)
        r = float(np.sqrt(np.mean((err / (atol + rtol * np.maximum(np.abs(y), np.abs(y1)))) ** 2)))
        if r <= 1:
            t, y, k1 = t + h, y1, k[-1]
        h *= min(10.0, max(0.2, 0.9 * max(r, 1e-10) ** -0.2))
    return y


# ---------------------------------------------------------------- features to joint rotations
def six_to_mat(v):
    """columns x, y, z from the first two (x kept, y made square to it)"""
    x = v[..., :3] / np.maximum(np.linalg.norm(v[..., :3], axis=-1, keepdims=True), 1e-9)
    z = np.cross(x, v[..., 3:6]); z /= np.maximum(np.linalg.norm(z, axis=-1, keepdims=True), 1e-9)
    return np.stack([x, np.cross(z, x), z], -1)


def decode(feat, parents, rest):
    """turns (F, J, 3, 3): how far each joint has turned from the rest pose, in the model's frame; root path (F, 3); joints (F, J, 3)"""
    F, J = feat.shape[:2]
    R, ch = six_to_mat(feat[..., 3:9]), children_of(parents)
    vel = np.zeros((F, 3)); vel[1:, 0] = feat[:-1, 0, 9]; vel[1:, 2] = feat[:-1, 0, 11]
    root = np.cumsum(np.einsum('tji,tj->ti', R[:, 0], vel), 0)          # slot 0 is the way the body faces
    root[:, 1] = feat[:, 0, 1]
    turn, pos = np.zeros((F, J, 3, 3)), np.zeros((F, J, 3))
    for j, p in enumerate(parents):
        L = np.repeat(np.eye(3)[None], F, 0)
        if ch[j]:                                     # a joint's turn is written in its children's slots: take their mean
            U, _, Vt = np.linalg.svd(R[:, ch[j]].sum(1).astype(float))
            U[:, :, 2] *= np.sign(np.linalg.det(U @ Vt))[:, None]
            L = U @ Vt
        turn[:, j] = L if p < 0 else turn[:, p] @ L
        pos[:, j] = root if p < 0 else pos[:, p] + turn[:, p] @ (rest[j] - rest[p])
    return turn, root, pos


# ---------------------------------------------------------------- commands
def build(folder, weights='general'):
    t = time.time()
    if weights == 'human':
        pack = Pack(folder / 'human' / 'manifest.json')
        build_denoiser(pack, folder / 'human' / 'denoiser.onnx', pack.m['layers'])
    else:
        build_denoiser(Pack(folder / 'unimate-fp16' / 'manifest.json'), folder / 'denoiser.onnx')
    if weights == 'general' or not (folder / 't5.onnx').exists():
        build_t5(Pack(folder / 't5-fp16' / 't5-manifest.json'), folder / 't5.onnx')
    print(f'UNIMATE built the {weights} model in {folder} ({time.time() - t:.0f} s)')


def browser_noise(seed, n):
    """the WebGPU port's noise (splitmix32 and Box-Muller), so its published clips can be made again"""
    s, out, M = seed & 0xffffffff, np.zeros(n, np.float32), 0xffffffff

    def nxt():
        nonlocal s
        s = (s + 0x9e3779b9) & M
        z = ((s ^ (s >> 16)) * 0x85ebca6b) & M
        z = ((z ^ (z >> 13)) * 0xc2b2ae35) & M
        return ((z ^ (z >> 16)) & M) / 4294967296
    for i in range(0, n, 2):
        u = max(nxt(), 1e-12); w = nxt()
        r = math.sqrt(-2 * math.log(u))
        out[i] = r * math.cos(2 * math.pi * w)
        if i + 1 < n:
            out[i + 1] = r * math.sin(2 * math.pi * w)
    return out


def check(um, clip, bundle, **kw):
    """remake a clip the WebGPU port published and measure the difference at the joints"""
    c = json.loads(Path(clip).read_text(encoding='utf-8'))
    b = json.loads((Path(bundle) / 'demo.json').read_text(encoding='utf-8'))
    raw = (Path(bundle) / 'demo.bin').read_bytes()
    a = {x['name']: np.frombuffer(raw, x['dtype'], int(np.prod(x['shape'])), x['offset']).reshape(x['shape']) for x in b['arrays']}
    par = c['skeleton']['parents']
    J = len(par)
    depth, rel, dist = topology(par)
    t, tp = rest_features(a['restPositions'], par)
    print('CHECK conditioning: ' + ', '.join(f'{n} {float(np.abs(x - a[k]).max()):.2g}' for n, x, k in (
        ('rest pose', t, 'tpos'), ('parents', tp, 'tposParents'), ('depth', depth, 'depths'), ('distance', dist, 'graphDist'),
        ('relation', rel, 'jointRelations'), ('caption', um.text(b['prompts'][0]['text']), 'caption0'))))
    want = np.frombuffer(base64.b64decode(c['positions']), np.float32).reshape(FRAMES, J, 3)
    noise = browser_noise(c['seed'], J * FEAT * FRAMES).reshape(J, FEAT, FRAMES).transpose(2, 0, 1)
    sk = um.skeleton(a['restPositions'], par, a['jointNamesEmb'])
    rest = a['restPositions'] - [0, a['restPositions'][:, 1].min(), 0]
    move = float(np.linalg.norm(want - want[:1], axis=-1).max())
    um.evals, t0 = 0, time.time()
    pos = decode(um.sample(sk, c['prompt'], noise, **kw), par, rest)[2]
    e = np.linalg.norm(pos - want, axis=-1)
    print(f'CHECK {kw}: {um.evals} evaluations, {time.time() - t0:.1f} s; joints off by {e.mean():.4f} mean, {e.max():.4f} most '
          f'(the skeleton is 2 long; the clip moves joints up to {move:.2f})')


# ---------------------------------------------------------------- the human model
STORAGE = {'FloatStorage': '<f4', 'HalfStorage': '<f2', 'DoubleStorage': '<f8', 'LongStorage': '<i8', 'IntStorage': '<i4', 'BoolStorage': '?', 'ByteStorage': 'u1'}


def read_npy(path):
    """a .npy file that holds a dictionary, read without running anything in it: only numpy arrays may be rebuilt"""
    import importlib
    import pickle

    class Safe(pickle.Unpickler):
        def find_class(self, module, name):
            m = module.replace('numpy.core', 'numpy._core')
            if (m, name) in (('numpy._core.multiarray', '_reconstruct'), ('numpy._core.multiarray', 'scalar'), ('numpy', 'ndarray'), ('numpy', 'dtype')):
                try:
                    return getattr(importlib.import_module(m), name)
                except ImportError:                       # numpy before 2
                    return getattr(importlib.import_module(module.replace('numpy._core', 'numpy.core')), name)
            raise pickle.UnpicklingError(f'{path}: {module}.{name} is not allowed')
    with open(path, 'rb') as f:
        v = np.lib.format.read_magic(f)
        (np.lib.format.read_array_header_1_0 if v == (1, 0) else np.lib.format.read_array_header_2_0)(f)
        return Safe(f).load().item()


def read_checkpoint(path):
    """a torch checkpoint as numpy arrays, without torch and without running anything in it"""
    import collections
    import pickle
    import zipfile
    z = zipfile.ZipFile(path)
    top = z.namelist()[0].split('/')[0]

    def tensor(storage, offset, size, stride, *_):
        raw = np.frombuffer(z.read(f'{top}/data/{storage[1]}'), STORAGE[storage[0]])
        if not size:
            return raw[offset].copy()
        return np.lib.stride_tricks.as_strided(raw[offset:], size, [k * raw.itemsize for k in stride]).copy()

    class Nothing:
        def __init__(self, *a, **k):
            pass

        def __setstate__(self, state):
            pass

    class Safe(pickle.Unpickler):
        def find_class(self, module, name):
            if (module, name) == ('torch._utils', '_rebuild_tensor_v2'):
                return tensor
            if (module, name) == ('torch._utils', '_rebuild_parameter'):
                return lambda data, *a: data
            if module == 'torch' and name in STORAGE:
                return name
            return collections.OrderedDict if (module, name) == ('collections', 'OrderedDict') else Nothing

        def persistent_load(self, pid):
            return pid[1], pid[2]
    return Safe(z.open(f'{top}/data.pkl')).load()


def averaged(state, shadow):
    """the weights with their running averages put in, as the authors sample; the averages come as a list without names,
    in the order of the weights. The spectral encoder is one part that every block shares: it is in the list once"""
    out, left, shared = {}, list(shadow), {}
    for name, v in state.items():
        part = name.split('spectral_encoder.')[-1] if 'spectral_encoder.' in name else None
        out[name] = shared[part] if part in shared else left.pop(0) if left else v
        if part:
            shared[part] = out[name]
        if np.shape(out[name]) != np.shape(v):
            raise ValueError(f'the averaged weights do not line up at {name}')
    if left:
        raise ValueError(f'{len(left)} averaged weights are left over')
    return out


def prepare_human(src, folder):
    """the authors' files for people -> <folder>/human: the weights, and the one skeleton they were taught on"""
    src, dst = Path(src), Path(folder) / 'human'
    st, sk = read_npy(src / 'dataset_stats.npy')['mixamo'], read_npy(src / 'cond.npy')['mixamo']
    ck = read_checkpoint(src / 'checkpoint_step_120000.pt')
    w = averaged(ck['model_state_dict'], ck['ema_state_dict']['shadow_params'])
    rows = lambda kind: [np.asarray(st[f'{kind}_root'], float).tolist(),
                         np.asarray(next(v for k, v in st.items() if k.startswith(kind) and k != f'{kind}_root'), float).tolist()]
    rest = np.asarray(sk['tpos_first_frame'], float)
    rest[:, 1] -= rest[:, 1].min()
    dst.mkdir(parents=True, exist_ok=True)
    tensors, at = [], 0
    with open(dst / 'denoiser.bin', 'wb') as f:
        for name, v in w.items():
            v = np.ascontiguousarray(v, np.float32)
            f.write(b'\0' * (-at % 256)); at += -at % 256
            tensors.append({'name': name, 'shape': list(v.shape), 'dtype': 'float32', 'offset': at, 'byteLength': v.nbytes})
            f.write(v.tobytes()); at += v.nbytes
    man = {'file': 'denoiser.bin', 'source': 'Linzhan/UniMate unimate_mixamo_f60_v2, CC BY-NC 4.0: not for commercial use',
           'layers': len({k.split('.')[1] for k in w if k.startswith('transformer_blocks.')}), 'mean': rows('mean'),
           'std': np.maximum(rows('std'), 1e-8).tolist(), 'parents': [int(p) for p in sk['parents']], 'rest': rest.tolist(),
           'labels': [str(n) for n in sk['clean_joint_names']], 'tensors': tensors}
    (dst / 'manifest.json').write_text(json.dumps(man), encoding='utf-8')
    (dst / 'denoiser.onnx').unlink(missing_ok=True)
    build(Path(folder), 'human')


HUMAN = ['hips', 'spine_a', 'thigh_r', 'thigh_l', 'spine_b', 'calf_r', 'calf_l', 'chest', 'foot_r', 'foot_l', 'collar_l', 'collar_r', 'neck',
         'toe_r', 'toe_l', 'upper_l', 'upper_r', 'head', 'fore_l', 'fore_r', 'hand_l', 'hand_r']        # its joints, in its order


def human_clip(turn, pos, rest):
    """{joint: (turns, places)} in our axes, as retarget_clips.play gives a ready-made clip; the hand gets a tip to point with"""
    ours = lambda t, p: (np.einsum('ji,tjk,kl->til', TO_MODEL, t, TO_MODEL), p @ TO_MODEL)
    out = {n: ours(turn[:, i], pos[:, i]) for i, n in enumerate(HUMAN)}
    for s in 'lr':
        h, f = HUMAN.index(f'hand_{s}'), HUMAN.index(f'fore_{s}')
        out[f'tip_{s}'] = ours(turn[:, h], pos[:, h] + turn[:, h] @ ((rest[h] - rest[f]) * 0.35))
    return out


def weights_for(nodes, folder=None):
    """which model suits a character: the human one for two arms, two legs and no wings or tail (one that hangs down is
    no hindrance), when it is there"""
    from rig_clips import tail_hangs
    names = {n.get('name') for n in nodes} - ({'tail_1'} if tail_hangs(nodes) else set())
    person = {'arm_1_l', 'arm_1_r', 'leg_1_l', 'leg_1_r'} <= names and not names & {'tail_1', 'wing_1_l', 'fleg_1_l'}
    return 'human' if person and (Path(folder or model_dir()) / 'human' / 'manifest.json').exists() else 'general'


def make_human(um, model, out, clips, loops=(), seed=1, steps=8, stay=True):
    import retarget_clips as R
    import rig_clips as rc
    doc, binc = rc.read_glb(model)
    tg, man = R.Target(doc, binc), um.w.m
    par, rest = man['parents'], np.array(man['rest'])
    body = {'hips': 'hips', 'chest': 'chest', 'neck': ['neck'], 'head': 'head', 'sides': 'lr', 'knees': True, 'collar': 'collar_{s}',
            'legs': R._legs(leg=['thigh_{s}', 'calf_{s}', 'foot_{s}', 'toe_{s}']), 'floor': {'leg': ['toe_{s}']},
            'arm': ['upper_{s}', 'fore_{s}', 'hand_{s}', 'tip_{s}']}
    sk = um.skeleton(rest, par, np.stack([um.text(x) for x in man['labels']]))
    still = human_clip(np.repeat(np.eye(3)[None, None], len(par), 1), rest[None], rest)
    if any(a.get('name') in clips for a in doc.get('animations', [])):
        doc['animations'] = [a for a in doc['animations'] if a.get('name') not in clips]
        binc = bytearray(rc.compact(doc, binc))
    doc.setdefault('animations', [])
    for name, prompt in clips.items():
        t0, again = time.time(), name in loops
        noise = np.random.default_rng(seed).standard_normal((FRAMES, len(par), FEAT)).astype(np.float32)
        turn, root, pos = decode(um.sample(sk, prompt, noise, steps=steps), par, rest)
        local = np.stack([turn[:, j] if p < 0 else np.swapaxes(turn[:, p], 1, 2) @ turn[:, j] for j, p in enumerate(par)], 1)
        i, j = best_loop(local, root) if again else (0, FRAMES - 1)
        pos = pos[i:j + 1] - root[i] * [1, 0, 1]
        if stay or again:                                 # in place: take the steady travel out, the shot moves the character
            pos = pos - np.linspace(0, 1, len(pos))[:, None, None] * ((root[j] - root[i]) * [1, 0, 1])
        t, move, _, speed = R.carry(tg, body, still, human_clip(turn[i:j + 1], pos, rest), again, not R.AFLOAT.search(prompt.lower()))
        R.add_clip(doc, binc, tg, name, t, move)
        doc.setdefault('extras', {}).setdefault('unimate', {})[name] = {
            'prompt': prompt, 'seed': seed, 'weights': 'human', 'length_s': round((len(move) - 1) / FPS, 3), 'loops': again, 'speed_mps': round(float(speed), 3),
            'licence': 'made with UniMate weights, CC BY-NC 4.0: not for commercial use'}
        print(f'UNIMATE {Path(out).name}: {name}, {(len(move) - 1) / FPS:.2f} s{", loops" if again else ""}, human model, made in {time.time() - t0:.0f} s '
              '(CC BY-NC: not for commercial use)')
    rc.write_glb(out, doc, binc)


# ---------------------------------------------------------------- our own characters
TO_MODEL = np.array([[0.0, 0, -1], [0, 1, 0], [1, 0, 0]])       # ours: +X forward, left is -Z; the model's: +Z forward, left is +X
PARTS = {'spine': 'Spine', 'neck': 'Neck', 'head': 'Head', 'tail': 'Tail', 'jaw': 'Jaw', 'clavicle': 'Shoulder', 'hand': 'Hand',
         'arm_1': 'Shoulder', 'arm_2': 'Elbow', 'leg_1': 'Thigh', 'leg_2': 'Knee', 'leg_3': 'Ankle', 'leg_4': 'Foot',
         'fleg_1': 'Front Shoulder', 'fleg_2': 'Front Knee', 'fleg_3': 'Front Ankle', 'fleg_4': 'Front Foot',
         'hleg_1': 'Back Thigh', 'hleg_2': 'Back Knee', 'hleg_3': 'Back Ankle', 'hleg_4': 'Back Foot',
         'wing_1': 'Upper Wing', 'wing_2': 'Wing', 'wing_3': 'Lower Wing', 'wing_4': 'Wing End'}


def joint_label(name):
    """the words UniMate knows a sheet3d joint by; None for a joint it need not move (fingers, grips)"""
    if name == 'spine_1':
        return 'Hips'
    m = re.fullmatch(r'(.+?)(?:_([lr]))?', name)
    base, side = m.group(1), {'l': 'Left ', 'r': 'Right ', None: ''}[m.group(2)]
    part = PARTS.get(base) or PARTS.get(re.sub(r'_\d+$', '', base) if not side else '')
    return side + part if part else None


def rig_skeleton(rig):
    """(nodes, parents, rest positions in the model's frame, labels, metres per model unit), breadth first"""
    nodes = [i for i in rig.doc['skins'][0]['joints'] if joint_label(rig.doc['nodes'][i].get('name', ''))]
    at = {n: k for k, n in enumerate(nodes)}
    par = []
    for n in nodes:
        q = rig.parent.get(n)
        while q is not None and q not in at:
            q = rig.parent.get(q)
        par.append(-1 if q is None else at[q])
    pos = np.array([rig.pos(n) for n in nodes]) @ TO_MODEL.T
    order, par = bfs_order(par, pos)
    nodes, pos = [nodes[k] for k in order], pos[order]
    size = tree_diameter(pos, par) / 2
    rest = (pos - [pos[0, 0], pos[:, 1].min(), pos[0, 2]]) / size
    return nodes, par, rest, [joint_label(rig.doc['nodes'][n]['name']) for n in nodes], size


def best_loop(local, root, blend=8):
    """(first, last) frames between which the pose comes back closest to itself, at least 0.8 s apart"""
    F, best = len(local), None
    for i in range(0, F - 24):
        for j in range(i + 24, F - 1):
            gap = np.linalg.norm(local[j] - local[i], axis=(1, 2)).mean() + np.linalg.norm(local[j + 1] - local[i + 1], axis=(1, 2)).mean() \
                + 2 * abs(root[j, 1] - root[i, 1])
            if best is None or gap < best[0]:
                best = gap, i, j
    return best[1:]


def make(um, model, out, clips, loops=(), seed=1, steps=8, stay=True):
    import rig_clips as rc
    doc, binc = rc.read_glb(model)
    rig = rc.Rig(doc)
    if not doc.get('skins') or any(np.abs(rig.world[j][:3, :3] - np.eye(3)).max() > 1e-3 for j in doc['skins'][0]['joints']):
        raise ValueError('make needs a sheet3d skeleton: one skin, joints that rest unturned')
    nodes, par, rest, labels, size = rig_skeleton(rig)
    sk = um.skeleton(rest, par, np.stack([um.text(x) for x in labels]))
    P, JN, W = rc.skin_points(doc, binc)
    some = np.arange(0, len(P), max(1, len(P) // 4000))
    P, JN, W = P[some], JN[some], W[some]
    old = [a for a in doc.get('animations', []) if a.get('name') not in clips]
    if len(old) < len(doc.get('animations', [])):
        doc['animations'] = old
        binc = rc.compact(doc, binc)
    doc.setdefault('animations', [])
    for name, prompt in clips.items():
        t0 = time.time()
        rng = np.random.default_rng(seed)
        feat = um.sample(sk, prompt, rng.standard_normal((FRAMES, len(nodes), FEAT)).astype(np.float32), steps=steps)
        turn, root, _ = decode(feat, par, rest)
        local = np.stack([turn[:, j] if p < 0 else np.swapaxes(turn[:, p], 1, 2) @ turn[:, j] for j, p in enumerate(par)], 1)
        i, j = best_loop(local, root) if name in loops else (0, FRAMES - 1)
        local, root = local[i:j + 1], root[i:j + 1] - [root[i, 0], 0, root[i, 2]]
        if stay or name in loops:                         # in place: take the steady travel out, the shot moves the character
            root = root - np.linspace(0, 1, len(root))[:, None] * [root[-1, 0], 0, root[-1, 2]]
        local = np.einsum('ji,tnjk,kl->tnil', TO_MODEL, local, TO_MODEL)
        move = (root - [0, rest[0, 1], 0]) @ TO_MODEL * size
        q = np.array([[rc.mat_quat(m) for m in f] for f in local])
        for t in range(1, len(q)):
            q[t] *= np.where((q[t] * q[t - 1]).sum(-1, keepdims=True) < 0, -1, 1)
        if name in loops:                                 # share the last bit of difference out over the clip
            end = q[0] * np.where((q[0] * q[-1]).sum(-1, keepdims=True) < 0, -1, 1)
            f = np.linspace(0, 1, len(q))[:, None, None]
            q, move = q + f * (end - q[-1]), move + f[:, 0] * (move[0] - move[-1])
        q /= np.linalg.norm(q, axis=-1, keepdims=True)
        # stand on the floor: lift or lower the whole clip so its lowest skin point just touches
        low = []
        for t in range(len(q)):
            w = {}
            for k, n in enumerate(nodes):
                m = np.eye(4); m[:3, :3] = rc.q_mat(q[t, k])
                m[:3, 3] = rig.pos(n) + move[t] if par[k] < 0 else rig.pos(n) - rig.pos(nodes[par[k]])
                w[n] = m if par[k] < 0 else w[nodes[par[k]]] @ m
            y = np.zeros(len(P))
            for n in np.unique(JN[W > 0]):
                a = int(n)
                while a not in w:
                    a = rig.parent[a]
                y += (W * (JN == n)).sum(1) * ((P - rig.pos(a)) @ w[a][1, :3] + w[a][1, 3])
            low.append(y.min())
        move[:, 1] += rig.floor - min(low)
        tin = rc.add_accessor(doc, binc, np.arange(len(q)) / 30.0, 'SCALAR')
        an = {'name': name, 'samplers': [], 'channels': []}
        for k, n in enumerate(nodes):
            an['samplers'].append({'input': tin, 'output': rc.add_accessor(doc, binc, q[:, k], 'VEC4'), 'interpolation': 'LINEAR'})
            an['channels'].append({'sampler': k, 'target': {'node': n, 'path': 'rotation'}})
        an['samplers'].append({'input': tin, 'output': rc.add_accessor(doc, binc, rig.rest_trans(nodes[0]) + move, 'VEC3'), 'interpolation': 'LINEAR'})
        an['channels'].append({'sampler': len(nodes), 'target': {'node': nodes[0], 'path': 'translation'}})
        doc['animations'].append(an)
        doc.setdefault('extras', {}).setdefault('unimate', {})[name] = {'prompt': prompt, 'seed': seed, 'length_s': round((len(q) - 1) / 30, 3),
                                                                         'loops': name in loops, 'licence': 'made with UniMate weights, CC BY-NC 4.0: not for commercial use'}
        print(f'UNIMATE {Path(out).name}: {name}, {(len(q) - 1) / 30:.2f} s{", loops" if name in loops else ""}, {len(nodes)} joints, made in {time.time() - t0:.0f} s '
              '(CC BY-NC: not for commercial use)')
    rc.write_glb(out, doc, binc)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('what', choices=('build', 'check', 'bench', 'make', 'human')); ap.add_argument('model', nargs='?'); ap.add_argument('--dir')
    ap.add_argument('--out'); ap.add_argument('--loop', default='', help='make: names of the clips that should loop'); ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--travel', action='store_true', help='make: keep the way the character moves over the ground')
    ap.add_argument('--clip', action='append', default=[], help='make: name=what happens; check: a published clip (.json) of the WebGPU port'); ap.add_argument('--threads', type=int, default=0)
    ap.add_argument('--weights', default='auto', choices=('auto', 'general', 'human'), help='make: which model (auto: human for people, when it is there)')
    ap.add_argument('--skeleton', help='check: its skeleton bundle folder')
    ap.add_argument('--joints', type=int, default=28); ap.add_argument('--steps', type=int, default=8)
    ap.add_argument('--solver', default='midpoint', choices=('midpoint', 'euler', 'dopri5')); ap.add_argument('--guide-until', type=float, default=1.0)
    a = ap.parse_args()
    folder = Path(a.dir or model_dir())
    if a.what == 'build':
        build(folder); return 0
    if a.what == 'human':
        if not a.model:
            ap.error('human needs the folder with the downloaded files')
        prepare_human(a.model, folder); return 0
    weights = 'general' if a.weights == 'auto' else a.weights
    if a.what == 'make' and a.weights == 'auto' and a.model:
        import rig_clips
        weights = weights_for(rig_clips.read_glb(a.model)[0].get('nodes', []), folder)
    um = UniMate(folder, a.threads, weights)
    if a.what == 'check':
        check(um, a.clip[0] if a.clip else folder / 'check' / 'go2-an-object-jumps-forward-s2.json', a.skeleton or folder / 'skeletons' / 'go2',
              steps=a.steps, solver=a.solver, guide_until=a.guide_until)
        return 0
    if a.what == 'make':
        if not a.model or not a.out or not a.clip or any('=' not in c for c in a.clip):
            ap.error('make needs MODEL.glb, --out and at least one --clip "name=what happens"')
        (make_human if weights == 'human' else make)(um, a.model, a.out, dict(c.split('=', 1) for c in a.clip), set(filter(None, a.loop.split(','))), a.seed, a.steps, not a.travel)
        return 0
    par = [-1] + [max(0, j - 3) for j in range(1, a.joints)]
    sk = um.skeleton(np.random.default_rng(0).normal(size=(a.joints, 3)), par, np.zeros((a.joints, 768)))
    v, x = um.flow(sk, np.zeros(768, np.float32)), np.zeros((FRAMES, a.joints, FEAT), np.float32)
    v(0.0, x)
    t0 = time.time()
    for _ in range(4):
        v(0.5, x)
    print(f'BENCH {a.joints} joints: {(time.time() - t0) / 4:.2f} s for one guided evaluation')
    return 0


if __name__ == '__main__':
    sys.exit(main())
