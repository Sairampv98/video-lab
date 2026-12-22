# UniMate: One Unified Model to Animate Diverse Skeletons

- Code: https://github.com/Friedrich-M/UniMate, commit `b78c7807df7cf4231d4e67f8d0ece29c5e11025b` (7 October 2026)
- Paper: https://arxiv.org/abs/2609.05415 (SIGGRAPH Asia 2026)
- Authors: Linzhan Mou, Jiahui Lei, Zhiyang Dou, Chenyue Cai, Chaoyue Song, Adam Finkelstein, Szymon Rusinkiewicz
- Licence: MIT for the code. The weights have their own licence: see [the weights](../huggingface/unimate-webgpu.md).
- Used in: `studio/tools/unimate_cpu.py`. The network, its conditioning (rest pose, tree distances, spectral features) and
  its decoding are written again in numpy and ONNX from this code.

Credit line: Motion model: UniMate (Mou et al., SIGGRAPH Asia 2026).
