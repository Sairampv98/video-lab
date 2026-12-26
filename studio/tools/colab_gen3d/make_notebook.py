"""Writes gen3d_on_colab.ipynb: python make_notebook.py. The scripts and pictures come with the zip that pack.py makes, so the notebook stays small."""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'colab_qwen'))
from make_notebook import cell  # noqa: E402

CELLS = [('markdown', """# Generators that make a 3D person from pictures, on a free Colab T4

First: **Runtime > Change runtime type > T4 GPU > Save**. Then run the cells from top to bottom. Guide, results and licences: `studio/guides/gen3d-on-colab.md`.

**This is a test.** Several of these models are not free for commercial use, see the table of licences in the guide, and choose accordingly.

Work only in cells. Free Colab forbids web interfaces, tunnels and remote desktops, and ends the runtime for them. Keep this tab open."""),
         ('code', '!nvidia-smi'),
         ('markdown', 'Choose the zip that `python pack.py PICTURES_DIR gen3d.zip` wrote on your computer.'),
         ('code', "import os, sys\nfrom google.colab import files\nos.chdir('/content')\nfiles.upload_file('/content/up.zip')\n!unzip -o -q up.zip && ls in | head -50\nsys.path.insert(0, '/content')\nimport pick\nprint(*pick.JOBS)"),
         ('markdown', "Name the generators you want. `pick.start()` without a name runs all of them, which takes longer than one free session."),
         ('code', "pick.start('triposr', 'triposg', 'trellis')"),
         ('markdown', 'Progress. The first number after a name is 0 when the step worked; the logs are in `/content/log/NAME.txt`. Stopping this cell does not stop the work.'),
         ('code', 'pick.watch()'),
         ('markdown', 'Download what is new, as often as you like. Run nothing else until the file has arrived.'),
         ('code', 'pick.send()'),
         ('markdown', 'When everything is downloaded: **Runtime > Disconnect and delete runtime**.')]

if __name__ == '__main__':
    nb = {'nbformat': 4, 'nbformat_minor': 5, 'metadata': {'accelerator': 'GPU', 'colab': {'provenance': [], 'gpuType': 'T4'}, 'kernelspec': {'name': 'python3', 'display_name': 'Python 3'}},
          'cells': [cell(k, t, i) for i, (k, t) in enumerate(CELLS)]}
    (HERE / 'gen3d_on_colab.ipynb').write_text(json.dumps(nb, indent=1) + '\n', encoding='utf-8', newline='\n')
