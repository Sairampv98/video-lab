//! Small RGB image and mask helpers (no dependencies).

use crate::png;

#[derive(Clone)]
pub struct Img {
    pub w: usize,
    pub h: usize,
    pub px: Vec<[u8; 3]>,
}

#[derive(Clone)]
pub struct Mask {
    pub w: usize,
    pub h: usize,
    pub m: Vec<bool>,
}

pub fn luma(c: [u8; 3]) -> f32 {
    0.299 * c[0] as f32 + 0.587 * c[1] as f32 + 0.114 * c[2] as f32
}

pub fn chroma(c: [u8; 3]) -> f32 {
    let mx = c[0].max(c[1]).max(c[2]) as f32;
    let mn = c[0].min(c[1]).min(c[2]) as f32;
    mx - mn
}

pub fn cdist(a: [u8; 3], b: [u8; 3]) -> f32 {
    let d = |i: usize| (a[i] as f32 - b[i] as f32).powi(2);
    (d(0) + d(1) + d(2)).sqrt()
}

impl Img {
    pub fn new(w: usize, h: usize, c: [u8; 3]) -> Img {
        Img { w, h, px: vec![c; w * h] }
    }

    /// Decode a PNG; transparent pixels are laid over light gray so they read as background.
    pub fn load_png_bytes(data: &[u8]) -> Result<(Img, Option<Mask>), String> {
        let d = png::decode(data)?;
        let (w, h) = (d.w as usize, d.h as usize);
        let mut px = Vec::with_capacity(w * h);
        let mut alpha = Vec::with_capacity(w * h);
        let mut any_clear = false;
        for p in d.rgba.chunks(4) {
            let a = p[3] as f32 / 255.0;
            if p[3] < 250 {
                any_clear = true;
            }
            let mix = |c: u8| (c as f32 * a + 238.0 * (1.0 - a)).round() as u8;
            px.push([mix(p[0]), mix(p[1]), mix(p[2])]);
            alpha.push(p[3] >= 128);
        }
        let m = if any_clear { Some(Mask { w, h, m: alpha }) } else { None };
        Ok((Img { w, h, px }, m))
    }

    pub fn load(path: &str) -> Result<(Img, Option<Mask>), String> {
        let data = std::fs::read(path).map_err(|e| format!("cannot read {path}: {e}"))?;
        Img::load_png_bytes(&data).map_err(|e| format!("{path}: {e} (use a PNG or JPEG picture)"))
    }

    pub fn save(&self, path: &str) -> Result<(), String> {
        let mut raw = Vec::with_capacity(self.w * self.h * 3);
        for p in &self.px {
            raw.extend_from_slice(p);
        }
        std::fs::write(path, png::encode_rgb(self.w as u32, self.h as u32, &raw))
            .map_err(|e| format!("cannot write {path}: {e}"))
    }

    pub fn get(&self, x: usize, y: usize) -> [u8; 3] {
        self.px[y * self.w + x]
    }

    pub fn crop(&self, x0: usize, y0: usize, w: usize, h: usize) -> Img {
        let mut px = Vec::with_capacity(w * h);
        for y in y0..y0 + h {
            px.extend_from_slice(&self.px[y * self.w + x0..y * self.w + x0 + w]);
        }
        Img { w, h, px }
    }

    /// Bilinear sample at continuous pixel coordinates (pixel centres at i + 0.5).
    pub fn sample(&self, x: f32, y: f32) -> [f32; 3] {
        let fx = (x - 0.5).clamp(0.0, (self.w - 1) as f32);
        let fy = (y - 0.5).clamp(0.0, (self.h - 1) as f32);
        let (x0, y0) = (fx.floor() as usize, fy.floor() as usize);
        let (x1, y1) = ((x0 + 1).min(self.w - 1), (y0 + 1).min(self.h - 1));
        let (tx, ty) = (fx - x0 as f32, fy - y0 as f32);
        let mut out = [0.0; 3];
        for i in 0..3 {
            let a = self.get(x0, y0)[i] as f32 * (1.0 - tx) + self.get(x1, y0)[i] as f32 * tx;
            let b = self.get(x0, y1)[i] as f32 * (1.0 - tx) + self.get(x1, y1)[i] as f32 * tx;
            out[i] = a * (1.0 - ty) + b * ty;
        }
        out
    }

