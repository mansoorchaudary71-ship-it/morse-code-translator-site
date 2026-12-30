// Generates raster favicons (ICO + PNGs) into the site root at deploy time.
// Binary uploads are not possible through the push tooling, so the GitHub
// Actions Pages workflow runs this to rasterise assets/favicon.svg's shapes
// (Orbit Signal logo: navy arc, purple dash, teal centre dot on pale ground).
// Pure Node: zlib for PNG IDAT, no dependencies.
import { deflateSync } from 'node:zlib';
import { writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');

const BG = [238, 242, 251]; // #eef2fb
const NAVY = [23, 30, 61]; // #171e3d
const PURPLE = [90, 75, 209]; // #5a4bd1
const TEAL = [0, 169, 155]; // #00a99b

// Point tests in the favicon.svg 120x120 viewBox.
function pixel(x, y) {
  // Purple dash: rect x 82..108, y 18..29, rotated 38deg around (95, 23.5).
  const a = (-38 * Math.PI) / 180;
  const dx = x - 95, dy = y - 23.5;
  const rx = 95 + dx * Math.cos(a) - dy * Math.sin(a);
  const ry = 23.5 + dx * Math.sin(a) + dy * Math.cos(a);
  if (rx >= 82 && rx <= 108 && ry >= 18 && ry <= 29) return PURPLE;
  // Teal centre dot with pale core.
  const dc = Math.hypot(x - 60, y - 60);
  if (dc <= 4.5) return BG;
  if (dc <= 11) return TEAL;
  // Navy arc: circle r=40 stroke 9, gap on the right between -45deg and 17.5deg.
  if (Math.abs(dc - 40) <= 4.5) {
    const ang = (Math.atan2(y - 60, x - 60) * 180) / Math.PI;
    if (ang < -45 || ang > 17.5) return NAVY;
  }
  return BG;
}

function render(size) {
  const SS = 4; // supersample for antialiasing
  const rows = [];
  for (let j = 0; j < size; j++) {
    const row = Buffer.alloc(1 + size * 3);
    for (let i = 0; i < size; i++) {
      let r = 0, g = 0, b = 0;
      for (let sy = 0; sy < SS; sy++) for (let sx = 0; sx < SS; sx++) {
        const c = pixel(((i + (sx + 0.5) / SS) / size) * 120, ((j + (sy + 0.5) / SS) / size) * 120);
        r += c[0]; g += c[1]; b += c[2];
      }
      const n = SS * SS, o = 1 + i * 3;
      row[o] = Math.round(r / n); row[o + 1] = Math.round(g / n); row[o + 2] = Math.round(b / n);
    }
    rows.push(row);
  }
  return Buffer.concat(rows);
}

const CRC_TABLE = Array.from({ length: 256 }, (_, n) => {
  let c = n;
  for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
  return c >>> 0;
});
function crc32(buf) {
  let c = 0xffffffff;
  for (const byte of buf) c = CRC_TABLE[(c ^ byte) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}
function chunk(type, data) {
  const len = Buffer.alloc(4); len.writeUInt32BE(data.length);
  const body = Buffer.concat([Buffer.from(type), data]);
  const crc = Buffer.alloc(4); crc.writeUInt32BE(crc32(body));
  return Buffer.concat([len, body, crc]);
}
function png(size) {
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(size, 0); ihdr.writeUInt32BE(size, 4);
  ihdr[8] = 8; ihdr[9] = 2; // 8-bit RGB
  return Buffer.concat([
    Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]),
    chunk('IHDR', ihdr),
    chunk('IDAT', deflateSync(render(size), { level: 9 })),
    chunk('IEND', Buffer.alloc(0)),
  ]);
}
function ico(sizes) {
  const images = sizes.map(png);
  const head = Buffer.alloc(6);
  head.writeUInt16LE(1, 2); head.writeUInt16LE(sizes.length, 4);
  let offset = 6 + sizes.length * 16;
  const entries = sizes.map((size, i) => {
    const e = Buffer.alloc(16);
    e[0] = size >= 256 ? 0 : size; e[1] = e[0];
    e.writeUInt16LE(1, 4); e.writeUInt16LE(32, 6);
    e.writeUInt32LE(images[i].length, 8); e.writeUInt32LE(offset, 12);
    offset += images[i].length;
    return e;
  });
  return Buffer.concat([head, ...entries, ...images]);
}

