//! One build: sheet (or separate view pictures) in, engine script + model out.

use crate::face;
use crate::quad;
use crate::img::{Img, Mask};
use crate::prep::{self, Inputs, Kind};
use crate::sheet::{self, Cut, SegParams};
use crate::{script, skel};
use std::path::{Path, PathBuf};
use std::process::Command;

#[derive(Clone, Debug)]
pub struct Opts {
    pub sheet: Option<PathBuf>,
    /// Separate pictures per view (used instead of, or on top of, the sheet panels).
    pub files: Vec<(String, PathBuf)>,
    /// view name -> 1-based panel number.
    pub map: Vec<(String, usize)>,
    pub character: bool,
    pub kind: Option<Kind>,
    pub height: f64,
    pub out: PathBuf,
    pub run: bool,
    pub detail: f64,
    pub engine_dir: Option<PathBuf>,
    pub seg: SegParams,
    /// props: do not close see-through gaps
    pub keep_gaps: bool,
    /// props: which engine builds them ("sculta", "sculpta", or None = pick from the top view)
    pub prop_engine: Option<String>,
    /// two-legged characters: how far apart the built fingers fan (1 = the usual)
    pub finger_spread: f64,
    /// people: leave the hair one piece with the head, as it was before the skull (skull.rs)
    pub one_piece_hair: bool,
}

pub struct Report {
    pub notes: Vec<String>,
    pub out: PathBuf,
    pub script: PathBuf,
    pub glb: Option<PathBuf>,
    pub preview: Option<PathBuf>,
    pub log: String,
    pub size: [f64; 3],
    pub kind: Kind,
}

pub fn panel_map_default(n: usize) -> Vec<(String, usize)> {
    sheet::DEFAULT_ORDER.iter().enumerate().filter(|(i, _)| *i < n).map(|(i, v)| (v.to_string(), i + 1)).collect()
}


/// How much an angled picture's outline must overlap the one the front and side pictures predict to shape the model.
const AGREE: f64 = 0.90;

fn exe(name: &str) -> String {
    if cfg!(windows) {
        format!("{name}.exe")
    } else {
        name.to_string()
    }
}

/// Find an engine next to this program, in --engine-dir, or on PATH.
pub fn find_engine(name: &str, dir: Option<&Path>) -> PathBuf {
    let file = exe(name);
    if let Some(d) = dir {
        let p = d.join(&file);
        if p.exists() {
            return p;
        }
    }
    if let Ok(me) = std::env::current_exe() {
        if let Some(d) = me.parent() {
            let p = d.join(&file);
            if p.exists() {
                return p;
            }
        }
    }
    PathBuf::from(file)
}

/// Numbered picture of the panels found on a sheet, so the user can say which is which.
pub fn panel_overview(sheet_path: &Path) -> Result<(Img, usize), String> {
    let (img, _) = Img::load(sheet_path.to_str().unwrap())?;
    let panels = sheet::find_panels(&img);
    let mut out = img.clone();
    for (i, p) in panels.iter().enumerate() {
        crate::font::draw_number(&mut out, p.x + 4, p.y + 4, i + 1, 4);
    }
    Ok((out, panels.len()))
}

/// Builds the model. A two-legged character whose angled pictures fit the first build clearly better from other angles
/// (drawn sheets often turn their "45°" views only 20 or 25°) is built again with those angles (see yawfit.rs).
pub fn build(o: &Opts) -> Result<Report, String> {
    let rep = build_once(o)?;
    if !(o.character && o.run && rep.kind == Kind::Biped) {
        return Ok(rep);
    }
    let Some(glb) = rep.glb.clone().filter(|g| g.exists()) else { return Ok(rep) };
    let pics = crate::yawfit::shaping(&std::fs::read_to_string(&rep.script).unwrap_or_default());
    let Ok(fits) = crate::yawfit::fit(&o.out, &glb, &pics) else { return Ok(rep) };
    let (mut o2, mut moved) = (o.clone(), Vec::new());
    for ((_, deg), &(best, at_best, at_stated)) in pics.iter().zip(&fits) {
        if (best - deg).abs() < 10.0 || at_best - at_stated < 0.03 {
            continue;
        }
        let (old, new) = (format!("a{deg}"), format!("a{best}"));
        let hit = o2.files.iter_mut().map(|f| &mut f.0).chain(o2.map.iter_mut().map(|m| &mut m.0)).find(|k| **k == old);
        if let Some(k) = hit {
            *k = new;
            moved.push(format!(
                "the {deg}° picture fits the first build best seen from {best}° (outline {:.0}% there, {:.0}% at {deg}°), so the model was built again with it at {best}°: drawn sheets often turn their 45° views less",
                100.0 * at_best,
                100.0 * at_stated
            ));
        }
    }
    if moved.is_empty() {
        return Ok(rep);
    }
    // built again beside the first, and kept only if it matches the pictures better, each angled one at its best angle
    let first = crate::yawfit::total(&o.out, &glb, &pics).unwrap_or(0.0);
    o2.out = o.out.join("_angles");
    let _ = std::fs::remove_dir_all(&o2.out);
    let again = build_once(&o2)?;
    let pics2 = crate::yawfit::shaping(&std::fs::read_to_string(&again.script).unwrap_or_default());
    let second = again.glb.as_ref().map_or(Ok(0.0), |g| crate::yawfit::total(&o2.out, g, &pics2)).unwrap_or(0.0);
    let mut rep = if second > first {
        let entries: Vec<_> = std::fs::read_dir(&o2.out).map_err(|e| e.to_string())?.flatten().collect();
        for e in entries {
            let to = o.out.join(e.file_name());
            if e.path().is_file() {
                std::fs::rename(e.path(), &to).or_else(|_| std::fs::copy(e.path(), &to).map(|_| ())).map_err(|x| x.to_string())?;
            }
        }
        let mut r = again;
        r.out = o.out.clone();
        r.script = o.out.join(r.script.file_name().unwrap_or_default());
        r.glb = r.glb.map(|g| o.out.join(g.file_name().unwrap_or_default()));
        r.preview = r.preview.map(|g| o.out.join(g.file_name().unwrap_or_default()));
        moved.push(format!("built with those angles it matches its pictures {:.1}% against {:.1}% before, so that build is kept", 100.0 * second, 100.0 * first));
        r
    } else {
        moved = moved.into_iter().map(|m| m.replace(", so the model was built again with it at", "; built again at")).collect();
        moved.push(format!("built with those angles it matches its pictures {:.1}% against {:.1}% with the angles as labelled, so the first build is kept", 100.0 * second, 100.0 * first));
        rep
    };
    let _ = std::fs::remove_dir_all(&o2.out);
    rep.notes.splice(0..0, moved);
    write_report(&rep);
    Ok(rep)
}

