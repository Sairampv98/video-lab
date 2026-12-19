"""Stage 2 local audio builder: silky zero-grain music (C1-C6), audible SFX, peak-tamed voice bus, and linear -14 LUFS mix.

Usage:
  python -I episode-05-linked-lists/audio/build_stage2_audio.py \
      --scenes episode-05-linked-lists/script/ep05.scenes.v1.json \
      --timeline D:/video-studio-out/ep05_linked_lists/work/timeline.json \
      --out D:/video-studio-out/ep05_linked_lists/audio
"""
import argparse, json, subprocess as sp, sys, time
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt

SR = 48000
TOOLS = Path(__file__).resolve().parents[2] / "studio" / "tools"


def butter_lp(x, cutoff, order=4):
    sos = butter(order, cutoff, btype="low", fs=SR, output="sos")
    return sosfilt(sos, x, axis=0).astype(np.float32)


def butter_bp(x, f_lo, f_hi, order=3):
    sos = butter(order, [f_lo, f_hi], btype="bandpass", fs=SR, output="sos")
    return sosfilt(sos, x, axis=0).astype(np.float32)


def synth_music_bed(secs, bpm, key_semi, prog_id, seed):
    """Warm, grain-free felt-piano / soft-pad / bass bed (no aliased waveforms, no noise hats)."""
    beat = 60.0 / bpm
    bar = 4.0 * beat
    rng = np.random.default_rng(seed)
    progs = [
        [[0, 4, 7, 11], [-3, 0, 4, 7], [-7, -3, 0, 4], [-5, -1, 2, 7]],
        [[-3, 0, 4, 7], [-7, -3, 0, 4], [0, 4, 7, 11], [-5, -1, 2, 5]],
        [[2, 5, 9, 12], [-5, -1, 2, 7], [0, 4, 7, 11], [-3, 0, 4, 9]],
        [[0, 4, 7, 11], [2, 5, 9, 12], [-3, 0, 4, 7], [-5, -1, 2, 7]],
    ]
    prog = progs[prog_id % len(progs)]
    n = int(round(secs * SR))
    mix = np.zeros((n, 2), np.float32)

    def hz(semi, octave=4):
        return 261.63 * 2.0 ** ((semi + key_semi) / 12.0 + (octave - 4))

    def add(sig, start_s, pan=0.0, gain=1.0):
        s = max(0, int(start_s * SR))
        e = min(n, s + len(sig))
        if s >= n or e <= s:
            return
        l = gain * np.sqrt(0.5 * (1.0 - pan))
        r = gain * np.sqrt(0.5 * (1.0 + pan))
        mix[s:e, 0] += sig[:e - s] * l
        mix[s:e, 1] += sig[:e - s] * r

    bars = int(np.ceil(secs / bar)) + 1
    for b in range(bars):
        ch = prog[b % 4]
        t0 = b * bar

        # Smooth warm sine-pair pad (crossfaded across bar)
        L = int((bar + 1.4) * SR)
        t = np.arange(L, dtype=np.float32) / SR
        env = np.minimum(1.0, t / 1.1) * np.minimum(1.0, np.maximum(0.0, (bar + 1.4 - t) / 1.4))
        pad = np.zeros(L, np.float32)
        for semi in ch:
            f = hz(semi, 3)
            pad += 0.65 * np.sin(2.0 * np.pi * f * t) + 0.18 * np.sin(4.0 * np.pi * f * t)
        add(pad * env * 0.045, t0, pan=-0.12)

        # Warm soft sub-bass on beats 1 and 3
        for off in (0.0, 2.0 * beat):
            Lb = int(1.4 * beat * SR)
            tb = np.arange(Lb, dtype=np.float32) / SR
            env_b = np.minimum(1.0, tb / 0.015) * np.exp(-tb * 2.4)
            bass = (np.sin(2.0 * np.pi * hz(ch[0], 2) * tb) + 0.22 * np.sin(4.0 * np.pi * hz(ch[0], 2) * tb)) * env_b
            add(bass.astype(np.float32) * 0.15, t0 + off)

        # Gentle felt-piano arpeggio (pure sine + soft 2nd harmonic, smooth attack, zero high-freq harshness)
        for i in range(8):
            if rng.random() < 0.28:
                continue
            semi = ch[[0, 2, 1, 3, 2, 1, 3, 2][i]] + (12 if i in (3, 6) else 0)
            Lp = int(1.05 * SR)
            tp = np.arange(Lp, dtype=np.float32) / SR
            f = hz(semi, 4)
            env_p = np.minimum(1.0, tp / 0.012) * np.exp(-tp * 4.5)
            pl = (np.sin(2.0 * np.pi * f * tp) + 0.18 * np.sin(4.0 * np.pi * f * tp)) * env_p
            add(pl.astype(np.float32) * 0.085, t0 + i * beat / 2.0 + float(rng.normal(0.0, 0.004)), pan=0.28 if i % 2 else -0.18)

    # Silky low-pass at 2.8 kHz + clean stereo Haas ambience (zero metallic comb resonance)
    mix = butter_lp(mix, 2800.0, order=4)
    haas = int(0.018 * SR)
    ambient = np.zeros_like(mix)
    ambient[haas:, 0] = mix[:-haas, 1] * 0.22
    ambient[haas:, 1] = mix[:-haas, 0] * 0.22
    out = mix + butter_lp(ambient, 1400.0, order=2)

    rms = float(np.sqrt(np.mean(out ** 2))) or 1.0
    out = out * (0.08 / rms)   # steady -22 dBFS RMS
    pk = float(np.abs(out).max())
    if pk > 0.65:
        out *= 0.65 / pk
    return out.astype(np.float32)


