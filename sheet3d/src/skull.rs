//! The skull under the hair, and the hair as a piece of its own (people only).
//!
//! The pictures show one outline round head and hair, so a face between long hair came out as wide as the hair. Here hair
//! and skin are told apart by colour. The face keeps the width of its skin; where hair hides the head, a skull stands in
//! whose height and depth follow from its breadth. Measured on six heads of the CC0 people (bald or with short hair): the
//! crown lies 0.71 breadths above the eyes, the head is 1.32 breadths deep. On four other heads it was within 13 mm.
//!
//! Everything is worked out on outlines 1000 rows high, front, back and side at one scale.

use crate::img::{Img, Mask};
use crate::prep::{Kind, Views};

const ROWS: usize = 1000;
/// one hundredth of the body's height, in rows
const U: f64 = ROWS as f64 / 100.0;
/// the crown above the eyes and the depth of the head, in breadths of the skull
const CROWN: f64 = 0.71;
const DEPTH: f64 = 1.32;
/// how thick short hair is at least (share of the height, in rows)
const THICK: f64 = 0.45 * U;

type Lab = [f32; 3];

#[derive(Clone)]
pub struct Head {
    /// the body's outlines without the hair, at the size of the outlines they were made from
    pub front: Mask,
    pub left: Mask,
    /// the skull a little larger: the hair is nowhere thinner than this
    pub front_cap: Mask,
    pub left_cap: Mask,
    /// where the hair is, seen from the front and from the side
    pub hair_front: Mask,
    pub hair_left: Mask,
    pub long: bool,
    /// the skull's breadth and the hair's lower end below the crown, as shares of the height
    pub breadth: f64,
    pub end: f64,
    /// the chin, as a share of the height from the top of the picture
    pub chin: f64,
    hair: Lab,
    skin: Lab,
}

fn lab(c: [u8; 3]) -> Lab {
    let l = c.map(|v| (v as f32 / 255.0).powf(2.2));
    let q = [[0.4122, 0.5363, 0.0514], [0.2119, 0.6807, 0.1074], [0.0883, 0.2817, 0.6300]].map(|m: [f32; 3]| (m[0] * l[0] + m[1] * l[1] + m[2] * l[2]).cbrt());
    // lightness counts less than the hue: hair and skin both lie partly in shade
    [0.6 * (0.2105 * q[0] + 0.7936 * q[1] - 0.0041 * q[2]), 2.0 * (1.978 * q[0] - 2.4286 * q[1] + 0.4506 * q[2]), 2.0 * (0.0259 * q[0] + 0.7828 * q[1] - 0.8087 * q[2])]
}

fn far(a: Lab, b: Lab) -> f32 {
    ((a[0] - b[0]).powi(2) + (a[1] - b[1]).powi(2) + (a[2] - b[2]).powi(2)).sqrt()
}

fn median(mut v: Vec<f64>) -> Option<f64> {
    v.sort_by(f64::total_cmp);
    v.get(v.len() / 2).copied()
}

fn median_colour(v: &[Lab]) -> Option<Lab> {
    let k = |i: usize| median(v.iter().map(|c| c[i] as f64).collect()).map(|x| x as f32);
    Some([k(0)?, k(1)?, k(2)?])
}

/// A view at 1000 rows: its outline and its colours.
struct View {
    m: Mask,
    c: Vec<Lab>,
}

fn at_rows(m: &Mask) -> Mask {
    Mask::from_img(&m.to_img().resize(((m.w * ROWS) as f64 / m.h as f64).round() as usize, ROWS))
}

impl View {
    fn new(img: &Img, mask: &Mask) -> View {
        let m = at_rows(mask);
        // the edge repainted from inside, as the model is coloured: a drawn dark outline round the neck is not hair
        let c = crate::img::paint(img, mask, 12).resize(m.w, m.h).px.iter().map(|&p| lab(p)).collect();
        View { m, c }
    }
    fn hair(&self, hair: Lab, skin: Lab) -> Mask {
        Mask { w: self.m.w, h: self.m.h, m: self.m.m.iter().zip(&self.c).map(|(&b, &c)| b && far(c, hair) < far(c, skin)).collect() }
    }
}

/// first pixel of the outline in a row and the one after its last
fn ends(m: &Mask, y: usize) -> Option<(usize, usize)> {
    let r = &m.m[y * m.w..(y + 1) * m.w];
    Some((r.iter().position(|&b| b)?, r.iter().rposition(|&b| b)? + 1))
}