fn write_report(rep: &Report) {
    let mut txt = String::new();
    for n in &rep.notes {
        txt.push_str("- ");
        txt.push_str(n);
        txt.push('\n');
    }
    let _ = std::fs::write(rep.out.join("report.txt"), format!("{txt}\n--- engine output ---\n{}", rep.log));
}

fn build_once(o: &Opts) -> Result<Report, String> {
    std::fs::create_dir_all(&o.out).map_err(|e| format!("cannot make {}: {e}", o.out.display()))?;
    let mut cuts: std::collections::HashMap<String, Cut> = Default::default();
    let mut notes = Vec::new();
    let mut source = String::from("separate view pictures");
    if let Some(sp) = &o.sheet {
        source = sp.file_name().map(|s| s.to_string_lossy().to_string()).unwrap_or_default();
        let (img, alpha) = Img::load(sp.to_str().unwrap())?;
        let panels = sheet::find_panels(&img);
        notes.push(format!("found {} panel(s) on the sheet", panels.len()));
        let map = if o.map.is_empty() { panel_map_default(panels.len()) } else { o.map.clone() };
        if panels.len() == 1 && o.map.is_empty() {
            return Err("only one picture found. A single view is not enough: give a sheet with bordered panels, or separate front, side and top pictures".into());
        }
        for (view, n) in &map {
            let Some(p) = panels.get(n.wrapping_sub(1)) else {
                return Err(format!("{view}={n}: the sheet has only {} panels", panels.len()));
            };
            match sheet::cut_panel(&img, p, &o.seg, alpha.as_ref()) {
                Some(c) => {
                    cuts.insert(view.clone(), c);
                }
                None => notes.push(format!("panel {n} ({view}) looked empty, skipped")),
            }
        }
    }
    for (view, path) in &o.files {
        let (img, alpha) = Img::load(path.to_str().unwrap())?;
        let p = sheet::Panel { x: 0, y: 0, w: img.w, h: img.h };
        match sheet::cut_panel(&img, &p, &o.seg, alpha.as_ref()) {
            Some(c) => {
                cuts.insert(view.clone(), c);
            }
            None => return Err(format!("{}: could not find the subject on a plain background", path.display())),
        }
    }
    let take = |k: &str, c: &mut std::collections::HashMap<String, Cut>| c.remove(k);
    // hand close-ups shape the built hands; they aren't views of the whole subject
    let (hand_back, hand_side) = (take("hand_back", &mut cuts), take("hand_side", &mut cuts));
    let hand_shape = match &hand_back {
        Some(b) => match crate::handref::measure(b, hand_side.as_ref()) {
            Ok(hs) => {
                notes.push(format!(
                    "hand close-up read: palm {:.0}% of the hand's length, fingers {:.0}/{:.0}/{:.0}/{:.0}% (index to little){}",
                    hs.palm * 100.0,
                    hs.fingers[0] * 100.0,
                    hs.fingers[1] * 100.0,
                    hs.fingers[2] * 100.0,
                    hs.fingers[3] * 100.0,
                    hs.thick.map_or(String::from(", no side picture so the thickness is a guess"), |t| format!(", thickness {:.0}%", t * 100.0))
                ));
                Some(hs)
            }
            Err(e) => {
                notes.push(format!("{e}; the hands keep their usual proportions"));
                None
            }
        },
        None => None,
    };
    let inp = Inputs {
        front: take("front", &mut cuts),
        back: take("back", &mut cuts),
        left: take("left", &mut cuts),
        right: take("right", &mut cuts),
        top: take("top", &mut cuts),
        bottom: take("bottom", &mut cuts),
        angled: {
            let mut a: Vec<(f64, Cut)> = cuts.drain().filter_map(|(k, c)| crate::angle_of(&k).map(|d| (d, c))).collect();
            a.sort_by(|x, y| x.0.total_cmp(&y.0));
            a
        },
    };
    let mut v = prep::prepare(inp, o.kind, o.character, o.height, o.keep_gaps)?;
    let detail = |k: prep::Kind| if o.detail > 0.0 { o.detail } else if o.character && k == prep::Kind::Biped { 2.0 } else { 1.0 };
    // Many legs: the legs are found first, and the pictures are drawn again as a level camera sees them
    let many = if v.kind == prep::Kind::ManyLegs { Some(crate::legs::shape(&mut v, 1.3 / (200.0 * detail(prep::Kind::ManyLegs)))?) } else { None };
    v.wing_root = crate::wings::root(&v).filter(|_| many.is_none());
    // A long tail or open wings on two legs: the 45 degree pictures made the outline 1 to 3 points worse, and the
    // colours too even when they did not shape the model (a dinosaur's mouth on its cheek, a hawk's beak on the back of
    // its head). Measured on 22 Dec. An upright bird's wings are not found here; its build command has no such pictures.
    let two_wings = v.wing_root.is_some() && v.kind == prep::Kind::Biped;
    if !v.angled.is_empty() && many.is_none() && (two_wings || crate::tail::find(&v).is_some()) {
        v.notes.push(format!("the {} picture(s) taken at an angle were left out: with {} on two legs they make the model worse", v.angled.len(), if two_wings { "wings" } else { "a tail" }));
        v.angled.clear();
    }
    if v.wing_root.is_some() && v.kind == prep::Kind::Biped && v.size[0] > v.size[2] {
        v.notes.push("a bird: its body lies along its length, so it is shaped like a four-legged one, with two legs".into());
        v.kind = prep::Kind::Quadruped;
    }
    let v = v;
    notes.extend(v.notes.iter().cloned());
    prep::contact(&v).save(o.out.join("views_used.png").to_str().unwrap())?;
    let [l, w, h] = v.size;
    // 0 = automatic: two-legged characters get the finer mesh, so the face relief and the fingers keep their shape
    let detail = detail(v.kind);
    notes.push(format!("model box: length {l:.3} m, width {w:.3} m, height {h:.3} m ({})", v.kind.name()));
    let (script_path, engine, args): (PathBuf, &str, Vec<String>);
    if let Some(shape) = &many {
        let names = prep::write_views(&v, &o.out, 640)?;
        let angled = prep::write_angled(&v, &o.out, 640, &vec![0; v.angled.len()])?;
        let bones: usize = shape.legs.iter().map(|g| g.joints.len() - 1).sum();
        notes.push(format!("{} legs with {bones} bones; the body {}", shape.legs.len(), if shape.upright { "stands upright" } else { "lies along its length" }));
        let text = crate::legs::script(&v, shape, &names, &angled, l.max(w).max(h) / (200.0 * detail), script::mean_color(&v), &source);
        script_path = o.out.join("model.sculpta");
        std::fs::write(&script_path, text).map_err(|e| e.to_string())?;
        (engine, args) = engine_args(true);
    } else if o.character {
        let names = prep::write_views(&v, &o.out, 640)?;
        // Each angled picture is first placed where it fits the front and side outlines best, then scored there.
        let fits: Vec<(f64, i64)> = v.angled.iter().map(|(deg, cut)| prep::angled_agreement(&v, *deg, cut)).collect();
        let shifts: Vec<i64> = fits.iter().map(|f| f.1).collect();
        let angled = prep::write_angled(&v, &o.out, 640, &shifts)?;
        // An angled picture that disagrees with the front and side ones (the head turned, a leg moved) would carve
        // the model into sticks: it colours the model but does not shape it.
        let mut colour_only = Vec::new();
        for ((name, deg), (fit, shift)) in angled.iter().zip(fits.iter()) {
            let (fit, shift) = (*fit, *shift);
            let moved = if shift != 0 { format!(", moved {:.1} cm sideways to fit", 100.0 * shift as f64 * h / v.angled.iter().find(|(d, _)| d == deg).map_or(1.0, |(_, c)| c.mask.h as f64)) } else { String::new() };
            if v.kind == prep::Kind::Quadruped {
                // A four-legged subject's thin legs, antlers and snout sit in front of each other from the side; the
                // smallest mismatch between pictures carves them into sticks (the forest deer lost its antlers and
                // grew a stick under its snout). Its body is long and simple, so front and side shape it well.
                notes.push(format!("the {deg}° picture colours the model but does not shape it (four legs; it agrees {:.0}% with the front and side outlines{moved})", 100.0 * fit));
                colour_only.push(name.clone());
            } else if v.kind == prep::Kind::Legless {
                notes.push(format!("the {deg}° picture colours the model but does not shape it (no legs; it agrees {:.0}% with the front and side outlines{moved})", 100.0 * fit));
                colour_only.push(name.clone());
            } else if fit < AGREE {
                notes.push(format!("the {deg}° picture agrees with the front and side outlines only {:.0}% (under {:.0}%){moved}: used for colour, not shape", 100.0 * fit, 100.0 * AGREE));
                colour_only.push(name.clone());
            } else {
                notes.push(format!("the {deg}° picture agrees with the front and side outlines {:.0}%{moved}", 100.0 * fit));
            }
        }
        if angled.len() > colour_only.len() {
            let list: Vec<String> = angled.iter().filter(|(n, _)| !colour_only.contains(n)).map(|(_, d)| format!("{d}°")).collect();
            notes.push(format!("{} picture(s) taken at an angle used for shape and colour: {}", list.len(), list.join(", ")));
        }
        if v.right.is_none() {
            notes.push("no usable RIGHT view, so the right side is painted from the LEFT view, mirrored".into());
        }
        let mut chains = skel::build(&v, &mut notes);
        if !o.one_piece_hair {
            if let Some(z) = v.front.as_ref().and_then(|f| crate::skull::find(&v, &f.mask, &v.left.mask)).and_then(|hd| crate::skull::set_neck(&hd, &mut chains, l, h)) {
                notes.push(format!("long hair hides the neck: the head bone starts at the chin (z={z:.3})"));
            }
        }
        // wings are thin: the grid follows the body's size, not the wingspan, and they get a hull of their own
        let span = v.wing_root.map_or(w, |r| 2.0 * r);
        // a body without legs can be long and thin (a snake): the grid follows its thickness, as far as its length allows
        let legless = crate::legless::thickness(&v).map(|t| (t, (t / 48.0).clamp(l / 600.0, l.max(span).max(h) / 200.0) / detail));
        let cell = legless.map_or(l.max(span).max(h) / (200.0 * detail), |g| g.1);
        let mut wings = crate::wings::find(&v, cell).filter(|_| v.kind == prep::Kind::Quadruped || legless.is_some());
        if let (Some(g), Some(_)) = (&mut wings, legless) {
            g.chains.iter_mut().for_each(|c| c.name = c.name.replace("wing", "fin"));
        }
        if let Some(g) = &wings {
            for (m, name) in [(&g.body_front, "front_hull_mask.png"), (&g.front, "wing_front_mask.png"), (&g.top, "wing_top_mask.png")] {
                let s = ((640.0 / m.w.max(m.h) as f32).ceil() as usize).max(1);
                crate::img::soft_mask(m, m.w * s, m.h * s).save(o.out.join(name).to_str().unwrap())?;
            }
            chains.extend(g.chains.iter().map(|c| skel::Chain { name: c.name.clone(), parent: c.parent.clone(), joints: c.joints.clone() }));
            notes.push(format!("{} found: {:.2} m from tip to tip on a body {:.2} m wide; shaped from the top and front pictures, four bones each", if legless.is_some() { "side fins" } else { "wings" }, w, 2.0 * g.root));
        } else if v.wing_root.is_some() {
            notes.push("wings found, but on an upright character they are not shaped yet".into());
        }
        // Face template: the nose is taken out of the side outline the hull uses and added back narrow.
        let nose = chains.iter().find(|c| c.name == "head").and_then(|c| face::find_nose(&v, c.joints[0][2]));
        let puff = crate::tail::find_puff(&v);
        let hanging = crate::tail::find_hanging(&v);
        if nose.is_some() || puff.is_some() || hanging.is_some() {
            let mut m = nose.as_ref().map_or_else(|| v.left.mask.clone(), |n| face::without_nose(&v, n));
            if let Some(p) = &puff {
                crate::tail::without_puff(&mut m, p);
                notes.push(format!("a short round tail found in the side outline, {:.1} cm tall and standing {:.1} cm out: taken out of it and added back as a ball as wide as it is tall (from the front and the back it is hidden by the body)", 200.0 * p.r, 100.0 * p.out));
            }
            if let Some(t) = &hanging {
                crate::tail::without_hanging(&mut m, t, false);
                notes.push(format!("a hanging tail found behind the legs: above the place where it hangs free it stood {:.1} cm out as a ledge as wide as the hips, so it was taken out of the side outline there and added back as a tube up to the waist", 100.0 * t.out));
            }
            if let (Some(t), Some(c), None) = (&hanging, &v.front, &wings) {
                let mut m = c.mask.clone();
                crate::tail::front_without_hanging(&mut m, v.left.mask.h, t, w, h);
                let s = ((640.0 / m.w.max(m.h) as f32).ceil() as usize).max(1);
                crate::img::soft_mask(&m, m.w * s, m.h * s).save(o.out.join("front_hull_mask.png").to_str().unwrap())?;
            }
            let s = ((640.0 / m.w.max(m.h) as f32).ceil() as usize).max(1);
            crate::img::soft_mask(&m, m.w * s, m.h * s).save(o.out.join("left_hull_mask.png").to_str().unwrap())?;
        }
        if let Some(n) = &nose {
            notes.push(format!(
                "face template: a nose {:.1} cm long standing out {:.1} cm, taken out of the side outline and added back narrow",
                100.0 * n.length(),
                100.0 * n.height()
            ));
        } else if v.kind == prep::Kind::Biped {
            notes.push("face template: no human nose found in the side outline (a snout, a beak or a flat profile), so the face is left as the outlines make it".into());
        }
        // Each picture is enlarged by its own factor, but the hull blurs every outline by the same number of pixels: on
        // a long body the side came out at half the front's scale, and a blur that spared a thin tail there left the
        // front's pixel steps as fine lines along the whole body. A four-legged character's hull takes its outlines at
        // one scale (pixels per metre), the front's.
        let hull_px = (v.kind == prep::Kind::Quadruped).then(|| {
            let m = v.front.as_ref().or(v.back.as_ref()).map_or(&v.left.mask, |c| &c.mask);
            let s = (640.0 / m.w.max(m.h) as f64).ceil().max(1.0);
            m.h as f64 * s / h
        });
        if let (Some(px), None) = (hull_px, &nose) {
            let (mw, mh) = ((l * px).round() as usize, (h * px).round() as usize);
            let side = wings.as_ref().and_then(|g| crate::wings::side_body(&v.left.mask, g, l));
            crate::img::soft_mask(side.as_ref().unwrap_or(&v.left.mask), mw, mh).save(o.out.join("left_hull_mask.png").to_str().unwrap())?;
        }
        // A body without legs: all three outlines at one scale too, but no longer than 2400 pixels (the snake's were
        // 11310 long and the build never ended), without the side fins, and with thin fins as wide as the grid can hold.
        let mut own_masks = false;
        let mut barrel = quad::barrel(&v, &chains, wings.as_ref().map(|g| &g.body_front));
        let mut legless_px = None;
        if let Some((_, cell)) = legless {
            let front = wings.as_ref().map(|g| Mask { w: g.body_front.w, h: g.body_front.h, m: g.body_front.m.clone() }).or_else(|| v.front.as_ref().map(|c| c.mask.clone())).or_else(|| v.back.as_ref().map(|c| c.mask.flip_x()));
            let top = v.top.as_ref().filter(|_| v.top_shape_ok).map(|c| c.mask.clone()).or_else(|| crate::legless::top_guess(&v));
            if v.top.is_none() {
                notes.push("no top picture: the body's outline from above was worked out from the other pictures, and side fins are not found (give a picture from above for a fish)".into());
            }
            barrel = crate::legless::barrel(&v, front.as_ref(), top.as_ref(), wings.as_ref().map(|g| g.root), cell);
            let px = (2400.0 / l).min(front.as_ref().map_or(f64::MAX, |m| m.h as f64 * (640.0 / m.w.max(m.h) as f64).ceil().max(1.0) / h));
            let save = |m: &Mask, a: f64, b: f64, name: &str| crate::img::soft_mask(m, (a * px).round().max(8.0) as usize, (b * px).round().max(8.0) as usize).save(o.out.join(name).to_str().unwrap());
            let least = |a: f64, n: usize| (3.4 * cell / a * n as f64).ceil() as usize;
            if let Some(m) = &front {
                save(&crate::legless::thicken(m, least(w, m.w), false), w, h, "front_hull_mask.png")?;
            }
            if let Some(m) = &top {
                save(&crate::legless::thicken(m, least(w, m.h), true), l, w, "top_hull_mask.png")?;
            }
            save(&crate::legless::blunt(&v.left.mask, 0.7 * cell * v.left.mask.w as f64 / l), l, h, "left_hull_mask.png")?;
            legless_px = Some((px, top.is_some()));
            own_masks = true;
            notes.push("a body without legs: round in section along its whole length, with its fins as thin sheets".into());
        } else if barrel.is_some() {
            notes.push("four-legged body: round in section (a barrel along the body, as wide as fits inside the front and back outlines)".into());
        } else if v.kind == prep::Kind::Quadruped {
            notes.push("four-legged body: the body between the legs could not be measured, so its sections stay as the outlines make them (squarish)".into());
        }
        // Four-legged characters without a top picture: a top outline from the front, back and side pictures, so the
        // body is no wider anywhere than the picture nearest to it shows (a big head no longer widens the whole body).
        let tail = crate::tail::find(&v).filter(|_| v.top.is_none());
        let top_hull = match quad::top_outline(&v).filter(|_| legless.is_none()).or_else(|| tail.as_ref().map(|t| crate::tail::top_outline(&v, t))) {
            Some(m) => {
                let s = hull_px.unwrap_or(0.0);
                let (tw, th) = ((l * s).round() as usize, (w * s).round() as usize);
                crate::img::soft_mask(&m, tw.max(m.w), th.max(m.h)).save(o.out.join("top_hull_mask.png").to_str().unwrap())?;
                notes.push("no top picture, so the body's outline from above was worked out from the front, back and side pictures (top_hull_mask.png)".into());
                true
            }
            None => legless_px.is_some_and(|p| p.1),
        };
        let res = legless.map_or(l.max(if wings.is_some() { span } else { w }).max(h) / (200.0 * detail), |g| g.1);
        // The view pictures are enlarged to at least 640 px; blur the outlines by about one
        // pixel of the original sheet, so its pixel steps don't become ridges on the body.
        let up = (640.0 / v.left.mask.w.max(v.left.mask.h) as f64).ceil().max(1.0);
        let soften = match hull_px.or(legless_px.map(|p| p.0)) {
            Some(px) => (0.005 * h * px).clamp(1.5, 12.0),
            None => (1.5 * up).clamp(1.5, 8.0),
        };
        // Standing figures get elliptical cross-sections across their upright body; a four-legged
        // body runs along X, which horizontal sections don't fit, so it keeps the rounded hull.
        // The sections already round the body, so the hull's own fillet stays small: a wide smooth
        // join shrinks every outline, and more so with each extra (angled) picture.
        let mut section_rows: Vec<(f64, f64, f64)> = Vec::new();
        let (section, oval, round) = if v.kind == prep::Kind::Biped {
            // sections fitted from the 45 degree pictures, front and back halves apart, on the trunk and across the
            // shoulders (row 15b-16, step 2); the head and the legs stay round
            section_rows = section_rows_from(&v, &chains, &mut notes);
            let n = 2.0;
            (n, 0.0, 0.003 * h)
        } else if let Some((_, cell)) = legless {
            // the body is round already; rounding by thickness ate the tips of thin fins
            (0.0, 0.0, 0.3 * cell)
        } else {
            (0.0, 1.5, 0.012 * h)
        };
        // The skull under the hair and the hair as a piece of its own: from the outlines the hull has got so far
        let hair = {
            let front = match (&hanging, &v.front, &wings) {
                (Some(t), Some(c), None) => {
                    let mut m = c.mask.clone();
                    crate::tail::front_without_hanging(&mut m, v.left.mask.h, t, w, h);
                    Some(m)
                }
                (_, Some(c), None) => Some(c.mask.clone()),
                _ => None,
            };
            let mut side = nose.as_ref().map_or_else(|| v.left.mask.clone(), |n| face::without_nose(&v, n));
            if let Some(p) = &puff {
                crate::tail::without_puff(&mut side, p);
            }
            if let Some(t) = &hanging {
                crate::tail::without_hanging(&mut side, t, false);
            }
            front.filter(|_| !o.one_piece_hair).and_then(|f| crate::skull::find(&v, &f, &side))
        };
        if let Some(hd) = &hair {
            for (m, name) in [(&hd.front, "front_face_mask.png"), (&hd.left, "left_face_mask.png"), (&hd.front_cap, "front_cap_mask.png"), (&hd.left_cap, "left_cap_mask.png"), (&hd.hair_front, "hair_front_mask.png"), (&hd.hair_left, "hair_left_mask.png")] {
                let s = ((640.0 / m.w.max(m.h) as f32).ceil() as usize).max(1);
                crate::img::soft_mask(m, m.w * s, m.h * s).save(o.out.join(name).to_str().unwrap())?;
            }
            for name in names.iter().map(|n| n.to_string()).chain(angled.iter().map(|(n, _)| n.clone())) {
                let at = |f: String| o.out.join(f).to_str().unwrap().to_string();
                let (img, _) = crate::img::Img::load(&at(format!("{name}.png")))?;
                let (mask, _) = crate::img::Img::load(&at(format!("{name}_mask.png")))?;
                crate::skull::hair_picture(&img, &Mask::from_img(&mask), hd).save(&at(format!("hair_{name}.png")))?;
            }
            notes.push(format!("{} hair found by its colour, down to {:.0} cm below the top of the head: a piece of its own (hair) over a skull {:.1} cm across", if hd.long { "long" } else { "short" }, 100.0 * hd.end * h, 100.0 * hd.breadth * h));
        }
        let opts = script::CharOpts { hair: hair.is_some(), resolution: res, round, section, section_rows, oval, soften, hidden: if v.kind == prep::Kind::Biped { 0.25 } else { 0.0 }, power: 8.0, edge: if v.kind == prep::Kind::Biped { 0.1 } else { 0.05 } * l.min(w).min(h), wrist: if v.kind == prep::Kind::Biped { 0.11 * h } else { 0.0 }, texture: !angled.is_empty(), hands: v.kind == prep::Kind::Biped, hand_shape: hand_shape.clone(), colour_only: colour_only.clone(), finger_spread: o.finger_spread, nose: nose.clone(), puff: puff.clone(), hanging: hanging.clone(), top_hull, cuts: crate::tail::arm_ghosts(&v, &chains), left_hull: nose.is_some() || puff.is_some() || hanging.is_some() || hull_px.is_some() || own_masks, barrel, wings: wings.as_ref().map(|g| (1.5 * res, g.tilted)), own_masks };
        if angled.is_empty() {
            // with only the four straight pictures, the body's sides are seen face-on by none of
            // them, and a picture texture stretches the outline across them: blended colours look better
            notes.push("no angled pictures, so the model is coloured by blending the pictures (no sharp texture); add 45° views for a sharp texture".into());
        }
        let (text, fades) = script::sculpta(&v, &names, &angled, &chains, &opts, &source);
        prep::fade_wrists(&v, &o.out, &fades)?;
        script_path = o.out.join("model.sculpta");
        std::fs::write(&script_path, text).map_err(|e| e.to_string())?;
        (engine, args) = engine_args(true);
    } else if prop_uses_sculpta(&v, o, &mut notes) {
        // Rounded props (vases, lamps, bottles): Sculpta's hull gives smooth oval cross-sections
        // between the front and side outlines and a sharp picture texture; sculta's straight
        // extrusions would make them faceted.
        let names = prep::write_views(&v, &o.out, 640)?;
        let shifts: Vec<i64> = v.angled.iter().map(|(deg, cut)| prep::angled_agreement(&v, *deg, cut).1).collect();
        let angled = prep::write_angled(&v, &o.out, 640, &shifts)?;
        let res = l.max(w).max(h) / (150.0 * detail);
        let up = (640.0 / v.left.mask.w.max(v.left.mask.h) as f64).ceil().max(1.0);
        let soften = (1.5 * up).clamp(1.5, 8.0);
        let opts = script::CharOpts { hair: false, resolution: res, round: 0.004 * l.max(w).max(h), section: 2.0, section_rows: Vec::new(), oval: 0.0, soften, hidden: 0.0, power: 8.0, edge: 0.05 * l.min(w).min(h), wrist: 0.0, texture: true, hands: false, hand_shape: None, colour_only: Vec::new(), finger_spread: 1.0, nose: None, puff: None, hanging: None, top_hull: false, cuts: Vec::new(), left_hull: false, barrel: None, wings: None, own_masks: false };
        let (text, fades) = script::sculpta(&v, &names, &angled, &[], &opts, &source);
        prep::fade_wrists(&v, &o.out, &fades)?;
        script_path = o.out.join("model.sculpta");
        std::fs::write(&script_path, text).map_err(|e| e.to_string())?;
        (engine, args) = engine_args(true);
    } else {
        let at = script::atlas(&v, 512);
        at.save(o.out.join("atlas.png").to_str().unwrap())?;
        // Masks for the record (the outlines themselves go into the script).
        for (name, c) in [("front", v.front.as_ref()), ("left", Some(&v.left)), ("top", v.top.as_ref())] {
            if let Some(c) = c {
                c.mask.to_img().save(o.out.join(format!("{name}_mask.png")).to_str().unwrap())?;
            }
        }
        let tol = 0.9 / detail;
        let text = script::sculta(&v, &source, tol);
        script_path = o.out.join("model.sculta");
        std::fs::write(&script_path, text).map_err(|e| e.to_string())?;
        (engine, args) = engine_args(false);
    }
    let mut rep = Report {
        notes,
        out: o.out.clone(),
        script: script_path,
        glb: None,
        preview: None,
        log: String::new(),
        size: v.size,
        kind: v.kind,
    };
    if o.run {
        let (log, secs, preview, pnote) = run_engine(&o.out, engine == "sculpta", o.engine_dir.as_deref())?;
        rep.log = log;
        rep.notes.push(format!("{engine} built the model in {secs:.1} s"));
        rep.glb = Some(o.out.join("model.glb"));
        rep.preview = preview;
        // characters: also split into material regions (skin, top, bottom, ...) so each part can
        // be recoloured or given its own material
        if v.kind != Kind::Prop && o.out.join("model.glb").exists() {
            match crate::regions::regions(&o.out.join("model.glb"), &o.out.join("model_regions.glb"), &crate::regions::RegionOpts::default()) {
                Ok(msg) => {
                    let first = msg.lines().next().unwrap_or("").to_string();
                    let parts: Vec<String> = msg.lines().filter(|l| l.starts_with("- ")).map(|l| l[2..].split(':').next().unwrap_or("").to_string()).collect();
                    rep.notes.push(format!("{} ({}): model_regions.glb has one material per part; in model_regions_tint.glb each part's colour is one setting", first.trim_end_matches(':'), parts.join(", ")));
                }
                Err(e) => rep.notes.push(format!("splitting into material regions failed: {e}")),
            }
        }
        if let Some(n) = pnote {
            rep.notes.push(n);
        }
    }
    write_report(&rep);
    let _ = Mask::new(1, 1);
    Ok(rep)
}

