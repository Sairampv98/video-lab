// AffectUI: Episode 1 "the code, line by line". AffectUI's self-contained CodeBlock (clean variant, MIT) shows the
// Python binary search with its built-in colorizer; we drive which line is highlighted and the variable panel.
// Determinism: seek(t) computes the trace step for time t and re-renders React synchronously with flushSync,
// so the DOM is final before the screenshot. Nothing in the page runs on its own clock.
import { createRoot } from 'react-dom/client';
import { flushSync } from 'react-dom';
import { CodeBlock } from '../../vendor/affectui/components/code-block-clean.tsx';
import { loadFonts } from '/tools/motion.js';

const CODE = `def binary_search(items, target):
    low, high = 0, len(items) - 1
    while low <= high:
        mid = low + (high - low) // 2
        if items[mid] == target:
            return mid
        if items[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return -1`;
const ITEMS = [3, 8, 12, 17, 21, 26, 30, 35, 41, 47, 52, 58, 63, 70, 77, 85];
// Run the real algorithm once and record (line, low, mid, high) at every line it executes.
function trace(target) {
  const out = []; let low = 0, high = ITEMS.length - 1, mid = null;
  out.push({ line: 2, low, high, mid });
  while (true) {
    out.push({ line: 3, low, high, mid }); if (!(low <= high)) break;
    mid = low + Math.floor((high - low) / 2); out.push({ line: 4, low, high, mid });
    out.push({ line: 5, low, high, mid }); if (ITEMS[mid] === target) { out.push({ line: 6, low, high, mid, done: true }); return out; }
    out.push({ line: 7, low, high, mid });
    if (ITEMS[mid] < target) { low = mid + 1; out.push({ line: 8, low, high, mid }); }
    else { out.push({ line: 9, low, high, mid }); high = mid - 1; out.push({ line: 10, low, high, mid }); }
  }
  out.push({ line: 11, low, high, mid }); return out;
}
const STEPS = trace(63), STEP_S = 0.42, START = 0.6;

function Var({ name, value, color }) {
  return <div style={{ display: 'flex', alignItems: 'baseline', gap: 18, margin: '0 0 18px' }}>
    <span style={{ font: '600 34px Inter', color: '#4A5262', width: 240 }}>{name}</span>
    <span className="tnum" style={{ font: '800 64px Inter', color }}>{value ?? '-'}</span></div>;
}
function Scene({ t }) {
  const k = Math.max(0, Math.min(STEPS.length - 1, Math.floor((t - START) / STEP_S)));
  const s = t < START ? null : STEPS[k];
  return <div style={{ position: 'absolute', inset: 0 }}>
    <div style={{ position: 'absolute', left: 120, top: 80, font: '800 60px Inter', letterSpacing: '-.02em' }}>The whole idea in eleven lines</div>
    <div style={{ position: 'absolute', left: 120, top: 200, width: 1040, fontSize: 30, zoom: 1.0 }} className="code-host">
      <CodeBlock code={CODE} language="python" filename="binary_search.py" showLineNumbers highlightLines={s ? [s.line] : []} copyable={false} />
    </div>
    <div style={{ position: 'absolute', left: 1280, top: 220 }}>
      <div style={{ font: '700 34px Inter', color: '#1B1F2A', marginBottom: 30 }}>looking for 63</div>
      <Var name="low" value={s?.low} color="#3B82F6" />
      <Var name="mid" value={s?.mid} color="#B07D10" />
      <Var name="high" value={s?.high} color="#EF4444" />
      <Var name="items[mid]" value={s && s.mid != null ? ITEMS[s.mid] : null} color="#1B1F2A" />
      <div style={{ font: '800 54px Inter', color: '#2EC4B6', opacity: s?.done ? 1 : 0 }}>found at index 12</div>
    </div>
  </div>;
}
const root = createRoot(document.getElementById('stage'));
const seek = (t) => flushSync(() => root.render(<Scene t={t} />));
seek(0);
window.studio = { duration: START + STEPS.length * STEP_S + 1.2, fps: 30, seek };
window.studioReady = loadFonts();
