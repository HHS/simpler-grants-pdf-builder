# Word report scope and reliability

The standalone Word checker reports aggregate counts for recognized covers,
contents, writer instructions, and Builder metadata. Covers are recognized
from Word’s Cover Pages gallery or, since `hhs-nofo-metrics` 0.8.1, from a
plain-paragraph first section that ends in a section break and is followed by a
table of contents (the GrantSolutions Announcement Module layout). That first
section must have no headings, no line ending in sentence punctuation, at most
25 words per line and at most 100 words. Builder metadata lines are recognized
under a "Basic information" or "Before You Begin" heading. Opening text before a
section break remains countable. The counts describe recognized exclusions from
recovered text. When the report shows 0 cover page words but the document has a
cover, the **Why “Estimated”?** guidance asks users to delete the cover from the
copy they upload.

Investigation for #1169, against Builder's pinned `hhs-nofo-metrics` 0.6.0.
This changes report presentation, not formulas, source recognition, permissions
or upload handling.

## Content controls

For a direct Word upload, the Checker inspects `word/document.xml` for generic
`w:sdt` content controls and records only the aggregate number found and the
number with a direct restrictive `w:lock` editing setting. An explicit
`w:val="unlocked"` does not count as a restriction. This includes controls around
ordinary fields, paragraphs, multiple paragraphs, and table cells. It does not
inspect headers, footers, or other DOCX parts for this finding. A lock controls
editing in Word; it is not evidence about conversion or whether the text is a
template instruction.

The aggregate is calculated from the validated original `word/document.xml`,
before the temporary conversion copy is repaired or marked. This avoids
overcounting a structure that conversion preparation may clone. Detected controls
remain in the temporary conversion copy and are not exclusion
boundaries. The report therefore says that their text may have been recovered and
counted, missed, or changed, and that recovery cannot be verified control by
control. It does not tell people to unlock or remove controls. This is a
Checker-only source observation: normal Word-to-NOFO import and Builder's
rendered-HTML metrics panel do not gain DOCX control provenance.

The result page puts a detected-control finding in a visible warning and carries
the same aggregate finding into **Copy metrics**, browser print, and the
standalone Word report. No controls means only that none were detected in the
main document part; it is not a conversion-completeness finding.

## Why no rating is returned

`analyze_word` converts the Word body with Mammoth, then calls the package's
`hhs-nofo-fy27-html@0.5.0` source-native HTML profile. That pipeline uses
`estimate_kind="none"`. Its numeric results are `calculated` and deliberately
have no PDF-estimate reliability object. Builder still calls the displayed
results estimates because they describe recovered text, not guaranteed complete
Word coverage. `_safe_result` preserves the absence instead of inventing a rating.

The current PDF method compares scores with unknown-role content included and
excluded, along with classification coverage and failed-page evidence. It does
not establish how completely Word source structures survived conversion. A Word
reliability method would need a defined source-to-conversion coverage assessment
and validation corpus; successful arithmetic or no converter warning cannot
substitute for that work.

This is the current profile contract, not a failed check or a dependency on
Builder #1120. No identified pending PR or release provides Word conversion
reliability. This presentation fix does not promise such a feature. Sentence
fragment exclusions determine formula scope independently; they are not why a
Word rating is absent.

Pinned package references:

- [HTML versus PDF pipeline configuration](https://github.com/agilesix/hhs-nofo-metrics/blob/v0.6.0/src/hhs_nofo_metrics/analysis_pipelines.py)
- [Conditional metric reliability attachment](https://github.com/agilesix/hhs-nofo-metrics/blob/v0.6.0/src/hhs_nofo_metrics/semantic_html_engine.py)
- [PDF reliability evidence and sensitivity](https://github.com/agilesix/hhs-nofo-metrics/blob/v0.6.0/src/hhs_nofo_metrics/estimate_reliability.py)

## Presentation decision

Ordinary Word uploads do not need a second blue alert for a general limitation.
Put Word preparation/conversion guidance under **Measurement scope**, beginning
with bold **Why “Estimated”?** to connect the metric label to recovered text and
the effect of missing or changed text. Keep this explanation out of the metric
section to avoid repetition. The guidance is followed
by one plain explanation that conversion completeness is not checked and no
rating is assigned. Explicitly distinguish that limitation from a detected
problem. Keep metric cards marked **Estimated**, without repeating an absent
rating on every card. Unavailable values remain **Unavailable**.

Actual converter warnings remain separate in **Calculation notes**, alongside
other specific calculation notes. No warning is inferred from the general help
text. A warning-free conversion is not a complete-coverage guarantee.

PDF reliability notices and per-metric ratings are unchanged. If an upstream
Word result does supply a recognized rating, preserve its notice and per-metric
ratings; this change does not manufacture, suppress or downgrade supplied ratings.

**Copy metrics** reads the same scope guidance, absent-rating explanation,
metrics and calculation notes shown on screen. Browser printing uses that same
report markup; no separate Word PDF or report renderer is introduced.

## Information hierarchy

The upload form links to a dedicated **Document requirements** page instead of
placing the full preparation reference in a disclosure beside the file input.
The landing page keeps only the upload task, its short privacy notice, and a
clear path to the reference page. On a completed report, the page keeps the
page/scope summary, a detected-control warning, and reliability information
visible. Supporting method, exclusion, coverage, and conversion guidance appear
in the closed **How these estimates were calculated** disclosure. This keeps
current-run caveats visible without making every result page lead with reference
material.
