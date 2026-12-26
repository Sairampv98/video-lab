"""The address of a Kaggle session is a key to it: no message of the tool may show it."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools/kaggle_gpu'))
import kaggle_live  # noqa: E402

TOKEN = 'x' * 30 + '..' + 'y' * 60
URL = f'https://host.example/k/1/{TOKEN}/proxy'


class Live(unittest.TestCase):
    def test_the_token_is_hidden(self):
        for text in (f'GET {URL}/api/kernels failed', f'Max retries exceeded with url: /k/1/{TOKEN}/proxy/api'):
            self.assertNotIn(TOKEN, kaggle_live.hide(text, URL))

    def test_an_error_on_the_way_is_hidden_too(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / 's.txt'; f.write_text(URL + '\n')
            with mock.patch.dict(os.environ, KAGGLE_SERVER=str(f)), mock.patch.object(kaggle_live, 'api', side_effect=OSError(f'no way to {URL}/api')):
                with self.assertRaises(SystemExit) as e: kaggle_live.main(['kernels'])
            self.assertNotIn(TOKEN, str(e.exception)); self.assertIn('OSError', str(e.exception))


if __name__ == '__main__': unittest.main()
