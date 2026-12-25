"""Qwen-Image-Edit 2511 on studio/tools/colab_qwen/qwen_t4.py, which was made for 2509. Same commands:

    nk/bin/python qwen2511.py draw EMB.pt OUT --lora FILE=1.0 ...

Two things differ. 2511 gives the pictures that go in the time step 0, whatever step the drawn picture is at (zero_cond_t in diffusers); without
that it draws, but badly. And LoRA files come with other names for the same parts (lora_down, lora_up, alpha).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qwen_t4 as q  # noqa: E402

NOW = {}


def block_forward(self, hidden_states, encoder_hidden_states, encoder_hidden_states_mask, temb, image_rotary_emb=None, joint_attention_kwargs=None):
    """qwen_t4's block with one difference: the tokens after the drawn picture's own are modulated for time step 0"""
    import torch
    img, txt = hidden_states.float(), encoder_hidden_states.float(); new = NOW['new']; old = img.shape[1] - new

    def mods(layer, emb):
        p = layer(emb).float(); p = p.view(p.shape[0], -1, 6).transpose(1, 2)
        if id(layer) in q.EXTRA:
            down, up = q.EXTRA[id(layer)]; p = p + (torch.nn.functional.silu(emb.float()) @ down.T @ up.T).view(p.shape[0], 6, -1)
        return [x.unsqueeze(1) for x in p.unbind(1)]

    def bend(x, m): return (x * (m[1] + self.scale_shift) + m[0]).clamp(-q.CEILING, q.CEILING).to(torch.float16)
    i = [torch.cat([a.expand(-1, new, -1), b.expand(-1, old, -1)], 1) for a, b in zip(mods(self.img_mod, temb), mods(self.img_mod, NOW['zero']))]
    t = mods(self.txt_mod, temb)
    ai, at = self.attn(hidden_states=bend(self.img_norm1(img), i), encoder_hidden_states=bend(self.txt_norm1(txt), t),
                       encoder_hidden_states_mask=encoder_hidden_states_mask, image_rotary_emb=image_rotary_emb, **(joint_attention_kwargs or {}))
    img = img + i[2] * self.attn.to_out[0].by * ai.float(); txt = txt + t[2] * self.attn.to_add_out.by * at.float()
    img = img + i[5] * self.img_mlp.net[2].by * self.img_mlp(bend(self.img_norm2(img), i[3:])).float()
    txt = txt + t[5] * self.txt_mlp.net[2].by * self.txt_mlp(bend(self.txt_norm2(txt), t[3:])).float()
    return txt, img


def load_model(path=None, plain=q.load_model):
    q.block_forward = block_forward; model = plain(path); model.zero_cond_t = False           # done here, not by the model
    embed, forward = model.time_text_embed.forward, model.forward

    def both(timestep, *a, **k): NOW['zero'] = embed(timestep * 0, *a, **k); return embed(timestep, *a, **k)

    def seen(*a, **k):
        f, h, w = (k['img_shapes'][0] if isinstance(k['img_shapes'][0], (list, tuple)) and isinstance(k['img_shapes'][0][0], (list, tuple)) else k['img_shapes'])[0]
        NOW['new'] = f * h * w; return forward(*a, **k)
    model.time_text_embed.forward, model.forward = both, seen
    return model


def add_lora(model, path, strength, plain=q.add_lora):
    """the file with the names qwen_t4 knows, alpha multiplied in"""
    from safetensors.torch import load_file, save_file
    sd, out = load_file(path), {}
    for k, v in sd.items():
        n = k.removeprefix('transformer.').removeprefix('diffusion_model.')
        if n.endswith('.alpha'): continue
        if '.lora_up' in n: b = k.split('.lora_up')[0]; v = v.float() * (float(sd[b + '.alpha']) / v.shape[1] if b + '.alpha' in sd else 1)
        out[n.replace('.lora_down', '.lora_A').replace('.lora_up', '.lora_B')] = v.contiguous()
    f = '/tmp/lora.safetensors'; save_file(out, f); return plain(model, f, strength)


q.load_model, q.add_lora = load_model, add_lora
if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser(); p.add_argument('do', choices=['draw']); p.add_argument('emb'); p.add_argument('out'); p.add_argument('keys', nargs='*')
    p.add_argument('--size', default='768x1024'); p.add_argument('--seed', type=int, default=0); p.add_argument('--lora', action='append', default=[]); sys.exit(1 if q.draw(p.parse_args()) else 0)
