# Site menu in the header — issue #1453

Captured December 3, 2026 in local headless Chromium (Playwright) at device
scale factor 2. Both servers ran `manage.py runserver` against local SQLite
databases seeded with the same synthetic users and one synthetic NOFO
([`capture/seed.py`](capture/seed.py)). No real NOFO content, accounts or
deployed environment were used.

- **Before:** upstream `main` at `e23797df52f1545df62b04e7cad70f631e2b20d9`.
- **After:** this branch.

The guidance this change follows lives in
[UI patterns § Site menu](../../UI_PATTERNS.md#site-menu).

After the deploy: [follow-up for a stale stylesheet and long emails](followup/README.md).

## Before and after

| Screen | Before | After |
| --- | --- | --- |
| NOFO list, signed-in editor, 1280px | ![Before: inline header links](01-before-nofo-list-editor.png) | ![After: Menu button only](01-after-nofo-list-editor.png) |
| Subsection edit page, superuser, 1280px (after: menu open, Admin expanded) | ![Before: admin links inline](02-before-subsection-edit-superuser.png) | ![After: Admin section in the menu](02-after-subsection-edit-superuser.png) |
| Readability Checker, signed in, 1280px (after: menu open) | ![Before: email only](03-before-checker-signed-in.png) | ![After: Readability Checker is the current item](03-after-checker-signed-in.png) |
| NOFO edit page at 640px wide (1280px at 200% zoom), superuser (after: menu open) | ![Before: no header links](04-before-200-zoom-nofo-edit.png) | ![After: menu reachable; Contents toggle hidden](04-after-200-zoom-nofo-edit.png) |
| First Tab press on the NOFO list | ![Before: focus goes to the banner button](05-before-first-tab.png) | ![After: Skip to main content](05-after-first-tab.png) |

### Signed in and signed out

The same rules on two pages a signed-out visitor can reach, plus the signed-in
menus for comparison. The public checker switch
(`HHS_NOFO_PDF_METRICS_PILOT_ENABLED`) was on for row 09, so the checker page
loads signed out; the menu still has no **Readability Checker** link.

| Screen | Before | After (menu open) |
| --- | --- | --- |
| Login page, signed out | ![Before: Login link](08-before-signed-out-login.png) | ![After: Home and Login; Login is current](08-after-signed-out-login.png) |
| Readability Checker, signed out, public switch on | ![Before: Login link](09-before-checker-signed-out.png) | ![After: Home and Login only](09-after-checker-signed-out.png) |

| Signed out | Signed in (editor) | Signed in (superuser) |
| --- | --- | --- |
| ![Home and Login](08-after-signed-out-login.png) | ![Home, Compare, Readability Checker, Account](06-after-menu-open-editor.png) | ![Adds Admin, expanded](10-after-menu-open-superuser.png) |

### After only

- [Keyboard focus in the panel](07-after-keyboard-focus-in-panel.png): the 4px
  USWDS focus ring on **Readability Checker**.
- [Admin icon in forced colors](11-after-admin-icon-forced-colors.png): normal,
  dark high contrast and light high contrast, each collapsed then expanded. The
  +/− icon is a mask filled with the text colour, so it stays visible in all
  three (a background-image icon vanished on the dark background). Captured with
  Playwright's `forcedColors: 'active'` emulation, not Windows High Contrast.

## Prototype (background)

Before implementation, two static prototypes were built from Builder's bundled
USWDS 3.13, `shared.css`, `styles.css` and the real Contents side-navigation
markup and script. They informed the design discussion in #1453 and are kept
for background only; the implementation is the source of truth.

- [`prototype-header-links.html`](prototype/prototype-header-links.html): links in
  the header row on desktop, a Menu button below 64em.
- [`prototype-menu-only.html`](prototype/prototype-menu-only.html): the Menu
  button at every width (the option chosen).

To view them, serve a folder that holds the prototype next to a `static` link to
`nofos/bloom_nofos/static`, then open it with query parameters
`?user=editor|superuser|anon&page=list|edit|checker|compare|account`:

```sh
mkdir -p /tmp/proto && cd /tmp/proto
ln -s "$REPO/nofos/bloom_nofos/static" static
cp "$REPO/documentation/review-evidence/1453/prototype/"*.html .
python3 -m http.server 8765  # then open /prototype-menu-only.html?user=superuser&page=edit
```

| Prototype finding | Image |
| --- | --- |
| Header links on desktop (first option) | [p1](prototype/p1-header-links-desktop.png), [p2](prototype/p2-header-links-admin-dropdown.png) |
| Narrow-screen panel with Admin expanded | [p3](prototype/p3-narrow-panel-admin-open.png) |
| Problem: the Contents toggle sits above the menu overlay, so both panels open | [p4](prototype/p4-problem-contents-over-menu.png) |
| Fix: hide the Contents toggle while the menu is open | [p5](prototype/p5-fix-contents-toggle-hidden.png) |
| Active state (`usa-current`) | [p6](prototype/p6-active-state-desktop.png), [p7](prototype/p7-active-state-panel.png) |
| Focus ring | [p8](prototype/p8-focus-ring-desktop.png) |
| Menu-only header (chosen) | [p9](prototype/p9-menu-only-closed.png), [p10](prototype/p10-menu-only-open-admin.png), [p11](prototype/p11-menu-only-keyboard-focus.png) |

## Reproduce

[`capture/`](capture/) holds the scripts used here. With Playwright available to
Node, `axe-core` 4.10.2 installed next to the scripts in `axe/node_modules`, and a
scratch folder `$SP`:

1. Run `manage.py migrate`, then `manage.py shell < capture/seed.py`, in each
   checkout (upstream `main` and this branch).
2. Run `manage.py shell < capture/session.py` in each checkout and save the JSON
   after `JSON` as `$SP/sess-before.json` and `$SP/sess-after.json`.
3. Start upstream `main` on port 8001 and this branch on 8002.
4. Turn on `HHS_NOFO_PDF_METRICS_PILOT_ENABLED` in both databases for the
   signed-out checker images (row 09). `node capture/evidence.js "$SP"
   documentation/review-evidence/1453` captures the images; an optional third
   argument such as `08,09,10` captures only those. `node capture/real_a11y.js "$SP"` runs the accessibility and
   keyboard checks below.

## Validation and limits

- **axe-core 4.10.2** (WCAG 2.0/2.1/2.2 A and AA plus best practices), scoped to the
  site header and skip link: no violations on the NOFO list, NOFO edit page,
  Readability Checker, login page, Compare and account page at 1280px, 640px and
  320px, with the menu closed and open (Admin expanded for superusers).
- **Keyboard**, on the NOFO edit page as a superuser:
  - The first Tab press focuses **Skip to main content**; Enter moves focus to
    `#main-content`.
  - **Menu** moves focus to **Close**. Tab cycles Home, Compare, Readability
    Checker, Admin, Account and Close, and stays in the panel.
  - While the panel is open, `<main>` is inert and the Contents toggle is hidden.
  - Escape closes the panel, returns focus to **Menu** and brings the Contents
    toggle back.
- **Focus ring:** USWDS 4px `#2491ff`, 3.2:1 against white.
- **Tests:** the full Django suite passes on upstream `main` (3,255 tests, 3
  skips) and on this branch; see the PR test plan for branch counts. All 81
  JavaScript unit tests pass.
- **Not checked:** a deployed environment, real screen readers (NVDA, VoiceOver),
  browsers other than Chromium, and the pages that keep their own toolbar headers
  ([UI patterns § Pages with their own header](../../UI_PATTERNS.md#site-menu-own-header)).
  No PDF or full accessibility-compliance claim is made.
