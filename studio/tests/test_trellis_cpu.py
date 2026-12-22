"""gen3d/adapters/trellis_cpu.py against the operations it stands in for. It needs PyTorch and the TRELLIS folder, which
the studio's own Python does not have, so the checks run with the generator's Python; without that folder they are skipped.

Run: <venv python> -I tests/test_trellis_cpu.py
"""
import json, subprocess as sp, sys, unittest
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDIO / 'tools'))
import gen3d  # noqa: E402

CHECK = r'''
import json, sys
sys.path.insert(0, sys.argv[1])
import torch, torch.nn.functional as F
import trellis_cpu as tc
torch.manual_seed(0); torch.set_grad_enabled(False); torch.set_num_threads(2)
res = {}
R = 14
c = torch.nonzero(torch.rand(2, R, R, R) < 0.2).int(); f = torch.randn(len(c), 5); l = c.long()
m = tc.SubMConv3d(5, 7, 3); m.weight.data.normal_(); m.bias.data.normal_()
y = m(tc.SparseConvTensor(f, c, [R] * 3, 2)).features
d = torch.zeros(2, 5, R, R, R); d[l[:, 0], :, l[:, 1], l[:, 2], l[:, 3]] = f
r = F.conv3d(d, m.weight.permute(0, 4, 1, 2, 3), m.bias, padding=1)[l[:, 0], :, l[:, 1], l[:, 2], l[:, 3]]
res['conv'] = float((y - r).abs().max())
m = tc.SubMConv3d(5, 7, 1); m.weight.data.normal_(); m.bias.data.normal_()      # as spconv 2.3.8 does it: conv.py, `if self.conv1x1`
res['conv1'] = float((m(tc.SparseConvTensor(f, c, [R] * 3, 2)).features - (torch.mm(f, m.weight.view(5, 7)) + m.bias)).abs().max())
q, k, v = (torch.randn(1, 30, 4, 8) for _ in range(3)); n = [7, 1, 22]
mask = torch.block_diag(*[torch.ones(i, i) for i in n]).bool()
o = tc.memory_efficient_attention(q, k, v, tc.BlockDiagonalMask.from_seqlens(n))
r = F.scaled_dot_product_attention(*(t.transpose(1, 2) for t in (q, k, v)), attn_mask=mask).transpose(1, 2)
res['attention'] = float((o - r).abs().max())
tc.install(sys.argv[2])
from trellis.representations.mesh import cube2mesh as c2m
import trellis.modules.sparse as sparse
N = 32
g = torch.stack(torch.meshgrid(*[torch.arange(N)] * 3, indexing='ij'), -1).reshape(-1, 3)
ball = lambda p: (p.norm(dim=-1) - 0.3)
c = g[ball((g + .5) / N - .5).abs() < 1.6 / N]
co = torch.cat([torch.zeros(len(c), 1).int(), c.int()], 1)
A, B = c2m.SparseFeatures2Mesh(device='cpu', res=N), tc.surface_extractor(c2m)(res=N)
for name, noise in (('smooth', 0.02), ('rough', 0.6)):      # rough has many cells whose case depends on their neighbour
    h = torch.randn(len(c), A.feats_channels) * .5
    h[:, :8] = ball((c[:, None] + c2m.cube_corners.long()[None]) / N - .5) * 8 + torch.randn(len(c), 8) * noise
    a, b = (e(sparse.SparseTensor(h.clone(), co)) for e in (A, B))
    res[name] = [len(a.vertices), len(b.vertices), bool(torch.equal(a.faces, b.faces) and torch.equal(a.vertices, b.vertices) and torch.equal(a.vertex_attrs, b.vertex_attrs))]
print('RESULT' + json.dumps(res))
'''

ST = gen3d.status('trellis_image', gen3d.registry()['trellis_image'])


@unittest.skipUnless((Path(ST['folder']) / 'trellis').is_dir() and Path(ST['folder']) in Path(ST['python'] or '').parents, 'TRELLIS is not on this computer')
class T(unittest.TestCase):
    def test_same_as_the_originals(self):
        r = sp.run([ST['python'], '-W', 'ignore', '-c', CHECK, str(STUDIO / 'gen3d' / 'adapters'), ST['folder']], capture_output=True, text=True, timeout=300)
        line = [x for x in r.stdout.splitlines() if x.startswith('RESULT')]
        self.assertTrue(line, r.stderr[-1500:])
        res = json.loads(line[0][6:])
        self.assertLess(res['conv'], 1e-4)
        self.assertLess(res['conv1'], 1e-5)
        self.assertLess(res['attention'], 1e-5)
        for n in ('smooth', 'rough'):
            self.assertGreater(res[n][0], 500)
            self.assertTrue(res[n][2], f'{n}: {res[n]}')


if __name__ == '__main__':
    unittest.main(verbosity=1)
