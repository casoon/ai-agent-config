#!/usr/bin/env node
/* Prüft eine Seite mit Motion-System in headless Chromium, in drei Modi:
     desktop  — Maus, zeitbasierte Reveals
     mobile   — Touch, Scroll-Timeline
     reduce   — prefers-reduced-motion
   Für jedes Motion-Element: hineinscrollen, warten, prüfen, dass im
   Viewport nichts mehr unsichtbar ist. Danach Anker-Sprung ans Seitenende
   (Elemente, über die gesprungen wurde, müssen sichtbar sein) und Zähler
   auf Endwert. Exit-Code 1 bei Befund.

   Aufruf:
     node check-motion.mjs <url> [--out <dir>] [--modes desktop,mobile,reduce]
   Braucht playwright-core (z. B. im Scratch-Verzeichnis: npm i playwright-core)
   und einen installierten Chromium (~/Library/Caches/ms-playwright). */
import { existsSync, mkdirSync, readdirSync } from 'node:fs';
import { homedir } from 'node:os';
import { join } from 'node:path';
import { chromium } from 'playwright-core';

const args = process.argv.slice(2);
const url = args.find((a) => /^https?:/.test(a));
if (!url) {
  console.error('Aufruf: node check-motion.mjs <url> [--out dir] [--modes desktop,mobile,reduce]');
  process.exit(2);
}
const opt = (name, def) => {
  const i = args.indexOf(`--${name}`);
  return i >= 0 ? args[i + 1] : def;
};
const out = opt('out', null);
const modes = opt('modes', 'desktop,mobile,reduce').split(',');
if (out) mkdirSync(out, { recursive: true });

function findChromium() {
  const base = join(homedir(), 'Library/Caches/ms-playwright');
  if (!existsSync(base)) return undefined;
  const dir = readdirSync(base).filter((d) => /^chromium-\d+$/.test(d)).sort().pop();
  if (!dir) return undefined;
  const mac = join(base, dir, 'chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing');
  const linux = join(base, dir, 'chrome-linux/chrome');
  return [mac, linux].find(existsSync);
}

const browser = await chromium.launch({ executablePath: process.env.CHROMIUM ?? findChromium() });
let failed = false;

for (const mode of modes) {
  const ctx = await browser.newContext(
    mode === 'mobile'
      ? { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 }
      : { viewport: { width: 1440, height: 900 }, reducedMotion: mode === 'reduce' ? 'reduce' : 'no-preference' },
  );
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.goto(url, { waitUntil: 'networkidle' });
  await page.waitForTimeout(800);

  const hiddenInView = () =>
    page.evaluate(() =>
      [...document.querySelectorAll('[data-reveal], [data-stagger] > *, .m-w, [data-draw]')]
        .filter((e) => {
          const r = e.getBoundingClientRect();
          return r.bottom > 0 && r.top < innerHeight * 0.8 && Number(getComputedStyle(e).opacity) < 0.05;
        })
        .map((e) => `${e.tagName.toLowerCase()} "${(e.textContent || '').trim().slice(0, 30)}"`),
    );

  const meta = await page.evaluate(() => ({
    cls: document.documentElement.className,
    count: document.querySelectorAll('[data-reveal], [data-stagger], [data-split], [data-draw], [data-count]').length,
  }));
  const problems = [];
  const targets = await page.evaluate(() =>
    [...document.querySelectorAll('[data-reveal], [data-stagger], [data-split], [data-draw], .m-stack, [data-scrub]')].map(
      (_, i) => i,
    ),
  );
  for (const i of targets) {
    await page.evaluate((n) => {
      document
        .querySelectorAll('[data-reveal], [data-stagger], [data-split], [data-draw], .m-stack, [data-scrub]')
        [n].scrollIntoView({ block: 'center' });
    }, i);
    await page.waitForTimeout(1600);
    const hidden = await hiddenInView();
    if (hidden.length) problems.push(`nach Scroll zu Element ${i}: unsichtbar im Viewport: ${hidden.join(', ')}`);
    if (out && i % 3 === 0) await page.screenshot({ path: join(out, `${mode}-${String(i).padStart(2, '0')}.png`) });
  }

  // Anker-Sprung: frisch laden, direkt ans Ende — Übersprungenes muss sichtbar sein
  await page.goto(url, { waitUntil: 'networkidle' });
  await page.evaluate(() => scrollTo(0, document.body.scrollHeight));
  await page.waitForTimeout(1600);
  const skipped = await page.evaluate(() =>
    [...document.querySelectorAll('.m-on [data-reveal], .m-on [data-stagger], .m-on [data-split]')]
      .filter((e) => !e.classList.contains('is-in'))
      .map((e) => e.tagName.toLowerCase()),
  );
  if (skipped.length) problems.push(`nach Sprung ans Ende nicht eingeblendet: ${skipped.length} Elemente`);
  const counts = await page.evaluate(() =>
    [...document.querySelectorAll('[data-count]')].filter((e) => e.textContent !== e.dataset.count).map((e) => e.textContent),
  );
  if (counts.length && mode !== 'reduce') problems.push(`Zähler nicht auf Endwert: ${counts.join(', ')}`);
  if (errors.length) problems.push(`JS-Fehler: ${errors.join(' | ')}`);

  console.log(`\n[${mode}] html.class="${meta.cls}", ${meta.count} Motion-Elemente`);
  if (problems.length) {
    failed = true;
    for (const p of problems) console.log(`  ✗ ${p}`);
  } else console.log('  ✓ nichts versteckt, Sprung und Zähler in Ordnung');
  await ctx.close();
}

await browser.close();
process.exit(failed ? 1 : 0);
