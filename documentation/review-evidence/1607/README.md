# Step 1 contact headings · #1607

December 29, 2026. Compare the shared callout on main at 2d6b1302480555e6d1a201e885f8ab8e275a7047 and `benbrasso/step-one-contact-headings`.

Render an unnamed portrait sidebar box with `**Have questions?** Go to [Contacts and Support](#contacts-and-support).` followed by Application due date and Key facts. Use the Django callout template and Martor with synthetic content in a compact HRSA White fixture. The Chromium 133 screenshots pair the rendered boxes with a review-only outline derived from the actual H3 and H4 elements.

| Check | [Before](before-outline.png) | [After](after-outline.png) |
| --- | --- | --- |
| Chromium accessibility tree | Strong text inside paragraph | Level 4 heading followed by paragraph |
| Heading levels under Basic information | H4, H4 | H4, H4, H4 |
| Prince 16.2 tagged PDF, relevant structure children | H3, P, H4, P, H4, P | H3, H4, P, H4, P, H4, P |

Run Prince with `--tagged-pdf` on the rendered HTML. Inspect `Root.StructTreeRoot.K.K` with pikepdf. The contact paragraph retains a Link descendant. Check the destination in the PDF and Tab to the first link in Chromium. Repeat with “Have a question?”, “Need help?”, “Need assistance?” and “Questions?”. All five updated samples produced three H4 elements and three H4 tags.

Chromium computed heading and paragraph colors and sizes matched across 21 theme stylesheets. The focused fixture uses local fonts and a simplified page shell. This does not verify pagination of a full NOFO or speech output on a physical device.
