const { chromium, devices } = require('playwright'); const fs = require('fs'); const [SP, OUT] = process.argv.slice(2);
const S = JSON.parse(fs.readFileSync(SP + '/sess-after.json')); const old = fs.readFileSync(SP + '/old-styles.css');
(async () => { const b = await chromium.launch();
  async function shot(name, who, path, stale, admin) {
    const ctx = await b.newContext({ ...devices['iPhone 13'], reducedMotion: 'reduce' });
    await ctx.addCookies([{ name: S.cookie, value: S[who], domain: '127.0.0.1', path: '/' }]);
    const p = await ctx.newPage();
    if (stale) await p.route(/\/static\/styles\.css/, r => r.fulfill({ contentType: 'text/css', body: old }));
    await p.goto('http://127.0.0.1:8002' + path); await p.waitForLoadState('networkidle');
    await p.focus('.usa-menu-btn'); await p.keyboard.press('Enter'); await p.waitForTimeout(250);
    if (admin) { await p.focus('[aria-controls=site-menu-admin]'); await p.keyboard.press('Enter'); await p.waitForTimeout(150); }
    const r = await p.evaluate(() => { const a = document.querySelector('.site-header__email').parentElement, n = document.querySelector('.site-header .usa-nav'), c = document.querySelector('.usa-nav__close');
      const nr = n.getBoundingClientRect(); let over = 0; for (const e of n.querySelectorAll('a, button, span')) over = Math.max(over, e.getBoundingClientRect().right - nr.right);
      return { name: a.innerText.replace(/\n/g, ' | '), overflowPx: Math.round(over), closeGapRight: Math.round(nr.right - c.getBoundingClientRect().right), focus: document.activeElement.textContent.trim().slice(0, 10) || 'Close' }; });
    console.log(name, JSON.stringify(r));
    await p.screenshot({ path: `${OUT}/${name}.png` }); await ctx.close();
  }
  await shot('stale-account', 'admin@example.com', '/users/account', true, true);
  await shot('stale-list', 'admin@example.com', '/nofos/', true, false);
  await shot('fixed-account-long-email', 'long', '/users/account', false, true);
  await shot('fixed-list-long-email', 'long', '/nofos/', false, false);
  await b.close(); })();
