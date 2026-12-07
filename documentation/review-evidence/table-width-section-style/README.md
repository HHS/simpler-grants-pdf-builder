# Full-width table toggle reproduction evidence

The [before-and-after screenshot](table-width-style-loss.png) shows the same
synthetic section in local Chromium on unmodified Builder main at
`57825e9a`. The fixture deliberately started with `bg-base-lightest`, so the
separate section style was visible in View HTML. Enabling full-width tables
removed it; disabling full-width tables did not restore it. This evidence
does not establish an affected production draft.
