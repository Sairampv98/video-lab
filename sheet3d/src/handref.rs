//! Hand close-ups: proportions of the hand read from a picture of the back of the hand (wrist at
//! the top, fingers pointing down) and, optionally, one from the thumb side.
//! All lengths are shares of the hand's length from the wrist to the tip of the middle finger.

use crate::img::Mask;
use crate::sheet::Cut;

#[derive(Clone, Debug)]
pub struct HandShape {
    /// wrist to where the fingers part (the web between them)
    pub palm: f64,
    /// visible length below the web: index, middle, ring, little finger
    pub fingers: [f64; 4],
    /// width of each finger, same order
    pub widths: [f64; 4],
    /// palm width across
    pub palm_w: f64,
    /// palm thickness, from the side picture
    pub thick: Option<f64>,
    /// skin colour of the back of the hand (sRGB 0..1)
    pub skin: [f64; 3],
}

fn runs(row: &[bool]) -> Vec<(usize, usize)> {
    let mut out = Vec::new();
    let mut i = 0;
    while i < row.len() {
        if row[i] {
            let j0 = i;
            while i < row.len() && row[i] {
                i += 1;
            }
            out.push((j0, i - 1));
        } else {
            i += 1;
        }
    }
    out
}

fn median(mut v: Vec<f64>) -> f64 {
    if v.is_empty() {
        return 0.0;
    }
    v.sort_by(|a, b| a.total_cmp(b));
    v[v.len() / 2]
}

/// The hand alone, upright: keeps the largest piece that reaches the top edge (the arm and hand;
/// clothes or a body part beside it in the picture drop out), then turns it so the line from the
/// middle of the arm at the top to the lowest fingertip points straight down. Returns the mask
/// and the turn (radians, about the picture's centre).
fn upright(m: &Mask) -> (Mask, f64) {
    let (w, h) = (m.w, m.h);
    let mut lab = vec![0u32; w * h];
    let mut best = (0u32, 0usize);
    let mut next = 1u32;
    for i in 0..w {
        if !m.m[i] || lab[i] != 0 {
            continue;
        }
        let mut stack = vec![i];
        lab[i] = next;
        let mut n = 0usize;
        while let Some(k) = stack.pop() {
            n += 1;
            let (x, y) = (k % w, k / w);
            let mut push = |q: usize| {
                if m.m[q] && lab[q] == 0 {
                    lab[q] = next;
                    stack.push(q);
                }
            };
            if x > 0 { push(k - 1); }
            if x + 1 < w { push(k + 1); }
            if y > 0 { push(k - w); }
            if y + 1 < h { push(k + w); }
        }
        if n > best.1 {
            best = (next, n);
        }
        next += 1;
    }
    if best.1 == 0 {
        return (Mask { w, h, m: m.m.clone() }, 0.0);
    }
    let keep: Vec<bool> = lab.iter().map(|&l| l == best.0).collect();
    // top: the middle of the kept pixels in the top 3% of rows; tip: the lowest kept pixel
    let (mut sx, mut n) = (0.0, 0.0);
    for y in 0..(h * 3 / 100).max(1) {
        for x in 0..w {
            if keep[y * w + x] {
                sx += x as f64;
                n += 1.0;
            }
        }
    }
    let low = (0..h).rev().find(|&y| (0..w).any(|x| keep[y * w + x])).unwrap_or(h - 1);
    let lx: Vec<f64> = (0..w).filter(|&x| keep[low * w + x]).map(|x| x as f64).collect();
    let tipx = lx.iter().sum::<f64>() / lx.len().max(1) as f64;
    let topx = if n > 0.0 { sx / n } else { tipx };
    let ang = (tipx - topx).atan2(low as f64);
    if ang.abs() < 0.06 {
        return (Mask { w, h, m: keep }, 0.0);
    }
    // turn by -ang about the centre (sample the source for each output pixel)
    let (cx, cy) = (w as f64 / 2.0, h as f64 / 2.0);
    let (c, sn) = (ang.cos(), ang.sin());
    let mut out = vec![false; w * h];
    for y in 0..h {
        for x in 0..w {
            let (dx, dy) = (x as f64 - cx, y as f64 - cy);
            // output (dx,dy) came from source rotated by +ang
            let sx = cx + c * dx + sn * dy;
            let sy = cy - sn * dx + c * dy;
            if sx >= 0.0 && sy >= 0.0 && (sx as usize) < w && (sy as usize) < h {
                out[y * w + x] = keep[sy as usize * w + sx as usize];
            }
        }
    }
    (Mask { w, h, m: out }, ang)
}

/// A close-up drawn the other way up (fingers pointing up, the sleeve at the bottom edge) is
/// turned over so the wrist is at the top. Returns the mask and whether it was turned.
fn wrist_up(m: &Mask) -> (Mask, bool) {
    let (w, h) = (m.w, m.h);
    let row = |j: usize| (0..w).filter(|&i| m.m[j * w + i]).count();
    let (top, bot) = ((0..3.min(h)).map(row).sum::<usize>(), (h.saturating_sub(3)..h).map(row).sum::<usize>());
    if bot > top {
        let mut out = vec![false; w * h];
        for j in 0..h {
            out[j * w..(j + 1) * w].copy_from_slice(&m.m[(h - 1 - j) * w..(h - j) * w]);
        }
        (Mask { w, h, m: out }, true)
    } else {
        (Mask { w, h, m: m.m.clone() }, false)
    }
}

