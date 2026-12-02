// Capture the recorded editing time card (#1448, PR B) from a local Builder.
// Usage: node capture_active_time.js <base url> <sessionid> <label> <output directory> [query]
// Captures <label>-kpi-row.png and <label>-time-cards.png; when the card is on,
// also <label>-monthly-table.png with "View monthly data" open.

const { chromium } = require("playwright");

const [base, sessionId, label, outDir, query = ""] = process.argv.slice(2);
if (!base || !sessionId || !label || !outDir) {
  console.error("Usage: node capture_active_time.js <base url> <sessionid> <label> <output directory> [query]");
  process.exit(1);
}

(async () => {
  const browser = await chromium.launch();
  const context = await browser.newContext({ viewport: { width: 1280, height: 900 }, deviceScaleFactor: 2 });
  await context.addCookies([{ name: "sessionid", value: sessionId, url: base }]);
  const page = await context.newPage();
  await page.goto(`${base}/nofos/metrics${query}`);
  await page.waitForSelector("#metrics-chart-grid .metrics-chart-card");
  await page.evaluate(() => window.scrollTo(0, 0));

  await page.locator("#metrics-kpi-row").screenshot({ path: `${outDir}/${label}-kpi-row.png` });

  // The elapsed card is fourth; when the switch is on, the new card is fifth.
  const cards = page.locator(".metrics-chart-card");
  const boxes = [await cards.nth(3).boundingBox(), await cards.nth(4).boundingBox()];
  const grid = await page.locator("#metrics-chart-grid").boundingBox();
  const top = Math.min(...boxes.map((b) => b.y)) - 8;
  const bottom = Math.max(...boxes.map((b) => b.y + b.height)) + 8;
  await page.screenshot({
    path: `${outDir}/${label}-time-cards.png`,
    clip: { x: grid.x - 8, y: top, width: grid.width + 16, height: bottom - top },
    fullPage: true,
  });

  const title = await cards.nth(4).locator("h3").textContent();
  if (title.includes("recorded editing time")) {
    await cards.nth(4).locator("details.metrics-data-details").evaluate((el) => { el.open = true; });
    await cards.nth(4).screenshot({ path: `${outDir}/${label}-monthly-table.png` });
  }
  await browser.close();
})();