/// Engine name and arguments for a model folder (the script is model.sculpta or model.sculta).
/// Whether a prop is built with Sculpta (rounded shapes) rather than sculta (straight extrusions).
/// Without a choice given, a top view that fills little of its box (round or oval, like a vase or
/// a lamp) picks Sculpta; a boxy one (a table, a crate) or no top view keeps sculta.
fn prop_uses_sculpta(v: &prep::Views, o: &Opts, notes: &mut Vec<String>) -> bool {
    match o.prop_engine.as_deref() {
        Some("sculpta") => return true,
        Some("sculta") => return false,
        _ => {}
    }
    let Some(t) = v.top.as_ref() else { return false };
    let m = &t.mask;
    let (mut x0, mut y0, mut x1, mut y1, mut n) = (usize::MAX, usize::MAX, 0, 0, 0usize);
    for y in 0..m.h {
        for x in 0..m.w {
            if m.m[y * m.w + x] {
                n += 1;
                x0 = x0.min(x);
                y0 = y0.min(y);
                x1 = x1.max(x);
                y1 = y1.max(y);
            }
        }
    }
    if n == 0 {
        return false;
    }
    let fill = n as f64 / ((x1 - x0 + 1) * (y1 - y0 + 1)) as f64;
    let round = fill < 0.86;
    notes.push(format!(
        "top view fills {:.0}% of its box, so the prop is built as {} (choose with --engine sculta|sculpta)",
        fill * 100.0,
        if round { "a rounded shape with Sculpta" } else { "straight outlines with sculta" }
    ));
    round
}

