// Episode 2: the coat check problem (hash tables).
import { THREE, mat, group, box, cyl, text, arrow, named } from './common.mjs';

function bag(name, label, color, ink) {
  const body = box(name + '_Body', 0.62, 0.72, 0.3, mat('Mat_' + name, color, { roughness: 0.7 }));
  body.position.y = -0.62;
  const handle = named(new THREE.Mesh(new THREE.TorusGeometry(0.16, 0.035, 10, 24, Math.PI), mat('Mat_BagHandle', 0x3b2f2f)), name + '_Handle');
  handle.position.y = -0.26;
  const tag = box(name + '_Tag', 0.5, 0.2, 0.02, mat('Mat_Tag', 0xfffbe6));
  tag.position.set(0, -0.55, 0.165);
  const tagText = text(name + '_TagText', label, 0.1, ink, 0.01);
  tagText.position.set(0, 0, 0.015);
  tag.add(tagText);
  // Origin is at the top of the handle, so the bag hangs from a hook when placed on its tip.
  return group(name, [body, handle, tag]);
}

export function buildEp02() {
  const scene = new THREE.Scene();
  scene.name = 'EP02_HashTable';
  const ink = mat('Mat_Ink', 0x1e1e24);
  const wood = mat('Mat_Wood', 0x9c6b3c, { roughness: 0.75 });
  const metal = mat('Mat_Metal', 0xb8bcc2, { metalness: 0.8, roughness: 0.3 });

  // --- Counter in front of the rack.
  const top = box('Counter_Top', 13, 0.12, 1.4, wood); top.position.set(0, 1.1, 2.2);
  const front = box('Counter_Front', 13, 1.04, 0.1, mat('Mat_CounterFront', 0x6d4c2f)); front.position.set(0, 0.52, 2.85);
  scene.add(group('Counter', [top, front]));

  // --- Rack with 11 hooks. Each hook node's origin is the hook tip, where a bag's origin goes.
  const board = box('HookRack_Board', 12.6, 1.4, 0.12, wood); board.position.set(0, 3.0, 0);
  const rack = group('HookRack', [board]);
  for (let i = 0; i <= 10; i += 1) {
    const x = -5.5 + i * 1.1;
    const peg = cyl('Hook_' + i + '_Peg', 0.04, 0.04, 0.35, metal, 12);
    peg.rotation.x = Math.PI / 2; peg.position.set(0, 0.06, -0.17);
    const tip = cyl('Hook_' + i + '_Tip', 0.04, 0.04, 0.14, metal, 12);
    tip.position.set(0, 0.11, 0);
    const plate = box('Hook_' + i + '_Plate', 0.5, 0.36, 0.03, mat('Mat_NumberPlate', 0xf4ebd9));
    plate.position.set(0, 0.42, -0.2);
    const num = text('Hook_' + i + '_Number', String(i), 0.22, ink, 0.02);
    num.position.set(0, 0, 0.025);
    plate.add(num);
    const hook = group('Hook_' + i, [peg, tip, plate]);
    hook.position.set(x, 2.7, 0.26);
    rack.add(hook);
  }
  scene.add(rack);

  // --- Bags waiting on the counter, named by guest.
  const guests = [
    ['SAI', 0xe63946], ['RAVI', 0x3a86ff], ['ANU', 0x2a9d8f], ['MEERA', 0x8338ec],
    ['DEV', 0xff9f1c], ['ASHA', 0xff006e], ['ISA', 0x6a994e],
  ];
  const bags = group('Bags');
  guests.forEach(([n, c], i) => {
    const b = bag('Bag_' + n, n, c, ink);
    b.position.set(-4.5 + i * 1.5, 2.25, 2.2);
    bags.add(b);
  });
  scene.add(bags);

  // --- The hash machine: a name card goes in the funnel, a hook number shows on the display.
  const shell = mat('Mat_Machine', 0x264653, { metalness: 0.3, roughness: 0.4 });
  const body = box('HashMachine_Body', 1.6, 1.4, 1.2, shell); body.position.y = 0.7;
  const funnel = cyl('HashMachine_Funnel', 0.55, 0.18, 0.6, mat('Mat_Funnel', 0xe9c46a, { metalness: 0.4 }), 32, true);
  funnel.position.y = 1.7;
  const display = box('HashMachine_Display', 0.9, 0.5, 0.05, mat('Mat_Display', 0x0b0f14, { emissive: 0x0b0f14 }));
  display.position.set(0, 0.85, 0.62);
  const digit = text('HashMachine_DisplayDigit', '9', 0.34, mat('Mat_DisplayGlow', 0x7cfc00, { emissive: 0x7cfc00 }), 0.01);
  digit.position.set(0, 0, 0.03);
  display.add(digit);
  const chute = box('HashMachine_Chute', 0.5, 0.08, 0.7, shell);
  chute.rotation.x = 0.35; chute.position.set(0, 0.25, 0.85);
  const label = text('HashMachine_Label', 'hash( )', 0.16, mat('Mat_White', 0xffffff), 0.01);
  label.position.set(0, 1.25, 0.61);
  const machine = group('HashMachine', [body, funnel, display, chute, label]);
  machine.position.set(9, 0, 1);
  scene.add(machine);

  // --- A name card to feed the machine.
  const card = box('NameCard', 0.8, 0.45, 0.02, mat('Mat_Card', 0xffffff));
  const cardText = text('NameCard_Text', 'SAI', 0.18, ink, 0.01);
  cardText.position.set(0, 0, 0.015);
  card.add(cardText);
  card.position.set(9, 2.6, 1);
  scene.add(card);

  // --- Arrow for showing linear probing (9, 0, 1, 2, 3).
  const probe = arrow('ProbeArrow', 0xff9f1c, 'probe', ink);
  probe.position.set(-5.5 + 9 * 1.1, 3.95, 0.3);
  scene.add(probe);

  return scene;
}
