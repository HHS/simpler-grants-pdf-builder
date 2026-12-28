# Prepare for clearance usage

Local Django and Chromium renders with synthetic records. The baseline is
the clearance pilot at `808a2e8a`. The after state adds simulated standalone
activity to the same four existing sources. No production data or external
conversion was used.

| Screen | Before | After |
| --- | --- | --- |
| Reports navigation | [Three links](dashboard-before.png) | [Clearance link after Word downloads](dashboard-after.png) |
| Word downloads | [Four sources](word-before.png) | [Fifth source and separate Bloom counts](word-after.png) |

The [new agency report](usage-after.png) has 50 submissions, 40 results,
35 download attempts and 30 documents returned. The [internal pilot](internal-after.png)
has four submissions and four download attempts. Three documents were
returned. Those attempts are excluded from the 35 agency attempts.
See the [390 px layout](usage-mobile.png) and [empty state with recording off](empty-after.png).

The [metrics guide](../../../BUILDER_METRICS.md#prepare-for-clearance-usage)
defines the counts and switches. Run the Django tests in
`nofos.tests_nofos.test_clearance_metrics` and
`nofos.tests_nofos.test_word_download_metrics_page` and the dashboard test
with `node --test tests/js/builder_metrics.test.cjs`.
