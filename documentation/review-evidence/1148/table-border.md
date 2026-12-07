# Synthetic section table-border rehearsal

December 7, 2026. [#1148](https://github.com/HHS/simpler-grants-pdf-builder/issues/1148).
See the [candidate interface](../../design-pilot/DESIGN_CANDIDATE_INTERFACE.md#bounded-table-border)
for the request schema and the reviewer removal path.

On the loopback issuer with a private scratch database, used the repository's
invented FY27 review fixture. Through the scoped HTTP tools, proposed a solid
4 px red top border for the Funding details section, which has one table. No
arbitrary stylesheet was accepted. The candidate revision remained unchanged
during preflight; after apply, saved HTML matched preflight exactly and source
content remained unchanged.

Chromium reported no top border on either the Funding details or Application
checklist table at baseline. Preflight and saved HTML both rendered the new
4 px solid border on Funding details, and the checklist's border remained
absent. The reviewer saw the exact rule and removed it through the ordinary
review page; the original HTML and computed border values returned.

![Funding details table before applying the proposal.](table-border-before.png)

![The same table with a thin red top border; its content and header styling are unchanged.](table-border-saved.png)

Tests reject unknown or ambiguous targets, sections without tables, invalid
widths and colors, and unexpected fields. No PDF, CSS upload, or production
change was involved. This is a demonstration of reversible scope, not a real
layout recommendation or evidence of print appearance.