pub fn engine_args(character: bool) -> (&'static str, Vec<String>) {
    let v = |a: &[&str]| a.iter().map(|s| s.to_string()).collect::<Vec<_>>();
    if character {
        ("sculpta", v(&["eval", "--render", "preview.png", "--views", "front,side,top,iso", "--size", "512", "--poses", "poses.png", "--out", "model.glb", "model.sculpta"]))
    } else {
        ("sculta", v(&["eval", "--out", "model.glb", "--render", "shape.png", "--view", "quad", "model.sculta"]))
    }
}

/// Run the engine on the script in `dir` and make the colour preview.
/// Returns (engine output, seconds, colour preview, note).
pub fn run_engine(dir: &Path, character: bool, engine_dir: Option<&Path>) -> Result<(String, f64, Option<PathBuf>, Option<String>), String> {
    let (engine, args) = engine_args(character);
    let bin = find_engine(engine, engine_dir);
    let t0 = std::time::Instant::now();
    let out = Command::new(&bin)
        .args(&args)
        .current_dir(dir)
        .output()
        .map_err(|e| format!("cannot run {} ({e}). Put it next to sheet3d or pass --engine-dir", bin.display()))?;
    let log = format!("{}{}", String::from_utf8_lossy(&out.stdout), String::from_utf8_lossy(&out.stderr));
    if !out.status.success() {
        return Err(format!("{engine} failed:\n{log}"));
    }
    let secs = t0.elapsed().as_secs_f64();
    let glb = dir.join("model.glb");
    let (mut preview, mut note) = (None, None);
    if glb.exists() {
        match crate::preview::render_glb(&glb, 900, 640) {
            Ok(img) => {
                let p = dir.join("preview_colour.png");
                img.save(p.to_str().unwrap())?;
                preview = Some(p);
            }
            Err(e) => note = Some(format!("colour preview failed: {e}")),
        }
    }
    Ok((log, secs, preview, note))
}

