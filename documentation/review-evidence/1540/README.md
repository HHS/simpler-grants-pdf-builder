# Monthly readability trend targets

[Issue #1540](https://github.com/HHS/simpler-grants-pdf-builder/issues/1540) tracks adding the Edit NOFO panel’s targets to the Saved readability metrics charts. See the [readability metrics guide](../../readability/READABILITY_METRICS.md#target-comparisons) for the current target configuration.

Captured December 15, 2026, in local Chromium at a 1280 × 960 viewport. The before image uses upstream main at `04a92c11`. The after image uses the `benbrasso/readability-chart-targets` branch. Both show the same monthly-trends section rendered by Django with the SAMHSA filter and two synthetic NOFOs. The captures use no production records.

| Capture | What to look for |
| --- | --- |
| [Before](before.png) | Monthly averages from three synthetic months. |
| [After](after.png) | The same averages, with two grade-level ceilings and the passive-sentence ceiling marked by labeled dark green dashed lines. |

To reproduce, create three monthly saved checkpoints for two synthetic NOFOs in one OpDiv. Enable readability metrics, sign in with metrics-viewer permission, select that OpDiv on **Saved readability metrics**, and compare the **Monthly readability trends** section before and after the change. For these captures the averages were 13.8, 12.0 and 10.9 for grade level and 10.6%, 7.4% and 6.2% for passive sentences.
