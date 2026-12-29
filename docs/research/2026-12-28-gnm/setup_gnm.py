"""Gets everything the GNM research needs, with one command:

    python setup_gnm.py [--dir FOLDER]        run it with Python 3.12 (video-lab's own: $PY on Linux after cloud.sh, py -3.12 on Windows)
    python run_all.py   [--dir FOLDER]        then this runs every test and writes the numbers and pictures

FOLDER defaults to ~/video-lab-gnm-research. Nothing goes into video-lab and nothing of video-lab's setup changes. Run it again after a
failure: what is there and has the right sha256 is not fetched twice. About 3.4 GB of models and 0.7 to 1.1 GB of packages to fetch,
about 12 GB on disk at the end (the fetched files are kept, so a second run needs no network). Standard library only.

Where each thing comes from (all licences allow passing the files on):
  models    SAI's GNNmodels.zip.001-004 in github.com/Sairampv98/video-lab-pictures releases part1 and part2: Google's GNM v4 models
            (gnm-v4, glr-v4, gmr-v4, gnm-expression-mapper-v4), Apache-2.0. Every file is checked against its sha256 below.
  packages  the release gnm-research-2026-12-28 of video-lab-pictures when it is there (gnm-research-wheels-<linux|windows>-cp312.zip.00N,
            parts of one zip of the wheels of requirements-gnm.txt), else the same pinned versions from PyPI.
  GNM code  gnm-69a73d4-src.zip from that release when it is there, else github.com/google/GNM at commit 69a73d4. Apache-2.0."""
import argparse, hashlib, json, os, platform, shutil, subprocess, sys, urllib.error, urllib.request, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = 'https://github.com/Sairampv98/video-lab-pictures/releases/download'
PARTS = [('part1', 'GNNmodels.zip.001', '1d6b351763d08bf3493a5838b66005834d353f75488cd65aa6e96f48840de088'),
         ('part1', 'GNNmodels.zip.002', 'bc286070289c4098db89ac6108c691c38e9297399ec41fc919db1531accc19ea'),
         ('part2', 'GNNmodels.zip.003', 'fa4119bd2e6ceceb1eef66d426f8dd683372e0b618af8b473d9aae4ac165b42e'),
         ('part2', 'GNNmodels.zip.004', '19315c3cbf0be518c4b8661ed03574cdd9578806cf8a593702530387f61c1991')]
TAG = 'gnm-research-2026-12-28'
COMMIT = '69a73d4e70c0daacdb2af9e71cc8e52260868781'
SRC = ('gnm-69a73d4-src.zip', 'fe5e6d5618a9ef3de8cf67f8b3c2260f9cedcd84f9d255cab98f787ddc58f80d')
WHEELS = {'linux': [('gnm-research-wheels-linux-cp312.zip.001', '4824fdfab96f77916082160f77d615993294e73def87ae7bc6b0f1cbfb987a95'),
                    ('gnm-research-wheels-linux-cp312.zip.002', 'e52562ff95e7a991b82e931941f403103eccd187dbc9f4ad0bd70d4782680be2'),
                    ('gnm-research-wheels-linux-cp312.zip.003', '563e21f9136fc311279cc7309c14150eb1a72ff0bca0edbb59f6380512ebc2ab')],
          'windows': [('gnm-research-wheels-windows-cp312.zip.001', '78e73174d310f5ae652dd6738df111b744b8380ff3e11bb4b1adacda3776514c'),
                      ('gnm-research-wheels-windows-cp312.zip.002', '616a8f694631226d86c1903b3e2bc5a0c7864190d5bf4316eb163f77937ca712')]}
MODELS = {'gnm_head.npz': '89bfb586614cf9baf7afbbe552877d6e96ea9d1877117fb8d01ebca0b0a2fc44',
          'gnm_openxr_head.npz': '92b12b276fa9612c529ff58ff68847691ba31ec3551f498f8f7e32a5dc544229',
          'gnm_body.npz': '262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353',
          'glr_head_small/model.tflite': '3bc19356b095dd4973e9781c771eb0838787f7dc5c3e1544b56c7670d01cb174',
          'glr_head_small/metadata.json': '6e3426d4e9d84eeef0fc6fd29b00ed01ce7ea57d7da85e729a00c16bf41102b2',
          'glr_head_large/model.tflite': '78a9d416fa61f290d0c1a22be8a60626e0b6ce4befab048b8f8ba0e5039459cc',
          'glr_head_large/metadata.json': '6e3426d4e9d84eeef0fc6fd29b00ed01ce7ea57d7da85e729a00c16bf41102b2',
          'gmr_head/model.tflite': '6ad55f8ce0404940b7ac1da758ec7a663f7b433de20f6d3146c41506ddf7e877',
          'gmr_head/metadata.json': '2f5a27643cbf29a6d534668f2228aa8b86e2d701e61c9c78d19225025dad15e8',
          'gnm-expression-mapper-v4/model.tflite': '3ad858ea7c74dc6f01af3a76f442717d99de555d19616254a2271d0b5df97ea1',
          'gnm-expression-mapper-v4/metadata.json': 'd331bceff88edda9d328d1fc5cb475f98cbacd958048ee989dd0df0cfb95f367'}


