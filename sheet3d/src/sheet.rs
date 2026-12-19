//! Find the bordered panels of a character sheet and cut the subject out of each one.

use crate::img::{chroma, cdist, luma, Img, Mask};

#[derive(Clone, Debug)]
pub struct Panel {
    /// Interior rectangle (inside the border), in sheet pixels.
    pub x: usize,
    pub y: usize,
    pub w: usize,
    pub h: usize,
}

/// The order most character sheets use (and the one in the supplied sheets).
pub const DEFAULT_ORDER: [&str; 6] = ["front", "back", "left", "right", "top", "bottom"];

/// Find rectangular panels drawn with dark outlines. Falls back to the whole picture as one panel.
pub fn find_panels(img: &Img) -> Vec<Panel> {
    let dark = Mask { w: img.w, h: img.h, m: img.px.iter().map(|&c| luma(c) < 150.0).collect() };
    let (lab, sizes) = dark.components();
    let n = sizes.len();
    let mut bb = vec![(usize::MAX, usize::MAX, 0usize, 0usize); n];
    for y in 0..img.h {
        for x in 0..img.w {
            let l = lab[y * img.w + x];
            if l > 0 {
                let b = &mut bb[l as usize - 1];
                b.0 = b.0.min(x);
                b.1 = b.1.min(y);
                b.2 = b.2.max(x);
                b.3 = b.3.max(y);
            }
        }
    }
    let mut panels = Vec::new();
    for k in 0..n {
        let (x0, y0, x1, y1) = bb[k];
        let (w, h) = (x1 + 1 - x0, y1 + 1 - y0);
        if w < 40 || h < 40 || sizes[k] < (w + h) {
            continue;
        }
        // Pixels must sit on the box edges, and every edge must be mostly drawn.
        let band = 4usize;
        let (mut on_edge, mut top, mut bot, mut lef, mut rig) = (0usize, vec![false; w], vec![false; w], vec![false; h], vec![false; h]);
        for y in y0..=y1 {
            for x in x0..=x1 {
                if lab[y * img.w + x] as usize != k + 1 {
                    continue;
                }
                let near = x - x0 < band || x1 - x < band || y - y0 < band || y1 - y < band;
                if near {
                    on_edge += 1;
                }
                if y - y0 < band {
                    top[x - x0] = true;
                }
                if y1 - y < band {
                    bot[x - x0] = true;
                }
                if x - x0 < band {
                    lef[y - y0] = true;
                }
                if x1 - x < band {
                    rig[y - y0] = true;
                }
            }
        }
        let cover = |v: &Vec<bool>| v.iter().filter(|&&b| b).count() as f32 / v.len() as f32;
        if (on_edge as f32) < 0.85 * sizes[k] as f32 {
            continue;
        }
        if cover(&top) < 0.7 || cover(&bot) < 0.7 || cover(&lef) < 0.7 || cover(&rig) < 0.7 {
            continue;
        }
        // Border thickness: walk inward from the left edge at mid-height.
        let ym = (y0 + y1) / 2;
        let mut t = 0;
        while x0 + t < x1 && lab[ym * img.w + x0 + t] as usize == k + 1 {
            t += 1;
        }
        let inset = t.max(1) + 3;
        if w <= 2 * inset + 10 || h <= 2 * inset + 10 {
            continue;
        }
        panels.push(Panel { x: x0 + inset, y: y0 + inset, w: w - 2 * inset, h: h - 2 * inset });
    }
    if panels.is_empty() {
        return vec![Panel { x: 0, y: 0, w: img.w, h: img.h }];
    }
    // Reading order: rows by top edge, then left to right.
    panels.sort_by_key(|p| p.y);
    let mut rows: Vec<Vec<Panel>> = Vec::new();
    for p in panels {
        if let Some(r) = rows.last_mut() {
            let ry = r[0].y as i64;
            let tol = (r[0].h.min(p.h) / 2) as i64;
            if (p.y as i64 - ry).abs() <= tol {
                r.push(p);
                continue;
            }
        }
        rows.push(vec![p]);
    }
    let mut out = Vec::new();
    for mut r in rows {
        r.sort_by_key(|p| p.x);
        out.extend(r);
    }
    out
}

#[derive(Clone, Copy, Debug)]
pub struct SegParams {
    /// How far (luma) below the background a grey pixel can be and still count as background (shadows).
    pub shadow: f32,
    /// Colour saturation below which a pixel can be background.
    pub grey: f32,
    /// Largest colour step between neighbouring background pixels.
    pub step: f32,
    /// Props: keep holes the subject surrounds (a mug handle's gap) where they show the
    /// background's own colour, instead of filling every enclosed region.
    pub keep_holes: bool,
}

