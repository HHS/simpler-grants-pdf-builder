# Site menu follow-up: stale stylesheet, Account label and long emails

Follow-up to #1453, after its PR (#1454) was deployed. Captured December 3, 2026
in local headless Chromium with Playwright's **iPhone 13** device profile,
against local `runserver` with synthetic users. No real accounts were used.

## What was reported

Right after the deploy, the site menu on a phone showed:

- the email running into the label ("Account" + address with no space),
- the **Close** focus ring cut off at the screen edge, and
- the current item underlined.

The same phone later showed the menu correctly without any code change.

## Cause

`styles.css` is served at the same URL after every release, so a browser can
keep the previous release's copy while loading the new HTML. Without the
**Site menu** rules, the panel falls back to plain USWDS mobile styles. Loading
the new page with the pre-#1453 `styles.css` reproduces the report exactly:

![New HTML with the previous release's styles.css](01-stale-stylesheet-nofo-list.png)

## Changes

- `base.html` and `pdf_readability_base.html` link `styles.css` (and the
  checker's `pdf_readability.css`) with `?v=<app version>`, so each release
  loads its own copy.
- A space separates **Account** from the email. Screen readers, and any page
  without the stylesheet, read "Account" and the address as separate words.
- Long email addresses wrap inside the panel (`overflow-wrap: anywhere`).
- The **Close** X is centred in its button and focus ring. #1453 made Close a
  flex container, which ignores the USWDS `text-align: center`, so the X sat
  left of centre. It is now 0px off centre at 320px, 1280px and in the iPhone 13
  profile.

| NOFO list, long email | Account page, Admin open |
| --- | --- |
| ![Menu open with a long email that wraps](02-fixed-nofo-list-long-email.png) | ![Account current, Admin open, long email wraps](03-fixed-account-long-email-admin-open.png) |

![Close focused: the X centred in its focus ring](04-fixed-close-icon-centred.png)

## Reproduce

[`phone.js`](phone.js) captures these images. It expects the setup in
[the #1453 evidence README](../README.md#reproduce), a `long` session cookie for
a superuser with a long email in `sess-after.json`, and the previous
`styles.css` saved as `old-styles.css` in the scratch folder
(`git show e23797d:nofos/bloom_nofos/static/styles.css`).

## Limits

Checked in Chromium's iPhone emulation, not Safari on a device. The panel keeps
16px of padding on both sides at 390px, 1280px and in the iPhone profile.
