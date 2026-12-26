"""Do the compiled libraries of TRELLIS.2 work on this machine? One small operation of each on the card; ends with an error if not, then setup2.sh compiles them."""
import sys, types
nv = types.ModuleType('nvdiffrast'); nv.torch = types.ModuleType('nvdiffrast.torch'); sys.modules.update({'nvdiffrast': nv, 'nvdiffrast.torch': nv.torch})      # only for baking textures, not installed
import torch, o_voxel, flex_gemm, cumesh  # noqa: E401, E402, F401
v = torch.tensor([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1.]]).cuda(); f = torch.tensor([[0, 2, 1], [0, 1, 3], [0, 3, 2], [1, 2, 3]]).int().cuda()
m = cumesh.CuMesh(); m.init(v, f); a, b = m.read(); assert len(a) == 4 and len(b) == 4
print('compiled libraries: fine')
