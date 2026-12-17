# Application deadline on the BYB page with eRA

Captured December 17, 2026 in local Chromium using the Django HTML preview.
Compare [before](before.png) on `28f9f611` with [after](after.png) on
`codex/era-deadline`. Both crops show the same synthetic SAMHSA Light NOFO
with the generated Before you begin page, BYB page with eRA selected, and
June 15, 2027 as the application deadline.

To reproduce, open View HTML with these settings and scroll to “Apply by the
application due date.” The time changes from 5:00 p.m. local time to 11:59 p.m.
Eastern Time. The date stays the same. Local PDF template checks covered the
same wording. These images show HTML only and do not verify live DocRaptor output.

[Pull request #1558](https://github.com/HHS/simpler-grants-pdf-builder/pull/1558)
