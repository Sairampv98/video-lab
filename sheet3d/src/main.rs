//! sheet3d: character sheet -> 3D model, using sculta (props) and Sculpta (characters).

mod build;
mod face;
mod font;
mod attach;
mod gui;
mod handref;
mod img;
mod json;
mod legless;
mod legs;
mod png;
mod prep;
mod prompts;
mod quad;
mod regions;
mod preview;
mod script;
mod sheet;
mod skel;
mod skull;
mod tail;
mod trace;
mod wings;
mod yawfit;

use std::io::{BufRead, IsTerminal, Write};
use std::path::PathBuf;

const HELP: &str = "sheet3d: turn a character sheet into a 3D model.
Props (hard-surface objects) are built with sculta; characters (people, animals) with Sculpta.

USAGE
  sheet3d gui [--port 8765] [--engine-dir DIR] [--no-open]
      (double-clicking sheet3d.exe does the same)
      Open the browser page (http://127.0.0.1:8765). Nothing is installed; close the window to stop.
  sheet3d build SHEET.png [options]
      Build a model. If you leave out --prop and --character you are asked which it is.
  sheet3d build --front F.png --left S.png [--top T.png ...] [options]
      Build from separate pictures (one view each, plain background) instead of a sheet.
  sheet3d panels SHEET.png [--out panels.png]
      Number the panels found on a sheet, to use with --views.
  sheet3d preview MODEL.glb [--out preview.png]
      Render a GLB (textures and vertex colours) from four sides.
  sheet3d prompts CAST.json [--out picture_prompts]
      Turn a cast list (the characters and props of a scenario, made with the prompt in
      SCENARIO_TO_SHEETS.md) into ready image-model prompts for each one, with file names and
      the commands to build and attach them.
  sheet3d regions MODEL.glb [--colours 6] [--merge 9] [--out FILE.glb]
      Split a character into material regions found from its colours (skin, top, bottom, band
      for a belt, ...). Writes FILE.glb (painted colours, one material per part) and
      FILE_tint.glb (each part's colour is one setting). Character builds do this by themselves.
      --merge: colours closer than this are one part (lower = more parts).
  sheet3d recolour MODEL_tint.glb top=#1f4f9a skin=#7f6a9a ... [--out FILE.glb]
      Give parts of a _tint.glb new colours.
  sheet3d attach CHARACTER.glb PROP.glb [--bone head] [--offset X,Y,Z] [--at X,Y,Z] [--out FILE.glb]
      Put a separately built prop into the character, fixed to one bone, as its own object: a
      hat on the head (placed on the head by its shape), a sword in the hand (--bone grip_r).
      --offset nudges it (metres; X front, Y the character's left, Z up); --at places it exactly.

BUILD OPTIONS
  --prop | --character    what the sheet shows
  --kind auto|quadruped|biped|legless|many-legs   body plan for characters (default auto; legless = fish, snakes;
                          many-legs = spiders, crabs, insects, octopuses: needs a TOP picture)
  --height H              model height in metres (default 1.0)
  --views front=1,back=2,left=3,right=4,top=5,bottom=6
                          which panel (numbered by 'sheet3d panels') shows which view.
                          Default: panels 1-6 in that order. Give only the ones you have.
                          Pictures taken at an angle go in as a<degrees>=N, for example
                          a45=7,a-45=8 (see --angled for the angles).
  --front/--back/--left/--right/--top/--bottom FILE   separate view pictures
  --angled FILE:DEGREES   characters: a picture taken from part way round, for example a
                          three-quarter view. 0 is the front, 90 the model's left side (it faces
                          the picture's left), 180 the back, -90 its right side; 45 is front-left.
                          Give it more than once for more angles.
  --out DIR               output folder (default: <sheet name>_model)
  --hand-back FILE --hand-side FILE   characters: hand close-ups (wrist at the top, fingers
                          pointing down); the built hands take their palm and finger lengths,
                          finger widths and thickness from them
  --keep-holes            props: keep holes the prop surrounds (a mug handle's gap) where they show
                          the plain background. Off by default, because white parts of a subject
                          can look like background.
  --close-gaps            props: also close see-through parts open on one side (glass that the
                          background shows through). Off by default, since it fills real gaps
                          such as the space under a table. Holes the prop encloses are always filled.
  --engine sculta|sculpta props: straight outlines (sculta) or rounded sections and a picture
                          texture (Sculpta). Default: picked from how round the top view is
  --detail N              mesh detail, 1 = normal, 2 = finer and slower (default: 2 for two-legged
                          characters, so faces and fingers keep their shape; 1 for the rest)
  --finger-spread N       two-legged characters: how far apart the built fingers fan, 1 = as before
  --one-piece-hair        two-legged characters: no skull under the hair, hair and head in one piece
                          (about 9 degrees between the outer fingers and the hand's line), 2 = twice as far
  --shadow N --grey N     background removal: how dark a grey shadow may be (38) and how grey (24)
  --no-run                only write the engine script and pictures
  --engine-dir DIR        where sculta and sculpta are (default: next to sheet3d, then PATH)
";

fn parse_views(s: &str) -> Result<Vec<(String, usize)>, String> {
    let mut out = Vec::new();
    for part in s.split(',').filter(|p| !p.trim().is_empty()) {
        let (k, v) = part.split_once('=').ok_or(format!("--views: expected name=number, got '{part}'"))?;
        let k = k.trim().to_lowercase();
        if !["front", "back", "left", "right", "top", "bottom"].contains(&k.as_str()) && angle_of(&k).is_none() {
            return Err(format!("--views: unknown view '{k}' (an angled view is written like a45 or a-45)"));
        }
        let n: usize = v.trim().parse().map_err(|_| format!("--views: '{v}' is not a number"))?;
        out.push((k, n));
    }
    Ok(out)
}

/// "a45" -> 45 degrees: the name of a picture taken at an angle around the vertical.
pub fn angle_of(name: &str) -> Option<f64> {
    let d: f64 = name.strip_prefix('a')?.parse().ok()?;
    (d.is_finite() && d.abs() <= 360.0).then_some(d)
}

fn ask_prop_or_character() -> Result<bool, String> {
    if !std::io::stdin().is_terminal() {
        return Err("say --prop or --character".into());
    }
    loop {
        print!("Is this a prop (an object) or a character (a person or animal)? [p/c]: ");
        std::io::stdout().flush().ok();
        let mut line = String::new();
        std::io::stdin().lock().read_line(&mut line).map_err(|e| e.to_string())?;
        match line.trim().to_lowercase().as_str() {
            "p" | "prop" => return Ok(false),
            "c" | "character" | "char" => return Ok(true),
            "" => return Err("no answer".into()),
            _ => println!("Please type p or c."),
        }
    }
}

fn run() -> Result<(), String> {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let Some(cmd) = args.first() else {
        // Started with no arguments (for example by double-clicking sheet3d.exe): open the page.
        println!("Starting the sheet3d page. Run `sheet3d help` in a terminal for the command-line options.");
        return gui::serve(8765, None, true);
    };
    let mut i = 1;
    let mut pos = Vec::new();
    let mut kv: Vec<(String, String)> = Vec::new();
    let mut flags: Vec<String> = Vec::new();
    let takes_value = ["--port", "--engine-dir", "--engine", "--kind", "--height", "--views", "--out", "--detail", "--finger-spread", "--shadow", "--grey", "--front", "--back", "--left", "--right", "--top", "--bottom", "--side", "--angled", "--hand-back", "--hand-side", "--bone", "--offset", "--at", "--colours", "--colors", "--merge", "--split"];
    while i < args.len() {
        let a = &args[i];
        if a.starts_with("--") {
            if takes_value.contains(&a.as_str()) {
                let v = args.get(i + 1).ok_or(format!("{a} needs a value"))?;
                kv.push((a.clone(), v.clone()));
                i += 2;
                continue;
            }
            flags.push(a.clone());
        } else {
            pos.push(a.clone());
        }
        i += 1;
    }
    let get = |k: &str| kv.iter().rev().find(|(a, _)| a == k).map(|(_, b)| b.clone());
    let has = |k: &str| flags.iter().any(|f| f == k);
    match cmd.as_str() {
        "help" | "--help" | "-h" => {
            print!("{HELP}");
            Ok(())
        }
        "gui" => {
            let port: u16 = get("--port").map(|p| p.parse().unwrap_or(8765)).unwrap_or(8765);
            gui::serve(port, get("--engine-dir").map(PathBuf::from), !has("--no-open"))
        }
        "panels" => {
            let sheet = pos.first().ok_or("give the sheet picture")?;
            let (img, n) = build::panel_overview(std::path::Path::new(sheet))?;
            let out = get("--out").unwrap_or_else(|| "panels.png".into());
            img.save(&out)?;
            println!("{n} panels found; numbered picture written to {out}");
            Ok(())
        }
        "attach" => {
            let model = pos.first().ok_or("give the character's .glb and the prop's .glb")?;
            let prop = pos.get(1).ok_or("give the prop's .glb after the character's")?;
            let v3 = |k: &str| -> Result<Option<[f64; 3]>, String> {
                match get(k) {
                    None => Ok(None),
                    Some(s) => {
                        let v: Vec<f64> = s.split(',').map(|x| x.trim().parse::<f64>()).collect::<Result<_, _>>().map_err(|_| format!("{k}: expected x,y,z in metres"))?;
                        if v.len() != 3 {
                            return Err(format!("{k}: expected x,y,z in metres"));
                        }
                        Ok(Some([v[0], v[1], v[2]]))
                    }
                }
            };
            let o = attach::AttachOpts { bone: get("--bone").unwrap_or_else(|| "head".into()), offset: v3("--offset")?.unwrap_or([0.0; 3]), at: v3("--at")? };
            let out = get("--out").map(PathBuf::from).unwrap_or_else(|| PathBuf::from("with_prop.glb"));
            let msg = attach::attach(std::path::Path::new(model), std::path::Path::new(prop), &out, &o)?;
            println!("{msg}\nwrote {}", out.display());
            Ok(())
        }
        "regions" => {
            let model = pos.first().ok_or("give the model's .glb")?;
            let mut o = regions::RegionOpts::default();
            if let Some(v) = get("--colours").or_else(|| get("--colors")) {
                o.max = v.parse().map_err(|_| "--colours: a whole number, 2 to 12")?;
            }
            if let Some(v) = get("--split") {
                o.part = v.parse::<f64>().map_err(|_| "--split: a share of the surface, like 0.1")?;
            }
            if let Some(v) = get("--merge") {
                o.merge = v.parse().map_err(|_| "--merge: a number (colour distance, about 10 to 25)")?;
            }
            let out = get("--out").map(PathBuf::from).unwrap_or_else(|| {
                let p = std::path::Path::new(model);
                p.with_file_name(format!("{}_regions.glb", p.file_stem().and_then(|s| s.to_str()).unwrap_or("model")))
            });
            let msg = regions::regions(std::path::Path::new(model), &out, &o)?;
            println!("{msg}");
            Ok(())
        }
        "recolour" | "recolor" => {
            let model = pos.first().ok_or("give a _tint.glb made by sheet3d regions, then part=#rrggbb ...")?;
            let mut pairs = Vec::new();
            for a in pos.iter().skip(1) {
                let (n, c) = a.split_once('=').ok_or_else(|| format!("{a}: write part=#rrggbb, like top=#1f4f9a"))?;
                let h = c.trim_start_matches('#');
                if h.len() != 6 {
                    return Err(format!("{a}: the colour is #rrggbb, like #1f4f9a"));
                }
                let v = |i: usize| u8::from_str_radix(&h[i..i + 2], 16).map(|x| x as f64 / 255.0).map_err(|_| format!("{a}: the colour is #rrggbb"));
                pairs.push((n.to_string(), [v(0)?, v(2)?, v(4)?]));
            }
            if pairs.is_empty() {
                return Err("give at least one part=#rrggbb".into());
            }
            let out = get("--out").map(PathBuf::from).unwrap_or_else(|| {
                let p = std::path::Path::new(model);
                p.with_file_name(format!("{}_recoloured.glb", p.file_stem().and_then(|s| s.to_str()).unwrap_or("model")))
            });
            println!("{}", regions::recolour(std::path::Path::new(model), &out, &pairs)?);
            Ok(())
        }
        "prompts" => {
            let cast = pos.first().ok_or("give the cast list (.json) that the scenario prompt wrote")?;
            let out = get("--out").map(PathBuf::from).unwrap_or_else(|| PathBuf::from("picture_prompts"));
            println!("{}", prompts::prompts(std::path::Path::new(cast), &out)?);
            Ok(())
        }
        "preview" => {
            let glb = pos.first().ok_or("give a .glb file")?;
            let out = get("--out").unwrap_or_else(|| "preview.png".into());
            preview::render_glb(std::path::Path::new(glb), 900, 640)?.save(&out)?;
            println!("wrote {out}");
            Ok(())
        }
        "build" => {
            let sheet = pos.first().map(PathBuf::from);
            let mut files = Vec::new();
            for v in ["front", "back", "left", "right", "top", "bottom"] {
                if let Some(p) = get(&format!("--{v}")) {
                    files.push((v.to_string(), PathBuf::from(p)));
                }
            }
            if let Some(p) = get("--side") {
                files.push(("left".into(), PathBuf::from(p)));
            }
            for (flag, view) in [("--hand-back", "hand_back"), ("--hand-side", "hand_side")] {
                if let Some(p) = get(flag) {
                    files.push((view.into(), PathBuf::from(p)));
                }
            }
            for (_, v) in kv.iter().filter(|(k, _)| k == "--angled") {
                let (p, d) = v.rsplit_once(':').ok_or(format!("--angled: expected FILE:DEGREES, got '{v}'"))?;
                let d: f64 = d.trim().parse().map_err(|_| format!("--angled: '{d}' is not a number of degrees"))?;
                if d.abs() > 360.0 {
                    return Err(format!("--angled: {d} is not an angle from -360 to 360"));
                }
                files.push((format!("a{d}"), PathBuf::from(p)));
            }
            if sheet.is_none() && files.is_empty() {
                return Err("give a sheet picture, or --front/--left/--top pictures".into());
            }
            let character = if has("--character") {
                true
            } else if has("--prop") {
                false
            } else {
                ask_prop_or_character()?
            };
            let kind = match get("--kind").as_deref() {
                None | Some("auto") => None,
                Some("quadruped") | Some("animal") => Some(prep::Kind::Quadruped),
                Some("biped") | Some("human") => Some(prep::Kind::Biped),
                Some("legless") | Some("fish") | Some("snake") => Some(prep::Kind::Legless),
                Some("many-legs") | Some("many_legs") | Some("spider") | Some("tentacles") => Some(prep::Kind::ManyLegs),
                Some(k) => return Err(format!("--kind: '{k}' is not auto, quadruped, biped, legless or many-legs")),
            };
            let stem = sheet
                .as_ref()
                .or(files.first().map(|f| &f.1))
                .and_then(|p| p.file_stem())
                .map(|s| s.to_string_lossy().to_string())
                .unwrap_or_else(|| "model".into());
            let mut seg = sheet::SegParams::default();
            seg.keep_holes = has("--keep-holes");
            if let Some(s) = get("--shadow") {
                seg.shadow = s.parse().map_err(|_| "--shadow needs a number")?;
            }
            if let Some(s) = get("--grey") {
                seg.grey = s.parse().map_err(|_| "--grey needs a number")?;
            }
            let o = build::Opts {
                sheet,
                files,
                map: get("--views").map(|v| parse_views(&v)).transpose()?.unwrap_or_default(),
                character,
                kind,
                height: get("--height").map(|h| h.parse().map_err(|_| "--height needs a number")).transpose()?.unwrap_or(1.0),
                out: get("--out").map(PathBuf::from).unwrap_or_else(|| PathBuf::from(format!("{stem}_model"))),
                run: !has("--no-run"),
                detail: get("--detail").map(|d| d.parse().unwrap_or(1.0f64).clamp(0.3, 4.0)).unwrap_or(0.0),
                engine_dir: get("--engine-dir").map(PathBuf::from),
                seg,
                keep_gaps: !has("--close-gaps"),
                prop_engine: get("--engine").map(|s| s.to_string()),
                one_piece_hair: has("--one-piece-hair"),
                finger_spread: get("--finger-spread").map(|d| d.parse().unwrap_or(1.0f64).clamp(0.0, 4.0)).unwrap_or(1.0),
            };
            println!("Building a {} ...", if character { "character" } else { "prop" });
            let rep = build::build(&o)?;
            for n in &rep.notes {
                println!("- {n}");
            }
            println!("Script: {}", rep.script.display());
            if let Some(g) = &rep.glb {
                println!("Model:  {}", g.display());
            }
            if let Some(p) = &rep.preview {
                println!("Preview: {}", p.display());
            }
            Ok(())
        }
        other => Err(format!("unknown command '{other}'. Try: sheet3d help")),
    }
}

fn main() {
    if let Err(e) = run() {
        eprintln!("error: {e}");
        std::process::exit(1);
    }
}
