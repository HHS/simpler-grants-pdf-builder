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

// Invented median staff-hours for the Sep, Oct and Nov 2026 cohorts, per OpDiv
// filter value. mockup_seed.py gives CDC 7–9 NOFOs a month and HRSA and ACF 2
// each, so HRSA and ACF fall under the 5-NOFO minimum and show "No data". The
// existing elapsed card has no such minimum and still shows their values.
const ACTIVE_BY_GROUP = JSON.stringify({ all: [6.8, 6.1, 5.4], cdc: [7.2, 6.4, 5.7] });
// NOFOs behind each month's median: imported that month, with a first Download
// PDF. These match the seed's counts for each filter, and are shown even when the
// median is hidden, so viewers can see why a month says "No data".
const NOFOS_BY_GROUP = JSON.stringify({
  all: [11, 12, 13],
  cdc: [7, 8, 9],
  hrsa: [2, 2, 2],
  acf: [2, 2, 2],
});
// Share of the time between a person's saves that fell in 15–60 minute gaps
// (by minutes, not by number of gaps). Lower means the estimate is more
// trustworthy. Hidden with the median below the 5-NOFO minimum.
const GAP_SHARE_BY_GROUP = JSON.stringify({ all: [14, 16, 13], cdc: [13, 15, 12] });

const METRIC = `
      activeTime: {
        title: "Import → first PDF download: recorded editing time", unit: "median staff hours", type: "line", color: "var(--color--green)",
        good: "down", data: (${ACTIVE_BY_GROUP}[raw.group] || [null, null, null]),
        fmt: function (v) { return v === null || v === undefined ? "No data" : v.toFixed(1) + " staff hrs"; },
        extraCols: [
          { label: "NOFOs", values: (${NOFOS_BY_GROUP}[raw.group] || [null, null, null]),
            fmt: function (v) { return v === null || v === undefined ? "0" : String(v); } },
          { label: "Time between saves in 15–60 min gaps", values: (${GAP_SHARE_BY_GROUP}[raw.group] || [null, null, null]),
            fmt: function (v) { return v === null || v === undefined ? "No data" : v + "%"; } }
        ],
        def: "Staff time we can see from saved changes in NOFO Builder, from import to the first Download PDF. Real effort is usually higher: reading, reviewing, long stretches of editing between saves, and work outside NOFO Builder (such as Word, email or meetings) aren't counted. Shows the median for NOFOs imported that month. One person's saves less than 15 minutes apart count as continuous work, and each save adds 5 minutes for the work before it, so short pauses can also count. Everyone's time is added together, so two people working for an hour count as 2 staff hours, and the total can exceed the elapsed time when people work in parallel. Copies of NOFOs and internal and staging accounts are excluded. Months with fewer than 5 NOFOs show “No data.” This describes how long NOFOs take, not how individuals perform."
      },
      errorRate: {`;

const ELAPSED_DEF_NOW =
  "The median — the middle value, half faster / half slower — time from a NOFO's first import to the first time someone downloads a finished, non-watermarked PDF for it. This is full calendar time, including any time a NOFO spent waiting on outside review, not just active editing.";
const ELAPSED_DEF_PROPOSED =
  "The median calendar time from a NOFO's import to the first time someone selects Download PDF, for NOFOs imported that month. Includes nights, weekends and time waiting on review. It isn't directly comparable with recorded editing time, which adds up several people's hours. Preview PDFs and copies of NOFOs don't count.";

const BANNER = `<div class="usa-alert usa-alert--info usa-alert--slim margin-bottom-3"><div class="usa-alert__body"><p class="usa-alert__text"><b>Mockup for #1446.</b> Synthetic data. The recorded editing time card and tile are proposed, not built.</p></div></div>`;

async function capture(context, name, fullPage, query = "") {
  await context.addCookies([{ name: "sessionid", value: sessionId, url: BASE }]);
  const page = await context.newPage();
  await page.route(/\/nofos\/metrics(\?.*)?$/, async (route) => {
    // Only the page itself is rewritten; the filter's JSON requests pass through,
    // and the page's own code then picks values for the selected OpDiv.
    if (route.request().resourceType() !== "document") return route.continue();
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
      .replace(ELAPSED_DEF_NOW, ELAPSED_DEF_PROPOSED)
      // Let a metric add columns to its "View monthly data" table.
      .replace(
        `<th scope="col">Value</th></tr></thead><tbody>' +`,
        `<th scope="col">Value</th>' + (m.extraCols || []).map(function (c) { return '<th scope="col">' + c.label + '</th>'; }).join('') + '</tr></thead><tbody>' +`
      )
      .replace(
        `'</th><td>' + m.fmt(m.data[i]) + '</td></tr>';`,
        `'</th><td>' + m.fmt(m.data[i]) + '</td>' + (m.extraCols || []).map(function (c) { return '<td>' + c.fmt(c.values[i]) + '</td>'; }).join('') + '</tr>';`
      );
    if (!html.includes("m.extraCols || []")) throw new Error("Monthly table markup changed; update the mockup.");
    if (!html.includes(ELAPSED_DEF_PROPOSED)) throw new Error("Elapsed definition changed; update the mockup.");
    if (!html.includes("activeTime")) throw new Error("Dashboard markup changed; update the mockup.");
    await route.fulfill({ response, body: html });
  });
  await page.goto(`${BASE}/nofos/metrics${query}`);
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

  // Filtered to HRSA: elapsed time still shows values, recorded editing time is
  // suppressed because each month has fewer than 5 HRSA NOFOs.
  const hrsa = await browser.newContext({ viewport: { width: 1280, height: 900 }, deviceScaleFactor: 2 });
  const hrsaPage = await capture(hrsa, "mockup-scratch-hrsa", false, "?group=hrsa");
  await hrsaPage.evaluate(() => window.scrollTo(0, 0));
  const hrsaCards = hrsaPage.locator(".metrics-chart-card");
  const hrsaBoxes = [await hrsaCards.nth(3).boundingBox(), await hrsaCards.nth(4).boundingBox()];
  const hrsaGrid = await hrsaPage.locator("#metrics-chart-grid").boundingBox();
  const hrsaTop = Math.min(...hrsaBoxes.map((b) => b.y)) - 8;
  const hrsaBottom = Math.max(...hrsaBoxes.map((b) => b.y + b.height)) + 8;
  await hrsaPage.screenshot({
    path: `${outDir}/mockup-time-cards-hrsa.png`,
    clip: { x: hrsaGrid.x - 8, y: hrsaTop, width: hrsaGrid.width + 16, height: hrsaBottom - hrsaTop },
    fullPage: true,
  });

  // The new card with its monthly table open, for All OpDivs and for HRSA.
  for (const [page, file] of [[cropPage, "mockup-monthly-table.png"], [hrsaPage, "mockup-monthly-table-hrsa.png"]]) {
    const card = page.locator(".metrics-chart-card").nth(4);
    await card.locator("details.metrics-data-details").evaluate((el) => { el.open = true; });
    await card.screenshot({ path: `${outDir}/${file}` });
  }

  const phone = await browser.newContext({ ...devices["iPhone 13"], deviceScaleFactor: 1 });
  await capture(phone, "mockup-dashboard-mobile", true);

  await browser.close();
  require("fs").unlinkSync(`${outDir}/mockup-scratch.png`);
  require("fs").unlinkSync(`${outDir}/mockup-scratch-hrsa.png`);
  void page;
})();
