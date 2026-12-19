"""Stage 2 audio runner on a free Google Colab T4 via Colab API MCP.

Generates:
  - D:/video-studio-out/ep05_linked_lists/audio/voice/<scene_id>.wav + <scene_id>.timing.json (Qwen3-TTS 1.7B CustomVoice ryan)
  - D:/video-studio-out/ep05_linked_lists/audio/music/<cue>.wav (ACE-Step 1.5 turbo)
  - D:/video-studio-out/ep05_linked_lists/audio/sfx/<sfx_id>.wav (MOSS SoundEffect v2)
  - D:/video-studio-out/ep05_linked_lists/audio/colab_audio_metrics.json

Every output file is downloaded immediately after generation, and the T4 runtime is deleted at the end.
Resumable: skips outputs already present locally.

Usage:
  python -I episode-05-linked-lists/audio/colab_audio.py --scenes episode-05-linked-lists/script/ep05.scenes.v1.json --out D:/video-studio-out/ep05_linked_lists/audio
"""
import argparse, json, os, subprocess, sys, time, urllib.error, urllib.request, uuid
from pathlib import Path

MCP_URL = "https://colaboratory.googleapis.com/mcp"
PROJECT = "ignou-final-year"
AUDIOCPP_URL = "https://github.com/0xShug0/audio.cpp/releases/download/v0.9.8-mr3-acemusic/audio-v0.9.8-mr3-acemusic-bin-ubuntu-x64-cuda12.8-colab.tar.gz"
AUDIOCPP_SHA256 = "509b75baeb8473c02f117c2dcf58433f8c44f9097e16834b99bf6ca64fd9a7e7"
HF_REPO = "audio-cpp/audio.cpp-gguf"