def say(x):
    print(f'GNM RESEARCH: {x}', flush=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def get(url, p, want=None, missing_ok=False):
    """the file at url as p, checked; None when missing_ok and the server says it is not there"""
    if p.exists() and (want is None or sha(p) == want):
        return p
    part = p.with_name(p.name + '.part')
    for attempt in range(4):
        say(f'fetching {url}')
        try:
            with urllib.request.urlopen(url, timeout=120) as r, open(part, 'wb') as f:
                shutil.copyfileobj(r, f, 1 << 22)
            part.replace(p)
            if want is None or sha(p) == want:
                return p
            say('  the sha256 differs, fetching again')
        except urllib.error.HTTPError as e:
            if e.code == 404 and missing_ok:
                return None
            say(f'  {e}')
        except OSError as e:
            say(f'  {e}')
    raise SystemExit(f'GNM RESEARCH: {url} could not be fetched whole')


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--dir', default=str(Path.home() / 'video-lab-gnm-research'))
    a.add_argument('--wheels', help='a folder of wheels to use instead of the release or PyPI (for another Python version)')
    o = a.parse_args()
    if sys.version_info[:2] != (3, 12) and not o.wheels:
        raise SystemExit(f'GNM RESEARCH: run this with Python 3.12 (this is {platform.python_version()}); the packages are pinned for 3.12')
    if platform.machine().lower() not in ('x86_64', 'amd64'):
        raise SystemExit('GNM RESEARCH: the packages are for 64-bit Intel or AMD computers only')
    d = Path(o.dir).expanduser().resolve(); dl = d / 'downloads'; dl.mkdir(parents=True, exist_ok=True)
    system = 'windows' if os.name == 'nt' else 'linux'

    # 1 a Python of its own with the pinned packages
    venv = d / 'venv'
    py = venv / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    if not py.exists():
        subprocess.run([sys.executable, '-m', 'venv', str(venv)], check=True)
    pip = [str(py), '-m', 'pip', 'install', '--quiet', '--disable-pip-version-check', '-r', str(HERE / 'requirements-gnm.txt')]
    wheels = Path(o.wheels) if o.wheels else d / f'wheels-{system}'
    if not o.wheels and not any(wheels.glob('*.whl')):
        first = get(f'{SITE}/{TAG}/{WHEELS[system][0][0]}', dl / WHEELS[system][0][0], WHEELS[system][0][1], missing_ok=True)
        if first:
            parts = [first] + [get(f'{SITE}/{TAG}/{n}', dl / n, s) for n, s in WHEELS[system][1:]]
            whole = dl / 'wheels.zip'
            with open(whole, 'wb') as out:
                for p in parts:
                    with open(p, 'rb') as f:
                        shutil.copyfileobj(f, out, 1 << 22)
            with zipfile.ZipFile(whole) as f:
                f.extractall(wheels)
            whole.unlink()
    if any(wheels.glob('*.whl')):
        say(f'installing the pinned packages from {wheels} (offline)')
        subprocess.run(pip + ['--no-index', '--find-links', str(wheels)], check=True)
    else:
        say(f'the release {TAG} has no package bundle yet: installing the same pinned versions from PyPI')
        subprocess.run(pip + ['--only-binary=:all:'], check=True)

    # 2 Google's GNM code at the tested commit
    if not (d / 'GNM' / 'gnm').is_dir():
        z = get(f'{SITE}/{TAG}/{SRC[0]}', dl / SRC[0], SRC[1], missing_ok=True)
        if z is None:
            z = get(f'https://github.com/google/GNM/archive/{COMMIT}.zip', dl / f'GNM-{COMMIT[:7]}.zip')
        with zipfile.ZipFile(z) as f:
            top = f.namelist()[0].split('/')[0]
            f.extractall(d / 'unpack')
        (d / 'unpack' / top).replace(d / 'GNM'); shutil.rmtree(d / 'unpack', ignore_errors=True)

    # 3 the models: the four parts joined and unpacked (they are Deflate64, so with scripts/unzip64.py in the new Python), every file checked
    m = d / 'models' / 'GNNmodels'
    if not all((m / k).exists() and sha(m / k) == v for k, v in MODELS.items()):
        parts = [get(f'{SITE}/{t}/{n}', dl / n, s) for t, n, s in PARTS]
        whole = dl / 'GNNmodels.zip'
        with open(whole, 'wb') as out:
            for p in parts:
                with open(p, 'rb') as f:
                    shutil.copyfileobj(f, out, 1 << 22)
        say('unpacking the models')
        subprocess.run([str(py), '-I', str(HERE / 'scripts' / 'unzip64.py'), str(whole), str(d / 'models')], check=True)
        whole.unlink()
        bad = [k for k, v in MODELS.items() if not (m / k).exists() or sha(m / k) != v]
        if bad:
            raise SystemExit(f'GNM RESEARCH: these model files are not the tested ones: {bad}')

    # 4 the check: every part loads from these files, with the network shut for it
    env = {**os.environ, 'PYTHONPATH': str(d / 'GNM'), 'TF_CPP_MIN_LOG_LEVEL': '3', 'HTTPS_PROXY': 'http://127.0.0.1:9', 'HTTP_PROXY': 'http://127.0.0.1:9'}
    check = ("import sys; from gnm.shape import gnm_numpy; from gnm.prediction.predictors import landmarks, gmr; "
             "from gnm import gnm_specs; from gnm.shape.conversion.openxr.pca_to_openxr import expression_mapper as em; M=sys.argv[1]; "
             "gnm_numpy.GNM.from_custom_file(M+'/gnm_body.npz'); landmarks.LandmarkModel.from_custom_dir(M+'/glr_head_small'); "
             "em.ExpressionMapper.from_path(M+'/gnm-expression-mapper-v4', gnm_version=gnm_specs.GNMMajorVersion.V4); print('every part loads')")
    subprocess.run([str(py), '-c', check, str(m)], check=True, env=env)
    (d / 'gnm_research.json').write_text(json.dumps({'python': str(py), 'gnm': str(d / 'GNM'), 'models': str(m)}, indent=1))
    say(f'READY in {d}\n  next: python "{HERE / "run_all.py"}" --dir "{d}"')


if __name__ == '__main__':
    main()
