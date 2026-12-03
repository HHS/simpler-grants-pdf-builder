const { chromium } = require("playwright");
const fs = require("fs");

const output = __dirname;
const baseUrl = "http://127.0.0.1:8012";

async function capture(page, name, path, before) {
  await page.goto(`${baseUrl}${path}`, { waitUntil: "networkidle" });
  if (before) {
    await page.addStyleTag({
      content: ".usa-header { border-bottom: 0 !important; } .usa-menu-btn { cursor: default !important; }",
    });
    await page.evaluate(() => {
      document.body.innerHTML = document.body.innerHTML
        .replaceAll("Sign in", "Login")
        .replaceAll("Sign-in", "Login")
        .replaceAll("Sign out", "Logout");
    });
  }
  const computed = await page.evaluate(() => {
    const header = document.querySelector(".usa-header");
    const menu = document.querySelector(".usa-menu-btn");
    return {
      headerBorderBottom: getComputedStyle(header).borderBottom,
      menuCursor: getComputedStyle(menu).cursor,
    };
  });
  await page.screenshot({ path: `${output}/${name}.png`, fullPage: true });
  return { name, ...computed };
}

(async () => {
  const browser = await chromium.launch();
  const context = await browser.newContext({
    viewport: { width: 390, height: 844 },
    deviceScaleFactor: 2,
    reducedMotion: "reduce",
  });
  const page = await context.newPage();
  const results = [];
  results.push(await capture(page, "before-home", "/", true));
  results.push(await capture(page, "after-home", "/", false));
  results.push(await capture(page, "before-sign-in", "/users/login/", true));
  results.push(await capture(page, "after-sign-in", "/users/login/", false));
  fs.writeFileSync(`${output}/capture-results.json`, `${JSON.stringify(results, null, 2)}\n`);
  await browser.close();
})();
