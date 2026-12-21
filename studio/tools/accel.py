"""Which accelerators this computer has, for the model generators (tools/gen3d.py) and anything else that can use one.

    python -I tools/accel.py                 what the system shows (no Python packages needed)
    python -I tools/accel.py --python PY     also what that Python's torch / onnxruntime can use

Two looks:
  1. The system: NVIDIA (nvidia-smi), AMD (rocm-smi, or the GPU's name), Intel GPUs, NPUs (Intel AI Boost, AMD Ryzen AI,
     Qualcomm Hexagon) and Apple silicon, from the operating system's own list of devices (lspci, Windows' video
     controllers and PnP devices, macOS's system profiler). Nothing to install.
  2. A Python with the generator installed: what torch can use (cuda for NVIDIA, cuda built for ROCm for AMD, xpu for
     Intel, mps for Apple, xla for a TPU, DirectML) and which onnxruntime providers it has (CUDA, ROCm, DirectML,
     OpenVINO for Intel GPUs and NPUs, QNN for Qualcomm NPUs, VitisAI for AMD NPUs, CoreML).
best() picks the device string a generator should be given, in this order: cuda, xpu, mps, directml, xla, npu, cpu.
"""
import json, os, platform, re, shutil, subprocess as sp, sys

PROBE = r'''
import json
r = {"torch": None, "devices": [], "onnx_providers": []}
try:
    import torch
    r["torch"] = torch.__version__
    if torch.cuda.is_available():
        hip = getattr(torch.version, "hip", None)
        for i in range(torch.cuda.device_count()):
            r["devices"].append({"device": "cuda", "index": i, "name": torch.cuda.get_device_name(i), "vendor": "amd" if hip else "nvidia",
                                 "memory_gb": round(torch.cuda.get_device_properties(i).total_memory / 2**30, 1)})
    if getattr(torch, "xpu", None) is not None and torch.xpu.is_available():
        for i in range(torch.xpu.device_count()):
            r["devices"].append({"device": "xpu", "index": i, "name": torch.xpu.get_device_name(i), "vendor": "intel"})
    if getattr(torch.backends, "mps", None) is not None and torch.backends.mps.is_available():
        r["devices"].append({"device": "mps", "index": 0, "name": "Apple GPU", "vendor": "apple"})
except Exception as e:
    r["torch_error"] = str(e)[:200]
try:
    import torch_directml
    for i in range(torch_directml.device_count()):
        r["devices"].append({"device": "directml", "index": i, "name": torch_directml.device_name(i), "vendor": "directml"})
except Exception:
    pass
try:
    import torch_xla.core.xla_model as xm
    r["devices"].append({"device": "xla", "index": 0, "name": str(xm.xla_device()), "vendor": "tpu"})
except Exception:
    pass
try:
    import onnxruntime as ort
    r["onnx_providers"] = ort.get_available_providers()
except Exception:
    pass
print("ACCEL " + json.dumps(r))
'''

NPU_WORDS = ('ai boost', 'npu', 'neural', 'ryzen ai', 'ipu', 'hexagon', 'vpu')


def run(cmd, timeout=20):
    try:
        r = sp.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.stdout if r.returncode == 0 else ''
    except (OSError, sp.TimeoutExpired):
        return ''


def vendor_of(name):
    n = name.lower()
    if 'nvidia' in n or 'geforce' in n or 'quadro' in n or 'rtx' in n:
        return 'nvidia'
    if 'amd' in n or 'radeon' in n or 'ati ' in n:
        return 'amd'
    if 'intel' in n or ' arc' in n or 'iris' in n:
        return 'intel'
    if 'apple' in n:
        return 'apple'
    if 'qualcomm' in n or 'adreno' in n:
        return 'qualcomm'
    return 'other'


def system():
    """[{kind: gpu|npu, vendor, name, memory_gb?}] from the operating system"""
    found = []
    out = run(['nvidia-smi', '--query-gpu=name,memory.total', '--format=csv,noheader,nounits']) if shutil.which('nvidia-smi') else ''
    for line in out.splitlines():
        name, _, mem = line.partition(',')
        found.append({'kind': 'gpu', 'vendor': 'nvidia', 'name': name.strip(), 'memory_gb': round(float(mem or 0) / 1024, 1),
                      'driver_tool': 'nvidia-smi'})
    sysname = platform.system()
    names = []
    if sysname == 'Linux' and shutil.which('lspci'):
        for line in run(['lspci']).splitlines():
            if re.search(r'VGA|3D controller|Display|Processing accelerators|System peripheral.*(Neural|NPU)', line, re.I):
                names.append(line.split(': ', 1)[-1])
    elif sysname == 'Windows':
        ps = 'powershell'
        out = run([ps, '-NoProfile', '-Command', 'Get-CimInstance Win32_VideoController | Select-Object -ExpandProperty Name'])
        names += [x.strip() for x in out.splitlines() if x.strip()]
        out = run([ps, '-NoProfile', '-Command',
                   "Get-PnpDevice -PresentOnly | Where-Object { $_.FriendlyName -match 'NPU|AI Boost|Neural|Ryzen AI|Hexagon|IPU' } | "
                   "Select-Object -ExpandProperty FriendlyName"])
        names += [x.strip() for x in out.splitlines() if x.strip()]
    elif sysname == 'Darwin':
        out = run(['system_profiler', 'SPDisplaysDataType', '-json'])
        try:
            for d in json.loads(out).get('SPDisplaysDataType', []):
                names.append(d.get('sppci_model') or d.get('_name', ''))
        except ValueError:
            pass
        if platform.machine() == 'arm64':
            names.append('Apple Neural Engine (NPU)')
    seen = {f['name'].lower() for f in found}
    for n in names:
        if not n or n.lower() in seen:
            continue
        seen.add(n.lower())
        kind = 'npu' if any(w in n.lower() for w in NPU_WORDS) else 'gpu'
        found.append({'kind': kind, 'vendor': vendor_of(n), 'name': n})
    if shutil.which('rocm-smi') and not any(f['vendor'] == 'amd' for f in found):
        found.append({'kind': 'gpu', 'vendor': 'amd', 'name': 'AMD GPU (rocm-smi)'})
    return found


def probe(python):
    """what a Python's torch and onnxruntime can use; None when that Python cannot be run"""
    out = run([python, '-c', PROBE], timeout=120)
    for line in out.splitlines():
        if line.startswith('ACCEL '):
            return json.loads(line[6:])
    return None


ORDER = ['cuda', 'xpu', 'mps', 'directml', 'xla', 'npu', 'cpu']
NPU_PROVIDERS = {'OpenVINOExecutionProvider': 'intel', 'QNNExecutionProvider': 'qualcomm', 'VitisAIExecutionProvider': 'amd'}


def best(info, allowed=None):
    """the device string for a generator: the first of ORDER that is available and that the generator takes"""
    have = {d['device'] for d in (info or {}).get('devices', [])}
    if any(p in NPU_PROVIDERS for p in (info or {}).get('onnx_providers', [])):
        have.add('npu')
    have.add('cpu')
    for d in ORDER:
        if d in have and (allowed is None or d in allowed):
            return d
    return 'cpu'


def report(python=None):
    r = {'system': system(), 'python': None}
    if python:
        r['python'] = probe(python)
        r['best'] = best(r['python'])
    return r


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--python', help='a Python with torch (the one the generators run in)')
    a = ap.parse_args(argv)
    print(json.dumps(report(a.python), indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
