const { test } = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { join } = require('node:path');
const { runInNewContext } = require('node:vm');

const template = readFileSync(join(__dirname,
  '../../nofos/nofos/templates/nofos/builder_metrics.html'), 'utf8');
const source = template.match(/<script>([\s\S]*?)<\/script>/)[1];

function render(values, disclosures = [], events = {}, extra = {}, elements = {}, absentMetrics = []) {
  const cards = [];
  const raw = { months: values.map((_, i) => `Month ${i + 1}`), ...extra };
  for (const key of ['totalUsers', 'activeUsers', 'nofosCreated',
    'timeToPdfHours', 'errorRatePct', 'avgWarnings', 'wordDownloads']) {
    if (!absentMetrics.includes(key)) raw[key] = values;
  }
  const document = {
    getElementById(id) {
      if (id === 'metrics-data') return { textContent: JSON.stringify(raw) };
      if (id === 'metrics-tooltip') return { classList: { remove: () => {} } };
      if (id in elements) return elements[id];
      return { addEventListener: () => {}, appendChild: el => { if (id === 'metrics-chart-grid') cards.push(el.innerHTML); } };
    },
    createElement: () => ({}),
    querySelectorAll: selector => selector === '.metrics-data-details' ? disclosures : [],
  };
  runInNewContext(source, { document, window: { addEventListener: (name, handler) => { events[name] = handler; } } });
  return cards;
}

test('all-zero bars have zero height and lines stay at the baseline', () => {
  const cards = render([0, 0]);
  const heights = [...cards[1].matchAll(/<rect x="[^"]*" y="[^"]*" width="[^"]*" height="([^"]*)"/g)];
  assert.equal(heights.length, 2);
  heights.forEach(match => assert.equal(Number(match[1]), 0));
  assert.match(cards[0], /cy="166"/);
});

test('missing observations have no bars and remain explicit in monthly tables', () => {
  const cards = render([0, null]);
  assert.equal([...cards[1].matchAll(/<rect x=/g)].length, 1);
  assert.match(cards[1], /<td>0<\/td>/);
  assert.match(cards[1], /<td>No data<\/td>/);
});

test('all charts expose historical values in semantic tables', () => {
  for (const card of render([1, 2, null])) {
    assert.match(card, /<caption>.+ monthly values<\/caption>/);
    assert.match(card, /<th scope="col">Month<\/th>/);
    assert.match(card, /<th scope="row">Month 1<\/th>/);
    assert.match(card, /Month 3 \(in progress\)/);
  }
});

test('all-missing data does not create chart marks', () => {
  for (const card of render([null, null])) {
    assert.doesNotMatch(card, /<rect |<circle /);
    assert.equal([...card.matchAll(/<td>No data<\/td>/g)].length, 2);
  }
});

test('monthly tables are inside closed disclosures with metric-specific labels', () => {
  for (const card of render(Array(12).fill(1))) {
    assert.match(card, /<details class="metrics-data-details[^">]*">/);
    assert.match(card, /<summary><span>View monthly data<span class="usa-sr-only"> for .+<\/span><\/span><\/summary>/);
    assert.match(card, /<\/table><\/details><p class="metrics-chart-def/);
    assert.equal([...card.matchAll(/<th scope="row">/g)].length, 12);
  }
});

test('only the error-rate card offers the drill-down, and only when given a URL', () => {
  const url = '/nofos/metrics/import-errors?group=cdc';
  const cards = render([1, 2], [], {}, { importErrorsUrl: url });
  const linked = cards.filter(card => card.includes('Review import errors'));

  assert.equal(linked.length, 1);
  assert.match(linked[0], /<h3>Blocking import errors<\/h3>/);
  // Sits between the monthly-data disclosure and the definition, so the reader
  // meets it after the numbers and before the footnote.
  assert.match(linked[0], new RegExp(
    '</details><p class="font-sans-2xs margin-top-1"><a href="'
    + url.replace('?', '\\?') + '">Review import errors</a></p>'
    + '<p class="metrics-chart-def'));
});

test('a payload without the drill-down URL renders no link at all', () => {
  for (const card of render([1, 2])) {
    assert.doesNotMatch(card, /Review import errors|href="undefined"/);
  }
});

test('printing opens all tables and restores mixed states, including repeated print events', () => {
  const disclosures = [{ open: false }, { open: true }, { open: false }];
  const events = {};
  render([1, null], disclosures, events);
  events.afterprint();
  events.beforeprint();
  events.beforeprint();
  assert.deepEqual(disclosures.map(el => el.open), [true, true, true]);
  events.afterprint();
  assert.deepEqual(disclosures.map(el => el.open), [false, true, false]);
  disclosures[0].open = true;
  events.beforeprint();
  events.afterprint();
  assert.deepEqual(disclosures.map(el => el.open), [true, true, false]);
});

test('the Word downloads card links to its page only when given a URL', () => {
  const url = '/nofos/metrics/word-downloads?group=cdc';
  const cards = render([1, 2], [], {}, { wordDownloadsUrl: url });
  const linked = cards.filter(card => card.includes('Review Word downloads'));

  assert.equal(linked.length, 1);
  assert.match(linked[0], /<h3>Word downloads<\/h3>/);
  assert.match(linked[0], new RegExp(
    '</details><p class="font-sans-2xs margin-top-1"><a href="'
    + url.replace('?', '\\?') + '">Review Word downloads</a></p>'
    + '<p class="metrics-chart-def'));
  for (const card of render([1, 2])) {
    assert.doesNotMatch(card, /Review Word downloads/);
  }
});

test('a scoped dashboard omits the unavailable Word downloads metric', () => {
  const cards = render([1, 2], [], {}, {}, {}, ['wordDownloads']);

  assert.equal(cards.length, 6);
  assert.ok(cards.every(card => !card.includes('Word downloads')));
});

test('the related-links Word downloads link follows the selected OpDiv', () => {
  const link = { href: '/nofos/metrics/word-downloads?group=all' };
  render([1, 2], [], {}, { wordDownloadsUrl: '/nofos/metrics/word-downloads?group=hrsa' },
    { 'metrics-word-downloads-link': link });
  assert.equal(link.href, '/nofos/metrics/word-downloads?group=hrsa');

  // Without a URL in the payload, the server-rendered link is left alone.
  const untouched = { href: '/nofos/metrics/word-downloads?group=all' };
  render([1, 2], [], {}, {}, { 'metrics-word-downloads-link': untouched });
  assert.equal(untouched.href, '/nofos/metrics/word-downloads?group=all');
});

test('the clearance usage link follows the selected OpDiv', () => {
  const link = { href: '/nofos/metrics/prepare-for-clearance-usage?group=all' };
  const url = '/nofos/metrics/prepare-for-clearance-usage?group=hrsa';
  render([1, 2], [], {}, { clearanceUsageUrl: url },
    { 'metrics-clearance-usage-link': link });
  assert.equal(link.href, url);
});