class ColabClient:
    def __init__(self):
        self.token = None
        self.token_t = 0.0
        self.req_id = 1
        self.conn_url = None
        self.conn_token = None
        self.conn_t = 0.0

    def _auth_token(self):
        if self.token and (time.time() - self.token_t) < 2400:
            return self.token
        env = os.environ.copy()
        env["CLOUDSDK_CONFIG"] = str(Path.home() / ".config" / "gcloud-colab")
        gcloud = "gcloud.cmd" if os.name == "nt" else "gcloud"
        r = subprocess.run([gcloud, "auth", "application-default", "print-access-token"],
                           capture_output=True, text=True, env=env, check=True)
        self.token = r.stdout.strip()
        self.token_t = time.time()
        return self.token

    def call(self, tool_name, arguments, timeout=660):
        self.req_id += 1
        body = json.dumps({
            "jsonrpc": "2.0",
            "id": self.req_id,
            "method": "tools/call",
            "params": {"name": tool_name, "arguments": arguments},
        }).encode("utf-8")
        for attempt in range(3):
            headers = {
                "Authorization": f"Bearer {self._auth_token()}",
                "x-goog-user-project": PROJECT,
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
            }
            req = urllib.request.Request(MCP_URL, data=body, headers=headers, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    raw = resp.read().decode("utf-8")
                    ctype = resp.headers.get("Content-Type", "")
                    if "text/event-stream" in ctype or raw.lstrip().startswith("data:"):
                        objs = []
                        for line in raw.splitlines():
                            if line.startswith("data:"):
                                payload = line[5:].strip()
                                if payload and payload != "[DONE]":
                                    objs.append(json.loads(payload))
                        msg = objs[-1]
                    else:
                        msg = json.loads(raw)
                    if "error" in msg:
                        raise RuntimeError(f"MCP error on {tool_name}: {msg['error']}")
                    res = msg.get("result", {})
                    if res.get("isError"):
                        txt = "\n".join(c.get("text", "") for c in res.get("content", []))
                        raise RuntimeError(f"Tool error on {tool_name}: {txt}")
                    if "structuredContent" in res:
                        return res["structuredContent"]
                    txt = "\n".join(c.get("text", "") for c in res.get("content", []))
                    return json.loads(txt) if txt.strip().startswith("{") else {"text": txt}
            except urllib.error.HTTPError as e:
                err_body = e.read().decode("utf-8", errors="replace")
                if e.code == 401 and attempt < 2:
                    self.token = None
                    continue
                if e.code in (429, 503, 504) and attempt < 2:
                    time.sleep(5 * (attempt + 1))
                    continue
                raise RuntimeError(f"HTTP {e.code} on {tool_name}: {err_body}")
        raise RuntimeError(f"Failed {tool_name}")

    def exec_code(self, session, code):
        eid = str(uuid.uuid4())
        for attempt in range(4):
            try:
                res = self.call("execute_code", {"session": session, "code": code, "executionId": eid}, timeout=660)
                if res.get("executionError"):
                    ee = res["executionError"]
                    raise RuntimeError(f"Remote Python error {ee.get('name')}: {ee.get('value')}\n" + "\n".join(ee.get("traceback", [])))
                return res
            except RuntimeError as e:
                s = str(e)
                if ("DEADLINE_EXCEEDED" in s or "UNAVAILABLE" in s) and attempt < 3:
                    print(f"  reattaching executionId={eid} after timeout/unavailable...", flush=True)
                    time.sleep(3)
                    continue
                if "RESOURCE_EXHAUSTED" in s and attempt < 3:
                    time.sleep(10 * (attempt + 1))
                    continue
                raise

    def refresh_conn(self, runtime_name):
        if not self.conn_url or (time.time() - self.conn_t) > 2400:
            rt = self.call("get_runtime", {"name": runtime_name})
            ci = rt["connectionInfo"]
            self.conn_url = ci["url"].rstrip("/")
            self.conn_token = ci["token"]
            self.conn_t = time.time()

    def download_file(self, runtime_name, remote_path_rel, local_path):
        self.refresh_conn(runtime_name)
        url = f"{self.conn_url}/files/{remote_path_rel.lstrip('/')}"
        req = urllib.request.Request(url, headers={"X-Colab-Runtime-Proxy-Token": self.conn_token})
        try:
            with urllib.request.urlopen(req, timeout=180) as resp:
                data = resp.read()
        except urllib.error.HTTPError as e:
            if e.code in (401, 404):
                self.conn_url = None
                self.refresh_conn(runtime_name)
                url = f"{self.conn_url}/files/{remote_path_rel.lstrip('/')}"
                req = urllib.request.Request(url, headers={"X-Colab-Runtime-Proxy-Token": self.conn_token})
                with urllib.request.urlopen(req, timeout=180) as resp:
                    data = resp.read()
            else:
                raise
        local_path.parent.mkdir(parents=True, exist_ok=True)
        local_path.write_bytes(data)
        return len(data)


REMOTE_HELPERS = r'''
import glob, hashlib, json, os, re, shutil, subprocess, time, urllib.request, wave, base64
import numpy as np, psutil, requests
from huggingface_hub import hf_hub_download

OUT_ROOT = "/content/ep05_out"
os.makedirs(f"{OUT_ROOT}/voice", exist_ok=True)
os.makedirs(f"{OUT_ROOT}/music", exist_ok=True)
os.makedirs(f"{OUT_ROOT}/sfx", exist_ok=True)

def gpu_stats():
    r = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.used,memory.total", "--format=csv,noheader,nounits"],
                       capture_output=True, text=True, check=True)
    parts = [p.strip() for p in r.stdout.strip().splitlines()[0].split(",")]
    return {"gpu": parts[0], "vram_used_mib": int(parts[1]), "vram_total_mib": int(parts[2]),
            "ram_used_mib": int(psutil.virtual_memory().used / 2**20)}

# Exact voice.py timing helpers (for 24 kHz mono)
SR_VOICE = 24000
GAP_SENTENCE, GAP_LEAD, GAP_TAIL = 0.28, 0.25, 0.45
ONES = "zero one two three four five six seven eight nine".split()

def split_sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]

def spoken_len(word):
    w = re.sub(r"[^\w]", "", word)
    if not w: return 1
    if w.isdigit(): return sum(len(ONES[int(c)]) for c in w) * 0.8 + 2
    return len(w) + 1

def speech_runs(a, sr=SR_VOICE, hop_s=0.01, floor_db=-38.0, min_gap=0.07):
    hop = int(hop_s * sr)
    n = len(a) // hop
    if n == 0: return 0.0, len(a) / sr, []
    rms = np.sqrt(np.mean(a[:n * hop].reshape(n, hop) ** 2, axis=1)) + 1e-9
    loud = rms > rms.max() * 10 ** (floor_db / 20)
    idx = np.nonzero(loud)[0]
    if len(idx) == 0: return 0.0, len(a) / sr, []
    s, e = idx[0], idx[-1] + 1
    gaps, run = [], None
    for i in range(s, e):
        if not loud[i]: run = i if run is None else run
        elif run is not None:
            if (i - run) * hop_s >= min_gap: gaps.append((run * hop_s, i * hop_s))
            run = None
    return s * hop_s, e * hop_s, gaps

def word_times(text, a, t0):
    s, e, gaps = speech_runs(a)
    clauses = [c.strip() for c in re.split(r"(?<=[,;:])\s+", text) if c.strip()]
    need = len(clauses) - 1
    bounds = []
    if need > 0 and len(gaps) >= need:
        bounds = sorted(sorted(gaps, key=lambda g: g[1] - g[0], reverse=True)[:need])
    elif need > 0:
        clauses = [text]
    spans, cur = [], s
    for g in bounds:
        spans.append((cur, g[0])); cur = g[1]
    spans.append((cur, e))
    out = []
    for clause, (cs, ce) in zip(clauses, spans):
        ws = clause.split()
        wl = [spoken_len(w) for w in ws]
        tot = float(sum(wl)) or 1.0
        acc = 0.0
        for w, l in zip(ws, wl):
            st = cs + (ce - cs) * acc / tot
            acc += l
            out.append({"w": w, "start": round(t0 + st, 3), "end": round(t0 + cs + (ce - cs) * acc / tot, 3)})
    return out

def read_wav_f32(raw_bytes):
    import io
    with wave.open(io.BytesIO(raw_bytes), "rb") as wf:
        sr = wf.getframerate()
        ch = wf.getnchannels()
        pcm = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
        if ch > 1:
            pcm = pcm.reshape(-1, ch).mean(axis=1)
        return pcm, sr

def write_wav_i16(path, arr, sr):
    pcm = np.clip(arr * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())

print("HELPERS_OK", json.dumps(gpu_stats()))
'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenes", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--keep-runtime", action="store_true")
    a = ap.parse_args()

    doc = json.loads(Path(a.scenes).read_text(encoding="utf-8"))
    out_dir = Path(a.out)
    voice_dir = out_dir / "voice"
    music_dir = out_dir / "music"
    sfx_dir = out_dir / "sfx"
    for d in (voice_dir, music_dir, sfx_dir):
        d.mkdir(parents=True, exist_ok=True)

    need_voice = [sc for sc in doc["scenes"]
                  if not (voice_dir / f"{sc['id']}.wav").exists() or not (voice_dir / f"{sc['id']}.timing.json").exists()]
    need_music = [(cid, cue) for cid, cue in doc["music_cues"].items()
                  if not (music_dir / f"{cid}.wav").exists()]
    need_sfx = [(sid, prompt) for sid, prompt in doc["sfx_lib"].items()
                if not (sfx_dir / f"{sid}.wav").exists()]

    print(f"Pending: {len(need_voice)} voice scenes, {len(need_music)} music cues, {len(need_sfx)} SFX", flush=True)
    if not need_voice and not need_music and not need_sfx:
        print("All Stage 2 Colab outputs already exist locally.")
        return

    c = ColabClient()
    rts = c.call("list_runtimes", {}).get("runtimes", [])
    t4_rt = next((r for r in rts if r.get("name") == "runtimes/ep05-audio"), None)
    other_gpu = [r.get("name") for r in rts if r.get("name") != "runtimes/ep05-audio" and r.get("runtimeSpec", {}).get("variant") == "VARIANT_GPU"]
    if other_gpu and not t4_rt:
        raise RuntimeError(f"Another GPU runtime is already active ({other_gpu}); wait until it finishes before starting ep05-audio.")
    created_rt = False
    if t4_rt:
        rt_name = t4_rt["name"]
        print(f"Reusing existing ep05 T4 runtime: {rt_name}", flush=True)
    else:
        print("Creating free Colab T4 runtime (ep05-audio)...", flush=True)
        rt = c.call("create_runtime", {
            "requestId": str(uuid.uuid4()),
            "runtimeId": "ep05-audio",
            "runtime": {"runtimeSpec": {"variant": "VARIANT_GPU", "accelerator": "T4", "shape": "SHAPE_STANDARD"}},
        }, timeout=300)
        rt_name = rt["name"]
        created_rt = True
        print(f"Created runtime: {rt_name}", flush=True)

    metrics_path = out_dir / "colab_audio_metrics.json"
    metrics = json.loads(metrics_path.read_text(encoding="utf-8")) if metrics_path.exists() else {"runtime": rt_name, "jobs": []}
    metrics["runtime"] = rt_name

    def save_metrics():
        metrics_path.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")

    session = None
    try:
        sess = c.call("create_session", {"parent": rt_name, "sessionId": f"ep05-{uuid.uuid4().hex[:8]}"})
        session = sess["name"]
        print(f"Session: {session}", flush=True)

        # Step 1: GPU check + helpers + audio.cpp install
        res = c.exec_code(session, REMOTE_HELPERS)
        print(res["stdout"].strip(), flush=True)
        if "Tesla T4" not in res["stdout"]:
            raise RuntimeError("No Tesla T4 GPU detected on runtime!")

        setup_code = f'''
if not os.path.exists("/content/audio-cpp-prebuilt/.ready"):
    os.makedirs("/content/audio-cpp-prebuilt", exist_ok=True)
    tgz = "/content/audio-v0.9.8-mr3-acemusic-bin-ubuntu-x64-cuda12.8-colab.tar.gz"
    if not os.path.exists(tgz):
        print("Downloading audio.cpp tarball...", flush=True)
        urllib.request.urlretrieve("{AUDIOCPP_URL}", tgz)
    h = hashlib.sha256(open(tgz, "rb").read()).hexdigest()
    assert h == "{AUDIOCPP_SHA256}", f"SHA256 mismatch: {{h}}"
    import tarfile
    with tarfile.open(tgz) as t:
        t.extractall("/content/audio-cpp-prebuilt", filter="data")
    subprocess.run("pip install -q --target /content/cuda12-libs nvidia-cublas-cu12 nvidia-cuda-runtime-cu12 nvidia-cufft-cu12 nvidia-curand-cu12 nvidia-cuda-nvrtc-cu12", shell=True, check=True)
    open("/content/audio-cpp-prebuilt/.ready", "w").write("ok")

CU12 = ":".join(sorted({{os.path.dirname(p) for p in glob.glob("/content/cuda12-libs/nvidia/*/lib/*.so*")}}))
SERVER = [p for p in glob.glob("/content/audio-cpp-prebuilt/**/audiocpp_server", recursive=True) if os.access(p, os.X_OK)][0]
os.environ["LD_LIBRARY_PATH"] = CU12 + ":" + os.path.dirname(SERVER) + ":" + os.environ.get("LD_LIBRARY_PATH", "")
ldd_out = subprocess.run(["ldd", SERVER], capture_output=True, text=True, check=True).stdout
missing = [l for l in ldd_out.splitlines() if "not found" in l]
assert not missing, f"Missing libs: {{missing}}"
print("ENGINE_READY", SERVER)

PORT = 8090
BASE = f"http://127.0.0.1:{{PORT}}"
srv_proc = None
def start_srv(model_id, args):
    global srv_proc
    stop_srv()
    log = open(f"/content/srv_{{model_id}}.log", "w")
    srv_proc = subprocess.Popen([SERVER, "--no-ui", "--host", "127.0.0.1", "--port", str(PORT), "--backend", "cuda",
                                 "--model-id", model_id, "--log"] + args, stdout=log, stderr=subprocess.STDOUT)
    for _ in range(900):
        try:
            if requests.get(BASE + "/health", timeout=2).ok:
                return srv_proc
        except Exception:
            pass
        if srv_proc.poll() is not None:
            break
        time.sleep(1)
    raise RuntimeError(open(f"/content/srv_{{model_id}}.log").read()[-2000:])

def stop_srv():
    global srv_proc
    if srv_proc is not None and srv_proc.poll() is None:
        srv_proc.terminate()
        try:
            srv_proc.wait(15)
        except subprocess.TimeoutExpired:
            srv_proc.kill()
    srv_proc = None
'''
        res = c.exec_code(session, setup_code)
        print(res["stdout"].strip(), flush=True)

        # Step 2: Qwen3-TTS 1.7B CustomVoice (ryan)
        if need_voice:
            print("Starting Qwen3-TTS 1.7B CustomVoice (ryan)...", flush=True)
            start_tts = f'''
t0 = time.time()
tts_path = hf_hub_download("{HF_REPO}", "Qwen3-TTS-12Hz-1.7B-CustomVoice-GGUF/qwen3-tts-12hz-1.7b-customvoice-q8_0.gguf", local_dir="/content/models")
start_srv("qwen3tts_ryan", ["--task", "tts", "--family", "qwen3_tts", "--model", tts_path])
rw = requests.post(BASE + "/v1/audio/speech", json={{"model": "qwen3tts_ryan", "input": "Warm up.", "seed": 123, "options": {{"voice_id": "ryan"}}}}, timeout=300)
rw.raise_for_status()
print("TTS_WARM", round(time.time() - t0, 1), "s", json.dumps(gpu_stats()))
'''
            print(c.exec_code(session, start_tts)["stdout"].strip(), flush=True)

            for sc in need_voice:
                sid = sc["id"]
                vo = sc["vo"]
                instruct = sc.get("qwen3_instruct", "")
                scene_code = f'''
t0 = time.time()
parts = [np.zeros(int(GAP_LEAD * SR_VOICE), np.float32)]
timing = []
t_cur = GAP_LEAD
sents = split_sentences({json.dumps(vo)})
for idx, sent in enumerate(sents):
    body = {{"model": "qwen3tts_ryan", "input": sent, "seed": 123 + idx, "options": {{"voice_id": "ryan"}}}}
    if {json.dumps(instruct)}:
        body["instruct"] = {json.dumps(instruct)}
    r = requests.post(BASE + "/v1/audio/speech", json=body, timeout=300)
    r.raise_for_status()
    a, sr = read_wav_f32(r.content)
    assert sr == SR_VOICE, f"Expected 24000 Hz, got {{sr}}"
    timing.append({{"text": sent, "start": round(t_cur, 3), "end": round(t_cur + len(a) / SR_VOICE, 3), "words": word_times(sent, a, t_cur)}})
    parts += [a, np.zeros(int(GAP_SENTENCE * SR_VOICE), np.float32)]
    t_cur += len(a) / SR_VOICE + GAP_SENTENCE
parts.append(np.zeros(int(GAP_TAIL * SR_VOICE), np.float32))
wav = np.concatenate(parts)
peak = float(np.abs(wav).max()) or 1.0
wav = wav * (0.89 / peak)
dur = round(len(wav) / SR_VOICE, 3)
wav_path = f"{{OUT_ROOT}}/voice/{sid}.wav"
tim_path = f"{{OUT_ROOT}}/voice/{sid}.timing.json"
write_wav_i16(wav_path, wav, SR_VOICE)
json.dump({{"voice": "qwen3tts_1.7b_customvoice_ryan", "instruct": {json.dumps(instruct)}, "duration": dur, "sentences": timing}}, open(tim_path, "w"), indent=1)
wall = round(time.time() - t0, 2)
st = gpu_stats()
print("VOICE_DONE", json.dumps({{"id": "{sid}", "audio_s": dur, "wall_s": wall, "rtf": round(wall / max(dur, 0.1), 3), **st}}))
'''
                r = c.exec_code(session, scene_code)
                line = [l for l in r["stdout"].splitlines() if l.startswith("VOICE_DONE ")][-1]
                info = json.loads(line.split(" ", 1)[1])
                b1 = c.download_file(rt_name, f"content/ep05_out/voice/{sid}.wav", voice_dir / f"{sid}.wav")
                b2 = c.download_file(rt_name, f"content/ep05_out/voice/{sid}.timing.json", voice_dir / f"{sid}.timing.json")
                info["bytes"] = b1 + b2
                metrics["jobs"].append({"stage": "voice", **info})
                save_metrics()
                print(f"  {sid}: {info['audio_s']}s audio in {info['wall_s']}s (RTF {info['rtf']}) -> downloaded {b1//1024} KB", flush=True)

            c.exec_code(session, 'stop_srv(); os.remove("/content/models/Qwen3-TTS-12Hz-1.7B-CustomVoice-GGUF/qwen3-tts-12hz-1.7b-customvoice-q8_0.gguf")')

        # Step 3: ACE-Step 1.5 turbo music cues
        if need_music:
            print("Starting ACE-Step 1.5 turbo...", flush=True)
            start_ace = f'''
t0 = time.time()
ace_path = hf_hub_download("{HF_REPO}", "ACE-Step1.5-GGUF/turbo/ace-step-1.5-turbo-q8_0.gguf", local_dir="/content/models")
start_srv("ace_step_1.5_turbo", ["--task", "gen", "--family", "ace_step", "--model", ace_path])
rw = requests.post(BASE + "/v1/tasks/run", json={{"model": "ace_step_1.5_turbo", "request": {{"text": "Soft piano bed, 80 BPM.", "seed": 123, "options": {{"duration_sec": 2, "route": "text2music", "lyrics": "[Instrumental]", "bpm": 80}}}}}}, timeout=600)
rw.raise_for_status()
print("ACE_WARM", round(time.time() - t0, 1), "s", json.dumps(gpu_stats()))
'''
            print(c.exec_code(session, start_ace)["stdout"].strip(), flush=True)

            for idx, (cid, cue) in enumerate(need_music):
                mus_code = f'''
t0 = time.time()
r = requests.post(BASE + "/v1/tasks/run", json={{"model": "ace_step_1.5_turbo", "request": {{"text": {json.dumps(cue["prompt"])}, "seed": {200 + idx}, "options": {{"duration_sec": 120, "route": "text2music", "lyrics": "[Instrumental]", "bpm": {int(cue["bpm"])}}}}}}}, timeout=600)
r.raise_for_status()
raw = base64.b64decode(r.json()["audio"])
out_p = f"{{OUT_ROOT}}/music/{cid}.wav"
open(out_p, "wb").write(raw)
wall = round(time.time() - t0, 2)
st = gpu_stats()
print("MUSIC_DONE", json.dumps({{"id": "{cid}", "wall_s": wall, "bytes": len(raw), **st}}))
'''
                r = c.exec_code(session, mus_code)
                line = [l for l in r["stdout"].splitlines() if l.startswith("MUSIC_DONE ")][-1]
                info = json.loads(line.split(" ", 1)[1])
                b = c.download_file(rt_name, f"content/ep05_out/music/{cid}.wav", music_dir / f"{cid}.wav")
                metrics["jobs"].append({"stage": "music", **info})
                save_metrics()
                print(f"  {cid}: 120s bed in {info['wall_s']}s -> downloaded {b//1024} KB", flush=True)

            c.exec_code(session, 'stop_srv(); os.remove("/content/models/ACE-Step1.5-GGUF/turbo/ace-step-1.5-turbo-q8_0.gguf")')

        # Step 4: MOSS SoundEffect v2
        if need_sfx:
            print("Starting MOSS SoundEffect v2...", flush=True)
            start_moss = f'''
t0 = time.time()
moss_path = hf_hub_download("{HF_REPO}", "MOSS-SoundEffect-v2-GGUF/moss-soundeffect-v2-q8_0.gguf", local_dir="/content/models")
start_srv("moss_soundeffect_v2", ["--task", "gen", "--family", "moss_soundeffect", "--model", moss_path])
rw = requests.post(BASE + "/v1/tasks/run", json={{"model": "moss_soundeffect_v2", "request": {{"text": "soft click", "seed": 123, "options": {{"duration_sec": 2}}}}}}, timeout=600)
rw.raise_for_status()
print("MOSS_WARM", round(time.time() - t0, 1), "s", json.dumps(gpu_stats()))
'''
            print(c.exec_code(session, start_moss)["stdout"].strip(), flush=True)

            for idx, (sid, prompt) in enumerate(need_sfx):
                sfx_code = f'''
t0 = time.time()
r = requests.post(BASE + "/v1/tasks/run", json={{"model": "moss_soundeffect_v2", "request": {{"text": {json.dumps(prompt)}, "seed": {300 + idx}, "options": {{"duration_sec": 3}}}}}}, timeout=600)
r.raise_for_status()
raw = base64.b64decode(r.json()["audio"])
out_p = f"{{OUT_ROOT}}/sfx/{sid}.wav"
open(out_p, "wb").write(raw)
wall = round(time.time() - t0, 2)
st = gpu_stats()
print("SFX_DONE", json.dumps({{"id": "{sid}", "wall_s": wall, "bytes": len(raw), **st}}))
'''
                r = c.exec_code(session, sfx_code)
                line = [l for l in r["stdout"].splitlines() if l.startswith("SFX_DONE ")][-1]
                info = json.loads(line.split(" ", 1)[1])
                b = c.download_file(rt_name, f"content/ep05_out/sfx/{sid}.wav", sfx_dir / f"{sid}.wav")
                metrics["jobs"].append({"stage": "sfx", **info})
                save_metrics()
                print(f"  {sid}: 3s sfx in {info['wall_s']}s -> downloaded {b//1024} KB", flush=True)

            c.exec_code(session, "stop_srv()")

        save_metrics()
        print(f"Saved metrics to {metrics_path}", flush=True)

    finally:
        if session:
            try:
                c.call("delete_session", {"name": session})
            except Exception as e:
                print(f"delete_session warn: {e}", flush=True)
        if not a.keep_runtime and created_rt and rt_name == "runtimes/ep05-audio":
            try:
                c.call("delete_runtime", {"name": rt_name, "allowMissing": True})
                print(f"Deleted Colab runtime: {rt_name}", flush=True)
            except Exception as e:
                print(f"delete_runtime warn: {e}", flush=True)


if __name__ == "__main__":
    main()
