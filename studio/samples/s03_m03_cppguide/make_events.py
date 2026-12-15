"""Write film/events.hpp (event times in seconds + frame count) from this sample's timeline.json, for the C++ film."""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
tl = json.loads((HERE / 'timeline.json').read_text(encoding='utf-8'))
lines = ['#pragma once', f"const int FRAMES = {tl['frames']};"] + [f"const double E_{k.upper()} = {v:.3f};" for k, v in tl['events'].items()]
(HERE / 'film' / 'events.hpp').write_text('\n'.join(lines) + '\n', encoding='utf-8')
print('events.hpp', len(lines) - 2, 'events', tl['frames'], 'frames')