fn share(m: &Mask, y: usize, a: usize, b: usize) -> f64 {
    let (a, b) = (a.min(m.w), b.min(m.w));
    if b <= a { 0.0 } else { m.m[y * m.w + a..y * m.w + b].iter().filter(|&&x| x).count() as f64 / (b - a) as f64 }
}

/// how far the hair goes on from pixel x in direction d, over gaps of up to g pixels
fn run_from(m: &Mask, y: usize, x: usize, d: i64, g: usize) -> usize {
    let (mut last, mut n, mut k) = (x, 0, x as i64);
    while k >= 0 && (k as usize) < m.w && n <= g {
        if m.m[y * m.w + k as usize] {
            (last, n) = (k as usize, 0);
        } else {
            n += 1;
        }
        k += d;
    }
    last
}

/// Long hair that lies flat on the back goes on below the place where it leaves the side outline (row `from`), and only
/// the picture from behind shows it, by its colour. Follows that colour down the middle of the back, in cells of the size
/// `n`, measured in the hair's own unevenness: brown hair on a black shirt differs by a few steps of colour only. Gives the
/// first row, about `up` rows above `from`, the last one, and the hair between them. Above `from` it is sharper than the
/// hair's likeness to skin, which takes a net sleeve for hair. Nothing when the colour does not
/// change within 18% of the height (black hair on a black dress), or changes at once.
fn lying(b: &View, from: usize, up: usize) -> Option<(usize, usize, Mask)> {
    let n = (0.6 * U) as usize;
    let (mid, rows, cols) = (b.m.w / 2, (18.0 * U) as usize / n, b.m.w / 2 / n);
    // the cell k columns right of the middle and j rows below `from`: its middle colour, where the body fills it
    let cell = |j: i64, k: i64| -> Option<Lab> {
        let (y0, x0) = (from as i64 + j * n as i64, mid as i64 + k * n as i64);
        if y0 < 0 || x0 < 0 || y0 as usize + n > ROWS || x0 as usize + n > b.m.w {
            return None;
        }
        let at: Vec<usize> = (0..n * n).map(|i| (y0 as usize + i / n) * b.m.w + x0 as usize + i % n).collect();
        if at.iter().filter(|&&i| b.m.m[i]).count() * 4 < at.len() * 3 {
            return None;
        }
        median_colour(&at.into_iter().map(|i| b.c[i]).collect::<Vec<_>>())
    };
    let known: Vec<Lab> = (-20..-1).flat_map(|j| (-5..5).map(move |k| (j, k))).filter_map(|(j, k)| cell(j, k)).collect();
    let Some(all) = median_colour(&known).filter(|_| known.len() > 60) else { return None };
    // how much the hair's own cells differ, at least two steps of an 8 bit picture
    let own: Vec<f32> = (0..3).map(|i| median(known.iter().map(|c| (c[i] - all[i]).abs() as f64).collect()).unwrap_or(0.0) as f32 * 1.5).zip([0.02, 0.0015, 0.0015]).map(|(s, least)| s.max(least)).collect();
    let off = |c: Lab, k: Lab| (0..3).map(|i| ((c[i] - k[i]) / own[i]).powi(2)).sum::<f32>().sqrt();
    let strip = |j: i64| median_colour(&(-5..5).filter_map(|k| cell(j, k)).collect::<Vec<_>>());
    // hair turns darker or lighter towards its tips, so a row is compared with the ones just above it
    let mut last: Vec<Lab> = (-8..-1).filter_map(strip).collect();
    let mut end = None;
    for j in 0..rows as i64 {
        let near = median_colour(&last[last.len().saturating_sub(7)..]);
        let other = |j: i64| strip(j).zip(near).map_or(true, |(c, k)| off(c, k) > 4.0);
        if other(j) && other(j + 1) && other(j + 2) {
            end = Some(j);
            break;
        }
        last.extend(strip(j));
    }
    let Some(end) = end.filter(|&j| j * n as i64 > (2.0 * U) as i64) else { return None };
    let tip = median_colour(&last[last.len().saturating_sub(7)..]).unwrap_or(all);
    let mut cells: Vec<(f64, f64)> = Vec::new();
    let first = -((up.min(from) / n) as i64);
    let alike = |j: i64, k: i64| cell(j, k).is_some_and(|c| off(c, all).min(off(c, tip)) < 4.0);
    for j in first..end {
        let is = |k: i64| alike(j, k);
        let reach = |d: i64| {
            let (mut far, mut k) = (0, 0i64);
            while k.abs() < cols as i64 && (is(k) || is(k + d)) {
                if is(k) {
                    far = k;
                }
                k += d;
            }
            far
        };
        cells.push((reach(-1) as f64, (reach(1) + 1) as f64));
    }
    // one row of cells that reaches further than its neighbours is cloth or skin of the hair's colour; between the rows
    // of cells the edge goes straight
    let near = |j: usize, f: fn(&(f64, f64)) -> f64| median(cells[j.saturating_sub(2)..(j + 3).min(cells.len())].iter().map(f).collect()).unwrap_or(0.0);
    let edge: Vec<(f64, f64)> = (0..cells.len()).map(|j| (near(j, |c| c.0), near(j, |c| c.1))).collect();
    // each column of cells ends where its own colour does, in the lowest 6% of the height: hair is cut in an arc or in tips
    let side = cols as i64 - 1;
    let ends: Vec<f64> = (-side..=side).map(|k| ((end - 10).max(1)..end).rev().find(|&j| alike(j, k) && alike(j - 1, k)).unwrap_or((end - 10).max(0)) as f64 + 1.0).collect();
    let ends: Vec<f64> = (0..ends.len()).map(|i| median(ends[i.saturating_sub(1)..(i + 2).min(ends.len())].to_vec()).unwrap_or(0.0)).collect();
    let mut m = Mask::new(b.m.w, ROWS);
    let y0 = (from as i64 + first * n as i64) as usize;
    for i in 0..cells.len() * n {
        let at = ((i as f64 + 0.5) / n as f64 - 0.5).clamp(0.0, (edge.len() - 1) as f64);
        let (k, s) = (at as usize, at.fract());
        let (p, q) = (edge[k], edge[(k + 1).min(edge.len() - 1)]);
        let x = |a: f64, b: f64| (mid as f64 + (a + (b - a) * s) * n as f64).round() as usize;
        for x in x(p.0, q.0)..x(p.1, q.1).min(b.m.w) {
            let at = ((x as f64 + 0.5 - mid as f64) / n as f64 - 0.5 + side as f64).clamp(0.0, (ends.len() - 1) as f64);
            let (k, s) = (at as usize, at.fract());
            let low = ends[k] + (ends[(k + 1).min(ends.len() - 1)] - ends[k]) * s;
            m.m[(y0 + i) * b.m.w + x] = (y0 + i) as f64 <= from as f64 + low * n as f64;
        }
    }
    Some((y0, y0 + cells.len() * n - 1, m))
}

