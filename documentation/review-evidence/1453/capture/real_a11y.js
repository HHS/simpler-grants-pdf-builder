const { chromium } = require('playwright'); const fs = require('fs');
const SP = process.argv[2]; const S = JSON.parse(fs.readFileSync(`${SP}/sess-after.json`));
const axeSrc = fs.readFileSync(`${SP}/axe/node_modules/axe-core/axe.min.js`, 'utf8');
const B = 'http://127.0.0.1:8002';
(async () => { const b = await chromium.launch();
  const open = async (who, path, w=1280, h=800) => { const ctx = await b.newContext({ viewport:{width:w,height:h} }); if (who) await ctx.addCookies([{name:S.cookie,value:S[who],domain:'127.0.0.1',path:'/'}]); const p = await ctx.newPage(); await p.goto(B+path.replace('{nofo}',S.nofo)); await p.waitForLoadState('networkidle'); return p; };
  const axeHeader = async p => { await p.addScriptTag({content:axeSrc}); return p.evaluate(async()=> (await axe.run({include:[['.site-header'],['.usa-skipnav']]},{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa','best-practice']}})).violations.map(v=>`${v.id} x${v.nodes.length}`)); };
  const cases = [['editor@example.com','/nofos/'],['admin@example.com','/nofos/{nofo}/edit'],['editor@example.com','/readability-checker/'],[null,'/users/login/'],['editor@example.com','/compare/'],['editor@example.com','/users/account']];
  for (const [who,path] of cases) for (const w of [1280, 640, 320]) {
    const p = await open(who,path,w); const closed = await axeHeader(p);
    await p.click('.usa-menu-btn'); await p.waitForTimeout(200);
    if (await p.$('button[aria-controls=site-menu-admin]')) await p.click('button[aria-controls=site-menu-admin]');
    const opened = await axeHeader(p);
    console.log(`${(who||'signed-out').padEnd(19)} ${path.padEnd(22)} ${w}px  closed:${closed.length?closed:'0'}  open:${opened.length?opened:'0'}`);
    await p.context().close(); }
  // keyboard
  const p = await open('admin@example.com','/nofos/{nofo}/edit');
  const act = () => p.evaluate(()=>{const a=document.activeElement;return (a.textContent||'').trim().split('\n')[0]||a.className;});
  await p.keyboard.press('Tab'); const first = await act();
  await p.keyboard.press('Enter'); await p.waitForTimeout(150);
  const afterSkip = await p.evaluate(()=>document.activeElement.id || document.activeElement.tagName);
  await p.focus('.usa-menu-btn'); await p.keyboard.press('Enter'); await p.waitForTimeout(250);
  const onOpen = await act(); const seq=[]; for(let i=0;i<7;i++){await p.keyboard.press('Tab'); seq.push(await act());}
  const toggleHidden = !(await p.isVisible('#side-nav-toggle'));
  const inert = await p.evaluate(()=>{const m=document.querySelector('main');return m.inert||m.getAttribute('aria-hidden');});
  await p.keyboard.press('Escape'); await p.waitForTimeout(200);
  console.log(`\nfirst Tab: "${first}" -> Enter moves focus to #${afterSkip}`);
  console.log(`Menu open: focus "${onOpen||'Close'}", Tab cycle: ${seq.join(' > ')}`);
  console.log(`main inert/aria-hidden while open: ${inert}; Contents toggle hidden while open: ${toggleHidden}`);
  console.log(`Escape: panel open=${await p.isVisible('.usa-nav')}, focus="${await act()}", Contents toggle back=${await p.isVisible('#side-nav-toggle')}`);
  await b.close(); })();
