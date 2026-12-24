"""Writes godot_on_colab.ipynb with colab_godot.py inside it, so only the project has to be uploaded.

    python -I studio/tools/colab_godot/make_notebook.py        # after every change to colab_godot.py
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def cell(kind, text, k):
    c = {'cell_type': kind, 'id': f'cell{k}', 'metadata': {}, 'source': text.splitlines(True)}
    return {**c, 'execution_count': None, 'outputs': []} if kind == 'code' else c


def notebook():
    cells = [
        ('markdown', """# Godot 4.8 renders on a Colab GPU

First: **Runtime > Change runtime type > T4 GPU > Save**. Then run the cells from top to bottom.

Work only in cells. Free Colab forbids web interfaces, tunnels and remote desktops, and ends the runtime for them.
Guide: `studio/guides/godot-on-colab.md` in video-lab."""),
        ('code', '!nvidia-smi'),
        ('code', '%%writefile /content/colab_godot.py\n' + (HERE / 'colab_godot.py').read_text(encoding='utf-8')),
        ('code', "import sys; sys.path.insert(0, '/content')\nimport colab_godot as cg\ncg.setup()"),
        ('markdown', 'Upload your Godot project as a zip with `project.godot` at its top level.'),
        ('code', "from google.colab import files\nfiles.upload_file('/content/project.zip')\ncg.unpack('/content/project.zip', '/content/project')"),
        ('markdown', "Render. `scene` may stay empty for the main scene. `user` is what the scene's script reads after `--`."),
        ('code', "said = cg.movie('/content/project', '/content/out.mp4', fps=24, res='1920x1080', scene='', user='')"),
        ('code', "files.download('/content/out.mp4')"),
        ('markdown', 'When everything is downloaded: **Runtime > Disconnect and delete runtime**.'),
    ]
    return {'nbformat': 4, 'nbformat_minor': 5,
            'metadata': {'accelerator': 'GPU', 'colab': {'provenance': [], 'gpuType': 'T4'},
                         'kernelspec': {'name': 'python3', 'display_name': 'Python 3'}},
            'cells': [cell(kind, text, k) for k, (kind, text) in enumerate(cells)]}


if __name__ == '__main__':
    (HERE / 'godot_on_colab.ipynb').write_text(json.dumps(notebook(), indent=1) + '\n', encoding='utf-8', newline='\n')
