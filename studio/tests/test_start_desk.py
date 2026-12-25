"""Cloud batch 31 (R3): one file to double-click that opens the desk (start-video-lab.sh, Start video-lab.cmd,
tools/start_desk.py).

- On a machine where nothing was started before (no last project, no projects), start-video-lab.sh makes "my_first_video",
  remembers it and serves the desk; the address answers. Run again, it opens the same project and makes no other.
- When the project's steps need something the computer lacks (here Godot, pointed at nothing), it opens on the Set up page.
- The desk's first page offers "New video" as the first entry of its list; making one turns the desk to the new project
  (headless Chrome).
- Start video-lab.cmd keeps Windows line endings. On Windows all the tests here start that file instead of the shell file.

Run: <venv python> -m unittest tests.test_start_desk
"""
import json, os, re, subprocess as sp, sys, tempfile, time, unittest, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
REPO = STUDIO.parent
sys.path.insert(0, str(HERE))
from test_pages import have_browser  # noqa: E402


def start(tmp, *extra, **env):
    """the start file of this system in the background; (process, the address it printed, everything it printed)"""
    e = dict(os.environ, VIDEO_LAB_HOME=str(tmp / 'home'), VIDEO_LAB_PROJECTS=str(tmp / 'projects'), REVIEW_DESK_DRYRUN='1', **env)
    file = [str(REPO / 'Start video-lab.cmd')] if os.name == 'nt' else ['bash', str(REPO / 'start-video-lab.sh')]
    p = sp.Popen([*file, '--no-window', *extra], stdin=sp.DEVNULL, stdout=sp.PIPE, stderr=sp.STDOUT, text=True, env=e)
    lines = []
    t0 = time.time()
    while time.time() - t0 < 300:
        line = p.stdout.readline()
        if not line:
            break
        lines.append(line)
        m = re.search(r'(http://127\.0\.0\.1:\d+/\?k=\S+)', line)
        if m:
            return p, m[1], ''.join(lines)
    end(p)
    return p, None, ''.join(lines)


def end(p):
    if os.name == 'nt' and p.poll() is None:       # the .cmd file's Python is a program of its own, which kill() would leave running
        sp.run(['taskkill', '/PID', str(p.pid), '/T', '/F'], capture_output=True)
    p.kill()


def stop(p):
    if os.name == 'nt':
        end(p)
    else:
        p.terminate()
    try:
        p.wait(20)
    except sp.TimeoutExpired:
        p.kill()
    p.stdout.close()


class Start(unittest.TestCase):
    def test_from_nothing_and_again(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            p, url, log = start(t)
            try:
                self.assertIsNotNone(url, log)
                self.assertIn('START a new project', log)
                self.assertTrue((t / 'projects' / 'my_first_video' / 'job.json').exists())
                self.assertEqual((t / 'home' / 'last_project').read_text().strip(), str(t / 'projects' / 'my_first_video'))
                with urllib.request.urlopen(url, timeout=30) as r:
                    self.assertIn('New video', r.read().decode('utf-8'))
            finally:
                stop(p)
            p, url, log = start(t)
            stop(p)
            self.assertIsNotNone(url, log)
            self.assertNotIn('START a new project', log)
            self.assertEqual(sorted(x.name for x in (t / 'projects').iterdir()), ['my_first_video'])

    def test_the_cmd_file_keeps_windows_endings(self):
        b = (REPO / 'Start video-lab.cmd').read_bytes()
        self.assertEqual(b.count(b'\n'), b.count(b'\r\n'))
        self.assertIn(b'studio\\tools\\start_desk.py', b)


@unittest.skipUnless(have_browser(), 'needs Chrome, node and npm packages')
class FirstPage(unittest.TestCase):
    def test_set_up_first_when_something_is_missing_and_new_video(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            p, url, log = start(t, GODOT=str(t / 'nowhere' / 'godot'))
            try:
                self.assertIsNotNone(url, log)
                self.assertIn('page=setup', url)
                r = sp.run(['node', str(HERE / 'desk_start_page.mjs'), url, 'Rainy fox'], capture_output=True, text=True,
                           cwd=STUDIO, timeout=600)
            finally:
                stop(p)
            got = next((json.loads(x[5:]) for x in r.stdout.splitlines() if x.startswith('DESK ')), None)
            self.assertIsNotNone(got, r.stdout[-800:] + r.stderr[-800:])
            self.assertEqual(got['errors'], [])
            self.assertIn('Set up', got['opens_on'])
            self.assertIn('New video', got['first'])
            self.assertIn('Set up', got['on'])
            self.assertIn('rainy_fox', got['title_after'].lower().replace(' ', '_'))
            self.assertTrue((t / 'projects' / 'rainy_fox' / 'job.json').exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)
