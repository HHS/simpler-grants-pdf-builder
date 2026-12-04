# Metrics print button verification

Local synthetic evidence for [#1443](https://github.com/HHS/simpler-grants-pdf-builder/issues/1443).
See the [current metrics print pattern](../../UI_PATTERNS.md#print-actions-on-metrics-reports).

| Report | Before | After |
| --- | --- | --- |
| Usage & quality metrics | [Header button](before-usage.jpg) | [Outlined action before the OpDiv selector](after-usage.jpg) |
| Saved readability metrics | [Existing outlined action](before-saved.jpg) | [Matching control and spacing](after-saved.jpg) |

Chromium rendered both versions of the actual Django pages with synthetic data
and local styles. At 1280 px and 390 px, pressing Enter on **Print this page**
triggered the browser's native `beforeprint` event on both pages. The outline
and computed button typography matched. In print media the button was hidden.
With the CDC filter response held before completion, the button was disabled;
after the response, it re-enabled and the print layout showed **OpDiv group:
CDC**, with the filter control hidden. The OS print dialog itself was not
inspected in the headless run.
