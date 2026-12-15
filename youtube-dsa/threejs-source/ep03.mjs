// Episode 3: the calculator that reads left to right (stacks).
import { THREE, mat, group, box, cyl, text, timesSign, named } from './common.mjs';

function plateGeometry() {
  // Lathe profile: a shallow plate, 0.9 m across, origin at its base centre.
  const pts = [
    [0.0, 0.0], [0.30, 0.0], [0.32, 0.01], [0.33, 0.03], [0.44, 0.07], [0.45, 0.085],
    [0.43, 0.09], [0.32, 0.05], [0.30, 0.035], [0.0, 0.035],
  ].map(([x, y]) => new THREE.Vector2(x, y));
  return new THREE.LatheGeometry(pts, 48);
}

function helix(turns, radius, height, tubeR) {
  const pts = [];
  const steps = turns * 40;
  for (let i = 0; i <= steps; i += 1) {
    const t = i / steps;
    const a = t * turns * Math.PI * 2;
    pts.push(new THREE.Vector3(Math.cos(a) * radius, t * height, Math.sin(a) * radius));
  }
  return new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), steps, tubeR, 8, false);
}

function tile(name, symbol, color, ink) {
  const t = box(name, 0.8, 0.8, 0.25, mat('Mat_' + name, color));
  const s = symbol === 'x' ? timesSign(name + '_Symbol', 0.42, ink) : text(name + '_Symbol', symbol, 0.4, ink);
  s.position.set(0, 0, 0.14);
  t.add(s);
  return t;
}

