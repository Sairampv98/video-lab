#!/bin/bash
# Everything the comparison needs on a free Colab T4: code at fixed commits, two Python environments, the weights.
# Run it from a cell; it takes 5 to 10 minutes. Safe to run again: what is there already is kept.
# In parts: bash setup.sh code | old | new | weights hunyuan_mv trellis ... (the disk does not hold every model of this folder at once)
# TripoSR, Zero123++ and Era3D need PyTorch 2.1.2, and Hunyuan3D-2 fails with the transformers 5 of Colab (its picture network's layers have other
# names there), so these four get a Python 3.10 of their own in /content/old. TRELLIS runs in Colab's own Python.
cd /content && mkdir -p src weights log
get() { [ -d "src/$1/.git" ] || git clone -q "https://github.com/$2" "src/$1"; git -C "src/$1" checkout -q "${3:-HEAD}"; echo "$1 $(git -C src/$1 rev-parse HEAD)"; }
code() {
  get triposr VAST-AI-Research/TripoSR 107cefdc244c39106fa830359024f6a2f1c78871
  get era3d pengHTYX/Era3D a2ce68da53c0dc4df403112c53692b9ba893a4f0
  get hunyuan Tencent-Hunyuan/Hunyuan3D-2 f8db63096c8282cb27354314d896feba5ba6ff8a
  get trellis microsoft/TRELLIS 193e0502b5cb3eb5997ec457d5340e95d09b158e
  git -C src/trellis submodule update --init -q                # FlexiCubes, its surface code
  get dinov2 facebookresearch/dinov2 7764ea0f912e53c92e82eb78a2a1631e92725fc8
  # Era3D decodes 12 pictures at once and runs out of memory on a T4 by 40 MB; one by one it fits
  grep -q enable_vae_slicing src/era3d/test_mvdiffusion_unclip.py ||
    sed -i 's/^\( *\)pipeline.unet.enable_xformers_memory_efficient_attention()$/&\n\1pipeline.enable_vae_slicing()/' src/era3d/test_mvdiffusion_unclip.py
}
old() {
  pip install -q uv
  [ -x old/bin/python ] || uv venv -q --python 3.10 old
  uv pip install -q --python old/bin/python --index-strategy unsafe-best-match --extra-index-url https://download.pytorch.org/whl/cu118 \
    torch==2.1.2+cu118 torchvision==0.16.2+cu118 xformers==0.0.23.post1+cu118 'numpy<2' 'setuptools<70' diffusers==0.26.0 \
    transformers==4.37.2 accelerate==0.21.0 huggingface-hub==0.23.5 omegaconf==2.3.0 einops==0.7.0 'opencv-python-headless<4.11' \
    trimesh==4.0.5 rembg==2.0.59 onnxruntime icecream matplotlib imageio scikit-image scipy moderngl==5.10.0 xatlas==0.0.9 PyMCubes==0.1.4 \
    safetensors tqdm pymeshlab pygltflib && echo "old: ready"
}
new() { pip install -q rembg onnxruntime onnx gguf pymeshlab pygltflib xatlas omegaconf trimesh einops easydict psutil plyfile && echo "new: ready"; }
weights() {          # names of folders in weights/, or nothing for all
  python3 - "$@" <<'P'
import sys
from concurrent.futures import ThreadPoolExecutor
from huggingface_hub import snapshot_download as get
W = '/content/weights/'
jobs = [('stabilityai/TripoSR', 'triposr', ['config.yaml', 'model.ckpt']),
        ('sudo-ai/zero123plus-v1.2', 'zero123plus', None),
        ('pengHTYX/MacLab-Era3D-512-6view', 'era3d', None),
        ('tencent/Hunyuan3D-2', 'hunyuan', ['hunyuan3d-dit-v2-0/config.yaml', 'hunyuan3d-dit-v2-0/model.fp16.safetensors']),
        ('tencent/Hunyuan3D-2mv', 'hunyuan_mv', ['hunyuan3d-dit-v2-mv/config.yaml', 'hunyuan3d-dit-v2-mv/model.fp16.safetensors']),
        ('microsoft/TRELLIS-image-large', 'trellis', ['pipeline.json', 'ckpts/ss_flow_img*', 'ckpts/ss_dec*', 'ckpts/slat_flow_img*', 'ckpts/slat_dec_mesh*'])]
jobs = [j for j in jobs if j[1] in sys.argv[1:] or not sys.argv[1:]]
def one(j):
    p = get(j[0], local_dir=W + j[1], allow_patterns=j[2])
    from huggingface_hub import HfApi
    print(j[0], HfApi().model_info(j[0]).sha, flush=True)
with ThreadPoolExecutor(3) as ex: list(ex.map(one, jobs))
P
  [ $? = 0 ] || return 1
  [ -d weights/trellis ] && [ ! -f weights/trellis/dinov2_vitl14_reg4_pretrain.pth ] && curl -fsSL -o weights/trellis/dinov2_vitl14_reg4_pretrain.pth https://dl.fbaipublicfiles.com/dinov2/dinov2_vitl14/dinov2_vitl14_reg4_pretrain.pth
  [ -d weights/trellis ] && [ ! -e weights/trellis/dinov2 ] && ln -s /content/src/dinov2 weights/trellis/dinov2
  echo "weights: ready"
}
[ -n "$1" ] && { "$@"; exit; }
code > log/code.txt 2>&1
old > log/old.txt 2>&1 & new > log/new.txt 2>&1 & weights > log/weights.txt 2>&1 & wait
tail -n 12 log/code.txt log/old.txt log/new.txt log/weights.txt | grep -v 'Fetching'; df -h /content | tail -1