    pub fn resize(&self, w: usize, h: usize) -> Img {
        let sx = self.w as f32 / w as f32;
        let sy = self.h as f32 / h as f32;
        let mut px = Vec::with_capacity(w * h);
        for y in 0..h {
            for x in 0..w {
                let c = self.sample((x as f32 + 0.5) * sx, (y as f32 + 0.5) * sy);
                px.push([c[0].round() as u8, c[1].round() as u8, c[2].round() as u8]);
            }
        }
        Img { w, h, px }
    }

    pub fn flip_x(&self) -> Img {
        let mut o = self.clone();
        for y in 0..self.h {
            for x in 0..self.w {
                o.px[y * self.w + x] = self.px[y * self.w + (self.w - 1 - x)];
            }
        }
        o
    }

    /// Rotate by k quarter turns clockwise.
    pub fn rot90(&self, k: u32) -> Img {
        let mut cur = self.clone();
        for _ in 0..(k % 4) {
            let (w, h) = (cur.h, cur.w);
            let mut px = vec![[0u8; 3]; w * h];
            for y in 0..h {
                for x in 0..w {
                    // clockwise: new(x, y) = old(y, oldh - 1 - x)
                    px[y * w + x] = cur.px[(cur.h - 1 - x) * cur.w + y];
                }
            }
            cur = Img { w, h, px };
        }
        cur
    }

    /// Paste another image at (x0, y0).
    pub fn blit(&mut self, o: &Img, x0: usize, y0: usize) {
        for y in 0..o.h {
            for x in 0..o.w {
                if x0 + x < self.w && y0 + y < self.h {
                    self.px[(y0 + y) * self.w + x0 + x] = o.px[y * o.w + x];
                }
            }
        }
    }
}

impl Mask {
    pub fn new(w: usize, h: usize) -> Mask {
        Mask { w, h, m: vec![false; w * h] }
    }

    pub fn at(&self, x: i64, y: i64) -> bool {
        x >= 0 && y >= 0 && (x as usize) < self.w && (y as usize) < self.h && self.m[y as usize * self.w + x as usize]
    }

    pub fn count(&self) -> usize {
        self.m.iter().filter(|&&b| b).count()
    }

    pub fn bbox(&self) -> Option<(usize, usize, usize, usize)> {
        let (mut x0, mut y0, mut x1, mut y1) = (usize::MAX, usize::MAX, 0, 0);
        for y in 0..self.h {
            for x in 0..self.w {
                if self.m[y * self.w + x] {
                    x0 = x0.min(x);
                    y0 = y0.min(y);
                    x1 = x1.max(x);
                    y1 = y1.max(y);
                }
            }
        }
        if x0 == usize::MAX {
            None
        } else {
            Some((x0, y0, x1 - x0 + 1, y1 - y0 + 1))
        }
    }

    pub fn crop(&self, x0: usize, y0: usize, w: usize, h: usize) -> Mask {
        let mut m = Vec::with_capacity(w * h);
        for y in y0..y0 + h {
            m.extend_from_slice(&self.m[y * self.w + x0..y * self.w + x0 + w]);
        }
        Mask { w, h, m }
    }

    /// Connected components (8-connected). Returns labels (0 = none) and sizes (index = label - 1).
    pub fn components(&self) -> (Vec<u32>, Vec<usize>) {
        let mut lab = vec![0u32; self.w * self.h];
        let mut sizes = Vec::new();
        let mut stack = Vec::new();
        for start in 0..self.w * self.h {
            if !self.m[start] || lab[start] != 0 {
                continue;
            }
            let id = sizes.len() as u32 + 1;
            let mut n = 0;
            lab[start] = id;
            stack.push(start);
            while let Some(i) = stack.pop() {
                n += 1;
                let (x, y) = ((i % self.w) as i64, (i / self.w) as i64);
                for dy in -1..=1 {
                    for dx in -1..=1 {
                        let (nx, ny) = (x + dx, y + dy);
                        if self.at(nx, ny) {
                            let j = ny as usize * self.w + nx as usize;
                            if lab[j] == 0 {
                                lab[j] = id;
                                stack.push(j);
                            }
                        }
                    }
                }
            }
            sizes.push(n);
        }
        (lab, sizes)
    }

    /// Keep components at least `frac` of the largest one.
    pub fn keep_big(&self, frac: f32) -> Mask {
        let (lab, sizes) = self.components();
        let big = sizes.iter().copied().max().unwrap_or(0);
        let mut o = Mask::new(self.w, self.h);
        for i in 0..lab.len() {
            if lab[i] > 0 && sizes[lab[i] as usize - 1] as f32 >= frac * big as f32 {
                o.m[i] = true;
            }
        }
        o
    }