impl Default for SegParams {
    fn default() -> Self {
        SegParams { shadow: 38.0, grey: 24.0, step: 14.0, keep_holes: false }
    }
}

/// Cut the subject out of one panel: grow the background in from the panel edge.
pub fn segment(img: &Img, p: &SegParams) -> Mask {
    let (w, h) = (img.w, img.h);
    // Background colour: median of the outer ring.
    let mut ring = Vec::new();
    for x in 0..w {
        for y in [0, 1, h - 2, h - 1] {
            ring.push(img.get(x, y));
        }
    }
    for y in 0..h {
        for x in [0, 1, w - 2, w - 1] {
            ring.push(img.get(x, y));
        }
    }
    let med = |i: usize| {
        let mut v: Vec<u8> = ring.iter().map(|c| c[i]).collect();
        v.sort();
        v[v.len() / 2]
    };
    let bg = [med(0), med(1), med(2)];
    let bl = luma(bg);
    let bg_like = |c: [u8; 3]| {
        let l = luma(c);
        chroma(c) < p.grey && l > bl - p.shadow && l < bl + 30.0 && cdist(c, bg) < p.shadow * 1.6
    };
    let mut isbg = vec![false; w * h];
    let mut stack = Vec::new();
    for x in 0..w {
        for y in [0, h - 1] {
            let i = y * w + x;
            if bg_like(img.px[i]) && !isbg[i] {
                isbg[i] = true;
                stack.push(i);
            }
        }
    }
    for y in 0..h {
        for x in [0, w - 1] {
            let i = y * w + x;
            if bg_like(img.px[i]) && !isbg[i] {
                isbg[i] = true;
                stack.push(i);
            }
        }
    }
    while let Some(i) = stack.pop() {
        let (x, y) = ((i % w) as i64, (i / w) as i64);
        for (dx, dy) in [(-1i64, 0i64), (1, 0), (0, -1), (0, 1)] {
            let (nx, ny) = (x + dx, y + dy);
            if nx < 0 || ny < 0 || nx >= w as i64 || ny >= h as i64 {
                continue;
            }
            let j = ny as usize * w + nx as usize;
            if !isbg[j] && bg_like(img.px[j]) && cdist(img.px[j], img.px[i]) < p.step {
                isbg[j] = true;
                stack.push(j);
            }
        }
    }
    let raw = Mask { w, h, m: isbg.iter().map(|b| !b).collect() };
    // Open by one pixel to drop fringes, keep the big pieces, fill holes.
    let mut m = raw.erode(1).dilate(1).keep_big(0.08).fill_holes();
    if p.keep_holes {
        // Enclosed regions in almost exactly the background's colour (much stricter than the
        // shadow-tolerant test above, so white or grey parts of the prop stay) and big enough not
        // to be noise are holes through the prop.
        let near_bg = |c: [u8; 3]| cdist(c, bg) < p.step && chroma(c) < p.grey;
        let min_px = (0.0005 * (w * h) as f64).max(20.0) as usize;
        let mut seen = vec![false; w * h];
        for start in 0..w * h {
            if seen[start] || !m.m[start] || !near_bg(img.px[start]) {
                continue;
            }
            let mut region = vec![start];
            seen[start] = true;
            let mut k = 0;
            while k < region.len() {
                let i = region[k];
                k += 1;
                let (x, y) = (i % w, i / w);
                let mut nb = Vec::with_capacity(4);
                if x > 0 { nb.push(i - 1); }
                if x + 1 < w { nb.push(i + 1); }
                if y > 0 { nb.push(i - w); }
                if y + 1 < h { nb.push(i + w); }
                for j in nb {
                    if !seen[j] && m.m[j] && near_bg(img.px[j]) {
                        seen[j] = true;
                        region.push(j);
                    }
                }
            }
            if region.len() >= min_px {
                for i in region {
                    m.m[i] = false;
                }
            }
        }
    }
    m
}

/// One cut-out view: tight crop of the colour picture and its mask.
#[derive(Clone)]
pub struct Cut {
    pub img: Img,
    pub mask: Mask,
}

pub fn cut_panel(sheet: &Img, pan: &Panel, p: &SegParams, alpha: Option<&Mask>) -> Option<Cut> {
    let sub = sheet.crop(pan.x, pan.y, pan.w, pan.h);
    let mask = match alpha {
        Some(a) => a.crop(pan.x, pan.y, pan.w, pan.h).keep_big(0.08).fill_holes(),
        None => segment(&sub, p),
    };
    let (x, y, w, h) = mask.bbox()?;
    if w < 4 || h < 4 {
        return None;
    }
    Some(Cut { img: sub.crop(x, y, w, h), mask: mask.crop(x, y, w, h) })
}
