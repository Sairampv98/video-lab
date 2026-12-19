import { loadSceneBundle, injectBaseCss, el, seg, uiEase, mix, PAL } from '../common/kit.js';

injectBaseCss({ transparent: true });
const stage = document.getElementById('stage');
let bundle, panel, opBanner, headVal, rows = {}, chainStr;

const TRACK_ROWS = [
  { addr: 'Track 0', name: 'Mail', col: '#D97706' },
  { addr: 'Track 2', name: 'Sleeper', col: '#3B82F6' },
  { addr: 'Track 5', name: 'Dining', col: '#2EC4B6' },
  { addr: 'Track 9', name: 'Guard', col: '#8B5CF6' },
];

window.studioReady = (async () => {
  bundle = await loadSceneBundle('e05-11');
  panel = el('div', { className: 'glass-card', style: { position: 'absolute', left: '1190px', top: '54px', width: '666px', height: '972px', padding: '32px', display: 'flex', flexDirection: 'column', gap: '20px', background: 'rgba(255, 251, 242, 0.96)' } }, stage);

  el('div', { html: `<div style="font:700 18px Inter;color:${PAL.low};letter-spacing:.08em">WORKED TRACE · SIDE BY SIDE</div><div style="font:800 36px Fraunces;margin-top:4px">Memory Address Table</div>` }, panel);

  opBanner = el('div', { className: 'mono', style: { padding: '16px 20px', borderRadius: '14px', background: '#1B1F2A', color: '#FFD166', font: '700 24px JetBrains Mono' }, text: '# empty list' }, panel);

  const headBox = el('div', { style: { display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '16px 22px', borderRadius: '14px', background: '#DCFCE7', border: '2.5px solid #16A34A' } }, panel);
  el('div', { style: { font: '800 26px Inter', color: '#166534' }, text: 'HEAD POINTER' }, headBox);
  headVal = el('div', { className: 'mono', style: { font: '800 30px JetBrains Mono', color: '#166534' }, text: 'NULL' }, headBox);

  const tbl = el('div', { style: { border: `2.5px solid ${PAL.ink}`, borderRadius: '16px', overflow: 'hidden', background: '#FFFFFF' } }, panel);
  const hdr = el('div', { style: { display: 'grid', gridTemplateColumns: '140px 1fr 165px', padding: '14px 18px', background: '#EDE6D8', font: '800 20px Inter', borderBottom: `2px solid ${PAL.ink}` },
    html: '<span>ADDR</span><span>VALUE</span><span>NEXT</span>' }, tbl);

  TRACK_ROWS.forEach((tr) => {
    const r = el('div', { style: { display: 'grid', gridTemplateColumns: '140px 1fr 165px', padding: '20px 18px', borderBottom: '1.5px solid #E2E8F0', alignItems: 'center', opacity: 0.35 } }, tbl);
    const cAddr = el('div', { className: 'mono', style: { font: '700 22px JetBrains Mono', color: PAL.ink2 }, text: tr.addr }, r);
    const cVal = el('div', { style: { font: '800 26px Inter', color: PAL.ink }, text: '—' }, r);
    const cNext = el('div', { className: 'mono', style: { font: '700 22px JetBrains Mono', color: PAL.low }, text: '—' }, r);
    rows[tr.addr] = { r, cAddr, cVal, cNext, col: tr.col, name: tr.name };
  });

  chainStr = el('div', { className: 'mono', style: { marginTop: 'auto', padding: '18px 20px', borderRadius: '14px', background: '#EFF6FF', border: '2px solid #3B82F6', font: '700 22px JetBrains Mono', color: '#1E3A8A', lineHeight: 1.4 }, text: 'Order: (empty)' }, panel);
  return true;
})();

function setRow(addr, active, val, nxt, highlightBg = 'transparent') {
  const row = rows[addr];
  row.r.style.opacity = active ? 1 : 0.28;
  row.r.style.background = highlightBg;
  row.cVal.textContent = active ? val : '(free)';
  row.cVal.style.color = active ? row.col : PAL.ink2;
  row.cNext.textContent = active ? nxt : '—';
  row.cNext.style.color = nxt === 'NULL' ? PAL.high : PAL.low;
}

