// Serve one folder over HTTP on 127.0.0.1 only (never on other interfaces).
//
//   node tools/serve_static.mjs <dir> [--port 8770] [--compress none|gzip|br] [--no-cache] [--log]
//
// Used for: the Mesh2Motion build (dist/), Godot web exports (index.html, .wasm, .pck), guide pages.
// --compress compresses responses on the fly (like a CDN or a production web server would), so start-time
// measurements can compare raw against gzip and brotli transfer. --no-cache sends Cache-Control: no-store;
// without it files get a one-hour max-age, so a second load in the same browser profile is a "warm" start.
// Prints "READY http://127.0.0.1:<port>/" when it listens. Stop it with Ctrl+C (or by its process id).
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';

const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const WITH_VALUE = ['--port', '--compress'];
const root = path.resolve(args.find((a, i) => !a.startsWith('--') && !(i > 0 && WITH_VALUE.includes(args[i - 1]))) || '.');
const port = Number(opt('--port', 8770));
const compress = opt('--compress', 'none');
const noCache = args.includes('--no-cache');
const log = args.includes('--log');
const TYPES = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8', '.json': 'application/json; charset=utf-8', '.wasm': 'application/wasm',
  '.pck': 'application/octet-stream', '.glb': 'model/gltf-binary', '.gltf': 'model/gltf+json', '.png': 'image/png',
  '.jpg': 'image/jpeg', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.ico': 'image/x-icon', '.mp4': 'video/mp4',
  '.woff2': 'font/woff2', '.woff': 'font/woff', '.otf': 'font/otf', '.ttf': 'font/ttf', '.txt': 'text/plain; charset=utf-8',
  '.map': 'application/json', '.wav': 'audio/wav', '.ogg': 'audio/ogg',
};

const CACHE = new Map();
const server = http.createServer((req, res) => {
  let rel = decodeURIComponent((req.url || '/').split('?')[0]);
  if (rel.endsWith('/')) rel += 'index.html';
  const file = path.resolve(root, '.' + rel);
  if (!file.startsWith(root) || !fs.existsSync(file) || !fs.statSync(file).isFile()) {
    res.writeHead(404, { 'Content-Type': 'text/plain' }); res.end('not found'); if (log) console.log('404', rel); return;
  }
  const type = TYPES[path.extname(file).toLowerCase()] || 'application/octet-stream';
  const headers = { 'Content-Type': type, 'Cache-Control': noCache ? 'no-store' : 'public, max-age=3600' };
  const accept = String(req.headers['accept-encoding'] || '');
  const body = fs.readFileSync(file);
  let out = body;
  // Compressed bodies are cached in memory per file (keyed by size and mtime), like a production server's
  // precompressed .br/.gz files, so a start-time measurement does not include the compression itself.
  const st = fs.statSync(file);
  const packed = (enc, make) => {
    const key = `${enc}|${file}|${st.size}|${st.mtimeMs}`;
    if (!CACHE.has(key)) CACHE.set(key, make());
    headers['Content-Encoding'] = enc;
    return CACHE.get(key);
  };
  if (compress === 'br' && accept.includes('br')) {
    out = packed('br', () => zlib.brotliCompressSync(body, { params: { [zlib.constants.BROTLI_PARAM_QUALITY]: 11, [zlib.constants.BROTLI_PARAM_SIZE_HINT]: body.length } }));
  } else if ((compress === 'gzip' || compress === 'br') && accept.includes('gzip')) {
    out = packed('gzip', () => zlib.gzipSync(body, { level: 9 }));
  }
  headers['Content-Length'] = out.length;
  res.writeHead(200, headers); res.end(out);
  if (log) console.log(200, rel, body.length, '->', out.length);
});
server.listen(port, '127.0.0.1', () => console.log(`READY http://127.0.0.1:${port}/  (root ${root}, compress ${compress}${noCache ? ', no-cache' : ''})`));
