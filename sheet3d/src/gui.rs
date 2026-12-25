//! The browser page: a small web server on 127.0.0.1 that serves one page and runs builds.
//! Nothing leaves the computer; the page has no outside links or downloads.

use crate::build::{self, Opts};
use crate::img::Img;
use crate::json;
use crate::prep::Kind;
use crate::sheet::{self, SegParams};
use std::io::{Read, Write};
use std::net::{TcpListener, TcpStream};
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};

const PAGE: &str = include_str!("gui.html");

struct State {
    /// Folder for this session's uploads and builds.
    root: PathBuf,
    engine_dir: Option<PathBuf>,
    /// Current sheet (or none) and the folder of the latest build.
    sheet: Option<PathBuf>,
    /// The boxes to pick views from: on the sheet, or one per separate picture (with its file).
    panels: Vec<sheet::Panel>,
    pics: Vec<PathBuf>,
    last_out: Option<PathBuf>,
    last_character: bool,
    builds: usize,
}

pub fn serve(port: u16, engine_dir: Option<PathBuf>, open: bool) -> Result<(), String> {
    let stamp = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map(|d| d.as_secs()).unwrap_or(0);
    let root = std::env::current_dir().map_err(|e| e.to_string())?.join("sheet3d_work").join(format!("session_{stamp}"));
    std::fs::create_dir_all(&root).map_err(|e| format!("cannot make {}: {e}", root.display()))?;
    let listener = TcpListener::bind(("127.0.0.1", port)).map_err(|e| format!("cannot listen on port {port} ({e}); try --port 8766"))?;
    let url = format!("http://127.0.0.1:{port}/");
    println!("sheet3d is running at {url}");
    println!("Work folder: {}", root.display());
    println!("Leave this window open while you use the page; close it (or press Ctrl+C) to stop.");
    for (name, _) in [("sculpta", 0), ("sculta", 1)] {
        let p = build::find_engine(name, engine_dir.as_deref());
        if !p.exists() && which(&p).is_none() {
            println!("Warning: {} not found next to sheet3d; builds that need it will fail.", p.display());
        }
    }
    if open {
        open_browser(&url);
    }
    let st = Arc::new(Mutex::new(State { root, engine_dir, sheet: None, panels: Vec::new(), pics: Vec::new(), last_out: None, last_character: true, builds: 0 }));
    for conn in listener.incoming() {
        let Ok(stream) = conn else { continue };
        let st = st.clone();
        std::thread::spawn(move || {
            let _ = handle(stream, &st);
        });
    }
    Ok(())
}

fn which(p: &Path) -> Option<PathBuf> {
    if p.components().count() > 1 {
        return None;
    }
    let path = std::env::var_os("PATH")?;
    std::env::split_paths(&path).map(|d| d.join(p)).find(|c| c.exists())
}

fn open_browser(url: &str) {
    let r = if cfg!(windows) {
        std::process::Command::new("cmd").args(["/C", "start", "", url]).spawn()
    } else if cfg!(target_os = "macos") {
        std::process::Command::new("open").arg(url).spawn()
    } else {
        std::process::Command::new("xdg-open").arg(url).spawn()
    };
    if r.is_err() {
        println!("Open {url} in your browser.");
    }
}

struct Req {
    method: String,
    path: String,
    body: Vec<u8>,
}

fn read_req(s: &mut TcpStream) -> Result<Req, String> {
    let mut buf = Vec::new();
    let mut tmp = [0u8; 65536];
    let head_end;
    loop {
        let n = s.read(&mut tmp).map_err(|e| e.to_string())?;
        if n == 0 {
            return Err("closed".into());
        }
        buf.extend_from_slice(&tmp[..n]);
        if let Some(i) = find(&buf, b"\r\n\r\n") {
            head_end = i + 4;
            break;
        }
        if buf.len() > 1 << 20 {
            return Err("header too long".into());
        }
    }
    let head = String::from_utf8_lossy(&buf[..head_end]).to_string();
    let mut lines = head.lines();
    let first = lines.next().unwrap_or("");
    let mut parts = first.split_whitespace();
    let method = parts.next().unwrap_or("").to_string();
    let path = parts.next().unwrap_or("/").to_string();
    let mut len = 0usize;
    for l in lines {
        if let Some((k, v)) = l.split_once(':') {
            if k.trim().eq_ignore_ascii_case("content-length") {
                len = v.trim().parse().unwrap_or(0);
            }
        }
    }
    if len > 200 << 20 {
        return Err("upload too large".into());
    }
    let mut body = buf[head_end..].to_vec();
    while body.len() < len {
        let n = s.read(&mut tmp).map_err(|e| e.to_string())?;
        if n == 0 {
            break;
        }
        body.extend_from_slice(&tmp[..n]);
    }
    body.truncate(len);
    Ok(Req { method, path, body })
}

