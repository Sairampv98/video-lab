// Folders and programs for Node stage scripts; same rules as tools/paths.py:
// environment variable, then studio/studio.env, then a portable default.
import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
export const STUDIO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const DEFAULTS = { STUDIO_OUT: path.join(STUDIO, '..', 'studio-out'), CHROME_PATH: 'google-chrome' };
const file = {};
const envFile = process.env.STUDIO_ENV || path.join(STUDIO, 'studio.env');
if (fs.existsSync(envFile)) for (const raw of fs.readFileSync(envFile, 'utf8').split(/\r?\n/)) {
  const line = raw.trim(); if (!line || line.startsWith('#') || !line.includes('=')) continue;
  const i = line.indexOf('='); file[line.slice(0, i).trim()] = line.slice(i + 1).trim();
}
export function P(name, dflt) {
  const v = process.env[name] || file[name] || DEFAULTS[name] || dflt;
  if (v === undefined) throw new Error(`${name} is not set: export it or add it to ${envFile}`);
  return v;
}
