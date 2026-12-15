// Episode 1: the dictionary problem (binary search).
import { THREE, mat, group, box, cyl, text, arrow, named } from './common.mjs';

export function buildEp01() {
  const scene = new THREE.Scene();
  scene.name = 'EP01_BinarySearch';
  const ink = mat('Mat_Ink', 0x1e1e24);
  const paper = mat('Mat_Paper', 0xf7f1e3);

  // --- Dictionary: lies flat; the page block is split into two halves that can slide apart.
  const cover = mat('Mat_BookCover', 0x8c1c13, { roughness: 0.45 });
  const back = box('Book_Cover_Back', 2.2, 0.06, 2.9, cover); back.position.y = 0.03;
  const front = box('Book_Cover_Front', 2.2, 0.06, 2.9, cover); front.position.y = 0.87;
  const spine = box('Book_Spine', 0.06, 0.9, 2.9, cover); spine.position.set(-1.1, 0.45, 0);
  const left = box('Book_Pages_Left', 1.05, 0.78, 2.8, paper); left.position.set(-0.53, 0.45, 0);
  const right = box('Book_Pages_Right', 1.05, 0.78, 2.8, paper); right.position.set(0.53, 0.45, 0);
  const title = text('Book_Title', 'DICTIONARY', 0.2, mat('Mat_Gold', 0xd4a017, { metalness: 0.6, roughness: 0.3 }), 0.02);
  title.rotation.x = -Math.PI / 2; title.position.set(0, 0.905, 0);
  front.add(named(title, 'Book_Title')); title.position.set(0, 0.035, 0);
  const dictionary = group('Dictionary', [back, front, spine, left, right]);
  dictionary.position.set(-14, 0, 0);
  scene.add(dictionary);

  // --- The 16-cell sorted array. Each cell has its own material so cells can be dimmed one by one.
  const values = [3, 8, 12, 17, 21, 26, 30, 35, 41, 47, 52, 58, 63, 70, 77, 85];
  const row = group('ArrayRow');
  const startX = -7.5;
  values.forEach((v, i) => {
    const id = String(i).padStart(2, '0');
    const cell = box('Cell_' + id, 0.9, 0.9, 0.9, mat('Mat_Cell_' + id, 0xf4ebd9, { unique: true }));
    cell.position.set(startX + i, 0.45, 0);
    const val = text('Val_' + id, String(v), 0.34, ink);
    val.position.set(0, 0, 0.47);
    cell.add(val);
    const idx = text('Idx_' + id, String(i), 0.2, mat('Mat_IndexText', 0x6c757d));
    idx.rotation.x = -Math.PI / 2;
    idx.position.set(0, -0.44, 0.75);
    cell.add(idx);
    row.add(cell);
  });
  // A see-through ghost cell for "where 50 would go" (index 10).
  const ghost = box('Cell_Ghost', 0.9, 0.9, 0.9, mat('Mat_Ghost', 0x2a9d8f, { opacity: 0.35 }));
  ghost.position.set(startX + 10, 0.45, 2.2);
  const ghostVal = text('Val_Ghost', '50', 0.34, mat('Mat_GhostText', 0x2a9d8f));
  ghostVal.position.set(0, 0, 0.47);
  ghost.add(ghostVal);
  row.add(ghost);
  scene.add(row);

  // --- Pointers: origin at the arrow tip, set to sit on top of a cell (y = 0.9).
  const labelInk = ink;
  const pLow = arrow('Ptr_Low', 0x3a86ff, 'low', labelInk); pLow.position.set(startX + 0, 0.95, 0);
  const pMid = arrow('Ptr_Mid', 0xff9f1c, 'mid', labelInk); pMid.position.set(startX + 7, 0.95, 0);
  const pHigh = arrow('Ptr_High', 0xe63946, 'high', labelInk); pHigh.position.set(startX + 15, 0.95, 0);
  scene.add(group('Pointers', [pLow, pMid, pHigh]));

  // --- Number line 1 to 100 with a range bar that shrinks as guesses halve the range.
  const lineMat = mat('Mat_NumberLine', 0x343a40);
  const base = box('NumberLine_Base', 10.2, 0.08, 0.08, lineMat);
  const nl = group('NumberLine', [base]);
  for (let n = 1; n <= 100; n += 1) {
    if (n !== 1 && n % 5 !== 0) continue;
    const major = n === 1 || n % 25 === 0;
    const tick = box('Tick_' + n, 0.03, major ? 0.4 : 0.2, 0.03, lineMat);
    const x = -5 + (n - 1) * (10 / 99);
    tick.position.set(x, major ? 0.2 : 0.1, 0);
    nl.add(tick);
    if (major) {
      const lbl = text('TickLabel_' + n, String(n), 0.28, ink);
      lbl.position.set(x, -0.35, 0);
      nl.add(lbl);
    }
  }
  const range = box('RangeBar', 10, 0.18, 0.12, mat('Mat_RangeBar', 0x2a9d8f, { opacity: 0.85 }));
  range.position.set(0, 0.55, 0);
  nl.add(range);
  const guess = arrow('GuessMarker', 0xff9f1c, '50', ink);
  guess.position.set(-5 + 49 * (10 / 99), 0.7, 0);
  nl.add(guess);
  nl.position.set(0, 1, -6);
  scene.add(nl);

  // --- Babylonian-style clay tablet with rows of wedge marks (a stylised reconstruction, not a copy).
  const clay = mat('Mat_Clay', 0xb08060, { roughness: 0.9 });
  const slab = box('Tablet_Slab', 2.4, 3.2, 0.45, clay);
  const tablet = group('Tablet', [slab]);
  const wedgeMat = mat('Mat_ClayDark', 0x7a5236, { roughness: 0.95 });
  let w = 0;
  for (let r = 0; r < 9; r += 1) {
    const y = 1.25 - r * 0.31;
    const count = 4 + ((r * 7) % 5);
    for (let c = 0; c < count; c += 1) {
      const wedge = named(new THREE.Mesh(new THREE.ConeGeometry(0.06, 0.2, 3), wedgeMat), 'Wedge_' + String(w++).padStart(3, '0'));
      wedge.rotation.z = (c % 3 === 0) ? Math.PI / 2 : Math.PI;
      wedge.position.set(-0.95 + c * 0.22, y, 0.23);
      tablet.add(wedge);
    }
  }
  tablet.position.set(14, 1.6, 0);
  scene.add(tablet);

  return scene;
}