pub fn measure(back: &Cut, side: Option<&Cut>) -> Result<HandShape, String> {
    let (bm, flipped) = wrist_up(&back.mask);
    let (up, ang) = upright(&bm);
    let m = &up;
    let (w, h) = (m.w, m.h);
    let (cx, cy, ca, sa) = (w as f64 / 2.0, h as f64 / 2.0, ang.cos(), ang.sin());
    let src = |x: usize, y: usize| -> (usize, usize) {
        let (dx, dy) = (x as f64 - cx, y as f64 - cy);
        let sx = (cx + ca * dx + sa * dy).clamp(0.0, w as f64 - 1.0);
        let sy = (cy - sa * dx + ca * dy).clamp(0.0, h as f64 - 1.0);
        let sy = if flipped { h as f64 - 1.0 - sy } else { sy };
        (sx as usize, sy as usize)
    };
    let row = |j: usize| -> Vec<bool> { m.m[j * w..(j + 1) * w].to_vec() };
    // runs wider than 1% of the picture, so stray pixels don't count as fingers
    let min_run = (w / 100).max(2);
    let rs: Vec<Vec<(usize, usize)>> = (0..h).map(|j| runs(&row(j)).into_iter().filter(|(a, b)| b - a + 1 >= min_run).collect()).collect();
    // the wrist: the narrowest row in the top 30% of the picture
    let width = |j: usize| rs[j].iter().map(|(a, b)| b - a + 1).max().unwrap_or(0);
    let wr = (0..(h * 3 / 10).max(1)).min_by_key(|&j| width(j)).unwrap_or(0);
    // where the fingers part: the first row with four or more runs that lasts 5 rows
    let base = (wr..h.saturating_sub(5))
        .find(|&j| (j..j + 5).all(|k| rs[k].len() >= 4))
        .ok_or("hand close-up: couldn't find four separate fingers; the fingers need white space between them")?;
    // follow each run down from just below the web to its tip
    let start = (base + 3).min(h - 1);
    let mut fingers: Vec<(f64, f64, f64)> = Vec::new(); // (centre x, visible length rows, median width)
    for &(a, b) in &rs[start] {
        let mut c = (a + b) / 2;
        let mut j = start;
        let mut ws = Vec::new();
        while j < h {
            let Some(&(x, y)) = rs[j].iter().find(|(x, y)| *x <= c && c <= *y) else { break };
            c = (x + y) / 2;
            ws.push((y - x + 1) as f64);
            j += 1;
        }
        fingers.push(((a + b) as f64 / 2.0, (j - base) as f64, median(ws)));
    }
    if fingers.len() < 4 {
        return Err("hand close-up: fewer than four fingers below the palm".into());
    }
    // the four longest are the fingers; a fifth (the thumb, if it reaches past the web) drops out
    fingers.sort_by(|a, b| b.1.total_cmp(&a.1));
    let mut four: Vec<(f64, f64, f64)> = fingers[..4].to_vec();
    four.sort_by(|a, b| a.0.total_cmp(&b.0));
    let tip = base as f64 + four.iter().map(|f| f.1).fold(0.0, f64::max);
    let len = (tip - wr as f64).max(1.0);
    // index finger next to the thumb: the thumb is the side that sticks out above the web; with no
    // thumb in sight, the little finger is the shorter of the two outer fingers
    let (mut left_out, mut right_out) = (0usize, 0usize);
    for j in wr..base {
        if let (Some(f), Some(l)) = (rs[j].first(), rs[j].last()) {
            if rs[j].len() >= 2 {
                if f.1 - f.0 < l.1 - l.0 {
                    left_out += 1;
                } else {
                    right_out += 1;
                }
            }
        }
    }
    let thumb_left = if left_out != right_out { left_out > right_out } else { four[0].1 > four[3].1 };
    if !thumb_left {
        four.reverse();
    }
    // palm width: the widest single run between the wrist and the web, below the thumb's base
    let palm_rows: Vec<usize> = (base - (base - wr) * 3 / 10..base).collect();
    let palm_w = median(palm_rows.iter().map(|&j| width(j) as f64).collect());
    // skin: the middle of the back of the hand
    let mut px: Vec<[f64; 3]> = Vec::new();
    for j in (wr + (base - wr) / 3)..(wr + 2 * (base - wr) / 3) {
        if let Some(&(a, b)) = rs[j].iter().max_by_key(|(a, b)| b - a) {
            for i in (a + (b - a) / 4)..(b - (b - a) / 4) {
                let (si, sj) = src(i, j);
                let [r, g, bb] = back.img.get(si * back.img.w / w, sj * back.img.h / h);
                px.push([r as f64 / 255.0, g as f64 / 255.0, bb as f64 / 255.0]);
            }
        }
    }
    let skin = [0, 1, 2].map(|k| median(px.iter().map(|p| p[k]).collect()));
    let thick = side.and_then(|s| {
        let (sw_, _) = wrist_up(&s.mask);
        let (smu, _) = upright(&sw_);
        let sm = &smu;
        // the side picture has the same wrist-to-tip length: thickness where the palm is, across
        // the middle of its length, at its thinnest (the thumb lies over part of it)
        let srs = |j: usize| runs(&sm.m[j * sm.w..(j + 1) * sm.w]).into_iter().map(|(a, b)| b - a + 1).max().unwrap_or(0);
        let rows = (sm.h * 45 / 100)..(sm.h * 65 / 100);
        let t = rows.map(srs).filter(|&t| t > 0).min()? as f64;
        Some(t / sm.h as f64)
    });
    let f = |x: f64| x / len;
    Ok(HandShape {
        palm: f(base as f64 - wr as f64),
        fingers: [f(four[0].1), f(four[1].1), f(four[2].1), f(four[3].1)],
        widths: [f(four[0].2), f(four[1].2), f(four[2].2), f(four[3].2)],
        palm_w: f(palm_w),
        thick,
        skin,
    })
}
