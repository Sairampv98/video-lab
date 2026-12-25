"""shotcut MCP server: stdio JSON-RPC handshake, tool list, call shapes and pure helpers (no Shotcut needed).

Live GUI tests of the MCP are run with `SHOTCUT_MCP_GUI=1 python -I tests/test_shotcut_mcp.py` on a machine that has
Shotcut installed; they open a tiny project, capture the window, save and close it.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
STUDIO = HERE.parent
SRV = STUDIO / 'tools' / 'mcp' / 'shotcut_mcp.py'


class McpClient:
    def __init__(self):
        self.p = subprocess.Popen([sys.executable, '-I', '-B', str(SRV)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, text=True, encoding='utf-8', bufsize=1)
        self.mid = 0

    def rpc(self, method, params=None):
        self.mid += 1
        msg = {'jsonrpc': '2.0', 'id': self.mid, 'method': method}
        if params is not None:
            msg['params'] = params
        self.p.stdin.write(json.dumps(msg) + '\n')
        self.p.stdin.flush()
        line = self.p.stdout.readline()
        if not line:
            raise RuntimeError('server closed: ' + (self.p.stderr.read() or '')[-400:])
        return json.loads(line)

    def notify(self, method, params=None):
        msg = {'jsonrpc': '2.0', 'method': method}
        if params is not None:
            msg['params'] = params
        self.p.stdin.write(json.dumps(msg) + '\n')
        self.p.stdin.flush()

    def call(self, name, args=None):
        return self.rpc('tools/call', {'name': name, 'arguments': args or {}})['result']

    def close(self):
        try:
            self.p.stdin.close()
        except Exception:
            pass
        try:
            self.p.wait(timeout=5)
        except Exception:
            self.p.kill()
        for stream in (self.p.stdout, self.p.stderr):
            try:
                stream.close()
            except Exception:
                pass


class Protocol(unittest.TestCase):
    def test_handshake_tools_list_and_ping(self):
        c = McpClient()
        try:
            init = c.rpc('initialize', {'protocolVersion': '2024-11-05', 'capabilities': {},
                                        'clientInfo': {'name': 'test', 'version': '0'}})
            self.assertEqual(init['result']['serverInfo']['name'], 'shotcut')
            self.assertEqual(init['result']['protocolVersion'], '2024-11-05')
            self.assertIn('tools', init['result']['capabilities'])
            c.notify('notifications/initialized')
            tl = c.rpc('tools/list')['result']['tools']
            self.assertEqual([t['name'] for t in tl],
                             ['shotcut_open', 'shotcut_windows', 'shotcut_status', 'shotcut_capture', 'shotcut_activate',
                              'shotcut_click', 'shotcut_drag', 'shotcut_keys', 'shotcut_save', 'shotcut_close'])
            for t in tl:
                self.assertEqual(t['inputSchema']['type'], 'object')
                self.assertTrue(t['description'])
            self.assertEqual(c.rpc('ping')['result'], {})
            self.assertEqual(c.rpc('nope/nope')['error']['code'], -32601)
        finally:
            c.close()

    @unittest.skipUnless(sys.platform == 'win32', 'lists real windows: Windows only')
    def test_call_shapes_and_unknown_tool(self):
        c = McpClient()
        try:
            c.rpc('initialize', {'protocolVersion': '2024-11-05'})
            r = c.call('not_a_tool')
            self.assertTrue(r['isError'])
            self.assertEqual(r['content'][0]['type'], 'text')
            w = c.call('shotcut_windows')
            self.assertFalse(w.get('isError'), w)
            payload = json.loads(w['content'][0]['text'])
            self.assertIsInstance(payload['windows'], list)
        finally:
            c.close()

    def test_helpers(self):
        sys.path.insert(0, str(STUDIO / 'tools' / 'mcp'))
        import shotcut_mcp as M
        info = M.title_info('D:/x/y.mlt - 1920x1080 30.00fps 2ch - Shotcut')
        self.assertEqual(info['project'], 'D:/x/y.mlt')
        self.assertEqual(info['profile'], '1920x1080 30.00fps 2ch')
        self.assertFalse(info['untitled'])
        un = M.title_info('Untitled - Automatic - Shotcut')
        self.assertTrue(un['untitled'])
        self.assertIsNone(un['project'])
        self.assertEqual(M._vk_for('ctrl'), [0x11])
        self.assertEqual(M._vk_for('space'), [0x20])
        self.assertEqual(M._vk_for('f11'), [0x7A])
        self.assertEqual(M._vk_for('enter'), [0x0D])
        if sys.platform == 'win32':      # a single letter goes through VkKeyScanW, a Windows call
            self.assertEqual(M._vk_for('s'), [0x53])


@unittest.skipUnless(os.environ.get('SHOTCUT_MCP_GUI'), 'set SHOTCUT_MCP_GUI=1 on a machine with Shotcut to run GUI tests')
class Live(unittest.TestCase):
    def test_open_capture_save_close(self):
        sys.path.insert(0, str(HERE))
        sys.path.insert(0, str(STUDIO / 'tools'))
        import synth_clips as synth
        import editor_bridge as B
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            clip = synth.make_clip(d / 'a.mp4', 'a', 2.0)
            doc = {'format': 'scenes.v1', 'fps': 30, 'scenes': [
                {'id': 's01', 'duration_s': 2.0, 'transition': {'type': 'cut', 'length_s': 0.0}}]}
            ed = B.build_from_join_finish(name='mcp', scenes_doc=doc, clips={'s01': {'path': clip, 'in_s': 0, 'dur_s': 2.0}},
                                          width=synth.W, height=synth.H)
            mlt = d / 'mcp.mlt'
            mlt.write_text(B.to_mlt(ed), encoding='utf-8')
            c = McpClient()
            try:
                c.rpc('initialize', {'protocolVersion': '2024-11-05'})
                self.assertFalse(json.loads(c.call('shotcut_close', {'force': True})['content'][0]['text'])['still_running'])
                opened = json.loads(c.call('shotcut_open', {'project': str(mlt)})['content'][0]['text'])
                self.assertIn('window', opened)
                st = json.loads(c.call('shotcut_status')['content'][0]['text'])
                self.assertTrue(st['running'])
                self.assertTrue(Path(st['project']).resolve() == mlt.resolve(), st)
                cap = c.call('shotcut_capture', {'path': str(d / 'shot.png'), 'max_width': 800})
                self.assertEqual([x['type'] for x in cap['content']], ['text', 'image'])
                self.assertTrue((d / 'shot.png').exists())
                saved = json.loads(c.call('shotcut_save', {'wait_s': 4})['content'][0]['text'])
                self.assertTrue(saved['file'] and saved['file']['bytes'] > 0)
                # the Shotcut-saved project still holds the embedded context and translates back
                parsed = B.from_mlt(mlt.read_text(encoding='utf-8'))
                self.assertIsNotNone(parsed['context'])
                res = B.compose_from_editor(parsed)
                self.assertEqual([s['id'] for s in res['scenes_doc']['scenes']], ['s01'])
                c.call('shotcut_close', {})
            finally:
                c.close()


if __name__ == '__main__':
    unittest.main(verbosity=2)