/// single rows that stick out or in are taken from their neighbours above and below
fn settle(m: &Mask, r: usize) -> Mask {
    let mut o = m.clone();
    for x in 0..m.w {
        for y in 0..m.h {
            let (a, b) = (y.saturating_sub(r), (y + r + 1).min(m.h));
            o.m[y * m.w + x] = 2 * (a..b).filter(|&j| m.m[j * m.w + x]).count() > b - a;
        }
    }
    o
}

/// `part` was made from `whole` at 1000 rows by taking pixels away: the same taken from the outline at its own size
fn taken(whole: &Mask, whole_rows: &Mask, part: &Mask) -> Mask {
    let mut o = whole.clone();
    for y in 0..o.h {
        for x in 0..o.w {
            let (j, i) = (((y as f64 + 0.5) * part.h as f64 / o.h as f64) as usize, ((x as f64 + 0.5) * part.w as f64 / o.w as f64) as usize);
            let k = j.min(part.h - 1) * part.w + i.min(part.w - 1);
            if whole_rows.m[k] && !part.m[k] {
                o.m[y * whole.w + x] = false;
            }
        }
    }
    o
}

/// Finds the hair and the skull of a person. `front` and `left` are the outlines the hull uses (the nose is already taken
/// out of the side). None when hair and face have one colour (a bald head, a mask, fur) or a picture is missing.
pub fn find(v: &Views, front: &Mask, left: &Mask) -> Option<Head> {
    if v.kind != Kind::Biped {
        return None;
    }
    let (fc, bc) = (v.front.as_ref()?, v.back.as_ref()?);
    let (f, b, l) = (View::new(&fc.img, &fc.mask), View::new(&bc.img, &bc.mask), View::new(&v.left.img, &v.left.mask));
    let (fh, lh) = (at_rows(front), at_rows(left));
    let ic = f.m.w / 2;
    let mid = f.m.w as f64 / 2.0;
    let r = |y: f64| y.round().max(0.0) as usize;
    let w = r(1.2 * U);
    if ic < 8 * w || b.m.w / 2 < 2 * w || (fh.w, lh.w) != (f.m.w, l.m.w) {
        return None;
    }
    let top = (0..ROWS / 4).find(|&y| share(&f.m, y, ic - 3, ic + 4) > 0.0)?;
    let pick = |p: &View, a: f64, z: f64| -> Vec<Lab> {
        let c = p.m.w / 2;
        (top + r(a * U)..top + r(z * U)).flat_map(|y| (c - w..c + w).map(move |x| y * p.m.w + x)).filter(|&i| p.m.m[i]).map(|i| p.c[i]).collect()
    };
    // the hair's colour: the back of the head. The skin's: what differs most from it down the middle of the face
    let hair = median_colour(&pick(&b, 1.5, 6.0))?;
    let strip = pick(&f, 1.0, 15.0);
    let cut = median(strip.iter().map(|&c| far(c, hair) as f64).collect())? as f32;
    // (at least as far as the middle one: in a flat drawing all of the skin has one colour)
    let skin = median_colour(&strip.into_iter().filter(|&c| far(c, hair) >= cut).collect::<Vec<_>>())?;
    // a bald head: most of the face has the colour of its back, and only an eye or a highlight differs. The middle distance
    // is 0.14 at least on six people with hair, 0.05 at most on a mannequin and a bald giant
    if cut < 0.09 || far(hair, skin) < 0.11 {
        return None;
    }
    let (hf, hb, hl) = (f.hair(hair, skin), b.hair(hair, skin).flip_x(), l.hair(hair, skin));
    let le = |y: usize| ends(&l.m, y.min(ROWS - 1)).unwrap_or((0, 0));

    // the chin: below it the front edge of the side outline steps back to the neck
    let s = r(0.8 * U);
    let step: Vec<f64> = (top + r(7.0 * U)..top + r(24.0 * U)).map(|y| le(y + s).0 as f64 - le(y).0 as f64).collect();
    let most = step[..r(17.0 * U).min(step.len())].iter().copied().fold(0.0, f64::max);
    if most < 0.5 * U {
        return None;
    }
    let chin = top + r(7.0 * U) + step.iter().position(|&x| x > 0.55 * most)? + s / 2;
    let hh = (chin - top) as f64;

    // the eyes: rows with something dark on both sides of the nose, nearest to the middle of the head
    let (g0, q) = (r(0.08 * hh), r(0.27 * hh));
    let dark = |y: usize| -> f64 { (q - g0) as f64 * share(&hf, y, ic - q, ic - g0).min(share(&hf, y, ic + g0, ic + q)) };
    let rows: Vec<usize> = (r(top as f64 + 0.3 * hh)..r(top as f64 + 0.72 * hh)).collect();
    let mut blocks: Vec<(usize, usize)> = Vec::new();
    for &y in &rows {
        if dark(y) > 0.025 * hh {
            match blocks.last_mut() {
                Some(k) if k.1 + 1 == y => k.1 = y,
                _ => blocks.push((y, y)),
            }
        }
    }
    let half = top as f64 + 0.5 * hh;
    let eye = blocks.iter().filter(|k| (k.1 - k.0 + 1) as f64 > 0.012 * hh).map(|k| 0.5 * (k.0 + k.1) as f64).min_by(|a, b| (a - half).abs().total_cmp(&(b - half).abs())).unwrap_or(half);
    let ec = chin as f64 - eye;

    // the face's half width in a row: from beside the nose outwards to the first hair of some width
    let cheek = |y: usize, d: i64| -> f64 {
        let (mut x, mut n) = (ic as i64 + d * r(0.12 * hh) as i64, 0i64);
        while x > 0 && (x as usize) < f.m.w - 1 && f.m.m[y * f.m.w + x as usize] && (n as f64) < 0.5 * U {
            n = if hf.m[y * f.m.w + x as usize] { n + 1 } else { 0 };
            x += d;
        }
        ((x - d * n) as f64 - mid).abs()
    };
    let face = 2.0 * median((r(eye + 0.12 * ec)..r(eye + 0.45 * ec)).map(|y| cheek(y, -1).min(cheek(y, 1))).collect())?;

    // the hair's lower end at the back, in the side picture: where its edge goes over to skin or cloth, or steps in. A brown
    // shirt is nearer to brown hair than to skin, so a lasting change of the edge's colour ends the hair too: within the
    // hair of six people it was 0.04 at most (0.12 in the last row of one), at its end 0.19 to 0.25
    let edge = |y: usize| -> Option<Lab> {
        let e = le(y);
        median_colour(&(e.1.saturating_sub(w).max(e.0)..e.1).map(|x| l.c[y * l.m.w + x]).collect::<Vec<_>>())
    };
    let mut above_it: Vec<Lab> = (top + r(2.0 * U)..r(eye)).filter_map(edge).collect();
    let mut bottom = r(eye);
    let mut miss = 0;
    for y in r(eye)..top + r(45.0 * U) {
        let e = le(y);
        let same = match (edge(y), median_colour(&above_it[above_it.len().saturating_sub(r(4.0 * U))..])) {
            (Some(c), Some(k)) if far(c, k) > 0.1 => false,
            (Some(c), _) => {
                above_it.push(c);
                true
            }
            _ => false,
        };
        miss = if same && share(&hl, y, e.0.max(e.1.saturating_sub(r(0.5 * U))), e.1) > 0.5 { 0 } else { miss + 1 };
        if y as f64 > eye + 0.5 * ec && miss as f64 > 0.8 * U {
            break;
        }
        if y > chin && e.1 as f64 - le(y + s).1 as f64 > U {
            bottom = y;
            break;
        }
        bottom = y - miss.min(y);
    }
    let long = bottom >= chin;
    // what long hair hangs in front of or behind: cloth nearer to its colour than skin is would join it at the shoulders
    let cloth = median_colour(&(bottom + r(1.5 * U)..bottom + r(5.0 * U)).filter_map(edge).collect::<Vec<_>>()).filter(|&c| long && far(c, hair) > 0.1);
    let bare_of = |p: &View, m: Mask| match cloth {
        Some(k) => Mask { w: m.w, h: m.h, m: m.m.iter().zip(&p.c).map(|(&b, &c)| b && far(c, hair) < far(c, k)).collect() },
        None => m,
    };
    let (hf, hl) = (bare_of(&f, hf.clone()), bare_of(&l, hl));
    let hb = bare_of(&b, hb.flip_x()).flip_x();
    // long hair that hangs beside the face, not only down the back
    let jaw = chin - r(0.3 * U);
    let beside = long && ends(&f.m, jaw).is_some_and(|e| share(&hf, jaw, e.0 + 1, e.0 + 4) > 0.5 && share(&hf, jaw, e.1 - 4, e.1 - 1) > 0.5);
    let above = median((r(eye - 0.32 * ec)..r(eye - 0.12 * ec)).filter_map(|y| ends(&f.m, y)).map(|e| (e.1 - e.0) as f64).collect())?;
    let breadth = if beside { (1.02 * face).min(above - 2.0 * THICK) } else { above - 2.0 * THICK };
    // a head is 7 to 20% of the height across; what else comes out is not one
    if !(4.0 * U..22.0 * U).contains(&breadth) || breadth < 0.5 * above {
        return None;
    }
    let depth = DEPTH * breadth;
    let bare = (top..r(eye)).find(|&y| (ic - w..ic + w).filter(|&x| f.m.m[y * f.m.w + x] && !hf.m[y * f.m.w + x]).count() as f64 > 1.2 * w as f64).map_or(eye, |y| y as f64);
    let crown = (top as f64 + THICK).max((eye - CROWN * breadth).min(bare - 0.3 * U));
    let brow = (r(eye - 0.28 * ec)..r(eye - 0.1 * ec).max(r(eye - 0.28 * ec) + 1)).map(|y| le(y).0).min()? as f64;

    // how far down hair is outermost on both sides in the front picture, no further than at the back
    let (mut hang_end, mut run) = (chin, 0);
    for y in top..=bottom.max(chin) {
        let Some(e) = ends(&f.m, y) else { continue };
        run = if y > chin && !(share(&hf, y, e.0, e.0 + 4) > 0.5 && share(&hf, y, e.1 - 4, e.1) > 0.5) { run + 1 } else { 0 };
        if run as f64 > 0.8 * U {
            break;
        }
        hang_end = y;
    }
    let neck = (0.8 * breadth).min(median((chin + r(0.5 * U)..chin + r(1.6 * U)).map(|y| 2.0 * (run_from(&inside(&f.m, &hf), y, ic, 1, 3) - ic) as f64).collect())?.max(0.4 * breadth));

    // front: where hair is outermost, the skull, the face or the neck instead
    let mut ff = fh.clone();
    let widest = eye - 0.1 * breadth;
    for y in 0..top + r(40.0 * U) {
        let Some(e) = ends(&fh, y) else { continue };
        let yf = y as f64;
        if yf < crown {
            ff.m[y * ff.w..(y + 1) * ff.w].fill(false);
            continue;
        }
        if !beside && yf > widest {
            break; // ears, sideburns and a beard: the outline is the head's own
        }
        let half = if yf < widest {
            0.5 * breadth * (1.0 - ((widest - yf) / (widest - crown)).powf(2.5)).max(0.0).powf(0.4)
        } else if yf < eye {
            0.5 * breadth
        } else if y <= chin {
            let q = (yf - eye) / ec;
            cheek(y, -1).max(cheek(y, 1)).max(0.5 * breadth * (1.0 - 0.42 * ((q - 0.25).max(0.0) / 0.75).powf(1.3)))
        } else if y <= hang_end {
            0.5 * neck
        } else {
            break;
        };
        // where hair is outermost it has some thickness, also where the picture's head is narrower than the skull
        let (on_a, on_z) = (hf.m[y * hf.w + (e.0 + 2).min(hf.w - 1)], hf.m[y * hf.w + e.1.saturating_sub(3)]);
        let a = r((mid - half).max(if on_a { e.0 as f64 + THICK } else { 0.0 }));
        let z = r((mid + half).min(if on_z { e.1 as f64 - THICK } else { ff.w as f64 }));
        if yf < eye || on_a {
            ff.m[y * ff.w..y * ff.w + a.min(ff.w)].fill(false);
        }
        if yf < eye || on_z {
            ff.m[y * ff.w + z..(y + 1) * ff.w].fill(false);
        }
    }

    // side: the brow to the back of the head, then in to the nape. Under short hair the picture shows where the nape is;
    // under long hair the back lies a finger's breadth inside
    let mut lf = lh.clone();
    let nape = eye + 0.42 * breadth;
    let shown = (bottom..bottom + r(1.2 * U)).map(|y| le(y).1).min()? as f64;
    let low = if long { brow + 0.82 * depth } else { shown.max(brow + 0.7 * depth) };
    let round = eye - 0.15 * breadth;
    for y in 0..=bottom {
        let Some(e) = ends(&lh, y) else { continue };
        let yf = y as f64;
        let row = y * lf.w;
        if yf < crown {
            lf.m[row..row + lh.w].fill(false);
            continue;
        }
        let arc = |p: f64| (1.0 - ((round - yf).max(0.0) / (round - crown)).powf(p)).max(0.0).powf(1.0 / p);
        let q = ((yf - eye) / if long { 0.42 * breadth } else { (bottom as f64 - eye).max(1.0) }).clamp(0.0, 1.0);
        let mut back = brow + 0.5 * depth * (1.0 + arc(2.3)) - (brow + depth - low) * (0.5 - 0.5 * (std::f64::consts::PI * q).cos());
        if yf > nape + 0.1 * breadth {
            back = (back + 1.1 * (yf - nape - 0.1 * breadth)).min((e.1 as f64 - 1.6 * U).max(back));
        }
        if hl.m[y * hl.w + e.1.saturating_sub(3)] {
            let a = r(back.min(e.1 as f64 - THICK)).max(e.0 + 1);
            lf.m[row + a.min(lh.w)..row + lh.w].fill(false);
        }
        if yf < eye && hl.m[y * hl.w + (e.0 + 2).min(e.1 - 1)] {
            lf.m[row..row + r((brow + 0.5 * depth * (1.0 - arc(2.6))).max(e.0 as f64 + THICK)).min(lh.w)].fill(false);
        }
    }

    // hair that goes on flat on the back: the side outline is its own there, and the body lies under it
    let flat = if long { lying(&b, bottom + 1, bottom.saturating_sub(hang_end)) } else { None };
    let end = flat.as_ref().map_or(bottom, |f| f.1);
    // the tips of the hair that stands off the back reach a little further down than the row where they end: the back goes
    // on where the outline is after them
    let after = (bottom + 1..bottom + r(4.0 * U)).find(|&y| le(y).1 as f64 - le(y + s).1 as f64 <= 0.5 * U).unwrap_or(bottom + 1);
    let rear = |m: &Mask, y: usize| ends(m, y).map_or(0, |e| e.1).min(ends(m, y.max(after)).map_or(usize::MAX, |e| e.1));
    for y in bottom + 1..=end {
        let Some(e) = ends(&lh, y) else { continue };
        // a finger's breadth, running out to what the mesh can still show
        let thick = THICK * (1.0 + 1.2 * ((end - y) as f64 / (5.0 * U)).min(1.0));
        lf.m[y * lf.w + r(rear(&lh, y) as f64 - thick).max(e.0 + 1)..(y + 1) * lf.w].fill(false);
    }

    // the hair's own zone, row by row. Above the eyes: all of the outline from the front, the hair joined to the crown
    // from the side. Below: from the back edge forward, and what the back picture shows round its middle
    let g = r(0.6 * U);
    let (mut zf, mut zl) = (Mask::new(f.m.w, ROWS), Mask::new(l.m.w, ROWS));
    let mut up = hl.clone();
    up.m[r(eye) * hl.w..].fill(false);
    let up = up.dilate(2).erode(2);
    let (id, _) = up.components();
    let mut count = std::collections::HashMap::new();
    for &i in id[(top + r(0.6 * U)) * up.w..(top + r(2.5 * U)) * up.w].iter().filter(|&&i| i > 0) {
        *count.entry(i).or_insert(0) += 1;
    }
    let main = count.into_iter().max_by_key(|&(i, n)| (n, i))?.0;
    let bm = hb.w / 2;
    for y in top..=bottom.max(r(eye)) {
        let Some(e) = ends(&f.m, y) else { continue };
        let row = y * f.m.w;
        if (y as f64) < eye {
            zf.m[row + e.0..row + e.1].fill(true);
            for x in 0..zl.w {
                zl.m[y * zl.w + x] = id[y * zl.w + x] == main;
            }
            continue;
        }
        if share(&hb, y, bm - g, bm + g) > 0.5 {
            // the back picture can be a pixel or two wider than the front
            let k = |x: usize| (x as f64 * f.m.w as f64 / hb.w as f64).round() as usize;
            zf.m[row + k(run_from(&hb, y, bm, -1, g))..row + k(run_from(&hb, y, bm, 1, g) + 1).min(f.m.w)].fill(true);
        }
        if beside && y <= hang_end {
            zf.m[row + e.0..row + e.1].fill(true);
        }
        let s = le(y);
        if s.1 > 0 {
            let a = run_from(&hl, y, s.1 - 1, -1, g);
            zl.m[y * zl.w + a..y * zl.w + s.1].fill(true);
        }
    }
    if let Some((first, end, m)) = &flat {
        for y in *first..=*end {
            let row = y * f.m.w;
            for x in 0..f.m.w {
                // the picture from behind is the other way round
                let k = ((f.m.w - 1 - x) as f64 * m.w as f64 / f.m.w as f64).round() as usize;
                let on = m.m[y * m.w + k.min(m.w - 1)];
                if y > bottom || y > hang_end {
                    zf.m[row + x] = on && (y > bottom || zf.m[row + x]);
                }
            }
            if let Some(e) = ends(&l.m, y).filter(|_| y > bottom) {
                zl.m[y * zl.w + rear(&l.m, y).saturating_sub(r(4.0 * THICK))..y * zl.w + e.1].fill(true);
            }
        }
    }
    let (zf, zl) = (settle(&zf, r(0.5 * U)), settle(&zl, r(0.4 * U)).erode(1).dilate(1));
    if zl.count() < 200 || zf.count() < 200 {
        return None;
    }
    let cap = |m: &Mask| {
        let mut c = m.clone();
        let q = (bottom + r(2.0 * U)).min(ROWS);
        c.m[q * m.w..].fill(false);
        c.dilate(r(0.35 * U) as i64)
    };
    Some(Head {
        front_cap: cap(&ff),
        left_cap: cap(&lf),
        front: taken(front, &fh, &ff),
        left: taken(left, &lh, &lf),
        hair_front: zf,
        hair_left: zl,
        long,
        breadth: breadth / ROWS as f64,
        end: (end - top) as f64 / ROWS as f64,
        chin: chin as f64 / ROWS as f64,
        hair,
        skin,
    })
}

