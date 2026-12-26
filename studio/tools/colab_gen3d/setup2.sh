#!/bin/bash
# Second part, for TripoSG, Hunyuan3D-2.1, Hi3DGen and TRELLIS.2: code at fixed commits, a Python environment in /content/mid, the weights, and
# the three libraries of TRELLIS.2, which have to be compiled. TRELLIS.2 and Hunyuan3D-2.1 come as 8-bit versions; the other two have none. Run setup.sh first. 10 to 15 minutes. Safe to run again.
# In parts: bash setup2.sh code | mid | build | weights triposg hi3dgen ...
cd /content && mkdir -p src weights log
get() { [ -d "src/$1/.git" ] || git clone -q "https://github.com/$2" "src/$1"; git -C "src/$1" checkout -q "${3:-HEAD}"; git -C "src/$1" submodule update --init --recursive -q; echo "$1 $(git -C src/$1 rev-parse HEAD)"; }
mid() {
  [ -x mid/bin/python ] || uv venv -q --python 3.10 mid
  uv pip install -q --python mid/bin/python \
    torch==2.5.1 torchvision==0.20.1 xformers==0.0.28.post3 spconv-cu121 'numpy<2' 'setuptools<70' diffusers==0.30.0 transformers==4.46.3 \
    accelerate==1.1.1 huggingface-hub==0.30.2 peft==0.13.2 jaxtyping typeguard einops==0.8.0 omegaconf==2.3.0 'opencv-python-headless<4.11' trimesh==4.4.7 \
    pymeshlab pygltflib scikit-image scipy safetensors tqdm kornia==0.8.0 timm==1.0.11 easydict plyfile rembg==2.0.65 onnxruntime gguf torchdiffeq matplotlib psutil && echo "mid: ready"
}
tag() { python3 -c "import sys, torch; print(f'py{sys.version_info[0]}{sys.version_info[1]}_torch{torch.__version__}_cu{torch.version.cuda}_t4')"; }
build() {          # half an hour on Colab's two cores; with prebuilt/trellis2_built_TAG.zip of the same Python, PyTorch and CUDA only seconds
  local site=$(python3 -c "import site; print(site.getsitepackages()[0])") z=trellis2_built_$(tag).zip
  pip install -q easydict trimesh plyfile zstandard onnx onnxruntime; pip install -q --no-deps gguf git+https://github.com/EasternJournalist/utils3d.git@9a4eb15e4021b67b12c460c7057d642626897ec8
  if [ -f "prebuilt/$z" ]; then
    unzip -q -o "prebuilt/$z" -d "$site"
    python3 try_built.py && { echo "o-voxel built: 0"; echo "flexgemm built: 0"; echo "cumesh built: 0"; return; }
  fi
  export CUDA_HOME=/usr/local/cuda TORCH_CUDA_ARCH_LIST=7.5
  apt-get install -y -qq libeigen3-dev libjpeg-dev > /dev/null 2>&1
  pip install -q easydict trimesh plyfile zstandard ninja onnx onnxruntime
  pip install -q --no-deps git+https://github.com/EasternJournalist/utils3d.git@9a4eb15e4021b67b12c460c7057d642626897ec8
  sed -i 's/c++17/c++20/g' src/flexgemm/setup.py src/cumesh/setup.py src/trellis2/o-voxel/setup.py
  for d in trellis2/o-voxel flexgemm cumesh; do pip install ./src/$d --no-build-isolation --no-deps > log/build_$(basename $d).txt 2>&1; echo "$d built: $?"; done
  mkdir -p out/built; (cd "$site" && zip -q -r "/content/out/built/$z" o_voxel* flex_gemm* cumesh*)          # comes back with the results
}
weights() {          # names of folders in weights/, or nothing for all
  python3 - "$@" <<'P'
import sys
from concurrent.futures import ThreadPoolExecutor
from huggingface_hub import snapshot_download as get, HfApi
W = '/content/weights/'
jobs = [('VAST-AI/TripoSG', 'triposg', None),
        ('tencent/Hunyuan3D-2.1', 'hunyuan21', ['hunyuan3d-dit-v2-1/config.yaml', 'hunyuan3d-vae-v2-1/*']), ('facebook/dinov2-large', 'dinov2_large', ['*.json', 'model.safetensors']),
        ('Rin247/Hunyuan3D-2.1', 'hunyuan21_int8', ['denoiser/*int8*', '*.json', '*.yaml', '*.md', 'image_encoder/*', '*vae*int8*']),
        ('Stable-X/trellis-normal-v0-1', 'hi3dgen/trellis-normal-v0-1', None), ('Stable-X/yoso-normal-v1-8-1', 'hi3dgen/yoso-normal-v1-8-1', None),
        ('microsoft/TRELLIS.2-4B', 'trellis2', ['*.json', 'ckpts/*.json', 'ckpts/shape_dec*', 'ckpts/tex_dec*']),
        ('Aero-Ex/Trellis2-GGUF', 'trellis2_q8', ['refiner/*Q8_0.gguf', 'shape/*_512_*Q8_0.gguf', 'texture/*_512_*Q8_0.gguf']),
        ('onnx-community/dinov3-vitl16-pretrain-lvd1689m-ONNX', 'dinov3', ['*.json', 'onnx/model.onnx', 'onnx/model.onnx_data*'])]
jobs = [j for j in jobs if j[1].split('/')[0] in sys.argv[1:] or not sys.argv[1:]]
def one(j):
    get(j[0], local_dir=W + j[1], allow_patterns=j[2]); print(j[0], HfApi().model_info(j[0]).sha, flush=True)
with ThreadPoolExecutor(2) as ex: list(ex.map(one, jobs))
P
  [ $? = 0 ] && echo "weights: ready"
}
code() {
  get triposg VAST-AI-Research/TripoSG a2fce33522cebc080247ad35ab811aeeedc19581
  get hunyuan21 Tencent-Hunyuan/Hunyuan3D-2.1 cb8965df64dd1b462fd77cbe86d7728e6b2e23ef
  get hi3dgen Stable-X/Hi3DGen c29f668ecec44b197275e9bf77f823c0c8a21076
  get stablenormal hugoycj/StableNormal 1b7203c988384cb62286a25865d7354be8fdbbf7
  get trellis2 microsoft/TRELLIS.2 75fbf0183001ed9876c8dbb35de6b68552ee08bd
  get flexgemm JeffreyXiang/FlexGEMM 6dd94a859c26ee8246888502eada3dd8ad85532e
  get cumesh JeffreyXiang/CuMesh 12289e1062f0603f2f0d0771b02e1395d247f26f
}
[ -n "$1" ] && { "$@"; exit; }
code > log/code2.txt 2>&1
mid > log/mid.txt 2>&1 & weights > log/weights2.txt 2>&1 & wait
build > log/build.txt 2>&1            # alone: its three compilers take 7 GB of Colab's 12 GB of memory
echo done >> log/build.txt; tail -n 8 log/code2.txt log/mid.txt log/build.txt; grep -aE 'ready|rror|^[a-zA-Z-]+/' log/weights2.txt
