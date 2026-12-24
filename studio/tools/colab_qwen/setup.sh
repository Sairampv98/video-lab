#!/bin/bash
# Puts Qwen-Image-Edit 2509 on a fresh Colab T4 (about 17 GB of models and 7 GB of Python packages, 4 minutes). Run it from a cell, detached:
#   subprocess.Popen("bash /content/setup.sh > /content/setup.log 2>&1", shell=True, start_new_session=True)
# "bash /content/setup.sh maps" also gets what `qwen_t4.py maps` needs. The last line of the log is READY. The text encoder runs in Colab's own Python, the picture model in /content/nk,
# because Nunchaku's wheel is built for torch 2.10. All parts are Apache-2.0.
set -e
cd /content
W=https://github.com/nunchux-ai/nunchaku/releases/download/v1.3.0dev20260306/nunchaku-1.3.0.dev20260306%2Bcu12.8torch2.10-cp313-cp313-linux_x86_64.whl
pip install -q uv 'bitsandbytes>=0.45'
( uv venv -q --python 3.13 nk
  uv pip install -q --python nk/bin/python 'torch==2.10.*' torchvision --index-url https://download.pytorch.org/whl/cu128
  uv pip install -q --python nk/bin/python 'diffusers==0.36.0' 'transformers<5' accelerate pillow 'huggingface_hub<1' "$W" ) &
A=$!
python -c "
from huggingface_hub import snapshot_download
snapshot_download('lite-infer/qwen-image-edit-2509-lightning-4steps-nunchaku-lite-int4_r32-bnb4-text-encoder', local_dir='qwen2509', ignore_patterns=['transformer/*'])" &
B=$!
python -c "
from huggingface_hub import hf_hub_download
hf_hub_download('nunchaku-ai/nunchaku-qwen-image-edit-2509', 'lightning-251115/svdq-int4_r32-qwen-image-edit-2509-lightning-4steps-251115.safetensors', local_dir='nkmodel')" &
C=$!
wait $A; wait $B; wait $C
if [ "$1" = maps ]; then          # 20 GB more: the model with all its steps, and Comfy Tatami's five material LoRAs
  python -c "
from huggingface_hub import hf_hub_download as get
get('nunchaku-ai/nunchaku-qwen-image-edit-2509', 'svdq-int4_r32-qwen-image-edit-2509.safetensors', local_dir='nkmodel')
for m in ('basecolor', 'normal', 'height', 'roughness', 'ao'): get('Comfy-Org/Comfy-Tatami', f'loras/comfy_tatami_{m}.safetensors', local_dir='tatami')
for m in ('albedo', 'normals', 'depth'): get('Comfy-Org/Comfy-Tatami', f'embeddings/marigold_v2_{m}_conditioning.safetensors', local_dir='tatami')
for m in ('albedo', 'normals', 'depth_log_stage2'): get('Comfy-Org/Comfy-Tatami', f'vae/marigold_v2_{m}_vae.safetensors', local_dir='tatami')"
fi
nk/bin/python -c "import nunchaku, torch; print(torch.__version__, torch.cuda.get_device_name(0))"
echo READY
