# Team activity and deletion (#1603)

Captured December 29, 2026 in Chromium at 1200 × 950 with a synthetic CDC
account viewed by a superuser. The local Django test client rendered the main
content with SQLite and Builder styles. Global navigation and footer were
omitted. These captures do not show a deployed environment.

| Page | Upstream b6441d18 | benbrasso/team-user-activity |
| --- | --- | --- |
| User details | [Before](details-before.png) | [After](details-after.png) |
| Delete confirmation | [Before](delete-before.png) | [After](delete-after.png) |

The same account signed in at 9:32 AM and saved an edit the following day.
The old confirmation displayed 9:12 AM because it used the month for minutes.
Both updated pages show the saved times. Details links to confirmation.
