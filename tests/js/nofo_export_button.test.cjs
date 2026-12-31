const { test } = require("node:test");
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const { runInNewContext } = require("node:vm");

const source = readFileSync(
  join(__dirname, "../../nofos/bloom_nofos/static/js/nofo_export_button.js"),
  "utf8"
);

function setup({ clearance = false, readability = !clearance, expiredMessage = "" } = {}) {
  let submit;
  const requests = [];
  const button = { disabled: false, getAttribute: () => "docx-modal" };
  const loading = { hidden: true };
  const success = { hidden: true };
  const error = { hidden: true };
  const heading = { textContent: "Generating Word report…" };
  const errorText = { textContent: "" };
  const nodes = {
    ".usa-modal__heading": heading,
    "[data-docx-error-text]": errorText,
    '[data-docx-state="loading"]': loading,
    '[data-docx-state="success"]': success,
    '[data-docx-state="error"]': error,
    "[data-docx-done-btn]": { addEventListener() {} },
  };
  const form = {
    dataset: { readabilityExpiredMessage: expiredMessage },
    hasAttribute: (name) => clearance ? name === "data-clearance-report" : readability && name === "data-readability-word-report",
    querySelector: () => button,
    addEventListener: (_name, listener) => { submit = listener; },
  };
  const modal = { querySelector: (selector) => nodes[selector] ?? null };
  runInNewContext(source, {
    window: {
      addEventListener() {},
      NofoExport: {
        downloadFormAsBlob: () => new Promise((resolve, reject) => {
          requests.push({ resolve, reject });
        }),
      },
    },
    document: {
      querySelectorAll: () => [form],
      getElementById: () => modal,
    },
    console: { error() {} },
    setTimeout: () => 1,
    clearTimeout() {},
  });
  return {
    button, loading, success, error, heading, errorText, requests,
    submit: () => submit({ preventDefault() {} }),
  };
}

test("readability Word export blocks repeat submissions while the download is pending", async () => {
  const ui = setup();
  const first = ui.submit();
  assert.equal(ui.button.disabled, true);
  assert.equal(ui.loading.hidden, false);

  await ui.submit();
  assert.equal(ui.requests.length, 1);

  ui.requests[0].resolve();
  await first;
  assert.equal(ui.button.disabled, false);
  assert.equal(ui.success.hidden, false);
});

test("a failed readability Word download re-enables the button for a retry", async () => {
  const ui = setup();
  const first = ui.submit();
  ui.requests[0].reject(new Error("Conversion failed"));
  await first;
  assert.equal(ui.button.disabled, false);
  assert.equal(ui.error.hidden, false);
  assert.match(ui.errorText.textContent, /Please try again/);
  assert.doesNotMatch(ui.errorText.textContent, /Conversion failed/);

  const retry = ui.submit();
  assert.equal(ui.button.disabled, true);
  assert.equal(ui.requests.length, 2);
  ui.requests[1].resolve();
  await retry;
  assert.equal(ui.button.disabled, false);
});

test("full-document Word downloads keep their existing button behavior", async () => {
  const ui = setup({ readability: false });
  const result = ui.submit();
  assert.equal(ui.button.disabled, false);
  ui.requests[0].resolve();
  await result;
});


test("expired readability results show the recovery instruction for each surface", async () => {
  for (const expiredMessage of [
    "Select Analyze another document and upload your file again. Then select Download Word.",
    "Close and reopen Readability metrics to refresh the results. Then select Download metrics as Word.",
  ]) {
    const ui = setup({ expiredMessage });
    const first = ui.submit();
    ui.requests[0].reject(Object.assign(new Error("Untrusted response"), { status: 410 }));
    await first;
    assert.equal(ui.heading.textContent, "Readability results expired");
    assert.equal(ui.errorText.textContent, expiredMessage);
    assert.equal(ui.error.hidden, false);
    assert.equal(ui.button.disabled, false);

    const retry = ui.submit();
    assert.equal(ui.heading.textContent, "Generating Word report…");
    ui.requests[1].resolve();
    await retry;
  }
});

test("clearance retry keeps results, prevents duplicates and explains expiration", async () => {
  const ui = setup({ clearance: true });
  const first = ui.submit();
  await ui.submit();
  assert.equal(ui.requests.length, 1);
  ui.requests[0].reject({ status: 502 });
  await first;
  assert.match(ui.errorText.textContent, /try Download for Clearance again/);
  assert.equal(ui.button.disabled, false);
  const retry = ui.submit();
  ui.requests[1].reject({ status: 410 });
  await retry;
  assert.equal(ui.heading.textContent, "Clearance results expired");
  assert.match(ui.errorText.textContent, /Prepare another NOFO/);
  assert.equal(ui.button.disabled, false);
});