export function buildEp03() {
  const scene = new THREE.Scene();
  scene.name = 'EP03_Stack';
  const ink = mat('Mat_Ink', 0x1e1e24);
  const steel = mat('Mat_Steel', 0xb8bcc2, { metalness: 0.85, roughness: 0.25 });
  const plateMat = mat('Mat_Plate', 0xfafafa, { roughness: 0.25 });

  // --- Spring-loaded plate dispenser. Every part's origin is at the bottom of the tube,
  // so scaling the spring on Y and moving the platform down stay in step.
  const tube = cyl('Dispenser_Tube', 0.55, 0.55, 2.4, mat('Mat_Glass', 0xa8dadc, { opacity: 0.25, roughness: 0.1 }), 48, true);
  tube.geometry.translate(0, 1.2, 0);
  const baseDisc = cyl('Dispenser_Base', 0.65, 0.7, 0.12, steel, 48);
  baseDisc.geometry.translate(0, -0.06, 0);
  const spring = named(new THREE.Mesh(helix(8, 0.32, 1.4, 0.025), steel), 'Dispenser_Spring');
  const platform = cyl('Dispenser_Platform', 0.47, 0.47, 0.05, steel, 48);
  platform.geometry.translate(0, 1.425, 0);
  const dispenser = group('PlateDispenser', [tube, baseDisc, spring, platform]);
  dispenser.position.set(-6, 0.12, 0);
  scene.add(dispenser);

  // --- Plates. Plain ones are numbered by name only; three carry an opening bracket on top.
  const plates = group('Plates');
  const pg = plateGeometry();
  for (let i = 1; i <= 6; i += 1) {
    const p = named(new THREE.Mesh(pg, plateMat), 'Plate_' + i);
    p.position.set(-6, 1.6 + (i - 1) * 0.1, 0);
    plates.add(p);
  }
  [['Plate_Curly', '{', 0x8338ec], ['Plate_Square', '[', 0x3a86ff], ['Plate_Round', '(', 0xe63946]].forEach(([n, sym, c], i) => {
    const p = named(new THREE.Mesh(pg, plateMat), n);
    const s = text(n + '_Symbol', sym, 0.32, mat('Mat_Symbol_' + n, c), 0.02);
    s.rotation.x = -Math.PI / 2; s.position.set(0, 0.05, 0);
    p.add(s);
    p.position.set(-3.6 + i * 1.1, 0.0, 1.6);
    plates.add(p);
  });
  scene.add(plates);

  // --- Bracket tokens for the balance check: { [ ( ) ] }
  const tokens = group('BracketTokens');
  const tokDefs = [
    ['Tok_CurlyOpen', '{', 0x8338ec], ['Tok_SquareOpen', '[', 0x3a86ff], ['Tok_RoundOpen', '(', 0xe63946],
    ['Tok_RoundClose', ')', 0xe63946], ['Tok_SquareClose', ']', 0x3a86ff], ['Tok_CurlyClose', '}', 0x8338ec],
  ];
  tokDefs.forEach(([n, sym, c], i) => {
    const disc = cyl(n, 0.36, 0.36, 0.12, mat('Mat_Token', 0xf4ebd9), 40);
    disc.rotation.x = Math.PI / 2;
    const s = text(n + '_Symbol', sym, 0.38, mat('Mat_Symbol_' + n.replace(/(Open|Close)$/, ''), c), 0.03);
    s.rotation.x = -Math.PI / 2; s.position.set(0, 0.075, 0);
    disc.add(s);
    disc.position.set(-2.75 + i * 1.1, 3.6, 0);
    tokens.add(disc);
  });
  scene.add(tokens);

  // --- Symbol tiles for 2 + 3 x 4 and (2 + 3) x 4, plus result tiles.
  const numColor = 0xf4ebd9;
  const opColor = 0xffd166;
  const tiles = group('Tiles');
  const tileDefs = [
    ['Tile_LParen', '(', opColor], ['Tile_2', '2', numColor], ['Tile_Plus', '+', opColor], ['Tile_3', '3', numColor],
    ['Tile_RParen', ')', opColor], ['Tile_Times', 'x', opColor], ['Tile_4', '4', numColor],
    ['Tile_5', '5', 0xc7f9cc], ['Tile_12', '12', 0xc7f9cc], ['Tile_14', '14', 0xc7f9cc], ['Tile_20', '20', 0xc7f9cc],
  ];
  tileDefs.forEach(([n, sym, c], i) => {
    const t = tile(n, sym, c, ink);
    t.position.set(-4.5 + i * 0.95, 5.2, 0);
    tiles.add(t);
  });
  scene.add(tiles);

  // --- Two open-top trays the tiles stack into. Origin at the inside floor centre.
  const trayMat = mat('Mat_Tray', 0x495057, { roughness: 0.5 });
  function tray(name, label, x) {
    const wall = 0.06, w = 1.0, d = 0.5, h = 3.2;
    const floor = box(name + '_Floor', w + 2 * wall, wall, d + 2 * wall, trayMat); floor.position.y = -wall / 2;
    const back = box(name + '_Back', w + 2 * wall, h, wall, trayMat); back.position.set(0, h / 2, -d / 2 - wall / 2);
    const l = box(name + '_Left', wall, h, d, trayMat); l.position.set(-w / 2 - wall / 2, h / 2, 0);
    const r = box(name + '_Right', wall, h, d, trayMat); r.position.set(w / 2 + wall / 2, h / 2, 0);
    const front = box(name + '_FrontLip', w + 2 * wall, 0.3, wall, trayMat); front.position.set(0, 0.15, d / 2 + wall / 2);
    const t = text(name + '_Label', label, 0.2, ink, 0.02);
    t.position.set(0, -0.35, d / 2 + 0.1);
    const g = group(name, [floor, back, l, r, front, t]);
    g.position.set(x, 0.06, 0);
    return g;
  }
  scene.add(tray('Tray_Numbers', 'numbers', 2.5));
  scene.add(tray('Tray_Ops', 'operators', 4.0));

  // --- The "operation cellar": a floor with an opening and a hinged trapdoor.
  const floorMat = mat('Mat_Floor', 0x8d99ae, { roughness: 0.85 });
  const fL = box('Cellar_FloorLeft', 1.5, 0.15, 4, floorMat); fL.position.set(-1.75, -0.075, 0);
  const fR = box('Cellar_FloorRight', 1.5, 0.15, 4, floorMat); fR.position.set(1.75, -0.075, 0);
  const fB = box('Cellar_FloorBack', 2.0, 0.15, 1.0, floorMat); fB.position.set(0, -0.075, -1.5);
  const fF = box('Cellar_FloorFront', 2.0, 0.15, 1.0, floorMat); fF.position.set(0, -0.075, 1.5);
  const pit = box('Cellar_Pit', 2.0, 2.0, 2.0, mat('Mat_Dark', 0x22223b)); pit.position.set(0, -1.15, 0);
  // Door node sits on the hinge line (back edge of the hole); rotate it on X to open.
  const doorMesh = box('Cellar_Door_Mesh', 2.0, 0.1, 2.0, mat('Mat_Door', 0x7f5539, { roughness: 0.8 }));
  doorMesh.position.set(0, 0.05, 1.0);
  const door = group('Cellar_Door', [doorMesh]);
  door.position.set(0, 0, -1.0);
  const cellarLabel = text('Cellar_Label', 'Keller', 0.3, ink, 0.03);
  cellarLabel.rotation.x = -Math.PI / 2; cellarLabel.position.set(0, 0.02, 1.55);
  const cellar = group('Cellar', [fL, fR, fB, fF, pit, door, cellarLabel]);
  cellar.position.set(9, 0, 0);
  scene.add(cellar);

  return scene;
}
