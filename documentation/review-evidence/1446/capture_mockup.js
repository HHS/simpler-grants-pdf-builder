// Capture the #1446 dashboard mockup from a local Builder seeded by mockup_seed.py.
//
// The proposed metric does not exist yet. This script intercepts the real
// /nofos/metrics page and adds one more entry to the page's own metric list, so
// the new card and tile are drawn by the existing chart and table code. All
// values are synthetic. Usage (Builder on 127.0.0.1:8001):
//
//   node capture_mockup.js <sessionid> <output directory>

const { chromium, devices } = require("playwright");

const [sessionId, outDir] = process.argv.slice(2);
if (!sessionId || !outDir) {
  console.error("Usage: node capture_mockup.js <sessionid> <output directory>");
  process.exit(1);
}
const BASE = "http://127.0.0.1:8001";

// Invented median staff-hours for the Sep, Oct and Nov 2026 cohorts.
const ACTIVE = "[6.8, 6.1, 5.4]";

const METRIC = `
      activeTime: {
        title: "Import → first PDF download: recorded editing time", unit: "median staff hours", type: "line", color: "var(--color--green)",
        good: "down", data: ${ACTIVE},
        fmt: function (v) { return v === null || v === undefined ? "No data" : v.toFixed(1) + " staff hrs"; },
        def: "Staff time we can see from saved changes in NOFO Builder, from import to the first Download PDF. Real effort is usually higher: reading, reviewing, long stretches of editing between saves, and work outside NOFO Builder (such as Word, email or meetings) aren't counted. Shows the median for NOFOs imported that month. One person's saves less than 15 minutes apart count as continuous work, and each save adds 5 minutes for the work before it, so short pauses can also count. Everyone's time is added together, so two people working for an hour count as 2 staff hours. Copies of NOFOs and internal and staging accounts are excluded. Months with fewer than 5 NOFOs show “No data.” This describes how long NOFOs take, not how individuals perform."
      },
      errorRate: {`;

const ELAPSED_DEF_NOW =
  "The median — the middle value, half faster / half slower — time from a NOFO's first import to the first time someone downloads a finished, non-watermarked PDF for it. This is full calendar time, including any time a NOFO spent waiting on outside review, not just active editing.";
const ELAPSED_DEF_PROPOSED =
  "The median calendar time from a NOFO's import to the first time someone selects Download PDF, for NOFOs imported that month. Includes nights, weekends and time waiting on review, so it is much longer than the recorded editing time. Preview PDFs and copies of NOFOs don't count.";

const BANNER = `<div class="usa-alert usa-alert--info usa-alert--slim margin-bottom-3"><div class="usa-alert__body"><p class="usa-alert__text"><b>Mockup for #1446.</b> Synthetic data. The recorded editing time card and tile are proposed, not built.</p></div></div>`;

async function capture(context, name, fullPage) {
  await context.addCookies([{ name: "sessionid", value: sessionId, url: BASE }]);
  const page = await context.newPage();
  await page.route(`${BASE}/nofos/metrics`, async (route) => {
    const response = await route.fetch();
    let html = await response.text();
    html = html
      .replace("      errorRate: {", METRIC)
      .replace(
        '["timeToPdf", "Typical time to first PDF"],',
        '["timeToPdf", "Typical time to first PDF"],\n      ["activeTime", "Typical recorded editing time"],'
      )
      .replace('<div class="metrics-page">', '<div class="metrics-page">' + BANNER)
      // Proposed rename and definition, so the two cards share an end point and cohort.
      .replace('title: "Import → first live PDF"', 'title: "Import → first PDF download: elapsed time"')
      .replace(ELAPSED_DEF_NOW, ELAPSED_DEF_PROPOSED);
    if (!html.includes(ELAPSED_DEF_PROPOSED)) throw new Error("Elapsed definition changed; update the mockup.");
    if (!html.includes("activeTime")) throw new Error("Dashboard markup changed; update the mockup.");
    await route.fulfill({ response, body: html });
  });
  await page.goto(`${BASE}/nofos/metrics`);
  await page.waitForSelector("#metrics-chart-grid .metrics-chart-card");
  await page.screenshot({ path: `${outDir}/${name}.png`, fullPage });
  return page;
}

(async () => {
  const browser = await chromium.launch();

  const desktop = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const page = await capture(desktop, "mockup-dashboard", true);
  // Close-up of the two time-to-PDF cards side by side.
  const crop = await browser.newContext({ viewport: { width: 1280, height: 900 }, deviceScaleFactor: 2 });
  const cropPage = await capture(crop, "mockup-scratch", false);
  const cards = cropPage.locator(".metrics-chart-card");
  // Measure from the top of the page so the boxes are page coordinates.
  await cropPage.evaluate(() => window.scrollTo(0, 0));
  // The grid has two columns: elapsed time ends row 2, staff time starts row 3.
  const boxes = [await cards.nth(3).boundingBox(), await cards.nth(4).boundingBox()];
  const grid = await cropPage.locator("#metrics-chart-grid").boundingBox();
  const top = Math.min(...boxes.map((b) => b.y)) - 8;
  const bottom = Math.max(...boxes.map((b) => b.y + b.height)) + 8;
  await cropPage.screenshot({
    path: `${outDir}/mockup-time-cards.png`,
    clip: { x: grid.x - 8, y: top, width: grid.width + 16, height: bottom - top },
    fullPage: true,
  });
  const kpi = cropPage.locator("#metrics-kpi-row");
  await kpi.screenshot({ path: `${outDir}/mockup-kpi-row.png` });

  const phone = await browser.newContext({ ...devices["iPhone 13"], deviceScaleFactor: 1 });
  await capture(phone, "mockup-dashboard-mobile", true);

  await browser.close();
  require("fs").unlinkSync(`${outDir}/mockup-scratch.png`);
  void page;
})();