const files = {
  'favicon-16x16.png': png(16),
  'favicon-32x32.png': png(32),
  'icon-48.png': png(48),
  'icon-96.png': png(96),
  'apple-touch-icon.png': png(180),
  'icon-192.png': png(192),
  'icon-512.png': png(512),
  'favicon.ico': ico([16, 32, 48]),
};
for (const [name, data] of Object.entries(files)) {
  writeFileSync(join(root, name), data);
  console.log(`icon ${name} ${data.length} bytes`);
}

// Card photos (speed, 2026-12-30): materialise assets/cards/*.webp from the
// base64 text bundle so HTML pages reference external lazy-loaded images
// instead of inlining ~380KB of data URIs on the homepage.
import { mkdirSync, readFileSync } from 'node:fs';
const cards = JSON.parse(readFileSync(join(root, 'scripts', 'cards-data.json'), 'utf8'));
mkdirSync(join(root, 'assets', 'cards'), { recursive: true });
for (const [name, b64] of Object.entries(cards)) {
  writeFileSync(join(root, 'assets', 'cards', name), Buffer.from(b64, 'base64'));
}
console.log(`Wrote ${Object.keys(cards).length} card images to assets/cards/`);

// Minify stylesheet at deploy time (source stays readable in the repo).
const cssPath = join(root, 'assets', 'style.css');
const css = readFileSync(cssPath, 'utf8')
  .replace(/\/\*[\s\S]*?\*\//g, '')
  .replace(/\s+/g, ' ')
  .replace(/\s*([{}:;,>])\s*/g, '$1')
  .replace(/;}/g, '}')
  .trim();
writeFileSync(cssPath, css);
console.log(`Minified style.css to ${css.length} bytes`);

// OG image 1200x630 PNG (SEO 2026-12-30): social platforms do not render
// SVG og:images, so rasterise a navy card with the Orbit Signal mark and
// an SOS dot-dash row at deploy time.
function ogPixel(x, y) {
  // Logo mark centred at (300,315), viewBox 120 scaled x3.2
  const lx = (x - 300) / 3.2 + 60, ly = (y - 315) / 3.2 + 60;
  if (lx >= 0 && lx <= 120 && ly >= 0 && ly <= 120) {
    const c = pixel(lx, ly);
    if (c !== BG) return c;
  }
  // SOS row: ... --- ... as teal dots / purple dashes, y 285..345
  const seq = [0,0,0,1,1,1,0,0,0]; let cx = 560;
  for (const dash of seq) {
    const w = dash ? 110 : 55;
    if (x >= cx && x < cx + w && y >= 288 && y < 343) {
      const r = 27, dx = Math.min(x - cx, cx + w - 1 - x), dy = Math.min(y - 288, 342 - y);
      if (dx >= r || dy >= r || Math.hypot(r - dx, r - dy) <= r) return dash ? PURPLE : TEAL;
    }
    cx += w + 28;
  }
  return NAVY;
}
function ogPng() {
  const W = 1200, H = 630, SS = 2, rows = [];
  for (let j = 0; j < H; j++) {
    const row = Buffer.alloc(1 + W * 3);
    for (let i = 0; i < W; i++) {
      let r = 0, g = 0, b = 0;
      for (let sy = 0; sy < SS; sy++) for (let sx = 0; sx < SS; sx++) {
        const c = ogPixel(i + (sx + 0.5) / SS, j + (sy + 0.5) / SS);
        r += c[0]; g += c[1]; b += c[2];
      }
      const n = SS * SS, o = 1 + i * 3;
      row[o] = Math.round(r / n); row[o + 1] = Math.round(g / n); row[o + 2] = Math.round(b / n);
    }
    rows.push(row);
  }
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(W, 0); ihdr.writeUInt32BE(H, 4);
  ihdr[8] = 8; ihdr[9] = 2;
  return Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]),
    chunk('IHDR', ihdr), chunk('IDAT', deflateSync(Buffer.concat(rows), { level: 9 })),
    chunk('IEND', Buffer.alloc(0))]);
}
mkdirSync(join(root, 'assets'), { recursive: true });
const og = ogPng();
writeFileSync(join(root, 'assets', 'og-image.png'), og);
console.log(`og-image.png ${og.length} bytes`);