/// Long hair hides the neck, and the skeleton took the narrowest place under the hair for it, down at the shoulders: the
/// head turned round a point in the chest, and what is looked for from there (nose, eyes) came out too low. Puts the head
/// bone's lower end at the chin and the neck's just below, in the middle of the head without its hair.
pub fn set_neck(hd: &Head, chains: &mut [crate::skel::Chain], l: f64, h: f64) -> Option<f64> {
    if !hd.long {
        return None;
    }
    let z = h * (1.0 - hd.chin);
    let mid = |z: f64| -> Option<f64> {
        let (a, b) = ends(&hd.left, (((1.0 - z / h) * hd.left.h as f64) as usize).min(hd.left.h - 1))?;
        Some(l * (0.5 - 0.5 * (a + b) as f64 / hd.left.w as f64))
    };
    let (low, up) = ([mid(z - 0.02 * h)?, 0.0, z - 0.02 * h], [mid(z)?, 0.0, z]);
    let was = chains.iter().find(|c| c.name == "head")?.joints.first()?[2];
    if (z - was).abs() < 0.01 * h {
        return None;
    }
    // a neck that already starts between the shoulders stays there
    let based = chains.iter().find(|c| c.name == "neck").and_then(|c| c.joints.first()).is_some_and(|q| q[2] < low[2]);
    for c in chains.iter_mut() {
        let n = c.joints.len();
        let mut put = |i: usize, p: [f64; 3]| c.joints[i][..3].copy_from_slice(&p);
        match c.name.as_str() {
            "spine" if n > 1 && !based => put(n - 1, low),
            "neck" if n == 2 => {
                if !based {
                    put(0, low);
                }
                put(1, up);
            }
            "head" if n == 2 => {
                put(0, up);
                put(1, [up[0], 0.0, h * 0.98]);
            }
            _ => {}
        }
    }
    Some(z)
}