/// The hull's section exponents by height for a standing figure (Sculpta's `section_rows`), from the pictures taken part
/// way round: one for the trunk, from the crotch up, and a pair (front half, back half) across the shoulders, up to the
/// base of the neck; ellipses below the crotch and above the neck. Empty when the pictures don't agree on either.
fn section_rows_from(v: &prep::Views, chains: &[skel::Chain], notes: &mut Vec<String>) -> Vec<(f64, f64, f64)> {
    let h = v.size[2];
    let neck = chains.iter().find(|c| c.name == "neck").and_then(|n| n.joints.first()).map(|j| j[2] / h).unwrap_or(0.82);
    // the pelvis joint sits 4% of the height above the crotch
    let crotch = chains.iter().find(|c| c.name == "spine").and_then(|n| n.joints.first()).map(|j| j[2] / h - 0.04).unwrap_or(0.47).max(0.3);
    if neck < crotch + 0.2 || neck > 0.95 {
        return Vec::new();
    }
    let split = crotch + 0.7 * (neck - crotch);
    // the trunk takes one exponent for both halves: drawn pictures place their edges less surely than their widths, and
    // split there they moved the sample person's outline the wrong way; across the shoulders the back is far squarer
    // than the front, which the halves are for
    let trunk = prep::fit_section(v, crotch + 0.03, split, false);
    let shoulders = prep::fit_section(v, split, neck - 0.01, true);
    if trunk.is_none() && shoulders.is_none() {
        return Vec::new();
    }
    let (tf, tb, tfit) = trunk.unwrap_or((2.0, 2.0, 0.0));
    let (sf, sb, sfit) = shoulders.unwrap_or((2.0, 2.0, 0.0));
    let r = |x: f64| (x * 1000.0).round() / 1000.0;
    notes.push(format!(
        "the 45 degree pictures give the body's sections (2 = an ellipse, more = squarer): trunk front {tf}, back {tb}; shoulders front {sf}, back {sb} (their edges fit within {:.1}%)",
        100.0 * tfit.max(sfit)
    ));
    vec![
        (r(crotch - 0.04), 2.0, 2.0),
        (r(crotch + 0.04), tf, tb),
        (r(split - 0.03), tf, tb),
        (r(split + 0.03), sf, sb),
        (r(neck - 0.01), sf, sb),
        (r(neck + 0.03), 2.0, 2.0),
    ]
}
