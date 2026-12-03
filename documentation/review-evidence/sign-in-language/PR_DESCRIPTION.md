## Summary

- Standardize user-facing authentication language to **Sign in**, **sign-in**,
  and **Sign out** across the header, landing page, authentication page, account
  page, team views, password-reset feedback, and Django-admin help text.
- Preserve technical routes, Django APIs, and the Login.gov proper name.
- Make the header/body boundary persistent even when no release alert appears,
  and give the mobile Menu button a pointer cursor.

The copy follows [USWDS's sign-in guidance](https://designsystem.digital.gov/templates/authentication-pages/sign-in/).

## Test plan

- [x] `python manage.py test bloom_nofos.tests_bloom_nofos.test_site_menu` (18 passed)
- [x] `isort --check` and `black --check` for changed Python files
- [x] `git diff --check`
- [x] Captured local mobile UI evidence below, using no production or identifying data
- [ ] Full `python manage.py test` — attempted; 3,275 tests ran, but 11 failures
  and 32 errors are in unrelated metrics/PDF/Word areas because the local
  `hhs_nofo_metrics` package is older than the profile and tagged-adapter pins
  required by current source. See the evidence record for details.

## UI evidence

The before screenshots are a **simulated local baseline**: the capture script
temporarily removes the new divider/cursor and replaces the prior labels in the
rendered DOM. The after screenshots are the local branch. Computed-style capture
confirms the after state has a `1px solid #dfe1e2` header border and `pointer`
cursor on Menu.

| Home | Sign-in page |
| --- | --- |
| Before: ![Simulated previous home header](https://raw.githubusercontent.com/HHS/simpler-grants-pdf-builder/codex/sign-in-language-header-cues/documentation/review-evidence/sign-in-language/before-home.png) | Before: ![Simulated previous sign-in page](https://raw.githubusercontent.com/HHS/simpler-grants-pdf-builder/codex/sign-in-language-header-cues/documentation/review-evidence/sign-in-language/before-sign-in.png) |
| After: ![Updated home header](https://raw.githubusercontent.com/HHS/simpler-grants-pdf-builder/codex/sign-in-language-header-cues/documentation/review-evidence/sign-in-language/after-home.png) | After: ![Updated sign-in page](https://raw.githubusercontent.com/HHS/simpler-grants-pdf-builder/codex/sign-in-language-header-cues/documentation/review-evidence/sign-in-language/after-sign-in.png) |

Details and the reproducible capture script are in
`documentation/review-evidence/sign-in-language/`.

## Checklist

- [x] Documentation/evidence is in `documentation/review-evidence/sign-in-language/`.
- [x] Updated `TASK-READABILITY-UPLOAD` and the shared Site menu UI pattern to
  use the renamed **Sign in** header action; rechecked after review changes.
- [x] Import rules are not affected.
- [x] Word export is not affected.
- [x] Theme behavior is not affected.
