// Captures the #1442 before/after review evidence from two local Builder
// worktrees, using the same synthetic records in a temporary SQLite database.
const { chromium } = require("/tmp/pdf-builder-1442-playwright/node_modules/playwright-core");

const chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const output = __dirname;

async function signIn(page, base) {
  await page.goto(`${base}/users/login/`, { waitUntil: "networkidle" });
  await page.getByLabel("Email").fill("reviewer@example.test");
  await page.getByLabel("Password").fill("synthetic-review");
  await Promise.all([
    page.waitForURL(/(?:users\/account|nofos\/)/),
    page.getByRole("button", { name: "Sign in" }).click(),
  ]);
}

async function capture(label, base) {
  const browser = await chromium.launch({ executablePath: chrome, headless: true });
  const page = await browser.newPage({ viewport: { width: 1280, height: 1200 } });
  await signIn(page, base);

  await page.goto(`${base}/nofos/metrics/readability-scores`, { waitUntil: "networkidle" });
  await page.screenshot({ path: `${output}/${label}-metrics-all.png`, fullPage: true });

  await page.goto(`${base}/nofos/metrics/readability-scores?group=cdc`, { waitUntil: "networkidle" });
  await page.screenshot({ path: `${output}/${label}-metrics-cdc.png`, fullPage: true });

  const historyHref = await page.getByRole("link", { name: "Synthetic CDC public health NOFO" }).getAttribute("href");
  await page.goto(`${base}${historyHref}`, { waitUntil: "networkidle" });
  await page.screenshot({ path: `${output}/${label}-snapshot-cdc.png`, fullPage: true });
  await browser.close();
}

;(async () => {
  await capture("before", "http://127.0.0.1:8011");
  await capture("after", "http://127.0.0.1:8010");
})();
