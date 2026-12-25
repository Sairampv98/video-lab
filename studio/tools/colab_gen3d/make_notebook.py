"""Writes gen3d_on_colab.ipynb with all the scripts inside it, so only the pictures have to be uploaded.

    python -I studio/tools/colab_gen3d/make_notebook.py        # after every change to one of the scripts
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'colab_qwen'))
from make_notebook import RUN, cell  # noqa: E402  (the same cell that runs a long command and shows its log)

FILES = {n: HERE / n for n in ('setup.sh', 'setup2.sh', 'setup3.sh', 'cut_out.py', 'eight_bit.py', 'gen3d_t4.py', 'trellis2_t4.py', 'qwen2511.py', 'qwen21_t4.py', 'ideogram_t4.py')}
FILES |= {'trellis_cpu.py': HERE.parents[1] / 'gen3d/adapters/trellis_cpu.py', 'qwen_t4.py': HERE.parent / 'colab_qwen/qwen_t4.py', 'qwen_setup.sh': HERE.parent / 'colab_qwen/setup.sh'}
OLD, MID = ('triposr', 'zero123', 'era3d', 'hunyuan', 'hunyuan_mv', 'qwen_mv', 'qwen21_mv', 'ideogram_mv'), ('triposg', 'hi3dgen', 'hunyuan21')
FIRST, SECOND = ('triposr', 'zero123', 'era3d', 'hunyuan', 'hunyuan_mv', 'trellis', 'trellis8', 'zero123_3d', 'era3d_3d'), MID + ('trellis2',)
THIRD = ('qwen', 'qwen_mv', 'qwen_3d', 'qwen21', 'qwen21_mv', 'qwen21_3d', 'ideogram', 'ideogram_mv', 'ideogram_3d')


def notebook():
    inside = lambda n: f'%%writefile /content/{n}\n' + FILES[n].read_text(encoding='utf-8')
    run = lambda m: ('code', f"run('{'old/bin/python' if m in OLD else 'mid/bin/python' if m in MID else 'python3'} gen3d_t4.py {m}', '{m}.log')")
    cells = [('markdown', """# Generators that make a 3D person from pictures, on a free Colab T4

First: **Runtime > Change runtime type > T4 GPU > Save**. Then run the cells from top to bottom.

Results and licences: `studio/guides/gen3d-on-colab.md`. **This notebook is a test only.** The weights of Zero123++ are for non-commercial use, Hunyuan3D-2 is not
licensed in the EU, the United Kingdom and South Korea, and Era3D is AGPL-3.0, Ideogram 4.6 dev and Qwen-Image 2.1 are non-commercial.

Work only in cells. Free Colab forbids web interfaces, tunnels and remote desktops, and ends the runtime for them."""),
             ('code', '!nvidia-smi')] + [('code', inside(n)) for n in FILES] + [
             ('code', RUN), ('markdown', 'Code, two Python environments and 25 GB of weights.'), ('code', "run('bash setup.sh', 'setup.log')"),
             ('markdown', 'Pictures: zip the folder that `cut_out.py` wrote (WHO_front.png and so on) and upload the zip.'),
             ('code', "from google.colab import files\nfiles.upload_file('/content/in.zip')\n!mkdir -p /content/in && unzip -o -q /content/in.zip -d /content/in && ls /content/in"),
             ('markdown', 'The generators, one after the other. The last two of this part need the pictures of `zero123` and `era3d`.')]
    cells += [run(m) for m in FIRST]
    cells += [('markdown', 'Second part: TripoSG and Hi3DGen, and the 8-bit versions of Hunyuan3D-2.1 and TRELLIS.2. 30 GB of weights: delete `/content/weights/zero123plus` and `/content/weights/era3d` first when the disk gets full.'), ('code', "run('bash setup2.sh', 'setup2.log')")] + [run(m) for m in SECOND]
    cells += [('markdown', 'Third part: Qwen-Image-Edit 2511, Qwen-Image 2.1 and Ideogram 4.6 dev draw the sides and the back, then Hunyuan3D-2mv and TRELLIS build from them. 45 GB more: delete the weights of the parts before.'), ('code', "run('bash setup3.sh', 'setup3.log')")] + [run(m) for m in THIRD]
    cells += [('code', "!cd /content && zip -q -r out.zip out -x 'out/era3d_in/*' 'out/era3d_raw/*'\nfiles.download('/content/out.zip')"),
              ('markdown', 'On your computer: `score.py` measures the models. When everything is downloaded: **Runtime > Disconnect and delete runtime**.')]
    return {'nbformat': 4, 'nbformat_minor': 5, 'metadata': {'accelerator': 'GPU', 'colab': {'provenance': [], 'gpuType': 'T4'},
            'kernelspec': {'name': 'python3', 'display_name': 'Python 3'}}, 'cells': [cell(k, t, i) for i, (k, t) in enumerate(cells)]}


if __name__ == '__main__':
    (HERE / 'gen3d_on_colab.ipynb').write_text(json.dumps(notebook(), indent=1) + '\n', encoding='utf-8', newline='\n')
