#!/bin/bash
# One trial of the material LoRAs on Qwen-Image-Edit 2511 instead of 2509 (they were made for 2509): one cloth piece and one whole person.
# QuantFunc's 4-bit weights (Apache-2.0) of the model with all its steps; "ultimate_speed" is the small one, since the LoRA needs 2 GB more on the T4.
# bash maps2511.sh get        bash maps2511.sh run
cd /content; W=nkmodel/nunchaku_qwen_image_edit_2511_ultimate_speed_int4.safetensors
case $1 in
get) set -e; HF_HUB_DISABLE_XET=1 python3 -c "
from huggingface_hub import hf_hub_download as get, snapshot_download
get('QuantFunc/Nunchaku-Qwen-Image-EDIT-2511', '$(basename $W)', local_dir='nkmodel')
snapshot_download('lite-infer/qwen-image-edit-2509-lightning-4steps-nunchaku-lite-int4_r32-bnb4-text-encoder', local_dir='qwen2509', allow_patterns=['vae/*'])
for m in ('normal', 'roughness'): get('Comfy-Org/Comfy-Tatami', f'loras/comfy_tatami_{m}.safetensors', local_dir='tatami')
for m in ('albedo', 'normals'): get('Comfy-Org/Comfy-Tatami', f'embeddings/marigold_v2_{m}_conditioning.safetensors', local_dir='tatami'); get('Comfy-Org/Comfy-Tatami', f'vae/marigold_v2_{m}_vae.safetensors', local_dir='tatami')
";;
run) QWEN_FULL=/content/$W nk/bin/python qwen_t4.py maps out/maps2511 maps/in/p68_piece0.png maps/in/p68_front.png --only normal,roughness --side 1024;;
esac
