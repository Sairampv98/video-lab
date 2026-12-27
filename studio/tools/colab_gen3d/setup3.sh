#!/bin/bash
# Third part, for the pictures of the side and the back: Qwen-Image-Edit 2511 (4 bit, Apache-2.0) with a camera LoRA, and Ideogram 4.6 dev (4 bit).
# Qwen-Image 2.1 (8 bit) is the third.
# Ideogram's weights: non-commercial licence, commercial use only below US$1M of revenue a year. Read it before you run this. Needs qwen_setup.sh, which
# is studio/tools/colab_qwen/setup.sh, next to it.
cd /content && mkdir -p weights log
env1() {          # Nunchaku's Python, as studio/tools/colab_qwen/setup.sh makes it, without its models
  eval "$(grep '^W=' qwen_setup.sh)"; pip install -q uv 'bitsandbytes>=0.45'
  [ -x nk/bin/python ] || uv venv -q --python 3.13 nk
  uv pip install -q --python nk/bin/python 'torch==2.10.*' torchvision --index-url https://download.pytorch.org/whl/cu128
  uv pip install -q --python nk/bin/python 'diffusers==0.36.0' 'transformers<5' accelerate pillow scipy 'huggingface_hub<1' "$W" && echo "nk: ready"
}
env2() {          # Ideogram 4.6 needs diffusers from its source; the rest is Colab's own
  [ -x ideo/bin/python ] || uv venv -q --system-site-packages --python /usr/bin/python3 ideo
  uv pip install -q --python ideo/bin/python 'git+https://github.com/huggingface/diffusers@0fe91f0368fa636e43701120873fd4270a2e0915' gguf bitsandbytes accelerate 'sdnq>=0.3.0' 'transformers>=5.18.0' && echo "ideo: ready"
  ls -d ideo/lib/python3*/site-packages/torch > /dev/null 2>&1 && uv pip uninstall -q --python ideo/bin/python torch torchvision      # a second torch without Colab's CUDA; Colab's own is seen again then
  ideo/bin/python -c "import diffusers, sdnq; print(diffusers.__version__, sdnq.__version__)"
}
weights() {          # one name per call: qwen2511, ideogram, qwen21. 18, 11 and 16 GB; Colab's disk does not hold everything of this folder at once
  HF_HUB_DISABLE_XET=1 python3 - "$1" <<'P'
import shutil, sys
from huggingface_hub import hf_hub_download, snapshot_download as get, HfApi
W = '/content/weights/'
SETS = {'qwen2511': (('lite-infer/qwen-image-edit-2509-lightning-4steps-nunchaku-lite-int4_r32-bnb4-text-encoder', '/content/qwen2509', None),
                     ('QuantFunc/Nunchaku-Qwen-Image-EDIT-2511', W + 'qwen2511', ['*ultimate_speed_int4*']),
                     ('lightx2v/Qwen-Image-Edit-2511-Lightning', W + 'qwen_lora', ['*4steps-V1.0-bf16*']),
                     ('fal/Qwen-Image-Edit-2511-Multiple-Angles-LoRA', W + 'qwen_lora', ['*.safetensors'])),
        'ideogram': (('OzzyGT/ideogram_4_6_dev_sdnq_dynamic_4bit', W + 'ideogram', None),),
        # Qwen-Image 2.1: Qwen Research License, for research and evaluation only
        'qwen21': (('lite-infer/qwen-image-2.1-turbo-nunchaku-lite-int4-r32', W + 'qwen21', None), ('unsloth/Qwen-Image-2.1-GGUF', W + 'qwen21', ['qwen-image-2.1-Q8_0.gguf']))}
for r, d, f in SETS[sys.argv[1]]:
    get(r, local_dir=d, allow_patterns=f, ignore_patterns=['transformer/diffusion*'] if '2.1' in r else ['transformer/*'] if '2509' in r else None); print(r, HfApi().model_info(r).sha, flush=True)
if sys.argv[1] == 'qwen21':
    for r, f, n in (('lightx2v/Qwen-Image-2.1-Lightning', 'pytorch_lora_weights.safetensors', 'lightning'),
                    ('akhaliq/Qwen-Image-2.1-Multiple-Angles-LoRA', 'checkpoints_v2/angles_v2_full_qwen21_multiple_angles_v2_qwen21_multiple_angles_v2_000001500.safetensors', 'angles_v2')):
        shutil.move(hf_hub_download(r, f, local_dir=W + 'qwen21/tmp'), W + f'qwen21/{n}.safetensors'); print(r, HfApi().model_info(r).sha, flush=True)
print(sys.argv[1] + ': ready')
P
}
case "$1" in env1|env2) "$1"; exit;; esac
[ -n "$1" ] && { weights "$1" 2>&1 | tee "log/weights_$1.txt"; exit; }          # bash setup3.sh ideogram
{ env1; env2; } > log/env3.txt 2>&1
tail -n 5 log/env3.txt