    /// Fill holes: empty regions that do not touch the border become filled.
    pub fn fill_holes(&self) -> Mask {
        let inv = Mask { w: self.w, h: self.h, m: self.m.iter().map(|b| !b).collect() };
        let (lab, _) = inv.components();
        let mut border = std::collections::HashSet::new();
        for x in 0..self.w {
            border.insert(lab[x]);
            border.insert(lab[(self.h - 1) * self.w + x]);
        }
        for y in 0..self.h {
            border.insert(lab[y * self.w]);
            border.insert(lab[y * self.w + self.w - 1]);
        }
        let mut o = self.clone();
        for i in 0..lab.len() {
            if lab[i] > 0 && !border.contains(&lab[i]) {
                o.m[i] = true;
            }
        }
        o
    }

    pub fn erode(&self, r: i64) -> Mask {
        let mut o = Mask::new(self.w, self.h);
        for y in 0..self.h as i64 {
            for x in 0..self.w as i64 {
                let mut all = true;
                'outer: for dy in -r..=r {
                    for dx in -r..=r {
                        if dx * dx + dy * dy <= r * r && !self.at(x + dx, y + dy) {
                            all = false;
                            break 'outer;
                        }
                    }
                }
                o.m[y as usize * self.w + x as usize] = all;
            }
        }
        o
    }

    pub fn dilate(&self, r: i64) -> Mask {
        let mut o = Mask::new(self.w, self.h);
        for y in 0..self.h as i64 {
            for x in 0..self.w as i64 {
                let mut any = false;
                'outer: for dy in -r..=r {
                    for dx in -r..=r {
                        if dx * dx + dy * dy <= r * r && self.at(x + dx, y + dy) {
                            any = true;
                            break 'outer;
                        }
                    }
                }
                o.m[y as usize * self.w + x as usize] = any;
            }
        }
        o
    }

    pub fn to_img(&self) -> Img {
        Img { w: self.w, h: self.h, px: self.m.iter().map(|&b| if b { [255; 3] } else { [0; 3] }).collect() }
    }

    pub fn from_img(img: &Img) -> Mask {
        Mask { w: img.w, h: img.h, m: img.px.iter().map(|&c| luma(c) > 127.0).collect() }
    }

    pub fn flip_x(&self) -> Mask {
        Mask::from_img(&self.to_img().flip_x())
    }

    pub fn rot90(&self, k: u32) -> Mask {
        Mask::from_img(&self.to_img().rot90(k))
    }

    /// Intersection over union after resizing `o` to this mask's size.
    pub fn iou(&self, o: &Mask) -> f32 {
        let r = Mask::from_img(&o.to_img().resize(self.w, self.h));
        let (mut i, mut u) = (0, 0);
        for k in 0..self.m.len() {
            if self.m[k] && r.m[k] {
                i += 1;
            }
            if self.m[k] || r.m[k] {
                u += 1;
            }
        }
        if u == 0 {
            0.0
        } else {
            i as f32 / u as f32
        }
    }
}

/// Fill pixels outside the mask with nearby inside colours, so bilinear lookups at the
/// silhouette edge never pick up background.
pub fn bleed(img: &Img, mask: &Mask, passes: usize) -> Img {
    let mut out = img.clone();
    let mut known = mask.m.clone();
    let (w, h) = (img.w as i64, img.h as i64);
    for _ in 0..passes {
        let mut next = known.clone();
        let mut upd = Vec::new();
        for y in 0..h {
            for x in 0..w {
                let i = (y * w + x) as usize;
                if known[i] {
                    continue;
                }
                let (mut s, mut n) = ([0u32; 3], 0);
                for (dx, dy) in [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)] {
                    let (nx, ny) = (x + dx, y + dy);
                    if nx >= 0 && ny >= 0 && nx < w && ny < h {
                        let j = (ny * w + nx) as usize;
                        if known[j] {
                            for c in 0..3 {
                                s[c] += out.px[j][c] as u32;
                            }
                            n += 1;
                        }
                    }
                }
                if n > 0 {
                    upd.push((i, [(s[0] / n) as u8, (s[1] / n) as u8, (s[2] / n) as u8]));
                    next[i] = true;
                }
            }
        }
        for (i, c) in upd {
            out.px[i] = c;
        }
        known = next;
    }
    // Whatever is left gets the mean colour.
    let (mut s, mut n) = ([0u64; 3], 0u64);
    for i in 0..mask.m.len() {
        if mask.m[i] {
            for c in 0..3 {
                s[c] += img.px[i][c] as u64;
            }
            n += 1;
        }
    }
    let mean = if n > 0 { [(s[0] / n) as u8, (s[1] / n) as u8, (s[2] / n) as u8] } else { [128; 3] };
    for i in 0..known.len() {
        if !known[i] {
            out.px[i] = mean;
        }
    }
    out
}

