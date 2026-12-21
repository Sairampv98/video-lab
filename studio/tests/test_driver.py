"""The LLM driver (tools/driver.py): the same actions, briefs and log from a CLI and from the app's loop, with stand-in
LLMs (no network, no keys).

Run: <venv python> -m unittest tests.test_driver
"""
import json, os, shutil, sys, tempfile, threading, unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace as NS

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools')); sys.path.insert(0, str(HERE))
import driver as DR  # noqa: E402
from test_review import make_job  # noqa: E402

PLAN = [('run', {}), ('approve', {'stage': 'model'}), ('note', {'stage': 'clip', 'text': 'too dark; lift it'}),
        ('approve', {'stage': 'clip'}), ('run', {}), ('done', {'summary': 'all stages through'})]


class ScriptedDriver:
    """a stand-in LLM that answers each brief with the next planned action"""

    def __init__(self, plan):
        self.plan, self.briefs, self.got = list(plan), [], []

    def user(self, text, image=None):
        self.briefs.append((text, image))

    def next(self, system):
        assert 'Driving video-lab' in system
        name, inp = self.plan.pop(0)
        return [(f'c{len(self.plan)}', name, inp)], ''

    def results(self, done):
        self.got += done


def actions(out):
    return [(r['action'], r['args']) for r in map(json.loads, (out / 'driver' / 'log.jsonl').read_text().splitlines())]


def states(out):
    st = json.loads((out / 'pipeline_status.json').read_text())['stages']
    return {k: (v.get('state'), (v.get('review') or {}).get('state')) for k, v in st.items()}


class T(unittest.TestCase):
    def test_cli_and_app_behave_the_same(self):
        with tempfile.TemporaryDirectory() as d1, tempfile.TemporaryDirectory() as d2:
            j1, o1 = make_job(d1)
            j2, o2 = make_job(d2)
            # a CLI agent: brief, then act, one command at a time
            b = DR.brief(j1)
            self.assertIn('nothing is waiting', b['next'])
            for name, inp in PLAN:
                DR.act(j1, name, inp, who='cli:test')
                if name == 'run' and len(actions(o1)) == 1:
                    w = DR.brief(j1)['waiting']
                    self.assertEqual(w['id'], 'model')
                    self.assertTrue(w['sheet'].endswith('review/model/sheet.jpg'))
            # the app: its loop with a stand-in LLM giving the same answers
            drv = ScriptedDriver(PLAN)
            n = DR.auto(j2, steps=10, driver=drv, who='app:test', log=lambda *_: None)
            self.assertEqual(n, len(PLAN))
            self.assertEqual(actions(o1), actions(o2))
            self.assertEqual(states(o1), states(o2))
            self.assertTrue(drv.briefs[0][1] is None and drv.briefs[1][1].endswith('sheet.jpg'), 'the sheet goes with a stop')
            who = {json.loads(x)['who'] for x in (o2 / 'driver' / 'log.jsonl').read_text().splitlines()}
            self.assertEqual(who, {'app:test'})

    def test_set_changes_the_script_and_puts_back_a_bad_value(self):
        with tempfile.TemporaryDirectory() as d:
            job, out = make_job(d)
            src = HERE.parent / 'projects' / 'lion_and_rabbit' / 'script.json'
            shutil.copyfile(src, Path(d) / 'script.json')
            before = (Path(d) / 'script.json').read_text()
            go, res = DR.act(job, 'set', {'path': ['characters', 'id=shashaka'], 'key': 'height_m', 'value': '0.75'})
            self.assertTrue(go)
            s = json.loads((Path(d) / 'script.json').read_text())
            self.assertEqual(next(c for c in s['characters'] if c['id'] == 'shashaka')['height_m'], 0.75)
            self.assertEqual(len((Path(d) / 'script.json').read_text().splitlines()), len(before.splitlines()), 'layout kept')
            go, res = DR.act(job, 'set', {'path': ['characters', 'id=shashaka'], 'key': 'kind', 'value': '"dragon"'})
            self.assertIn('put back', res)
            self.assertEqual(next(c for c in json.loads((Path(d) / 'script.json').read_text())['characters']
                                  if c['id'] == 'shashaka')['kind'], 'biped')

    def test_ask_stops_and_leaves_the_question(self):
        with tempfile.TemporaryDirectory() as d:
            job, out = make_job(d)
            drv = ScriptedDriver([('ask', {'question': 'Which voice for the deer?'})])
            self.assertEqual(DR.auto(job, steps=5, driver=drv, who='app:test', log=lambda *_: None), 1)
            self.assertIn('Which voice for the deer?', (out / 'driver' / 'questions.md').read_text())

    def test_the_cli_command_line(self):
        with tempfile.TemporaryDirectory() as d:
            job, out = make_job(d)
            self.assertEqual(DR.main(['act', str(job), 'note', 'clip', 'too', 'dark']), 0)
            self.assertEqual(actions(out), [('note', {'stage': 'clip', 'text': 'too dark'})])
            self.assertEqual(DR.main(['act', str(job), 'set', '[]', 'x']), 2)

    def test_tools_are_strict_schemas(self):
        for t in DR.tool_defs():
            self.assertEqual(set(t['input_schema']['required']), set(t['input_schema']['properties']))
            self.assertFalse(t['input_schema']['additionalProperties'])


