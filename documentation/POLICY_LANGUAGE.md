# Reviewing policy language in a clearance copy

**An unflagged document is not a compliance finding.** Builder checks imported
subsections against references configured in that environment. Compare the
review copy with the source, especially local instructions, conditional
provisions and anything the importer warned about.

## Which workflow are you using?

- **Saved NOFO:** The [Word export](DOCX_EXPORT.md) option uses `HHS_NOFO_POLICY_EXPORT_ENABLED`.
  See [IMPORT-046](IMPORT_RULES.md#import-046--policy-language-compliance-tagging).
  Do not assume the additional checks below are deployed.
- **Prepare for clearance:** The examples below describe the proposed
  [#1545 pilot](https://github.com/HHS/simpler-grants-pdf-builder/pull/1545)
  with the [matching safeguards merged in #1580](https://github.com/HHS/simpler-grants-pdf-builder/pull/1580).
  Verify the deployed version first. The separate
  `HHS_NOFO_CLEARANCE_PILOT_ENABLED` switch permits active superusers to
  prepare a copy without saving a draft. Neither switch configures references.

### Earlier templates in the combined pilot

The source tells you how the document arrived, not its template family.
Builder looks for a unique introductory heading on import: **Before you
begin** identifies an earlier template and **Before you get started** the
current family. A missing or ambiguous heading can leave the family unknown.
No warning does not prove the template is current.

- **Reusing a prior-year NOFO:** Open the saved NOFO’s Word export page.
  Builder uses the family recorded at import, not the year in the title.
  When clearance export is enabled, look for **Download for Clearance**
  beside the ordinary Word download.
- **Uploading Word:** In **Menu → Clearance**, select the completed Word
  template or GrantSolutions Announcement Module export and choose **Prepare
  for clearance**. For example, a GrantSolutions export with a recognized
  **Before you begin** heading gets the earlier-template warning. Check the
  title, number, conversion warnings and headings on the results page.
  Choose **Download for Clearance** where Word is enabled.

Both families use the same button. No migration or acknowledgment is needed.
On the saved export page or upload results, an identified earlier template
shows this warning:

> **This NOFO appears to use an earlier template**
>
> This NOFO may not reflect current HHS template requirements. Policy language checks are based on the current HHS master template. Review any flagged or missing language and confirm template requirements with your grants management office before submitting for clearance.

In the HTML and Word copy, the first-page **Clearance Review Summary** puts
this notice immediately before **Department Governance language handling**,
even when nothing is flagged:

> **Template review recommended**
>
> This NOFO appears to use an earlier HHS template. Policy language checks were performed against currently configured HHS policy language. These checks do not verify that the NOFO includes all required sections, headings, or content in the order specified by the current HHS master template.

Both families use the same policy checks, inline flags and missing
requirement warnings. Builder measures readability before omissions. Check the actual
sections, headings, content and order against the master template yourself.
Use **View HTML** in dev. Reserve Word verification for the restricted pilot.
If preparation stops because content could be lost, keep the original and
contact support; do not remove program text to get past the check.

## Reading the results

### When Builder keeps a partial match

Suppose a reference covers only the introduction to **Cooperative agreement
terms**. The rest of the subsection describes the recipient’s responsibilities.
Both clearance copies keep the entire subsection and show the same note:

> Review “Cooperative agreement terms”. We kept the full subsection because it may include program text alongside standard HHS language.

Look under **Items to review** in a saved NOFO’s clearance summary or on
upload results. In the uploaded document’s clearance summary, look under
**Check against the original Word document**. A partial match alone does
not mean the author changed the approved wording.

### When readability metrics are unavailable

If analysis fails or any of the four values is missing, both workflows
still run policy checks and allow clearance downloads where enabled.
The HTML and Word summaries replace the metrics table with this notice:

> **Readability metrics unavailable**
>
> Readability metrics could not be calculated for this NOFO. Policy language checks were still performed.

Upload results also suggest trying later or using Microsoft Word. To retry,
prepare a fresh copy or calculate metrics in Word using the full original
NOFO. Downloading the same prepared upload again reuses its original results.
The saved export page has no additional alert.

### Interpreting policy findings

| What you see | What to check |
| --- | --- |
| Omission notice | A complete fixed body matched a current variant. Check that the notice replaced only that body. Child headings and local text must still appear. |
| Earlier version | The text matched a superseded reference. Compare the visible wording with the current approved source. |
| Possible alteration or heading change | Review the heading, location, links and text. A flag does not establish an unauthorized edit. Priority review changes the emphasis, not the match. |
| Retained text warning | A fragment or placeholder is not enough to remove the subsection. Check the full text in the copy. It does not count as omitted. |
| Missing expected language | Check the source and imported location. A flagged provision in the expected context can count as present. A match only under a former parent does not satisfy the current requirement. An ambiguous match satisfies neither candidate. |
| Ordinary text without a flag | It may be program content, outside coverage, or unrecognized. Review it normally. |

For example, suppose **Risk review** belongs under **Application review**.
In an earlier template, Builder can omit a complete fixed body there if the
approved heading, wording, parent and governed links all match. A local
child stays visible. If the reference has no parent configured, the same
wording stays visible because Builder cannot verify its location. If only
the heading remains, look for a review flag in the summary and under the
heading in the copy.

### What makes two passages match?

- **Heading and location:** The name and approved alternatives ignore case and
  extra whitespace. Use the immediate parent heading (or section for a top-level
  child) to distinguish repeated titles. A matching fixed body under a configured
  parent with a new title can trigger a possible rename, not automatic approval.
  Changing both heading and body can leave text unrecognized. This is not a
  check of heading order or the number of occurrences.
- **Wording:** Line breaks, extra spaces, typographic quotes and dash variants
  can compare equal. Bold within a word does not split it. Case, numbers,
  citations and other punctuation matter. Adding a local sentence to a fixed
  paragraph keeps the body visible. A separate child is checked separately.
- **Links:** With *No links expected*, adding a link changes the result.
  *Required link* needs one link with a unique visible label and the exact
  approved destination. Changing only the URL can trigger review. *Optional
  links* compares wording only; never use it to bypass a governed destination.
- **Structure:** Plain reference text cannot verify list order, nesting, tables
  or other non-prose structure. Review these manually. A span inside a
  subsection or a `{placeholder}` may help recognize language but cannot by
  itself authorize removal of surrounding content.

## FY27 coverage to verify

As of December 28, 2026, [#1546](https://github.com/HHS/simpler-grants-pdf-builder/issues/1546)
has **candidate categories, not an approved or deployed inventory**. Both
research and non-research drafts informed this table. Neither source type
automatically selects a division or research-specific rule set.

| Category | Research and non-research treatment | Manual check |
| --- | --- | --- |
| Shared fixed prose with one governed link | One candidate provisionally required in both | Confirm it is universal and verify label and destination. |
| Conditional fixed introduction or linked text | Three candidates optional in both | Check applicability, any local continuation and governed links. Absence alone gives no warning. |
| Local destinations, multiple governed links or structured lists | Three held out in both | Verify destinations or list structure against the source. |
| Division exceptions and source-specific alternatives | Not established | Confirm applicability and approved versions separately, including both Announcement Module export types. |

Before relying on a result, an authorized maintainer should check **each**
environment in Django admin → **Policy language slots**. Filter by current
status, open each entry and compare key, version, required status, variants,
heading, parent and link settings with the approved inventory. Check historical
rows too. Production preparation rejects `DEMO-` keys, even alongside real
references. An empty set is not coverage. Record the environment, release,
source version, exceptions and verification date privately; keep governed
text and draft files out of public issues.

## Practice in an isolated local database

Use the [practice Word file](../nofos/nofos/fixtures/design_pilot/full_fy27.docx)
with the combined pilot. Do not add these records to a shared environment.

1. In **Policy language slots**, add key `PRACTICE-01`, name **Application review**,
   type **Fixed**, scope **Whole subsection**, template version `v1`.
   Check **Is current** and **Required**. Leave **Flag prominently** off,
   parent and alternate headings blank for this unique example, and choose
   **No links expected**.
2. Add one variant with this canonical text and save:

   > The fictional review team checks eligibility before it scores the work plan. It considers whether the project can start on time and reach the intended audience.

3. Use the pinned metrics package and a local, non-production checkout
   in HTML-only mode (for example, set `ENVIRONMENT=dev` before startup).
   Sign in as an active superuser.
   In Django admin → Constance, note the original value of
   `HHS_NOFO_CLEARANCE_PILOT_ENABLED` and turn it on. Leave the saved
   export switch alone. Open **Menu → Clearance**, select the practice
   file and choose **Prepare for clearance**. If you see **Download for
   Clearance** instead of **View HTML**, stop and check the environment.
4. Prepare a fresh copy for each row. Compare the summary with **View HTML**.
   Restore the initial reference settings between cases unless instructed
   otherwise. Restore the original pilot switch when finished.

| Change | Expected result with this single reference |
| --- | --- |
| None | One omission notice under Application review. |
| Replace “before” with “after” in Word | No omission; edited wording visible and flagged. |
| Append “Local workshops earn five points.” to the same body | Original text and added sentence visible together, flagged. |
| Change the configured name to **Practice heading** only | Missing required provision; original paragraph visible. |
| Keep that name and clear **Required** | No missing warning; original paragraph still visible. |
| Restore the name and required status. Supersede v1 as below, then upload the original. | Earlier version flagged; v1 text remains visible. |

For the last row, clear **Is current** on v1, save, then add a current v2
with the same key and settings and the variant “The team scores each proposal
twice.” Set v1’s **Superseded by** to v2. Only one row per key can be current.
The key groups revisions; a version label alone does not make a revision
current. Do not overwrite v1 or add its old wording to the current alternatives.

To check an earlier template, restore v1 as the sole current reference
in a fresh practice database. In a copy of the original Word file, change
**Before You Get Started** to **Before You Begin**. Prepare it twice:

1. Leave **Parent heading** blank. Expect both template notices, the
   paragraph visible for review and zero omissions.
2. Set **Parent heading** to **Step 4: Learn About Review and Award** and
   prepare again. Expect both template notices, but now one omission. The
   template warning is independent of the policy result.

Repeat the matrix with equivalent content in a test Announcement Module
export and a template-based file. Include a separate child heading with local
instructions and check that they survive even when the parent is omitted.
Record any differences in imported headings before changing references.

## Updating the references

1. **Confirm scope.** Obtain the approved version, effective date and owner
   decision for each template and division. Compare the new and prior wording,
   titles, links, placement and exceptions. Mark required only when absence
   must be reported across the entire configured audience.
2. **Choose the change.** Use admin for approved alternatives, corrected
   settings and new fixed revisions. Enter each interchangeable complete
   wording as its own variant. Use separate lines for approved headings.
   Do not treat a historical title as approved by default. Seek engineering
   review for new matching logic, conditional enforcement, multiple required
   destinations or reliable comparison of structured content.
3. **Protect history.** Record the previous configuration and pause affected
   workflows during changes. Follow the v1/v2 sequence for replacements.
   Retiring without replacement removes the required check when the row is
   no longer current, but older wording can still match as prior. Do not
   delete historical variants to suppress a warning. Escalate if recognition
   must stop entirely.
4. **Verify before reopening.** Repeat the matrix for both sources and both
   template types. Test alternate headings, changed links and unmatched
   program text. Compare dev HTML only; reserve Word layout and content
   checks for authorized production testing with test data. If a check fails,
   pause the affected workflow and restore the last verified settings.
   **Discard earlier results and prepare a fresh copy.** Changing references
   or toggling the pilot off and on does not invalidate already prepared
   copies. The same login can reuse them for up to one hour from preparation.
   If a copy omitted the wrong text, leave the pilot off for a full hour
   after disabling it so outstanding results expire before reopening.
   Recheck both the missing list and retained text.
5. **Record the decision.** Update this coverage table, the private inventory
   and any open gaps. Distinguish configured rules from those actually
   verified in each environment. Never use an unverified result as sign-off.