window.studio = { duration: 69.1, fps: 30, seek(rawT) {
  const t = rawT - (bundle?.head || 0);
  panel.style.opacity = uiEase(seg(t, 0.0, 0.6));

  let op = '# empty list', head = 'NULL', order = 'Order: (empty)';
  let s0 = [false, '—', '—', 'transparent'];
  let s2 = [false, '—', '—', 'transparent'];
  let s5 = [false, '—', '—', 'transparent'];
  let s9 = [false, '—', '—', 'transparent'];

  if (t >= 11.1 && t < 17.7) {
    op = "1. prepend('Guard')  @ Track 9";
    head = t >= 14.5 ? 'Track 9' : 'NULL';
    s9 = [true, 'Guard', t >= 13.5 ? 'NULL' : '?', '#F0FDF4'];
    order = 'Order: Guard -> NULL';
  } else if (t >= 17.7 && t < 24.5) {
    op = "2. prepend('Sleeper') @ Track 2";
    head = t >= 22.0 ? 'Track 2' : 'Track 9';
    s9 = [true, 'Guard', 'NULL', 'transparent'];
    s2 = [true, 'Sleeper', t >= 20.2 ? 'Track 9' : '?', '#EFF6FF'];
    order = 'Order: Sleeper -> Guard -> NULL';
  } else if (t >= 24.5 && t < 34.2) {
    op = "3. prepend('Mail')   @ Track 0";
    head = t >= 29.5 ? 'Track 0' : 'Track 2';
    s9 = [true, 'Guard', 'NULL', 'transparent'];
    s2 = [true, 'Sleeper', 'Track 9', 'transparent'];
    s0 = [true, 'Mail', t >= 27.1 ? 'Track 2' : '?', '#FEF3C7'];
    order = 'Order: Mail -> Sleeper -> Guard -> NULL';
  } else if (t >= 34.2 && t < 47.9) {
    op = "4. insert_after(Mail, 'Dining') @ 5";
    head = 'Track 0';
    s9 = [true, 'Guard', 'NULL', 'transparent'];
    s2 = [true, 'Sleeper', 'Track 9', 'transparent'];
    s5 = [true, 'Dining', t >= 38.6 ? 'Track 2' : '?', t >= 34.4 && t < 42.1 ? '#CCFBF1' : 'transparent'];
    s0 = [true, 'Mail', t >= 42.1 ? 'Track 5' : 'Track 2', t >= 42.1 ? '#FEF3C7' : 'transparent'];
    order = t >= 42.1 ? 'Mail -> Dining -> Sleeper -> Guard' : 'Mail -> Sleeper -> Guard';
  } else if (t >= 47.9) {
    op = "5. delete('Sleeper')  @ Track 2";
    head = 'Track 0';
    s9 = [true, 'Guard', 'NULL', 'transparent'];
    s0 = [true, 'Mail', 'Track 5', (t >= 49.8 && t < 51.8) ? '#DCFCE7' : 'transparent'];
    s5 = [true, 'Dining', t >= 56.6 ? 'Track 9' : 'Track 2', (t >= 51.8 && t < 59.5) ? '#CCFBF1' : 'transparent'];
    const alive = t < 62.5;
    s2 = [alive, 'Sleeper (dropped)', 'Track 9', alive && t >= 54.0 ? '#FEE2E2' : 'transparent'];
    order = t >= 56.6 ? 'Order: Mail -> Dining -> Guard -> NULL' : 'Order: Mail -> Dining -> Sleeper -> Guard';
  }

  opBanner.textContent = op;
  headVal.textContent = head;
  headVal.style.color = head === 'NULL' ? PAL.high : '#166534';
  setRow('Track 0', ...s0);
  setRow('Track 2', ...s2);
  setRow('Track 5', ...s5);
  setRow('Track 9', ...s9);
  chainStr.textContent = order;
} };