/// How wide the line is that is drawn round the figure, in pixels, or None for a picture without one (a photo, a render,
/// a painting). A drawn line is dark at the edge and ends at once: a little further in, the colour behind it is back. A
/// surface that only gets darker towards its edge does that slowly, and in few places.
pub fn drawn_line(img: &Img, mask: &Mask) -> Option<f32> {
    let (x0, y0, x1, y1) = mask.bbox()?;
    let h = (x1.saturating_sub(x0)).max(y1.saturating_sub(y0)) as f32;
    let (w, n) = (mask.w, mask.m.len());
    // the nearest edge pixel of each pixel in the band along the edge, and the distance to it
    let mut near = vec![u32::MAX; n];
    let mut dist = vec![f32::INFINITY; n];
    let mut todo = std::collections::VecDeque::new();
    for i in 0..n {
        let (x, y) = ((i % w) as i64, (i / w) as i64);
        if mask.m[i] && !(mask.at(x - 1, y) && mask.at(x + 1, y) && mask.at(x, y - 1) && mask.at(x, y + 1)) {
            near[i] = i as u32;
            dist[i] = 0.0;
            todo.push_back(i);
        }
    }
    let (line, back, deep) = ((0.005 * h).max(1.5), (0.014 * h).max(4.0), (0.024 * h).max(7.0));
    while let Some(i) = todo.pop_front() {
        let e = near[i] as usize;
        for dy in -1..=1i64 {
            for dx in -1..=1i64 {
                let (x, y) = ((i % w) as i64 + dx, (i / w) as i64 + dy);
                if !mask.at(x, y) {
                    continue;
                }
                let j = y as usize * w + x as usize;
                let d = ((x - (e % w) as i64) as f32).hypot((y - (e / w) as i64) as f32);
                if d < dist[j] && d <= deep {
                    dist[j] = d;
                    near[j] = e as u32;
                    todo.push_back(j);
                }
            }
        }
    }
    let mut at: std::collections::HashMap<u32, Vec<(f32, f32)>> = std::collections::HashMap::new();
    for i in 0..n {
        if near[i] != u32::MAX {
            at.entry(near[i]).or_default().push((dist[i], luma(img.px[i])));
        }
    }
    let (mut places, mut widths) = (0usize, Vec::new());
    for v in at.values_mut() {
        v.sort_by(|a, b| a.0.total_cmp(&b.0));
        let mut inside: Vec<f32> = v.iter().filter(|q| q.0 > back).map(|q| q.1).collect();
        if inside.is_empty() {
            continue;
        }
        inside.sort_by(f32::total_cmp);
        let c = inside[inside.len() / 2];
        // on black cloth a line can't be told
        if c < 35.0 {
            continue;
        }
        places += 1;
        let Some(k) = v.iter().position(|q| q.0 <= line && q.1 < 0.7 * c) else { continue };
        if let Some(q) = v[k..].iter().find(|q| q.0 <= back && q.1 > 0.88 * c) {
            widths.push(q.0);
        }
    }
    if places < 50 || (widths.len() as f32) < 0.7 * places as f32 {
        return None;
    }
    widths.sort_by(f32::total_cmp);
    // a pen line is thicker in some places; where another line meets it, it is no measure
    Some(widths[widths.len() * 19 / 20].min(2.0 * widths[widths.len() / 2]))
}

