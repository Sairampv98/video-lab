"""Materials on model pieces (tools/materials.py) and the ComfyUI client (tools/comfy.py) against a stand-in ComfyUI.

Run: <venv python> -m unittest tests.test_materials
"""
import io, json, os, sys, tempfile, threading, unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'tools')); sys.path.insert(0, str(HERE))
import materials as M  # noqa: E402
import comfy as C  # noqa: E402
import layers as LY  # noqa: E402
from test_layers import skinned_glb, clothed, base  # noqa: E402


def png(colour, size=16):
    b = io.BytesIO(); Image.new('RGB', (size, size), colour).save(b, 'PNG'); return b.getvalue()


class FakeComfy(BaseHTTPRequestHandler):
    queued = []

    def log_message(self, *a):
        pass

    def send(self, obj, ctype='application/json'):
        data = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
        self.send_response(200); self.send_header('Content-Type', ctype); self.end_headers(); self.wfile.write(data)

    def do_GET(self):
        if self.path == '/system_stats':
            return self.send({'system': {'comfyui_version': '0.49.1'}, 'devices': [{'name': 'cuda:0 Fake RTX', 'type': 'cuda', 'vram_total': 8 * 2**30}]})
        if self.path == '/object_info':
            return self.send({'KSampler': {}, 'SaveImage': {}, 'StableMaterialsGeneratePBRText': {}})
        if self.path.startswith('/models/'):
            return self.send(['comfy_tatami_basecolor.safetensors'] if self.path.endswith('loras') else [])
        if self.path.startswith('/history/'):
            pid = self.path.rsplit('/', 1)[1]
            outs = {'9': {'images': [{'filename': 'mat_basecolor_00001_.png', 'subfolder': '', 'type': 'output'}]},
                    '10': {'images': [{'filename': 'ComfyUI_00002_.png', 'subfolder': '', 'type': 'output'}]},
                    '11': {'images': [{'filename': 'preview.png', 'subfolder': '', 'type': 'temp'}]}}
            return self.send({pid: {'status': {'status_str': 'success', 'completed': True}, 'outputs': outs}})
        if self.path.startswith('/view'):
            return self.send(png((180, 60, 20)) if 'basecolor' in self.path else png((128, 128, 255)), 'image/png')
        self.send_response(404); self.end_headers()

    def do_POST(self):
        n = int(self.headers.get('Content-Length', 0)); body = self.rfile.read(n)
        if self.path == '/upload/image':
            return self.send({'name': 'studio_up.png'})
        if self.path == '/prompt':
            FakeComfy.queued.append(json.loads(body))
            return self.send({'prompt_id': 'p123', 'node_errors': {}})


