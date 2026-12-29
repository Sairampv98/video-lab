"""Runs every GNM test of the research, after setup_gnm.py, and prints the numbers of REPORT.md again:

    python run_all.py [--dir FOLDER] [--quick]

--quick leaves out the large landmark finder and the fitter (about 7 GB of memory and 5 minutes).
Writes FOLDER/out (pictures), FOLDER/set (the made-up test heads with their right answers) and FOLDER/res (the numbers as json).
The network is shut for every test, so each one shows that it works from the local files alone. Standard library only."""
import argparse, json, os, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
S = HERE / 'scripts'


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--dir', default=str(Path.home() / 'video-lab-gnm-research'))
    a.add_argument('--quick', action='store_true')
    o = a.parse_args()
    d = Path(o.dir).expanduser().resolve()
    cfg = json.loads((d / 'gnm_research.json').read_text())
    py, M, GNM = cfg['python'], cfg['models'], cfg['gnm']
    out, st, res = d / 'out', d / 'set', d / 'res'
    for p in (out, st, res):
        p.mkdir(exist_ok=True)
    env = {**os.environ, 'PYTHONPATH': GNM, 'TF_CPP_MIN_LOG_LEVEL': '3', 'HTTPS_PROXY': 'http://127.0.0.1:9', 'HTTP_PROXY': 'http://127.0.0.1:9',
           'HF_HUB_OFFLINE': '1'}
    one = 'h0_neutral_y0,h0_neutral_y30,h0_neutral_y60,h4_snarl_y0,h4_snarl_y30,h4_snarl_y60'
    steps = [('shape models: made-up heads and named OpenXR expressions', ['test_shapes.py', S, M, out]),
             ('body model: made-up bodies', ['test_body.py', S, M, out]),
             ('expression sampler: 20 named classes', ['test_sampler.py', S, M, GNM, out]),
             ('made-up test heads with right answers (24 pictures)', ['gen_set.py', S, M, GNM, st]),
             ('small landmark finder, with its own face search', ['run_glr.py', M, st, 'small']),
             ('small landmark finder, one pass each', ['run_glr_one.py', M, st, 'small', one]),
             ('large landmark finder, one pass each', ['run_glr_one.py', M, st, 'large', one]),
             ('mesh guesser (GMR)', ['run_gmr.py', S, M, st]),
             ('fitter, 3 pictures, the right camera', ['run_fit.py', S, M, st, 'h1_happy_y0,h4_snarl_y30,h6_corners_down_y60', out, '2.5']),
             ('expression mapper (383 to 68 OpenXR)', ['run_mapper.py', S, M, GNM]),
             ('body posing with and without the twist rig', ['run_body_pose.py', S, M, out]),
             ('wrist twist close-up', ['run_twist.py', S, M, out])]
    failed = []
    for what, cmd in steps:
        if o.quick and ('large' in what or 'fitter' in what):
            continue
        print(f'\n== {what}', flush=True)
        t = time.time()
        r = subprocess.run([py, str(S / cmd[0]), *map(str, cmd[1:])], env=env, cwd=d, capture_output=True, text=True, encoding='utf-8', errors='replace')
        keep = [x for x in r.stdout.splitlines() if not x.startswith(('WARNING', 'INFO', '{\'name'))]
        print('\n'.join(keep[-12:]))
        print(f'   {time.time() - t:.0f} s, exit {r.returncode}')
        if r.returncode:
            failed.append(what)
            print(r.stderr[-1500:])
    print('\nALL TESTS RAN' if not failed else f'\nFAILED: {failed}')
    print(f'pictures: {out}\nnumbers:  {res}')
    sys.exit(len(failed))


if __name__ == '__main__':
    main()