/// The squared distance, in pixels, from every pixel to the nearest one that is `on` (Felzenszwalb and Huttenlocher).
fn dist2(on: &[bool], w: usize, h: usize) -> Vec<f32> {
    let far = ((w + h) * (w + h)) as f64;
    let line = |f: &[f64]| -> Vec<f64> {
        let n = f.len();
        let (mut v, mut z, mut k) = (vec![0usize; n], vec![0f64; n + 1], 0usize);
        (z[0], z[1]) = (f64::NEG_INFINITY, f64::INFINITY);
        for q in 1..n {
            let cut = |p: usize| ((f[q] + (q * q) as f64) - (f[p] + (p * p) as f64)) / (2.0 * (q - p) as f64);
            let mut s = cut(v[k]);
            while s <= z[k] {
                k -= 1;
                s = cut(v[k]);
            }
            k += 1;
            (v[k], z[k], z[k + 1]) = (q, s, f64::INFINITY);
        }
        k = 0;
        (0..n)
            .map(|q| {
                while z[k + 1] < q as f64 {
                    k += 1;
                }
                (q as f64 - v[k] as f64).powi(2) + f[v[k]]
            })
            .collect()
    };
    let mut d: Vec<f64> = on.iter().map(|&o| if o { 0.0 } else { far }).collect();
    for row in d.chunks_mut(w) {
        let r = line(row);
        row.copy_from_slice(&r);
    }
    for x in 0..w {
        let c = line(&(0..h).map(|y| d[y * w + x]).collect::<Vec<_>>());
        for (y, c) in c.into_iter().enumerate() {
            d[y * w + x] = c;
        }
    }
    d.into_iter().map(|v| v as f32).collect()
}

/// The squared depth of every pixel in the figure; past the picture's border is outside too.
fn depth2(mask: &Mask) -> Vec<f32> {
    let (w, h) = (mask.w, mask.h);
    let mut deep = dist2(&mask.m.iter().map(|m| !m).collect::<Vec<_>>(), w, h);
    for (i, d) in deep.iter_mut().enumerate() {
        let (x, y) = (i % w, i / w);
        let b = (x + 1).min(w - x).min(y + 1).min(h - y) as f32;
        *d = d.min(b * b);
    }
    deep
}

/// The figure without its outermost pixels, which are half background: on a white page they are pale, and spread over the
/// side of an arm they made pale patches. One pixel goes always, and more while the colour still leans towards the page's
/// (a soft edge). A part too thin to lose them stays whole.
fn without_fringe(img: &Img, mask: &Mask) -> Mask {
    let (w, h) = (mask.w, mask.h);
    let deep = depth2(mask);
    let middle = |keep: &dyn Fn(usize) -> bool| -> Option<f32> {
        let mut v: Vec<f32> = (0..deep.len()).filter(|&i| keep(i)).map(|i| luma(img.px[i])).collect();
        v.sort_by(f32::total_cmp);
        v.get(v.len() / 2).copied()
    };
    let band = |lo: f32, hi: f32| middle(&|i| deep[i] > lo * lo && deep[i] <= hi * hi);
    let most = (0.005 * h as f32).ceil().max(3.0);
    let near = dist2(&mask.m, w, h);
    let page = middle(&|i| near[i] > most * most && near[i] <= 9.0 * most * most);
    let mut r = 1.0;
    if let (Some(inside), Some(page)) = (band(most + 2.0, most + 6.0), page) {
        while r < most && band(r, r + 1.0).is_some_and(|c| (c - inside) * (page - inside).signum() > 5.0) {
            r += 1.0;
        }
    }
    let mut inner = Mask { w, h, m: deep.iter().map(|&d| d > r * r).collect() };
    let reach = dist2(&inner.m, w, h);
    for i in 0..inner.m.len() {
        inner.m[i] |= mask.m[i] && reach[i] > (2.0 * r + 1.0).powi(2);
    }
    inner
}

