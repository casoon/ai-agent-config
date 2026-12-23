#!/usr/bin/env node
/**
 * Generates the icon set referenced in manifest.json from a single source logo.
 * Usage: node generate-icons.mjs <source-image> [out-dir] [--bg=#hex]
 */
import { mkdir } from 'node:fs/promises';
import { dirname, join } from 'node:path';
import { createRequire } from 'node:module';

// sharp aus dem Zielprojekt laden (Arbeitsverzeichnis), nicht relativ zum Skill-Ordner
const sharp = createRequire(`${process.cwd()}/`)('sharp');

const [sourcePath, outDirArg, ...rest] = process.argv.slice(2);
const bgArg = rest.find((a) => a.startsWith('--bg='));
const bg = bgArg ? bgArg.slice('--bg='.length) : '#ffffff';

if (!sourcePath) {
  console.error('Usage: node generate-icons.mjs <source-image> [out-dir] [--bg=#hex]');
  process.exit(1);
}

const outDir = outDirArg && !outDirArg.startsWith('--') ? outDirArg : dirname(sourcePath);
await mkdir(outDir, { recursive: true });

// apple-touch-icon must be fully opaque — iOS ignores alpha and can render black artifacts
await sharp(sourcePath)
  .resize(180, 180, { fit: 'contain', background: bg })
  .flatten({ background: bg })
  .png()
  .toFile(join(outDir, 'apple_touch_icon_180.png'));
console.log('✓ apple_touch_icon_180.png');

for (const size of [192, 512]) {
  await sharp(sourcePath)
    .resize(size, size, { fit: 'contain', background: { r: 0, g: 0, b: 0, alpha: 0 } })
    .png()
    .toFile(join(outDir, `icon-${size}.png`));
  console.log(`✓ icon-${size}.png`);
}

// Maskable icon: the OS applies a circular/rounded mask on top, so content must sit
// inside an ~80% safe zone on a solid background instead of touching the edges.
const maskableSize = 512;
const safeZone = Math.round(maskableSize * 0.8);
const iconBuffer = await sharp(sourcePath)
  .resize(safeZone, safeZone, { fit: 'contain', background: { r: 0, g: 0, b: 0, alpha: 0 } })
  .toBuffer();

await sharp({ create: { width: maskableSize, height: maskableSize, channels: 4, background: bg } })
  .composite([{ input: iconBuffer, gravity: 'center' }])
  .png()
  .toFile(join(outDir, 'icon-512-maskable.png'));
console.log('✓ icon-512-maskable.png');