fn find(h: &[u8], n: &[u8]) -> Option<usize> {
    h.windows(n.len()).position(|w| w == n)
}

fn send(s: &mut TcpStream, code: u16, ctype: &str, body: &[u8]) -> std::io::Result<()> {
    let reason = match code {
        200 => "OK",
        400 => "Bad Request",
        404 => "Not Found",
        _ => "Error",
    };
    write!(s, "HTTP/1.1 {code} {reason}\r\nContent-Type: {ctype}\r\nContent-Length: {}\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n", body.len())?;
    s.write_all(body)?;
    s.flush()
}

fn esc(s: &str) -> String {
    let mut o = String::with_capacity(s.len() + 2);
    o.push('"');
    for c in s.chars() {
        match c {
            '"' => o.push_str("\\\""),
            '\\' => o.push_str("\\\\"),
            '\n' => o.push_str("\\n"),
            '\r' => {}
            '\t' => o.push_str("\\t"),
            c if (c as u32) < 0x20 => o.push_str(&format!("\\u{:04x}", c as u32)),
            c => o.push(c),
        }
    }
    o.push('"');
    o
}

fn err_json(msg: &str) -> Vec<u8> {
    format!("{{\"error\":{}}}", esc(msg)).into_bytes()
}

fn handle(mut s: TcpStream, st: &Arc<Mutex<State>>) -> std::io::Result<()> {
    let req = match read_req(&mut s) {
        Ok(r) => r,
        Err(_) => return Ok(()),
    };
    let path = req.path.split('?').next().unwrap_or("/").to_string();
    match (req.method.as_str(), path.as_str()) {
        ("GET", "/") => send(&mut s, 200, "text/html; charset=utf-8", PAGE.as_bytes()),
        ("POST", "/api/sheet") => {
            let r = upload_sheet(st, &req.body);
            match r {
                Ok(j) => send(&mut s, 200, "application/json", j.as_bytes()),
                Err(e) => send(&mut s, 400, "application/json", &err_json(&e)),
            }
        }
        ("POST", "/api/picture") => {
            let q = req.path.split_once('?').map(|x| x.1).unwrap_or("");
            match upload_picture(st, &req.body, q) {
                Ok(j) => send(&mut s, 200, "application/json", j.as_bytes()),
                Err(e) => send(&mut s, 400, "application/json", &err_json(&e)),
            }
        }
        ("POST", "/api/build") => match do_build(st, &req.body) {
            Ok(j) => send(&mut s, 200, "application/json", j.as_bytes()),
            Err(e) => send(&mut s, 400, "application/json", &err_json(&e)),
        },
        ("POST", "/api/run") => match rerun(st, &req.body) {
            Ok(j) => send(&mut s, 200, "application/json", j.as_bytes()),
            Err(e) => send(&mut s, 400, "application/json", &err_json(&e)),
        },
        ("GET", p) if p.starts_with("/panel/") => {
            let n: usize = p.trim_start_matches("/panel/").trim_end_matches(".png").parse().unwrap_or(0);
            let g = st.lock().unwrap();
            let src = g.pics.get(n.wrapping_sub(1)).cloned().or(g.sheet.clone());
            let (Some(sp), Some(pn)) = (src, g.panels.get(n.wrapping_sub(1)).cloned()) else {
                return send(&mut s, 404, "text/plain", b"no such panel");
            };
            drop(g);
            match Img::load(sp.to_str().unwrap()) {
                Ok((img, _)) => {
                    let c = img.crop(pn.x, pn.y, pn.w, pn.h);
                    let sc = (200.0 / c.w.max(c.h) as f64).min(1.0);
                    let t = c.resize(((c.w as f64 * sc) as usize).max(1), ((c.h as f64 * sc) as usize).max(1));
                    let bytes = crate::png::encode_rgb(t.w as u32, t.h as u32, &t.px.iter().flat_map(|p| *p).collect::<Vec<u8>>());
                    send(&mut s, 200, "image/png", &bytes)
                }
                Err(e) => send(&mut s, 400, "text/plain", e.as_bytes()),
            }
        }
        ("GET", p) if p.starts_with("/out/") => {
            let name = p.trim_start_matches("/out/");
            let ok = !name.is_empty() && name.chars().all(|c| c.is_ascii_alphanumeric() || c == '.' || c == '_' || c == '-') && !name.starts_with('.');
            let dir = st.lock().unwrap().last_out.clone();
            let (true, Some(dir)) = (ok, dir) else {
                return send(&mut s, 404, "text/plain", b"not found");
            };
            match std::fs::read(dir.join(name)) {
                Ok(b) => {
                    let ct = match name.rsplit('.').next().unwrap_or("") {
                        "png" => "image/png",
                        "glb" => "model/gltf-binary",
                        _ => "text/plain; charset=utf-8",
                    };
                    send(&mut s, 200, ct, &b)
                }
                Err(_) => send(&mut s, 404, "text/plain", b"not found"),
            }
        }
        _ => send(&mut s, 404, "text/plain", b"not found"),
    }
}

