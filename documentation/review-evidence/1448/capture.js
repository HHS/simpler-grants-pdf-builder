// Capture the time-to-first-PDF card and the "How historical metrics are
// preserved" panel from a local Builder, for #1448's before/after evidence.
// Usage: node capture.js <base url> <sessionid> <before|after> <output directory>

const { chromium } = require("playwright");

const [base, sessionId, label, outDir] = process.argv.slice(2);
if (!base || !sessionId || !label || !outDir) {
  console.error("Usage: node capture.js <base url> <sessionid> <before|after> <output directory>");
  process.exit(1);
}

(async () => {
  const browser = await chromium.launch();
  const context = await browser.newContext({
    viewport: { width: 1280, height: 900 },
    deviceScaleFactor: 2,
  });
  await context.addCookies([{ name: "sessionid", value: sessionId, url: base }]);
  const page = await context.newPage();
  await page.goto(`${base}/nofos/metrics`);
  await page.waitForSelector("#metrics-chart-grid .metrics-chart-card");

  // The fourth card is time to first PDF, in both versions.
  const card = page.locator(".metrics-chart-card").nth(3);
  await card.locator("details.metrics-data-details").evaluate((el) => { el.open = true; });
  await card.screenshot({ path: `${outDir}/${label}-time-card.png` });

  const panel = page.locator("details", { hasText: "How historical metrics are preserved" }).first();
  await panel.evaluate((el) => { el.open = true; });
  await panel.screenshot({ path: `${outDir}/${label}-history-panel.png` });

  await browser.close();
})();
