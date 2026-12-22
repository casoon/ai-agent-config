#!/usr/bin/env node
/**
 * Generates a 1200x630 WebP Open Graph image from a logo and optional title text.
 * Usage: node generate-og-image.mjs <logo|-> <out.webp> [--title="..."] [--bg=#hex] [--textColor=#hex]
 */
import { mkdir } from 'node:fs/promises';
import { dirname } from 'node:path';
import { createRequire } from 'node:module';

// sharp aus dem Zielprojekt laden (Arbeitsverzeichnis), nicht relativ zum Skill-Ordner
const sharp = createRequire(`${process.cwd()}/`)('sharp');

function parseArgs(argv) {
  const [logo, out, ...rest] = argv;
  const opts = { logo, out, bg: '#1e293b', textColor: '#ffffff', title: '' };
  for (const arg of rest) {
    const match = arg.match(/^--([a-zA-Z]+)=(.*)$/);
    if (match && match[1] in opts) opts[match[1]] = match[2];
  }
  return opts;
}

const { logo, out, bg, textColor, title } = parseArgs(process.argv.slice(2));

if (!logo || !out) {
  console.error(
    'Usage: node generate-og-image.mjs <logo|-> <out.webp> [--title="..."] [--bg=#hex] [--textColor=#hex]'
  );
  process.exit(1);
}

const WIDTH = 1200;
const HEIGHT = 630;
const LOGO_SIZE = 220;

await mkdir(dirname(out) || '.', { recursive: true });

const layers = [];
let contentBottom = Math.round(HEIGHT * 0.18);

if (logo !== '-') {
  const logoBuffer = await sharp(logo).resize(LOGO_SIZE, LOGO_SIZE, { fit: 'inside' }).toBuffer();
  const meta = await sharp(logoBuffer).metadata();
  const left = Math.round((WIDTH - (meta.width ?? LOGO_SIZE)) / 2);
  const top = contentBottom;
  layers.push({ input: logoBuffer, left, top });
  contentBottom = top + (meta.height ?? LOGO_SIZE);
}

if (title) {
  // Single-line only — long titles are not wrapped, keep taglines short (~40 chars).
  const escaped = title.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  const textTop = contentBottom + 30;
  const textHeight = Math.max(HEIGHT - textTop, 60);
  const svg = `<svg width="${WIDTH}" height="${textHeight}" xmlns="http://www.w3.org/2000/svg">
    <text x="50%" y="50%" text-anchor="middle" dominant-baseline="middle"
      font-family="sans-serif" font-size="52" font-weight="600" fill="${textColor}">${escaped}</text>
  </svg>`;
  layers.push({ input: Buffer.from(svg), left: 0, top: textTop });
}

await sharp({ create: { width: WIDTH, height: HEIGHT, channels: 4, background: bg } })
  .composite(layers)
  .webp({ quality: 90 })
  .toFile(out);

console.log(`✓ ${out}`);
