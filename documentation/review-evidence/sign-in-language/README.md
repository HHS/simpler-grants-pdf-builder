# Sign-in language and header cues — PR pending

Captured on December 3, 2026 from the `codex/sign-in-language` working branch,
using the local Django development server at `127.0.0.1:8012` and a fresh SQLite
database. The pages are signed out and contain no production or identifying data.

## Method and limitations

`capture.js` renders the current local application at a 390 px-wide viewport with
reduced motion. It captures the changed state directly. Its paired "before"
screenshots are a local, simulated baseline: the script temporarily removes the
new header border and pointer cursor, and substitutes the prior user-facing
authentication labels in the rendered DOM. They are not production captures.

The capture recorded the computed style for the changed control. The after state
has `border-bottom: 1px solid rgb(223, 225, 226)` on the site header and `cursor:
pointer` on the Menu button; the simulated before state has no border and a
default cursor.

## Screens

| Home | Sign-in page |
| --- | --- |
| Before: ![Simulated previous home header](before-home.png) | Before: ![Simulated previous sign-in page](before-sign-in.png) |
| After: ![Updated home header](after-home.png) | After: ![Updated sign-in page](after-sign-in.png) |

## Validation

- `python manage.py test bloom_nofos.tests_bloom_nofos.test_site_menu` — 18 tests passed.
- `git diff --check` passed.
- The focused test verifies the Sign in, Sign out, Last sign-in, header divider,
  and Menu pointer changes.
- The full suite was attempted: 3,275 tests ran, with 11 failures and 32 errors
  outside this change. This local environment has an older `hhs_nofo_metrics`
  package than the current source expects (for example, it lacks the pinned
  `hhs-nofo-fy27-html@0.6.0` profile and `hhs-tagged-pdf-adapter@0.1.8`).

The implementation uses USWDS's preferred `sign in` verb and `sign-in`
adjective/noun terminology. Technical routes and APIs, and the Login.gov proper
name, are unchanged.