class T(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.srv = ThreadingHTTPServer(('127.0.0.1', 0), FakeComfy)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        os.environ['COMFYUI_URL'] = f'http://127.0.0.1:{self.srv.server_address[1]}'
        self.wf = self.d / 'wf'; self.wf.mkdir()
        C.WF = self.wf
        (self.wf / 'sm.json').write_text(json.dumps({'name': 'StableMaterials', 'needs': {'nodes': ['StableMaterials']}}))
        (self.wf / 'tat.json').write_text(json.dumps({'name': 'Tatami', 'needs': {'models': {'loras': ['comfy_tatami_'], 'diffusion_models': ['qwen_image_edit']}}}))
        api = {'3': {'class_type': 'KSampler', 'inputs': {'seed': 5, 'steps': 4}},
               '6': {'class_type': 'CLIPTextEncode', 'inputs': {'text': 'a material: {{prompt}}'}},
               '7': {'class_type': 'LoadImage', 'inputs': {'image': '{{image}}'}},
               '9': {'class_type': 'SaveImage', 'inputs': {'filename_prefix': 'mat_basecolor'}},
               '10': {'class_type': 'SaveImage', 'inputs': {'filename_prefix': 'x'}, '_meta': {'title': 'Save normal'}}}
        (self.wf / 'sm.api.json').write_text(json.dumps(api))

    def tearDown(self):
        self.srv.shutdown(); self.srv.server_close(); os.environ.pop('COMFYUI_URL', None)

    def test_status_says_what_is_missing(self):
        st = C.status()
        self.assertTrue(st['running']); self.assertEqual(st['devices'][0]['type'], 'cuda')
        w = {x['id']: x for x in st['workflows']}
        self.assertTrue(w['sm']['ready'])
        self.assertFalse(w['tat']['ready'])
        self.assertTrue(any('tat.api.json' in m for m in w['tat']['missing']))
        self.assertTrue(any('diffusion_models/qwen_image_edit' in m for m in w['tat']['missing']))

    def test_run_fills_the_graph_and_names_the_maps(self):
        (self.d / 'pic.png').write_bytes(png((10, 10, 10)))
        maps = C.run('sm', prompt='old red leather', image=str(self.d / 'pic.png'), seed=42, out=self.d / 'maps', log=lambda *_: None)
        sent = FakeComfy.queued[-1]['prompt']
        self.assertEqual(sent['6']['inputs']['text'], 'a material: old red leather')
        self.assertEqual(sent['7']['inputs']['image'], 'studio_up.png')
        self.assertEqual(sent['3']['inputs']['seed'], 42)
        self.assertEqual(sorted(maps), ['basecolor', 'normal'])
        self.assertFalse((self.d / 'maps' / 'preview.png').exists())

    def test_a_normal_workflow_file_is_refused(self):
        (self.wf / 'sm.api.json').write_text(json.dumps({'nodes': [], 'links': []}))
        with self.assertRaises(SystemExit):
            C.run('sm', prompt='x', out=self.d / 'm', log=lambda *_: None)

    def test_maps_on_the_clothes_of_a_layered_model(self):
        skinned_glb(self.d / 'c.glb', [('body', *clothed())]); skinned_glb(self.d / 'b.glb', [('body', *base())])
        LY.split(self.d / 'c.glb', self.d / 'l.glb', base=self.d / 'b.glb')
        mdir = self.d / 'leather'; mdir.mkdir()
        (mdir / 'Leather_Color.png').write_bytes(png((120, 70, 30)))
        (mdir / 'Leather_NormalGL.png').write_bytes(png((128, 128, 255)))
        (mdir / 'Leather_Roughness.png').write_bytes(png((150, 150, 150)))
        out = self.d / 'cache'
        reps = M.dress(self.d / 'l.glb', {'clothes': {'from': 'maps', 'folder': str(mdir), 'tile': 0.25}}, self.d, out, log=lambda *_: None)
        self.assertEqual(reps[0]['maps'], ['basecolor', 'normal', 'roughness'])
        doc, binc = LY.read_glb(self.d / 'l.glb')
        cl = next(m for m in doc['meshes'] if m['name'] == 'clothes')['primitives'][0]
        self.assertIn('TEXCOORD_0', cl['attributes'])
        mat = doc['materials'][cl['material']]
        self.assertIn('baseColorTexture', mat['pbrMetallicRoughness']); self.assertIn('normalTexture', mat)
        self.assertIn('metallicRoughnessTexture', mat['pbrMetallicRoughness'])
        body = next(m for m in doc['meshes'] if m['name'] == 'body')['primitives'][0]
        self.assertNotIn('TEXCOORD_0', body['attributes'])
        uv = LY.acc_read(doc, binc, cl['attributes']['TEXCOORD_0'])
        self.assertGreater(np.ptp(uv[:, 1]), 2.0, 'a tile every 0.25 m over a 0.7 m band')
        # the second run makes nothing again: the maps are kept by setting
        self.assertEqual(len([p for p in out.iterdir() if p.is_dir()]), 1)
        M.dress(self.d / 'l.glb', {'clothes': {'from': 'maps', 'folder': str(mdir), 'tile': 0.25}}, self.d, out, log=lambda *_: None)
        self.assertEqual(len([p for p in out.iterdir() if p.is_dir()]), 1)

    def test_a_missing_piece_is_named(self):
        skinned_glb(self.d / 'c.glb', [('body', *clothed())])
        with self.assertRaises(SystemExit) as e:
            M.apply(self.d / 'c.glb', 'hair', {'basecolor': self.d / 'x.png'}, self.d / 'o.glb')
        self.assertIn('body', str(e.exception))


if __name__ == '__main__':
    unittest.main()
