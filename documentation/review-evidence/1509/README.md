# Internal link review — December 14, 2026

[Operator steps](../../EDITOR_TASKS.md#task-link-fix-broken) ·
[Agent contract](../../design-pilot/DESIGN_CANDIDATE_INTERFACE.md)

Changed one Word hyperlink in a copy of the FY27 review fixture to point
to a missing bookmark. The launcher reported the broken link and exported
a proposal for the Milestone schedule heading. In a separate local SQLite
Builder, a signed-in operator imported the file pair. The warning remained
until confirmation. After repair, the link in View HTML navigated to
Milestone schedule. No deployed system or PDF tested.

| Same editor without suggestion | Before confirmation |
| --- | --- |
| ![One link warning](before.png) | ![Suggestion with original and proposed fragments above the warning](suggestion.png) |

[375 px layout](review375.png). At 375 and 1250 px the alert contents fit.
Chrome rendered the alert heading in Source Sans Pro Bold (23.36 px),
matching the existing warning. The page heading used Merriweather Bold.

The proposal is for the importing operator's current session. A newer
suggestion replaces it. Other editors still have the ordinary warning.
The draft exists before confirmation. A failed recheck rolls back only the
repair. A cleared warning checks destination existence, not author intent.
The five unmodified practice imports examined had no broken fragments, so
these checks do not measure how often real notices qualify.