fn upload_sheet(st: &Arc<Mutex<State>>, body: &[u8]) -> Result<String, String> {
    if body.len() < 8 || &body[..8] != b"\x89PNG\r\n\x1a\n" {
        return Err("the page should send a PNG; try another picture".into());
    }
    let (img, _) = Img::load_png_bytes(body)?;
    let mut g = st.lock().unwrap();
    let path = g.root.join("sheet.png");
    std::fs::write(&path, body).map_err(|e| e.to_string())?;
    let panels = sheet::find_panels(&img);
    let defaults = build::panel_map_default(panels.len());
    let mut items = Vec::new();
    for (i, p) in panels.iter().enumerate() {
        let guess = defaults.iter().find(|(_, n)| *n == i + 1).map(|(v, _)| v.as_str()).unwrap_or("");
        items.push(format!("{{\"n\":{},\"w\":{},\"h\":{},\"view\":{}}}", i + 1, p.w, p.h, esc(guess)));
    }
    g.sheet = Some(path);
    g.panels = panels;
    g.pics.clear();
    Ok(format!("{{\"w\":{},\"h\":{},\"panels\":[{}]}}", img.w, img.h, items.join(",")))
}

/// Guess a picture's view from its file name: front.png, a45.png, back-left.png, side.png ...
fn view_from_name(name: &str) -> &'static str {
    let n = name.to_lowercase();
    let stem = n.rsplit_once('.').map(|x| x.0).unwrap_or(&n).replace(['_', ' '], "-");
    for (k, v) in [("a45", "a45"), ("a-45", "a-45"), ("a135", "a135"), ("a-135", "a-135")] {
        if stem == k {
            return v;
        }
    }
    let has = |w: &str| stem.contains(w);
    // hand close-ups shape the built hands (hand_back, hand_side)
    if has("hand") {
        return if has("side") || has("thumb") { "hand_side" } else { "hand_back" };
    }
    if has("face") || has("close") {
        return "";
    }
    if has("back-left") || has("backleft") || has("rear-left") {
        "a135"
    } else if has("back-right") || has("backright") || has("rear-right") {
        "a-135"
    } else if has("front-left") || has("frontleft") || has("three-quarter-left") {
        "a45"
    } else if has("front-right") || has("frontright") || has("three-quarter-right") {
        "a-45"
    } else if has("front") {
        "front"
    } else if has("back") || has("rear") {
        "back"
    } else if has("left") || has("side") {
        "left"
    } else if has("right") {
        "right"
    } else if has("top") {
        "top"
    } else if has("bottom") || has("under") {
        "bottom"
    } else {
        ""
    }
}

/// One of several separate pictures (one view each). `first=1` starts a new set.
fn upload_picture(st: &Arc<Mutex<State>>, body: &[u8], query: &str) -> Result<String, String> {
    if body.len() < 8 || &body[..8] != b"\x89PNG\r\n\x1a\n" {
        return Err("the page should send a PNG; try another picture".into());
    }
    let (img, _) = Img::load_png_bytes(body)?;
    let mut name = String::new();
    let mut first = false;
    for kv in query.split('&') {
        match kv.split_once('=') {
            Some(("name", v)) => name = v.chars().filter(|c| c.is_ascii_alphanumeric() || "._-".contains(*c)).take(60).collect(),
            Some(("first", "1")) => first = true,
            _ => {}
        }
    }
    let mut g = st.lock().unwrap();
    if first || g.pics.is_empty() {
        g.sheet = None;
        g.panels.clear();
        g.pics.clear();
    }
    let n = g.pics.len() + 1;
    let path = g.root.join(format!("picture_{n:02}.png"));
    std::fs::write(&path, body).map_err(|e| e.to_string())?;
    g.pics.push(path);
    g.panels.push(sheet::Panel { x: 0, y: 0, w: img.w, h: img.h });
    Ok(format!("{{\"n\":{n},\"w\":{},\"h\":{},\"view\":{}}}", img.w, img.h, esc(view_from_name(&name))))
}