/// the outline without its hair
fn inside(m: &Mask, hair: &Mask) -> Mask {
    Mask { w: m.w, h: m.h, m: m.m.iter().zip(&hair.m).map(|(&a, &b)| a && !b).collect() }
}

/// A picture for the hair alone: whatever is not surely hair takes the colour of the nearest hair, so that no skin or
/// cloth is painted on it.
pub fn hair_picture(img: &Img, mask: &Mask, hd: &Head) -> Img {
    let mask = if (mask.w, mask.h) == (img.w, img.h) { mask.clone() } else { Mask::from_img(&mask.to_img().resize(img.w, img.h)) };
    let last = ((hd.end + 0.03) * img.h as f64) as usize;
    let sure = Mask {
        w: img.w,
        h: img.h,
        m: (0..img.w * img.h).map(|i| mask.m[i] && i / img.w < last && { let c = lab(img.px[i]); far(c, hd.hair) < 0.5 * far(c, hd.skin) }).collect(),
    };
    // only the hair joined to the crown, without its rim: a beard, a collar or an ear in the shade can have its colour, and
    // at the rim hair and skin run into each other
    let sure = sure.erode(2).dilate(2);
    let (id, sizes) = sure.components();
    let crown = id[..(img.h / 12) * img.w].iter().copied().filter(|&i| i > 0).max_by_key(|&i| (sizes[i as usize - 1], i));
    let Some(crown) = crown else { return img.clone() };
    let joined = Mask { w: img.w, h: img.h, m: id.iter().map(|&i| i == crown).collect() };
    let core = joined.erode((0.004 * img.h as f64).round() as i64);
    let sure = if core.count() > 0 { core } else { joined };
    // the nearest hair, spread in two sweeps from pixel to pixel
    let (w, h) = (img.w as i64, img.h as i64);
    let mut from: Vec<i64> = (0..w * h).map(|i| if sure.m[i as usize] { i } else { -1 }).collect();
    let d = |i: i64, s: i64| if s < 0 { i64::MAX } else { (i % w - s % w).pow(2) + (i / w - s / w).pow(2) };
    for back in [false, true] {
        for k in 0..w * h {
            let i = if back { w * h - 1 - k } else { k };
            let (x, y) = (i % w, i / w);
            for (dx, dy) in [(-1, 0), (-1, -1), (0, -1), (1, -1)] {
                let (nx, ny) = if back { (x - dx, y - dy) } else { (x + dx, y + dy) };
                if nx >= 0 && nx < w && ny >= 0 && ny < h {
                    let s = from[(ny * w + nx) as usize];
                    if d(i, s) < d(i, from[i as usize]) {
                        from[i as usize] = s;
                    }
                }
            }
        }
    }
    Img { w: img.w, h: img.h, px: from.iter().enumerate().map(|(i, &s)| if s < 0 { img.px[i] } else { img.px[s as usize] }).collect() }
}