def synth_sfx_library(sfx_dir):
    sfx_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(42)

    # 1. rail_coupler: solid metallic latch + warm low thump (0.55 s)
    n = int(0.55 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    ring = (
        np.sin(2 * np.pi * 640 * t) * 0.55 * np.exp(-t * 14.0)
        + np.sin(2 * np.pi * 1180 * t) * 0.40 * np.exp(-t * 18.0)
        + np.sin(2 * np.pi * 1920 * t) * 0.25 * np.exp(-t * 24.0)
    )
    thud = np.sin(2 * np.pi * (150 * np.exp(-t * 12) + 58) * t) * np.exp(-t * 11.0) * 0.95
    latch_hit = butter_bp(rng.normal(0, 1, n).astype(np.float32), 450, 2600) * np.exp(-t * 28.0) * 0.45
    coupler = (ring + thud + latch_hit) * np.minimum(1.0, t / 0.003)

    # 2. shunt_slide: unmistakable steel-wheels-on-rails roll + rhythmic joint clacks (1.35 s)
    n2 = int(1.35 * SR)
    t2 = np.arange(n2, dtype=np.float32) / SR
    rumble = butter_bp(rng.normal(0, 1, n2).astype(np.float32), 95, 480)
    whoosh_body = butter_bp(rng.normal(0, 1, n2).astype(np.float32), 380, 1250) * 0.45
    env2 = np.sin(np.pi * t2 / 1.35) ** 0.7
    clack = np.zeros(n2, np.float32)
    for k_t in (0.18, 0.36, 0.78, 0.96):
        i0 = int(k_t * SR)
        m_len = min(int(0.08 * SR), n2 - i0)
        tm = np.arange(m_len, dtype=np.float32) / SR
        clack[i0:i0 + m_len] += (np.sin(2 * np.pi * 340 * tm) + 0.5 * np.sin(2 * np.pi * 680 * tm)) * np.exp(-tm * 32) * 0.75
    shunt = (rumble * 0.95 + whoosh_body + clack) * env2

    # 3. tick_soft: warm woodblock tap (0.18 s)
    n3 = int(0.18 * SR)
    t3 = np.arange(n3, dtype=np.float32) / SR
    tick = (np.sin(2 * np.pi * 760 * t3) * 0.75 + np.sin(2 * np.pi * 1520 * t3) * 0.30) * np.exp(-t3 * 40.0) * np.minimum(1.0, t3 / 0.002)

    # 4. buzz_wrong: warm low double-pulse error tone (0.45 s)
    n4 = int(0.45 * SR)
    t4 = np.arange(n4, dtype=np.float32) / SR
    buzz = (np.sin(2 * np.pi * 145 * t4) + 0.55 * np.sin(2 * np.pi * 205 * t4)) * np.exp(-t4 * 5.5) * np.minimum(1.0, t4 / 0.008)

    # 5. chime_found: clear two-note glockenspiel chime (0.85 s)
    n5 = int(0.85 * SR)
    t5 = np.arange(n5, dtype=np.float32) / SR
    c1 = (np.sin(2 * np.pi * 987.77 * t5) + 0.22 * np.sin(2 * np.pi * 1975.5 * t5)) * np.exp(-t5 * 6.0) * np.minimum(1.0, t5 / 0.003)
    c2 = np.zeros(n5, np.float32)
    off = int(0.14 * SR)
    tc2 = np.arange(n5 - off, dtype=np.float32) / SR
    c2[off:] = (np.sin(2 * np.pi * 1318.5 * tc2) + 0.22 * np.sin(2 * np.pi * 2637.0 * tc2)) * np.exp(-tc2 * 4.8) * np.minimum(1.0, tc2 / 0.003)
    chime = 0.65 * c1 + 0.80 * c2

    # 6. key_click: crisp 5-key mechanical keyboard burst (0.70 s)
    n6 = int(0.70 * SR)
    keys = np.zeros(n6, np.float32)
    for kt in (0.04, 0.16, 0.29, 0.41, 0.55):
        i0 = int(kt * SR)
        kl = min(int(0.045 * SR), n6 - i0)
        tk = np.arange(kl, dtype=np.float32) / SR
        k_sig = (butter_bp(rng.normal(0, 1, kl).astype(np.float32), 1200, 4800) * 0.4 + np.sin(2 * np.pi * 1450 * tk) * 0.6) * np.exp(-tk * 85)
        keys[i0:i0 + kl] += k_sig

    items = {
        "rail_coupler": coupler,
        "shunt_slide": shunt,
        "tick_soft": tick,
        "buzz_wrong": buzz,
        "chime_found": chime,
        "key_click": keys,
    }
    paths = {}
    for name, sig in items.items():
        # Match -7.5 dBFS pre-loudnorm peak -> lands ~ -1.5 dBFS in -14 LUFS linear master (loud & clean)
        pk = float(np.abs(sig).max()) or 1.0
        sig = (sig / pk * 0.42).astype(np.float32)
        st = np.stack([sig, sig], axis=1)
        p = sfx_dir / f"{name}.wav"
        sf.write(str(p), st, SR, subtype="PCM_16")
        paths[name] = p
    return paths


def prepare_clean_voice(voice_raw_dir, voice_clean_dir):
    """Smoothly limit isolated Kokoro spikes so loudnorm runs in pure linear (non-pumping) mode."""
    voice_clean_dir.mkdir(parents=True, exist_ok=True)
    for wav in sorted(voice_raw_dir.glob("*.wav")):
        a, sr = sf.read(str(wav), dtype="float32")
        # Normalize active RMS first, then soft-clip only isolated spikes above -10 dBFS
        rms = float(np.sqrt(np.mean(a ** 2))) or 1.0
        x = a * (10.0 ** (-18.0 / 20.0) / rms)
        thr = 0.34
        mag = np.abs(x)
        over = mag > thr
        # Smooth soft knee capping peak near 0.48 (-6.4 dBFS)
        capped = np.where(over, np.sign(x) * (thr + 0.14 * np.tanh((mag - thr) / 0.25)), x)
        sf.write(str(voice_clean_dir / wav.name), capped.astype(np.float32), sr, subtype="PCM_16")


def main():
    t0 = time.perf_counter()
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenes", required=True)
    ap.add_argument("--timeline", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    doc = json.loads(Path(a.scenes).read_text(encoding="utf-8"))
    tl = json.loads(Path(a.timeline).read_text(encoding="utf-8"))
    out_dir = Path(a.out)
    music_dir = out_dir / "music"
    sfx_dir = out_dir / "sfx"
    cuts_dir = out_dir / "cuts"
    voice_clean = out_dir / "voice_clean"
    music_dir.mkdir(parents=True, exist_ok=True)
    cuts_dir.mkdir(parents=True, exist_ok=True)

    prepare_clean_voice(out_dir / "voice", voice_clean)

    cue_cfg = {
        "C1": (96, 2, 0),
        "C2": (100, 0, 1),
        "C3": (88, 0, 0),
        "C4": (76, 2, 2),
        "C5": (96, 5, 3),
        "C6": (104, 7, 0),
    }
    total_n = int(round(tl["total_s"] * SR))
    bed = np.zeros((total_n, 2), np.float32)
    scene_map = {s["id"]: s for s in doc["scenes"]}

    spans = []
    for ts in tl["scenes"]:
        cue = scene_map[ts["id"]]["music"]["cue"]
        if spans and spans[-1]["cue"] == cue:
            spans[-1]["end_s"] = ts["end_s"]
        else:
            spans.append({"cue": cue, "start_s": ts["start_s"], "end_s": ts["end_s"]})

    xf_s = 2.0
    xf_n = int(xf_s * SR)
    for idx, spn in enumerate(spans):
        cid = spn["cue"]
        dur = (spn["end_s"] - spn["start_s"]) + (xf_s if idx < len(spans) - 1 else 0.0)
        bpm, key_s, prog_id = cue_cfg[cid]
        sig = synth_music_bed(dur, bpm, key_s, prog_id, seed=50 + idx)
        sf.write(str(music_dir / f"{cid}.wav"), sig[:min(len(sig), 60 * SR)], SR, subtype="PCM_16")
        s0 = int(round(spn["start_s"] * SR))
        e0 = min(total_n, s0 + len(sig))
        seg = sig[:e0 - s0].copy()
        if idx > 0 and len(seg) > xf_n:
            seg[:xf_n] *= np.linspace(0.0, 1.0, xf_n, dtype=np.float32)[:, None]
        if idx < len(spans) - 1 and len(seg) > xf_n:
            seg[-xf_n:] *= np.linspace(1.0, 0.0, xf_n, dtype=np.float32)[:, None]
        if idx == 0:
            fin = min(len(seg), int(0.8 * SR))
            seg[:fin] *= np.linspace(0.0, 1.0, fin, dtype=np.float32)[:, None]
        if idx == len(spans) - 1:
            fout = min(len(seg), int(2.5 * SR))
            seg[-fout:] *= np.linspace(1.0, 0.0, fout, dtype=np.float32)[:, None]
        bed[s0:e0] += seg

    bed_path = out_dir / "music_bed.wav"
    sf.write(str(bed_path), bed, SR, subtype="PCM_16")
    print(f"WROTE {bed_path} in {time.perf_counter() - t0:.1f}s")

    sfx_paths = synth_sfx_library(sfx_dir)
    sfx_data = {nm: sf.read(str(p), dtype="float32")[0] for nm, p in sfx_paths.items()}
    scene_sfx_stem = np.zeros((total_n, 2), np.float32)
    events_placed = 0
    for ts in tl["scenes"]:
        sc = scene_map[ts["id"]]
        for ev in sc.get("sfx", []):
            abs_t = ts["start_s"] + float(ev["t"])
            i0 = int(round(abs_t * SR))
            clip = sfx_data[ev["name"]]
            i1 = min(total_n, i0 + len(clip))
            if i0 < total_n and i1 > i0:
                scene_sfx_stem[i0:i1] += clip[:i1 - i0]
                events_placed += 1
    scene_sfx_path = sfx_dir / "scene_sfx_stem.wav"
    sf.write(str(scene_sfx_path), np.clip(scene_sfx_stem, -0.95, 0.95), SR, subtype="PCM_16")
    print(f"WROTE {scene_sfx_path} ({events_placed} events)")

    sp.run([sys.executable, "-I", str(TOOLS / "sfx_cuts.py"), str(a.timeline), "--out", str(cuts_dir)], check=True)
    stems = [str(scene_sfx_path)] + [str(p) for p in sorted(cuts_dir.glob("sfx_*.wav"))]

    mix_wav = out_dir / "mix_ep05.wav"
    rep_json = out_dir / "mix_report.json"
    sp.run([
        sys.executable, "-I", str(TOOLS / "mix.py"),
        "--timeline", str(a.timeline),
        "--voice-dir", str(voice_clean),
        "--music", str(bed_path),
        "--music_db", "-14.5",
        "--stems", ",".join(stems),
        "--stem_db", "0",
        "--out", str(mix_wav),
        "--report", str(rep_json),
    ], check=True)


if __name__ == "__main__":
    main()
