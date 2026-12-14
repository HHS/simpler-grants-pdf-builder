# Compact Step 1 callouts — local UI evidence

These images use a synthetic local draft (`CDC-EVIDENCE-001`), not a real
opportunity. They support [#1527](https://github.com/HHS/simpler-grants-pdf-builder/issues/1527).

## Configure Section control

Before selection, the new checkbox appears with the existing section options.

![Unchecked compact-callout option](configure-step1-compact-callouts.png)

After selection, the checkbox remains checked and the existing temporary slim
success alert confirms the saved state.

![Checked compact-callout option with success alert](configure-step1-compact-callouts-saved.png)

## Rendered HTML

After the setting was enabled, the local rendered HTML had the class
`section--content--right-col--compact`; computed callout content font size was
`11.3333px` (8.5 pt). The three Step 1 callouts were rendered together in the
right-column group.

![Synthetic compact Step 1 callouts](compact-callout-html.png)

This verifies the HTML and CSS treatment, not a guaranteed PDF page break: very
long callout content can still flow to a following page.
