"""Writes qwen_on_colab.ipynb with setup.sh and qwen_t4.py inside it, so only the jobs have to be uploaded.

    python -I studio/tools/colab_qwen/make_notebook.py        # after every change to setup.sh or qwen_t4.py
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN = """import os, subprocess, time
def run(command, log):
    \"\"\"Runs a long command and shows the new lines of its log, so that the cell stays busy and Colab does not end the runtime.\"\"\"
    p, seen = subprocess.Popen(f'cd /content; {command} > {log} 2>&1', shell=True), 0
    while True:
        done = p.poll() is not None
        text = open(f'/content/{log}', errors='replace').read()
        print(text[seen:], end='', flush=True); seen = len(text)
        if done:
            return print('ended with', p.returncode)
        time.sleep(3)
"""


def cell(kind, text, k):
    c = {'cell_type': kind, 'id': f'cell{k}', 'metadata': {}, 'source': text.splitlines(True)}
    return {**c, 'execution_count': None, 'outputs': []} if kind == 'code' else c


def notebook():
    inside = lambda f: f'%%writefile /content/{f}\n' + (HERE / f).read_text(encoding='utf-8')
    cells = [
        ('markdown', """# Character sheets and material maps with Qwen-Image-Edit 2509 on a free Colab T4

First: **Runtime > Change runtime type > T4 GPU > Save**. Then run the cells from top to bottom.

Work only in cells. Free Colab forbids web interfaces, tunnels and remote desktops, and ends the runtime for them.
Guide, with everything measured: `studio/guides/qwen-on-colab.md` in video-lab."""),
        ('code', '!nvidia-smi'),
        ('code', inside('setup.sh')),
        ('code', inside('qwen_t4.py')),
        ('code', RUN),
        ('markdown', 'Models and packages, 4 to 6 minutes. Add `maps` for the material maps too: `bash setup.sh maps`.'),
        ('code', "run('bash setup.sh', 'setup.log')"),
        ('markdown', """## A character sheet

`qwen_jobs.py make DIR2` made the folder `DIR2/qwen` on your computer. Zip what is in it (not the folder) and upload the zip."""),
        ('code', "from google.colab import files\nfiles.upload_file('/content/job.zip')\n!mkdir -p /content/job && unzip -o -q /content/job.zip -d /content/job && ls /content/job"),
        ('code', "run('python qwen_t4.py encode job/jobs.json job.pt', 'encode.log')"),
        ('code', "run('nk/bin/python qwen_t4.py draw job.pt out', 'draw.log')"),
        ('code', "!cd /content && zip -q -r out.zip out\nfiles.download('/content/out.zip')"),
        ('markdown', """## Material maps of a flat texture (needs `bash setup.sh maps`)

Upload square pictures of a surface seen from straight above into `/content/tex`."""),
        ('code', "!mkdir -p /content/tex\nfor name, data in files.upload().items(): open('/content/tex/' + name, 'wb').write(data)"),
        ('code', "run('nk/bin/python qwen_t4.py maps maps tex/*', 'maps.log')\n!cd /content && zip -q -r maps.zip maps\nfiles.download('/content/maps.zip')"),
        ('markdown', 'When everything is downloaded: **Runtime > Disconnect and delete runtime**.'),
    ]
    return {'nbformat': 4, 'nbformat_minor': 5,
            'metadata': {'accelerator': 'GPU', 'colab': {'provenance': [], 'gpuType': 'T4'},
                         'kernelspec': {'name': 'python3', 'display_name': 'Python 3'}},
            'cells': [cell(kind, text, k) for k, (kind, text) in enumerate(cells)]}


if __name__ == '__main__':
    (HERE / 'qwen_on_colab.ipynb').write_text(json.dumps(notebook(), indent=1) + '\n', encoding='utf-8', newline='\n')