fn do_build(st: &Arc<Mutex<State>>, body: &[u8]) -> Result<String, String> {
    let j = json::parse(&String::from_utf8_lossy(body))?;
    let (sheet, pics, out, engine_dir) = {
        let mut g = st.lock().unwrap();
        if g.sheet.is_none() && g.pics.is_empty() {
            return Err("upload a sheet or pictures first".into());
        }
        g.builds += 1;
        let out = g.root.join(format!("build_{:02}", g.builds));
        (g.sheet.clone(), g.pics.clone(), out, g.engine_dir.clone())
    };
    let character = j.get("type").and_then(|v| v.str()) == Some("character");
    let kind = match j.get("kind").and_then(|v| v.str()) {
        Some("biped") => Some(Kind::Biped),
        Some("quadruped") => Some(Kind::Quadruped),
        Some("legless") => Some(Kind::Legless),
        Some("many-legs") => Some(Kind::ManyLegs),
        _ => None,
    };
    let mut map = Vec::new();
    if let Some(m) = j.get("map") {
        for v in ["front", "back", "left", "right", "top", "bottom", "a45", "a-45", "a135", "a-135"] {
            if let Some(n) = m.get(v).and_then(|x| x.us()) {
                if n > 0 {
                    map.push((v.to_string(), n));
                }
            }
        }
    }
    if map.is_empty() {
        return Err("pick at least the front and one side view".into());
    }
    let num = |k: &str, d: f64| j.get(k).and_then(|v| v.num()).unwrap_or(d);
    // Separate pictures go in as files, a sheet's boxes by number.
    let (files, map): (Vec<(String, PathBuf)>, Vec<(String, usize)>) = if sheet.is_some() {
        (Vec::new(), map)
    } else {
        let mut f = Vec::new();
        for (v, n) in &map {
            let p = pics.get(n - 1).ok_or("that picture is gone; upload the pictures again")?;
            f.push((v.clone(), p.clone()));
        }
        (f, Vec::new())
    };
    let o = Opts {
        sheet,
        files,
        map,
        character,
        kind: if character { kind } else { Some(Kind::Prop) },
        height: num("height", 1.0).max(0.001),
        out: out.clone(),
        run: true,
        detail: { let d = num("detail", 0.0); if d > 0.0 { d.clamp(0.3, 4.0) } else { 0.0 } },
        engine_dir,
        seg: SegParams { shadow: num("shadow", 38.0) as f32, grey: num("grey", 24.0) as f32, step: 14.0, keep_holes: false },
        keep_gaps: j.get("close_gaps").and_then(|v| v.num()).unwrap_or(0.0) <= 0.0,
        prop_engine: None,
        finger_spread: 1.0,
        one_piece_hair: false,
    };
    let rep = build::build(&o)?;
    {
        let mut g = st.lock().unwrap();
        g.last_out = Some(out.clone());
        // the rebuild runs whichever engine wrote the script (props can use either)
        g.last_character = rep.script.extension().map_or(false, |e| e == "sculpta");
    }
    let script = std::fs::read_to_string(&rep.script).unwrap_or_default();
    let notes: Vec<String> = rep.notes.iter().map(|n| esc(n)).collect();
    Ok(format!(
        "{{\"notes\":[{}],\"log\":{},\"script\":{},\"script_name\":{},\"folder\":{},\"character\":{}}}",
        notes.join(","),
        esc(&rep.log),
        esc(&script),
        esc(&rep.script.file_name().unwrap().to_string_lossy()),
        esc(&out.display().to_string()),
        character
    ))
}

fn rerun(st: &Arc<Mutex<State>>, body: &[u8]) -> Result<String, String> {
    let (dir, character, engine_dir) = {
        let g = st.lock().unwrap();
        (g.last_out.clone().ok_or("build a model first")?, g.last_character, g.engine_dir.clone())
    };
    let name = if character { "model.sculpta" } else { "model.sculta" };
    std::fs::write(dir.join(name), body).map_err(|e| e.to_string())?;
    let (log, secs, _, note) = build::run_engine(&dir, character, engine_dir.as_deref())?;
    let mut notes = vec![esc(&format!("rebuilt from your edited script in {secs:.1} s"))];
    if let Some(n) = note {
        notes.push(esc(&n));
    }
    Ok(format!("{{\"notes\":[{}],\"log\":{}}}", notes.join(","), esc(&log)))
}
