const { chromium } = require('playwright');
const fs = require('fs');
const [SP, EV, ONLY] = process.argv.slice(2); // ONLY: optional name prefix filter, e.g. "08,09,10"
const S = { before: JSON.parse(fs.readFileSync(`${SP}/sess-before.json`)), after: JSON.parse(fs.readFileSync(`${SP}/sess-after.json`)) };
const PORT = { before: 8001, after: 8002 };
const log = [];
(async () => {
  const b = await chromium.launch();
  async function page(state, who, w, h) {
    const ctx = await b.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 2, reducedMotion: 'reduce' });
    if (who) await ctx.addCookies([{ name: S[state].cookie, value: S[state][who], domain: '127.0.0.1', path: '/' }]);
    return ctx.newPage();
  }
  const url = (state, path) => `http://127.0.0.1:${PORT[state]}${path.replace('{nofo}', S[state].nofo).replace('{section}', S[state].section).replace('{subsection}', S[state].subsection)}`;
  async function shot(name, state, who, path, w, h, fn, clipH) {
    if (ONLY && !ONLY.split(',').some(x => name.startsWith(x))) return;
    const p = await page(state, who, w, h);
    const r = await p.goto(url(state, path)); await p.waitForLoadState('networkidle'); await p.waitForTimeout(300);
    if (fn) await fn(p); await p.waitForTimeout(350);
    await p.screenshot({ path: `${EV}/${name}.png`, clip: clipH ? { x: 0, y: 0, width: w, height: clipH } : undefined });
    log.push(`${name}: ${state} ${who || 'signed-out'} ${path} ${w}x${h} -> ${r.status()}`);
    await p.context().close();
  }
  const SUB = '/nofos/{nofo}/section/{section}/subsection/{subsection}/edit';
  for (const st of ['before', 'after']) {
    await shot(`01-${st}-nofo-list-editor`, st, 'editor@example.com', '/nofos/', 1280, 800, null, 260);
    await shot(`02-${st}-subsection-edit-superuser`, st, 'admin@example.com', SUB, 1280, 800, st === 'after' ? async p => { await p.click('.usa-menu-btn'); await p.click('button[aria-controls=site-menu-admin]'); } : null, st === 'after' ? 700 : 260);
    await shot(`03-${st}-checker-signed-in`, st, 'editor@example.com', '/readability-checker/', 1280, 800, st === 'after' ? async p => { await p.click('.usa-menu-btn'); } : null, st === 'after' ? 560 : 260);
    await shot(`04-${st}-200-zoom-nofo-edit`, st, 'admin@example.com', '/nofos/{nofo}/edit', 640, 700, st === 'after' ? async p => { await p.click('.usa-menu-btn'); } : null);
    await shot(`05-${st}-first-tab`, st, 'editor@example.com', '/nofos/', 1280, 800, async p => { await p.keyboard.press('Tab'); }, 260);
  }
  // After-only states
  await shot('06-after-menu-open-editor', 'after', 'editor@example.com', '/nofos/', 1280, 640, async p => { await p.click('.usa-menu-btn'); });
  await shot('07-after-keyboard-focus-in-panel', 'after', 'editor@example.com', '/nofos/', 1280, 640, async p => { await p.focus('.usa-menu-btn'); await p.keyboard.press('Enter'); await p.waitForTimeout(250); for (let i = 0; i < 3; i++) await p.keyboard.press('Tab'); });
  // Signed in vs signed out. 09 needs the public checker switch
  // (HHS_NOFO_PDF_METRICS_PILOT_ENABLED) on in both databases.
  for (const st of ['before', 'after']) {
    const open = st === 'after' ? async p => { await p.click('.usa-menu-btn'); } : null;
    await shot(`08-${st}-signed-out-login`, st, null, '/users/login/', 1280, 640, open, st === 'after' ? null : 260);
    await shot(`09-${st}-checker-signed-out`, st, null, '/readability-checker/', 1280, 640, open, st === 'after' ? null : 260);
  }
  await shot('10-after-menu-open-superuser', 'after', 'admin@example.com', '/nofos/', 1280, 640, async p => { await p.click('.usa-menu-btn'); await p.click('button[aria-controls=site-menu-admin]'); });
  console.log(log.join('\n'));
  await b.close();
})();