class Desk(unittest.TestCase):
    def test_the_desk_shows_the_driver(self):
        import review_desk as RD
        with tempfile.TemporaryDirectory() as d:
            job, out = make_job(d)
            DR.act(job, 'ask', {'question': 'Which take?'}, who='cli:test')
            os.environ.pop('LLM_PROVIDER', None)
            dd = RD.Desk(job).driver_data()
            self.assertFalse(dd['status']['ready'])
            self.assertEqual(dd['questions'], [q for q in dd['questions'] if 'Which take?' in q])
            self.assertEqual(dd['log'][0]['who'], 'cli:test')
            self.assertIn('Next:', dd['brief'])
            with self.assertRaises(ValueError):
                RD.Desk(job).driver_start(5)


class FakeChat(BaseHTTPRequestHandler):
    bodies = []

    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        FakeChat.bodies.append(body)
        call = {'id': 'x1', 'type': 'function', 'function': {'name': 'ask', 'arguments': json.dumps({'question': 'Is s07 right?'})}}
        data = json.dumps({'choices': [{'message': {'role': 'assistant', 'content': 'Checking.', 'tool_calls': [call]}}]}).encode()
        self.send_response(200); self.send_header('Content-Type', 'application/json'); self.end_headers(); self.wfile.write(data)


class Providers(unittest.TestCase):
    def test_openai_compatible_server(self):
        srv = ThreadingHTTPServer(('127.0.0.1', 0), FakeChat)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            with tempfile.TemporaryDirectory() as d:
                job, out = make_job(d)
                drv = DR.OpenAICompatibleDriver('local-vl', f'http://127.0.0.1:{srv.server_address[1]}/v1')
                DR.auto(job, steps=3, driver=drv, who='app:openai_compatible:local-vl', log=lambda *_: None)
                body = FakeChat.bodies[-1]
                self.assertEqual(body['messages'][0]['role'], 'system')
                self.assertEqual({t['function']['name'] for t in body['tools']}, set(DR.ACTIONS))
                self.assertEqual(actions(out), [('ask', {'question': 'Is s07 right?'})])
        finally:
            srv.shutdown(); srv.server_close()

    def test_anthropic_request_shape(self):
        seen = {}

        class Msgs:
            def create(self, **kw):
                seen.update(kw)
                return NS(stop_reason='tool_use', content=[NS(type='thinking', thinking=''), NS(type='text', text='Running.'),
                                                           NS(type='tool_use', id='t1', name='done', input={'summary': 'ok'})])
        client = NS(beta=NS(messages=Msgs()))
        drv = DR.AnthropicDriver.__new__(DR.AnthropicDriver)
        drv.client, drv.model, drv.messages = client, 'claude-opus-5-6', []
        with tempfile.TemporaryDirectory() as d:
            job, out = make_job(d)
            DR.auto(job, steps=2, driver=drv, who='app:anthropic:claude-opus-5-6', log=lambda *_: None)
        self.assertEqual(seen['model'], 'claude-opus-5-6')
        self.assertEqual(seen['tool_choice'], {'type': 'auto'})
        self.assertEqual(seen['fallbacks'], 'default')
        self.assertIn('server-side-fallback-2026-07-01', seen['betas'])
        self.assertTrue(all(t['strict'] for t in seen['tools']))
        self.assertEqual(drv.messages[1]['content'][0].type, 'thinking', 'the reply goes back whole')


if __name__ == '__main__':
    unittest.main()