/// The picture as paint for the surface: bled past the edge, and without a line drawn round the figure. That line marks
/// where the figure ends in this one picture; on the model the same place is the middle of an arm's side, and the line
/// came out there as a dark band.
pub fn paint(img: &Img, mask: &Mask, passes: usize) -> Img {
    let Some(width) = drawn_line(img, mask) else { return bleed(img, &without_fringe(img, mask), passes + 8) };
    // one pixel more: the line's inner rim is soft
    let r = width.ceil() as i64 + 1;
    let (w, h) = (mask.w, mask.h);
    let deep = depth2(mask);
    let within = |k: i64| (k * k) as f32;
    let mut inner = Mask { w, h, m: deep.iter().map(|&d| d > within(r)).collect() };
    // a part thinner than its two lines has nothing behind them: it stays as it is drawn
    let reach = dist2(&inner.m, w, h);
    for i in 0..inner.m.len() {
        inner.m[i] |= mask.m[i] && reach[i] > within(3 * r);
    }
    // Another line close to the edge (between two fingers) is no colour to fill with: near the edge, a place much darker
    // than most of what lies round it gives nothing on.
    let mut from = inner.clone();
    let mut round = Vec::new();
    for i in 0..inner.m.len() {
        if !inner.m[i] || deep[i] > within(5 * r) {
            continue;
        }
        let (x, y) = ((i % mask.w) as i64, (i / mask.w) as i64);
        round.clear();
        for dy in (-3 * r..=3 * r).step_by(2) {
            for dx in (-3 * r..=3 * r).step_by(2) {
                if dx * dx + dy * dy <= 9 * r * r && inner.at(x + dx, y + dy) {
                    round.push(luma(img.px[(y + dy) as usize * mask.w + (x + dx) as usize]));
                }
            }
        }
        round.push(luma(img.px[i]));
        let k = round.len() * 3 / 5;
        let most = *round.select_nth_unstable_by(k, f32::total_cmp).1;
        from.m[i] = luma(img.px[i]) >= 0.8 * most;
    }
    let mut out = bleed(img, &from, passes + 6 * r as usize);
    for i in 0..inner.m.len() {
        if inner.m[i] {
            out.px[i] = img.px[i];
        }
    }
    out
}

/// Upscale a mask with bilinear filtering into a soft greyscale image (smoother outlines).
/// The mask is blurred first (sigma in source pixels), so the 50% outline is smooth, not a pixel staircase.
pub fn soft_mask(mask: &Mask, w: usize, h: usize) -> Img {
    // Upscale first, then blur at the target size. Blurring at the source size and upscaling
    // bilinearly leaves a kink in the outline at every source pixel, which shows as stripes
    // in the shading once the outline is extruded.
    let up = mask.to_img().resize(w, h);
    let scale = (w as f32 / mask.w.max(1) as f32).max(h as f32 / mask.h.max(1) as f32).max(1.0);
    let sigma = 1.2f32 * scale;
    let r = (sigma * 3.0).ceil() as i64;
    let k: Vec<f32> = (-r..=r).map(|i| (-(i * i) as f32 / (2.0 * sigma * sigma)).exp()).collect();
    let ks: f32 = k.iter().sum();
    let (mw, mh) = (w as i64, h as i64);
    let src: Vec<f32> = up.px.iter().map(|p| p[0] as f32 / 255.0).collect();
    let mut tmp = vec![0.0f32; src.len()];
    for y in 0..mh {
        for x in 0..mw {
            let mut a = 0.0;
            for (j, kv) in k.iter().enumerate() {
                let xx = (x + j as i64 - r).clamp(0, mw - 1);
                a += kv * src[(y * mw + xx) as usize];
            }
            tmp[(y * mw + x) as usize] = a / ks;
        }
    }
    let mut blur = vec![0.0f32; src.len()];
    for y in 0..mh {
        for x in 0..mw {
            let mut a = 0.0;
            for (j, kv) in k.iter().enumerate() {
                let yy = (y + j as i64 - r).clamp(0, mh - 1);
                a += kv * tmp[(yy * mw + x) as usize];
            }
            blur[(y * mw + x) as usize] = a / ks;
        }
    }
    Img { w, h, px: blur.iter().map(|&v| { let c = (v * 255.0).round() as u8; [c, c, c] }).collect() }
}

impl Mask {
    /// Fill each row and each column between its first and last pixel, and keep what both agree on.
    /// Closes see-through parts (glass) of hard-surface props without bridging gaps that are open on both axes.
    pub fn fill_spans(&self) -> Mask {
        let (w, h) = (self.w, self.h);
        let mut rows = Mask::new(w, h);
        for y in 0..h {
            let xs: Vec<usize> = (0..w).filter(|&x| self.m[y * w + x]).collect();
            if let (Some(&a), Some(&b)) = (xs.first(), xs.last()) {
                for x in a..=b {
                    rows.m[y * w + x] = true;
                }
            }
        }
        let mut cols = Mask::new(w, h);
        for x in 0..w {
            let ys: Vec<usize> = (0..h).filter(|&y| self.m[y * w + x]).collect();
            if let (Some(&a), Some(&b)) = (ys.first(), ys.last()) {
                for y in a..=b {
                    cols.m[y * w + x] = true;
                }
            }
        }
        // Union: a see-through part (glass) open on one side is still closed by the other
        // direction's span. It also closes C-shaped notches; use --keep-gaps for those props.
        Mask { w, h, m: (0..w * h).map(|i| rows.m[i] || cols.m[i]).collect() }
    }
}
