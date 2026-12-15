// gifenc: turn any studio clip into a small looping GIF for social posts, in Node, with no browser.
//   node catalogue/gifenc/make_gif.mjs <in.mp4> <out.gif> [width=640] [fps=12]
// How it works: ffmpeg decodes and scales the clip to raw RGBA frames on stdout; gifenc builds ONE palette of up to
// 256 colours from a sample of frames (quantize: a PnnQuant-style colour reduction), maps every pixel of every frame
// to its nearest palette colour (applyPalette), and writes LZW-compressed GIF frames (GIFEncoder.writeFrame).
// One shared palette stops the colours flickering between frames.
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import gifenc from 'gifenc';                 // the package is CommonJS: take the named functions off the default export
const { GIFEncoder, quantize, applyPalette } = gifenc;
const [inp, out, W = '640', FPS = '12'] = process.argv.slice(2);
const w = Number(W), fps = Number(FPS);
const t0 = performance.now();
const ff = spawn('ffmpeg', ['-v', 'error', '-i', inp, '-vf', `fps=${fps},scale=${w}:-2:flags=lanczos`, '-f', 'rawvideo', '-pix_fmt', 'rgba', '-'], { stdio: ['ignore', 'pipe', 'inherit'] });
const probe = spawn('ffprobe', ['-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', inp]);
let dims = ''; probe.stdout.on('data', (d) => (dims += d));
await new Promise((r) => probe.on('close', r));
const [sw, sh] = dims.trim().split(',').map(Number);
const h = Math.round((sh * w) / sw / 2) * 2, size = w * h * 4;
const frames = []; let buf = Buffer.alloc(0);
for await (const chunk of ff.stdout) {
  buf = Buffer.concat([buf, chunk]);
  while (buf.length >= size) { frames.push(new Uint8Array(buf.subarray(0, size))); buf = buf.subarray(size); }
}
// palette from every 6th frame stacked together
const sample = frames.filter((_, i) => i % 6 === 0);
const all = new Uint8Array(sample.length * size); sample.forEach((f, i) => all.set(f, i * size));
const palette = quantize(all, 255);          // 255 colours: index 255 is kept free as "transparent"
palette.push([0, 0, 0]);
const T = palette.length - 1;
const gif = GIFEncoder();
// Frame differencing: a pixel whose colour index did not change since the last frame is written as transparent,
// and dispose 1 keeps the previous frame underneath. Long runs of one index compress far better with LZW.
let prev = null;
frames.forEach((f, i) => {
  const idx = applyPalette(f, palette.slice(0, T));
  const outIdx = prev ? idx.map((v, k) => (v === prev[k] ? T : v)) : idx;
  gif.writeFrame(outIdx, w, h, { palette: i === 0 ? palette : undefined, delay: Math.round(1000 / fps), repeat: 0,
    transparent: i > 0, transparentIndex: T, dispose: 1 });
  prev = idx;
});
gif.finish();
fs.writeFileSync(out, gif.bytes());
const secs = (performance.now() - t0) / 1000;
console.log('RESULT ' + JSON.stringify({ out, frames: frames.length, size: `${w}x${h}`, kb: Math.round(gif.bytes().length / 1024), seconds: +secs.toFixed(1), perFrame: +(secs / frames.length).toFixed(3) }));
