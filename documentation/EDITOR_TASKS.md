# NOFO Builder editor tasks

Step-by-step instructions for common tasks in NOFO Builder. NOFO writers,
editors, support staff, and agents can use this reference to understand how
to complete tasks through the interface. Stable task IDs also let other
guides and tools link to the relevant instructions.

**Source-reviewed against:** upstream `main` at `5fe16ad6` (October 20, 2026),
after reviewing PRs closed October 6–20, 2026. Instructions describe merged
source; availability in a deployed environment depends on its version and settings.
The additions in this refresh are source-reviewed only.

**UI validation:** October 9, 2026, local instance at `036d6684` with synthetic content.
Verified subsection opening, renaming, saving and return navigation; callout and
page-break setting persistence; subsection creation; delete confirmation labels
(without submitting deletion); section-wide table-width persistence; metadata
saving; and Find & Replace search/results. Other tasks are source-reviewed only.
PDF generation requires the configured external PDF service and is not verified by local screen checks.

For support staff investigating a problem rather than performing a known edit,
see [quality review and triage](QUALITY_REVIEW_AND_TRIAGE.md). It explains how to
distinguish document corrections, learning needs and product improvements.

## How to use this page

- Each task has a stable ID (for example, `TASK-SUBSECTION-DELETE`). Link to
  the ID, not the heading text. IDs don't change when the wording does.
- Button and link labels are written exactly as they appear on screen, in
  **bold**.
- Tasks start from the **NOFO edit page**: the page you see after opening a
  NOFO from **All NOFOs**, unless a task names another starting point.
- Steps describe the current UI only. If a label on screen doesn't match this
  page, trust the screen and report the mismatch.

For Bloom group members, **NOFO Group** defaults to **All** on the NOFO list,
including when you return through **All NOFOs** in the editor. Choose **Bloom**
or another group to narrow the list without changing the selected status.
The Staging environment option is available outside production. Other users
see only their own group's NOFOs.

### For agents and tools referencing these tasks

When you use a task in a suggestion, report, or comment:

1. Use the **Steps** list without inventing actions. Expand referenced tasks
   so the comment includes the navigation needed to perform the fix. Fill in placeholders like
   `<subsection name>` with the relevant subsection name.
2. Keep instructions short. Include at most 6 steps and link to the explicit task anchor for
   the rest.
3. Check **Before you start** first. If the NOFO is published, most tasks
   need the status changed, or need modifications added, before anything can
   be edited.
4. Don't invent steps. If no task here covers the fix, describe the problem
   and leave out the steps.

## Key concepts

| Term | What it means in NOFO Builder | How it looks in the PDF |
| --- | --- | --- |
| Section | A top-level part of the NOFO (for example, "Step 1: Review the Opportunity"). Shown as a table on the NOFO edit page. | Usually starts on its own cover page, and is a Heading 2 |
| Subsection | A heading and its content, or a headingless body. This is the main unit you edit. | Usually Heading 3–7 and the content under it; lead introductory prose has no heading |
| Heading level | Set on headed subsections; the selector offers Heading 2 to Heading 7. | The size and nesting of the heading; follow the design guidance's H1–H6 limit |
| Callout box | A subsection styled with an accent color to draw attention. | Shaded or colored box |
| Note callout | A callout with the **Note** style: one short caveat for applicants, with no heading and a bold lead-in such as “Note for applicants:”. See [TASK-NOTE-CALLOUT](#task-note-callout). | Light box with a left rule in the theme colour |
| Subsection content | Written in **Markdown** in a text editor. Simple tables and lists are Markdown; merged-cell tables and lists requiring source marker semantics are stored as HTML. See [Word list editing](WORD_LIST_IMPORT.md). | Body text, lists, tables |
| Page break | A per-subsection setting that starts it on a new page. | New page before the heading |

For why NOFO Builder uses Markdown and preserved HTML, and how a future
rich-text editor could work, see [Text editor and
Markdown](NOFO_BUILDER_FAQ.md#text-editor-and-markdown).

### Before you start: NOFO status

The status shows in the summary box near the top of the NOFO edit page.

Statuses fall into three general groups:

| Status group | Can edit content? | Notes |
| --- | --- | --- |
| Draft | Yes | Can also be re-imported; NOFOs and subsections can be deleted |
| In progress or under review | Yes | Can't be deleted. Some of these statuses also prevent re-importing |
| Published or cancelled | **No** | To change a published NOFO, change the status or select **Add modifications** first. Cancelled NOFOs can only be exported |

Each status shows a description when you select it. If a task isn't available,
check the status first.

Archived NOFOs cannot be edited or have subsections deleted. Access also depends
on your account permissions and OpDiv group. **Delete subsection** is available
only for Draft NOFOs; being able to edit does not imply being able to delete.

For complex fixes, contact your grants policy office first. If additional help
is needed, contact the SimplerNOFOs team.

---

## Importing and reviewing Word documents

<a id="task-import-word"></a>

### TASK-IMPORT-WORD — Import a new Word NOFO

**Starting point:** **All NOFOs**, rather than an existing NOFO edit page.

**Steps**

1. Select **Import NOFO**.
2. Under **Select NOFO file**, choose the Word `.docx`, then select **Import**.
3. On the naming page, review the suggested name and select **Save NOFO name**.
4. If prompted for an opportunity number, enter the correct value and select
   **Save opportunity number**. The interim-number option is temporary; replace
   it before publishing.
5. Open the NOFO from **All NOFOs**. Review **Basic information**, **NOFO metadata**,
   **NOFO theme options**, and any import warnings before checking the PDF.
   If section titles repeat, check the content under each one. Builder keeps
   both sections and does not choose between template alternatives.

**Notes**

- To prepare a review copy without creating a draft, see [Prepare for clearance](#task-prepare-clearance).
- If you only need readability scores, use the **Readability Checker** link
  above the import field when available. See [Check Word or PDF
  readability](#task-readability-upload).
- If **Download for Clearance** is available, check its summary against the
  complete NOFO. For **Possible heading change**, verify the heading and its
  parent with your policy office. Check flagged wording, list structure and
  link destinations against the approved source. Correct the NOFO if needed
  and regenerate the copy. A flag is a request for review, not proof of an error.
  If only part of a subsection matches, the full text stays in the copy.
  For an earlier template, check retained text even if the wording looks
  right: Builder may not be able to confirm its parent heading. If a heading
  has a warning but no text, check whether the wording was deleted.


- New CDC-, FDA-, OASH-, and ONC-group imports start with their agency theme and the **Text only** cover.
  When a CDC, FDA, or OASH editor uploads a document whose OpDiv identifies another of those agencies,
  Builder keeps the editor’s group theme and asks them to check the uploaded document.
  Bloom imports use a recognized OpDiv or, when no OpDiv is recognized, the matching opportunity number.
  To use **Standard image** on an FDA or OASH notice, upload an image for that NOFO.
  See [Change theme, cover style, or icon style](#task-theme) for the available options.
- When the imported OpDiv identifies CMS, Builder suggests **CMS (Light)** under
  **NOFO theme options** on a new import, even if the opportunity number is blank
  or a placeholder.
- If a SAMHSA cover has no OpDiv label or Metadata block, Builder can read
  the full division name immediately above NOFO Name, Short Title and
  NOFO Number (or Opportunity Number) before Step 1. Check the suggested
  division after import. This does not set the access group.
- When the NOFO belongs to the SAMHSA OpDiv group or the Word document's
  **OpDiv** identifies SAMHSA, Builder selects **BYB page with eRA** under
  **Before you begin**. Reimport sets this option even if you previously
  selected another option.
- A recognized Word **Metadata** block supplies structured fields and is removed
  from the imported content. When several recognized blocks exist, the last is
  authoritative; fields are not combined with earlier blocks or legacy labels.
  Replace template placeholders before import. See [Word metadata import](WORD_METADATA_IMPORT.md).
- Supported **Assistance listing** labels within a Metadata block do not stop
  later Author, Subject or Keywords fields from being imported. Check **NOFO
  metadata** after import. Earlier records are not repaired automatically; edit
  those fields or re-import, noting that re-import replaces incoming metadata.
- Builder can omit a leading Word **Title** paragraph during import. The NOFO
  title suggestion comes from metadata, not that omitted paragraph; check it
  before saving the name.
- Word text using the **Strong1** character style imports as bold, retaining
  explicit bold-off overrides and separately applied italics. This applies only
  to a directly defined bold-only style. Other Strong1 definitions retain the
  existing conversion warning behavior; compare their formatting with Word.
  Redundant bold
  formatting imports as a single bold level. Review the result against Word;
  existing saved content receives this handling only when reimported.
- Import removes isolated bold formatting from a period, comma, question mark,
  or colon directly after text. If the whole sentence is bold, the punctuation
  stays bold with the sentence.
- Consecutive Word bullets at the same numbering level import as one list even
  when their internal list IDs differ, avoiding extra gaps between bullet groups.
  Numbered-list restarts remain separate.
- On import or reimport, Builder can join three or more single-item lists
  numbered 1, 2, 3 and onward when the same labelled fields or bullet
  introduction repeat. Check that each item includes its supporting paragraphs
  and bullets and that general instructions follow the list.
- Import also repairs clear groups of typed `•` bullets (at least two items).
  Following `o` lines become nested bullets when their parent bullet ends in a
  colon. Standalone `o` lines, isolated bullets, existing lists, and table content
  stay as supplied. Check the nesting after import; other ambiguous marker styles
  need correction in the source. This applies on import/reimport only.
- Empty **Appendix**, **Endnotes**, and **Footnotes** headings at Heading 1 or
  Heading 2 are omitted when they form an unused run at the end of the document.
  Capitalization and a trailing colon do not matter. Text, images, tables, lists,
  child headings, and referenced bookmarks preserve the heading. Builder also
  keeps an empty **Endnotes** or **Footnotes** heading if the body has a native
  note link, a numeric superscript, or two distinct bracketed note numbers
  below 1000 at sentence or paragraph endings. If an empty notes section is
  kept, compare the references with the source and supply any missing citations.
  You can add an omitted Appendix or Endnotes section from **NOFO Actions**.
  This cleanup applies on new import and reimport; it does not remove sections
  from already saved NOFOs automatically.
- Import repairs Word email links stored as file paths when the path ends in
  the displayed email address. Other broken links still need review.
- Builder keeps a linked bookmark even in an otherwise blank final paragraph.
  **Check links** flags these destinations for [review](#task-link-fix-broken).
- If a heading contains a web link, check the paragraph below it after import.
  Builder keeps the heading as plain text and puts the link underneath unless
  the same destination already appears in that heading’s body.
- In Step 1, Builder removes a leading standalone `Tagline:` paragraph from an
  untitled subsection on import and reimport. Following content is kept, and
  a subsection with no substantive content left is omitted. The **Tagline**
  field under **Basic information** is still filled in from the document.
- Builder standardizes paragraph-opening labels such as **PLEASE NOTE:** or
  **N.B.** to bold **Note:** on import or reimport, including in tables. A
  top-level paragraph entirely enclosed in parentheses, such as
  `(**NOTE:** Keep a signed copy.)`, also becomes a note callout. Text around
  an embedded parenthesized note stays ordinary prose. Use the subsection's
  **Edit** action to revise the label or note, and preview the PDF when a note
  follows a table.
- For an existing NOFO, reimport replaces sections and subsections and can lose
  manual edits. It is not a way to apply import repairs to saved edits in place.
  Reimport preserves saved theme, cover and introductory ownership choices.
- Adjacent bullet and numbered lists remain separate HTML lists after import,
  including within a nested list. Compare their markers and nesting with Word;
  this conversion does not repair previously saved content automatically.

<a id="task-import-recover"></a>

### TASK-IMPORT-RECOVER — Resolve a blocked Word import

**Starting point:** the import error page.

**Steps**

1. Read the error details and **What to do next**. Keep the error code if you
   need support.
2. For a long-heading error, use **Search Word for:** to find each affected
   passage. Check its Word style: use body text for prose, or shorten a real
   heading while preserving its meaning. Use the character limit shown on the
   error page. If a heading and paragraph were joined with Shift+Enter, replace
   that line break with a paragraph break and apply **Normal** to the prose only.
3. For an introductory-structure error, start with the identified content or
   heading. If a GrantSolutions cover or table of contents is flagged, compare
   the cover with **Metadata** and the contents entries with the headings.
   If the cover includes logos, check that the first logo matches the OpDiv
   in **Metadata** and the second is HHS. Use the OpDiv acronym, full name,
   or full name followed by its acronym in parentheses. “And” and “&” are equivalent.
   Builder skips matching exported front matter automatically. Resolve any
   discrepancies in the source before retrying. Remove template-only guidance from the import copy, or move
   applicant-facing content into the appropriate section. Change heading levels
   only when the details identify a heading-level problem.
4. Save the corrected Word file. Select **Try the import again**, choose the
   corrected file, and submit it again.
5. If the problem is unclear, use the **NOFO Builder Feedback Form** or email
   link under **Need help resolving this error?** Include the error code and
   what you were trying to do.

**Notes**

- Recoloring a General instructions table pale blue does not make it a supported
  Word instruction text box and does not resolve an introductory-structure error.
- For `IMPORT-INTRODUCTION-STRUCTURE`, no content is saved or replaced; an
  existing NOFO remains unchanged. See [import error codes](IMPORT_ERROR_CODES.md)
  for the recovery that applies to other errors.

<a id="task-template-instructions-review"></a>

### TASK-TEMPLATE-INSTRUCTIONS-REVIEW — Remove leftover template guidance

Use this when **Check for leftover template instructions** appears after import
or reimport, or when you find writer-only notes in the content.

**Steps**

1. For a new import, finish saving the NOFO name and open it from **All NOFOs**.
2. Find the subsection containing writer instructions or unused template options
   and select **Edit** ([TASK-SUBSECTION-EDIT](#task-subsection-edit)).
3. Remove only template guidance and unused options. Keep application deadlines,
   key facts and instructions applicants need. If an option requires a policy
   decision, resolve it with your grants policy office.
4. Select **Save subsection**, then **Preview PDF** to check the result.

Automatic cleanup removes verified blue instruction boxes even when Word’s compatibility copies differ only in spacing before commas or full stops.
Single-cell instruction tables beginning “Instructions for template managers” are also removed from applicant content, including tables that combine manager and writer guidance.
Cleanup does not remove every instruction container. The warning is
an invitation to review, not evidence that all highlighted content is disposable.

---

## Subsections

<a id="task-subsection-edit"></a>

### TASK-SUBSECTION-EDIT — Open a subsection for editing

All subsection-level tasks start here.

**Steps**

1. On the NOFO edit page, find the section table that contains
   `<subsection name>`. Use the side navigation to jump to the section.
2. In that subsection's row, select **Edit**.

You are now on the page titled **Subsection: `<subsection name>`**.

<a id="task-subsection-resolve-conflict"></a>

### TASK-SUBSECTION-RESOLVE-CONFLICT — Recover a save blocked by newer changes

Use this when saving shows **This subsection changed since you opened it.** or
**The editor was updated while this page was open.** Your submission has not
been saved; the page preserves it alongside the latest saved version.

**Steps**

1. Compare **Your unsaved version** with **Latest saved version**, including the
   heading, content, callout and page-break settings.
2. Select **Review and combine changes**. This opens the editor with the latest
   saved version and retains your unsaved version for reference; it does not save.
3. In **Version to save**, bring over the changes you want to keep, preserving
   newer work that should remain.
4. Select **Save combined version**. If someone saved again during your review,
   compare and combine the versions again.

To abandon your unsaved work, select **Discard my changes and return** instead.
Do not refresh away the preserved work or assume that opening the review saved it.

<a id="task-subsection-delete"></a>

### TASK-SUBSECTION-DELETE — Delete a subsection

**Before you start:** The NOFO must be Draft and not archived.

**Steps**

1. Open the subsection ([TASK-SUBSECTION-EDIT](#task-subsection-edit)).
2. Scroll to the bottom of the page and expand **Other actions**.
3. Select **Delete subsection**.
4. On the confirmation page, select **Yes, delete it**.

**Notes**

- Deleting is permanent. There's no undo.
- You can also delete from the section page: select **Configure section**,
  then select **Delete subsection** in the subsection's row.

<a id="task-endnotes-delete"></a>

### TASK-ENDNOTES-DELETE — Delete an empty Endnotes section

**Before you start:** The NOFO must be in Draft and must not be archived.
The section heading must be **Endnote** or **Endnotes**. Even a blank
subsection counts as a subsection. Review any remaining subsections before
[deleting one](#task-subsection-delete).

**Steps**

1. Select **Configure section** next to the Endnotes heading.
2. Select **Delete Endnotes section** beside the heading above **Add subsection**.
3. If you see **Possible endnote references found**, check whether the NOFO
   needs citations. You can go back to add them. Deleting the section leaves
   any references in the text.
4. Select **Yes, delete it** to return to the NOFO edit page.

**Endnotes section deleted** confirms the change. To add a new section later,
select **NOFO actions** → **Add Endnotes**.

<a id="task-subsection-add"></a>

### TASK-SUBSECTION-ADD — Add a new subsection

**Steps**

1. Open the subsection that the new one should come **after**
   ([TASK-SUBSECTION-EDIT](#task-subsection-edit)).
2. Expand **Other actions**, then select **Add subsection**.
3. Fill in the heading text, choose a **Heading level**, and add the content.
4. Select **Save subsection**.

**Notes**

- To add a subsection at the very top of a section, select
  **Configure section** on the NOFO edit page, then select the first
  **Add subsection** button.

<a id="task-subsection-split"></a>

### TASK-SUBSECTION-SPLIT — Split a long subsection into two

Use this when a subsection covers more than one topic or is too long to scan.

**Steps**

1. Open the subsection ([TASK-SUBSECTION-EDIT](#task-subsection-edit)).
2. In the content editor, cut the text that should move to the new
   subsection. Select **Save subsection**.
3. Saving returns to the NOFO edit page. Reopen the original subsection,
   expand **Other actions**, then select **Add subsection**.
4. Enter a heading, choose a **Heading level**, and paste the text.
5. Select **Save subsection**.

<a id="task-subsection-rename"></a>

### TASK-SUBSECTION-RENAME — Change a heading's text

**Steps**

1. Open the subsection ([TASK-SUBSECTION-EDIT](#task-subsection-edit)).
2. Edit **Subsection name**.
3. Select **Save subsection**.

**Notes**

- Other parts of the NOFO may link to this heading. After renaming, check the
  **Check links** tab on the NOFO edit page if it appears. Renaming
  a subsection keeps its existing heading ID.
- A subsection with no heading shows as **(#`<number>`)**. Its name field
  can't be edited.

---

## Headings and structure

<a id="task-heading-level"></a>

### TASK-HEADING-LEVEL — Fix a skipped or wrong heading level

Use this when headings skip a level, for example going from Heading 3 straight
to Heading 5. Screen reader users rely on heading levels to understand how a
document is organized.

**Steps**

1. On the NOFO edit page, look for **Check heading levels** under
   **Before publishing, address the following**. It lists each heading with
   a problem.
2. Open the subsection that has the problem ([TASK-SUBSECTION-EDIT](#task-subsection-edit)).
3. Change **Heading level** so it's no more than one level deeper than the
   heading above it.
4. Select **Save subsection**.

**Notes**

- The current UI offers Heading 7, but the supplied design/style guidance
  limits structural headings to H1–H6. Do not recommend H7 as an accessibility fix.
- The selector offers Heading 2 through Heading 7 for headed subsections.
  On the edit page, compare the **H2** label beside the section’s copy link
  button with the level shown in each subsection row. For example, a heading
  directly under the section is **H3**. You can’t change the section’s level
  here. Opening introductory prose is headingless and has no heading-level selector.
- Headings inside the content editor (lines starting with `#`) are separate
  from the **Heading level** setting. Check those too.

<a id="task-callout-toggle"></a>

### TASK-CALLOUT-TOGGLE — Make content a callout box, or remove one

**Steps**

1. Open the subsection ([TASK-SUBSECTION-EDIT](#task-subsection-edit)).
2. Check or uncheck **Is callout box?**.
3. Select **Save subsection**.

**Notes**

- Use callout boxes sparingly. When too much is highlighted, nothing stands
  out. The checkbox is disabled for headingless introductory prose.
- In the portrait Step 1 sidebar, start an unnamed contact box with a bold
  question and link to Contacts and Support in the same paragraph. Builder
  presents the question as a level-four heading in HTML and PDF. Keep the
  question in the body so you don’t repeat it as a subsection name.
- Both **Application Due Date** and **Application deadline** can identify
  imported deadline sidebar callouts. Check the saved content and PDF rather
  than changing the heading just to make it match a different template.

<a id="task-note-callout"></a>

### TASK-NOTE-CALLOUT — Add, edit or remove a note callout

A note callout is a short caveat for applicants, such as who a requirement
applies to. It shows as a light box with a left rule in the theme colour and
starts with a bold lead-in. Word imports create one for each standalone
paragraph that starts with a note label, such as `Note:`,
`Note for applicants:` or `Note (competing supplement applicants):`. See
[IMPORT-080](IMPORT_RULES.md#import-080--applicant-note-labels-and-note-callouts).
The same import treatment applies to a complete top-level parenthesized note,
such as `(**NOTE:** Keep a signed copy.)`; it does not apply to a note embedded
in another sentence.

**Steps**

1. To add one, select **Add subsection** where the note belongs. To change one,
   open it ([TASK-SUBSECTION-EDIT](#task-subsection-edit)). Notes show 📝 in the
   section's subsection list.
2. Leave **Subsection name** and **Heading level** blank. Notes have no heading.
3. Check **Is note?**, next to **Is callout box?**. You can check only one:
   checking one unchecks the other. **Is note?** is unavailable on subsections
   with a heading; add a new subsection without a heading instead.
4. Start the content with a bold lead-in, such as `**Note for applicants:**`,
   then the note text.
5. Select **Save subsection**, then **Preview PDF**.

To turn a note into a box callout, check **Is callout box?**. To make it
ordinary text, uncheck **Is note?**.

**Notes**

- Keep a note to one short paragraph. Use a box callout for content with
  headings, lists or tables.
- Notes can't go inside a list or table. Place the note after the list or
  table it qualifies.
- NOFOs imported before #1437 keep their notes as ordinary paragraphs with a
  bold `Note:` label. Reimport the NOFO, or follow these steps, to make them
  note callouts.
- If a note doesn't start with a label such as `**Note:**`, the editor shows a
  warning. You can still save it, but readers then rely on colour alone, and a
  Word export and reimport won't recreate the note.
- Keep the lead-in bold. Without bold the lead-in isn't shown in the theme
  colour.
- A Word export and reimport keep only a note's first paragraph as the note.
- In **Before you get started**, text can be a note or plain text, but not a
  box callout.

---

## Introductory content

<a id="task-introduction-edit"></a>

### TASK-INTRODUCTION-EDIT — Edit imported Before you get started content

**Before you start:** this task applies when **Before you get started** appears
as a section table with subsection **Edit** links. Qualifying new FY27 Word
imports retain their introductory text this way. Older and unrecognized records
can still use a generated introduction; reimport does not convert those records
into editable introductions.

**Steps**

1. On the NOFO edit page, find the **Before you get started** section table.
2. Select **Edit** in the row containing the prose or child heading to change.
3. Edit the content. Opening prose has a blank, disabled name and no heading-level
   selector; edit its body rather than trying to add the parent heading there.
4. Select **Save subsection**, then **Preview PDF** to check the introduction
   and its links.

**Notes**

- The parent heading and position are fixed. Genuine child headings can be
  edited normally; lead headingless prose cannot be turned into a callout.
- Imported introductory records do not offer the generated **BYB page setting**
  control. A generated record's template control, where available to your
  account, does not edit imported prose.
- Changing structured fields alone does not update authored introductory text.
  For deadline replacements, use [TASK-DEADLINE-UPDATE](#task-deadline-update).
- Keep one populated introduction when reimporting an editable-introduction NOFO.
  Missing, repeated, empty or unsafe introductory structure blocks the replacement.
  See [editable introductory content](EDITABLE_INTRODUCTION.md).

---

## Lists

<a id="task-list-review"></a>

### TASK-LIST-REVIEW — Check imported numbering and nesting

Use this after import, especially when **Check list numbering** appears.
The warning does not block import; it means some source numbering could not be
fully preserved.

**Steps**

1. Finish any new-import naming steps, then open the NOFO from **All NOFOs**.
2. Compare list markers, nesting, continuation paragraphs and restarts with Word.
   Include lists inside table cells.
3. Open the affected subsection ([TASK-SUBSECTION-EDIT](#task-subsection-edit)).
4. Correct the list in its existing Markdown or HTML representation. Preserve
   nested lists inside their parent item and retain required `type` and `start`
   attributes. Do not type a second number inside an automatically numbered item.
5. Select **Save subsection**, then **Preview PDF**. Check any list crossing a
   page boundary.

Supported native Word lists retain letter, Roman or decimal markers and starts
where needed. Unsupported custom numbering and typed marker-like text need
review. Existing records are not converted just by opening or saving them.
See [Word list import and editing](WORD_LIST_IMPORT.md).

Under **Eligibility → Types of eligible organizations**, import/reimport can
restore bullets for explicitly recognized organization-category paragraphs after
a supported domestic-organization introduction. Compare the list with Word,
including definitions and restrictions that must remain outside it. Existing or
mixed lists and unfamiliar category/intro wording are left unchanged; no repair
runs when ordinary edits are saved. See [the bounded eligibility import rule](IMPORT_RULES.md#import-070--missing-eligibility-organization-bullets).

---

## Tables

Most tables are written in Markdown, like this:

```markdown
| Column A | Column B |
| --- | --- |
| Value | Value |
```

**Exception:** tables with merged cells (cells that span more than one row or
column) are stored as **HTML** (`<table>`, `<tr>`, `<td rowspan="2">`). They
look more complicated in the editor, but you edit them the same way.

HRSA imports and reimports store two-column **Allowable expenses** and
**Unallowable expenses** tables as HTML. These tables use the full available
width and split it equally when no cells span rows. To change the split in the subsection editor,
replace the two `w-50` header classes with widths that add up to 100%
(for example, `w-60` and `w-40`). You can also replace the table with Markdown.

<a id="task-table-simplify-merged"></a>

### TASK-TABLE-SIMPLIFY-MERGED — Remove merged cells from a table

Use this when review identifies a specific problem with merged cells. Preserve
header relationships and all information; do not remove merges merely because
they exist. If the HTML repair is unclear, contact your grants policy office
first, then the SimplerNOFOs team if additional help is needed.

**Steps**

1. Open the subsection that contains the table ([TASK-SUBSECTION-EDIT](#task-subsection-edit)).
2. In the content editor, find the cells with `rowspan` or `colspan`.
3. Delete the `rowspan="…"` or `colspan="…"` attribute, then add the missing
   `<td>` cells so that every row has the same number of cells. Repeat the
   value in each cell where needed.
4. Select **Save subsection**.
5. Select **Preview PDF** to check the result.

**Notes**

- Editing saved content does not automatically convert HTML to Markdown.
  You can rewrite a simple table in Markdown by hand. Reimport processes the
  uploaded source document, replacing sections and subsections; it does not
  convert your saved edits in place.

<a id="task-table-split"></a>

### TASK-TABLE-SPLIT — Split a large table into smaller tables

Use this when a table has too many columns or rows, or groups more than one
idea.

**Steps**

1. Open the subsection that contains the table ([TASK-SUBSECTION-EDIT](#task-subsection-edit)).
2. In the content editor, find the row where the new table should start.
3. Add a blank line and a short introduction, such as a sentence or a bold
   label, to describe the new table.
4. For Markdown, place a copy of the header and divider lines above the
   moved rows. For HTML, create two complete `<table>` elements, each with
   its own header and body, and move the rows into the correct body. Close
   all table, row, and cell tags; place the introduction between the tables.
   If this HTML change is unclear, contact your grants policy office first,
   then the SimplerNOFOs team if additional help is needed.
5. Select **Save subsection**, then select **Preview PDF** to check.

<a id="task-table-header-row"></a>

### TASK-TABLE-HEADER-ROW — Add or fix a table's header row

**Steps**

1. Open the subsection that contains the table ([TASK-SUBSECTION-EDIT](#task-subsection-edit)).
2. Markdown table: make sure the second line is the divider row
   (`| --- | --- |`). The line above it becomes the header row.
3. HTML table: use `<th>` for header cells, changing both opening and
   closing tags (`<td>…</td>` to `<th>…</th>`). Preserve any attributes
   and check that each header describes its column.
4. Select **Save subsection**.

<a id="task-table-caption"></a>

### TASK-TABLE-CAPTION — Describe a table above it

**Steps**

1. Open the subsection containing the table ([TASK-SUBSECTION-EDIT](#task-subsection-edit)).
2. Check whether a nearby heading above the table describes its contents.
3. If it does not, add a caption on the line directly above the table. Start it
   with "Table:" followed by a short description, and make it bold, for example
   `**Table: Research plan details**`. Or update the nearby heading to describe
   the table accurately.
4. Select **Save subsection**, then **Preview PDF** to check the result.

**Notes**

- A “Table:” prefix is optional when a nearby descriptive heading already serves
  as the caption.
- NOFO Builder turns a paragraph that starts with “Table: ”, directly above a
  table, into the table's caption. See
  [Automatic table styling](TABLES.md#captions).
- Apply the review guidance's caption exemptions before requesting a change.

<a id="task-table-points-column"></a>

### TASK-TABLE-POINTS-COLUMN — Keep point values on one line, or let them wrap

Scoring columns with a header such as **Point value**, **Points** or
**Maximum points** shrink to fit automatically, and short values such as
"10 points" stay on one line. This includes tables in older NOFOs and tables
pasted into the editor. It applies only when every filled cell in the column is
a short point value, such as "10 points", "5", "0–10 points" or "Up to 5 points".

**Steps**

1. Open the subsection that contains the table ([TASK-SUBSECTION-EDIT](#task-subsection-edit)).
2. To let the column wrap normally, add `{: .col--wrap }` to the end of its
   header cell, for example `| **Point value** {: .col--wrap } |`. To set a fixed
   width instead, add a width class such as `{: .w-25 }`.
3. To turn the one-line layout on for a column with a different header, add
   `{: .col--points }` to its header cell.
4. Select **Save subsection**, then select **Preview PDF** to check the result.

**Notes**

- Removing `{: .col--points }` does not turn the layout off when the header
  still reads like a points header. Use `{: .col--wrap }`.
- If any filled cell in the column holds longer text, the column wraps normally.
- The live **Preview** tab in the content editor may still wrap point values.
  Check the saved subsection or **Preview PDF**.
- See [Automatic table styling](TABLES.md#points-columns).

<a id="task-table-full-width"></a>

### TASK-TABLE-FULL-WIDTH — Make tables full width

Tables are sized automatically using column counts, body-cell word counts,
and special header rules. These are layout rules, not table-complexity criteria.
You can make every table in a section use the full page width.

**Steps**

1. On the NOFO edit page, find the section and select **Configure section**.
2. Check **Use full-width tables for this section**. It saves automatically.

**Notes**

- This applies to every table in the section, not just one.

---

<a id="task-callout-compact"></a>

### TASK-CALLOUT-COMPACT — Try to keep Step 1 callout boxes together

In portrait output, Step 1 has the “Have questions?”, “Key facts,” and “Key
dates” callout boxes in the right column. If longer Key facts or Key dates
content moves one of those boxes to the next page, you can use compact text to
try to keep the group together.

**Steps**

1. On the NOFO edit page, find **Step 1: Review the Opportunity** and select
   **Configure section**.
2. Under **Section options**, check **Use compact text for Step 1 callout
   boxes**. It saves automatically and briefly confirms the change on the page.
3. Use **Preview PDF** to check the final page layout.

**Notes**

- This option is available only for Step 1 and affects all three right-column
  callout boxes together.
- It reduces their text size. It can help fit moderately long content, but does
  not guarantee that unlimited content will fit on one page.

---

## Page layout

<a id="task-pagebreak-add"></a>

### TASK-PAGEBREAK-ADD — Start a subsection on a new page

**Steps**

1. Open the subsection ([TASK-SUBSECTION-EDIT](#task-subsection-edit)).
2. Check **Add a page break**.
3. Select **Save subsection**.

<a id="task-pagebreak-remove"></a>

### TASK-PAGEBREAK-REMOVE — Remove unnecessary page breaks

**Steps**

1. Open the subsection ([TASK-SUBSECTION-EDIT](#task-subsection-edit)).
2. Uncheck **Add a page break**.
3. Select **Save subsection**.

**Notes**

- If you see the warning "This heading's class is …", unchecking will
  overwrite that class. Contact your grants policy office before changing it; contact the
  SimplerNOFOs team if additional help is needed.
- Import and bulk page-break removal restore breaks for **Eligibility** and
  **Program description** in Step 1, and **Application checklist** in Step 5.
  The subsection checkbox itself can be cleared; a later import or bulk
  removal can restore these defaults.
- To remove many at once, there is a **Remove Page Breaks** page at
  `/nofos/<NOFO id>/remove-page-breaks`. Nothing in the app links to it yet;
  contact your grants policy office first, then the SimplerNOFOs team
  if additional help is needed.

---

## Links

<a id="task-link-fix-broken"></a>

### TASK-LINK-FIX-BROKEN — Fix a broken internal link

**Steps**

1. On the NOFO edit page, open the **Check links** tab under
   **Before publishing, address the following**. Expand the link issues and look for
   entries labeled **Broken internal link**.
2. Open that subsection ([TASK-SUBSECTION-EDIT](#task-subsection-edit)).
3. In the content editor, find the link. It looks like `[link text](#some-id)`.
4. To get the target heading ID, open that heading's subsection and select
   **Copy** next to its ID. Keep a copy of any unsaved edits before navigating.
   Return to the broken link and replace its entire destination with the
   copied ID (which already starts with `#`); do not add another `#`.
5. Select **Save subsection**.
6. Return to **Check links**, confirm the warning cleared, and follow the repaired
   link to verify it opens the intended heading.

**Link to a blank paragraph** means the bookmark exists but the paragraph
has no text. Follow the link in **View HTML** and compare it with the source.
Use the steps above to point the link to the intended heading, or move the
bookmark to meaningful content in Word and reimport. Builder does not suggest
automatic repairs for these links.

After importing Word with design settings, you may see **Review a suggested
link repair** above **Before publishing**. Compare the link text, current
destination and proposed heading with the source. Select **Repair this link**
only if the heading is right. Builder checks again before saving and rechecks
the saved link. Follow it in **View HTML** to confirm where it goes.
**Leave unchanged** dismisses the suggestion without clearing the warning.
If the suggestion expires or the draft changes, use the manual steps above.

<a id="task-link-fix-email"></a>

### TASK-LINK-FIX-EMAIL — Add a link to an email address

**Steps**

1. On the NOFO edit page, open **Check links** under
   **Before publishing, address the following**.
2. Expand the list (for example, **3 link issues to fix**). Find the entry
   labeled **Email link needed for** your address and copy its Markdown.
3. Follow the link to jump to the subsection on the NOFO edit page. Select
   **Edit** for that subsection, then replace the address or its existing link
   with the copied Markdown, such as
   `[grants@example.gov](mailto:grants@example.gov)`.
4. Select **Save subsection**. The issue clears once every instance of that
   address in the subsection has a matching email link.

The check runs on saved subsection content, including imported content and
later edits. You can preview and download the NOFO while the warning is present.
Select **Copy links** to share the full list of link issues, including when
the list only contains email issues.

<a id="task-link-check-external"></a>

### TASK-LINK-CHECK-EXTERNAL — Check external links

**Steps**

1. On the NOFO edit page, select **Check external links** when it appears
   (the button is shown only when external links are present).
2. Select **Get link statuses** to check the destinations. Open a URL to
   verify it manually if the checker reports a problem.
3. In the affected row, expand **Edit link**. Enter the full address in
   **Destination URL** and select **Save**. Each save updates the link in that row
   only. **Link updated** confirms the save. If you already requested statuses,
   that row shows **Checking…** while Builder checks the new URL. Other rows
   keep their results, and you can keep working. If the subsection changed
   since you opened the checker, review the current link before trying again.
4. Use the link in the **Location** column to open the subsection if you need
   to change the link text, remove the link, or edit a destination that the
   checker cannot update on its own. See [Edit a subsection](#task-subsection-edit).

**Where missing destinations appear**

| Location | What you’ll see |
| --- | --- |
| NOFO edit page, under **Before publishing, address the following** | A **Check missing link destinations** tab with a count. Its warning lists the affected links and lets you jump to each subsection. |
| NOFO edit page, in the subsection | The link text is highlighted with the tooltip **Link with no destination**. |
| **Check external links** page, above the table | A warning counts the links with missing destinations. Editors can use the **Location** column to open the affected subsection. |
| **Check external links** page, in each affected row | The **Domain** column shows **No destination** and the **Status** column shows **Not checked**. |

Use the subsection editor to add an external URL or an internal destination
(for example, `[See eligibility](#eligibility)`) or remove the link markup if
ordinary text is intended.

<a id="task-endnote-review"></a>

### TASK-ENDNOTE-REVIEW — Investigate a broken endnote relationship

**Steps**

1. On the NOFO edit page, open **Check endnotes** under
   **Before publishing, address the following**.
2. Follow the affected subsection or section link and locate the reference
   and its matching citation entry.
3. Check that each reference has an entry and each entry has a reference;
   identify missing entries, duplicate citation entries, and broken destinations.
   Repeated body references may reuse one citation number. A grouped ID warning
   covers all links sharing that ID; unrelated defects remain separate.
   See the [warning catalog](ENDNOTE_WARNINGS.md) for combinations.
   For a content-format warning, use the quoted block to locate content that
   is not recognized as a citation. Keep valid citation continuation content.
4. If the correction is unclear, contact your grants policy office first.
   If additional help is needed, contact the SimplerNOFOs team.

**Notes**

- Builder supports native Word notes and unambiguous manually bracketed notes.
  Do not recommend adding or removing an Endnotes heading without identifying
  the source authoring workflow.
- Supported Word cross-references reuse a native citation with a unique link ID
  and a return link for each occurrence. Typed superscripts have no relationship
  to recover; replace them with actual Word endnotes or cross-references.
  Import repairs unambiguous duplicate native IDs and extracts a standalone
  References title from the first note. See the [Windows Word FAQ](endnote-import.md#faq-for-authors-using-microsoft-word-on-windows).
- Explicit URLs and DOI identifiers in eligible imported citations are linked
  automatically; incomplete references are not guessed. A native note's isolated
  return arrow is moved inline only when it matches the narrow import rule.
  Existing saved citations are not backfilled.
- Automatic linking happens during import/reimport, not simply when saved
  content is viewed. Correct source-maintained issues in the source; reimport
  replaces sections and subsections and can change child IDs.
- See [the import rules](IMPORT_RULES.md#footnotes--endnotes) for conversion
  behavior. This task identifies the issue; it does not prescribe a universal
  raw-HTML repair.

<a id="task-link-text"></a>

### TASK-LINK-TEXT — Make link text descriptive

Link text like "click here" or a bare URL doesn't tell screen reader users
where the link goes.

**Steps**

1. Open the subsection ([TASK-SUBSECTION-EDIT](#task-subsection-edit)).
2. Change `[click here](https://…)` to text that names the destination, such
   as `[Grants.gov application guide](https://…)`.
3. Select **Save subsection**.

---

## Text across the whole NOFO

<a id="task-find-replace"></a>

### TASK-FIND-REPLACE — Replace text everywhere

**Steps**

1. On the NOFO edit page, select **NOFO actions**, then **Find & Replace**.
2. Enter at least 3 characters in **Find text** and select **Find**.
3. Enter the new text in **Replace with**.
4. In the results table, uncheck any subsections you don't want to change.
5. Select the **Replace** button. Its label describes the selected scope,
   for example **Replace in all subsections**.

**Notes**

- Find & Replace doesn't search NOFO metadata (number, agency, subagency,
  and so on). Use the **Basic information** table for those.

---

## Cover, theme, and PDF metadata

<a id="task-cover-alt-text"></a>

### TASK-COVER-ALT-TEXT — Add or fix cover image alt text

**Steps**

**Before you start:** A cover image must already be present. Otherwise the
**Edit** link opens the upload page.

1. On the NOFO edit page, scroll to **NOFO cover image** and select **Edit**.
2. Update **Enter a short description of the image for screen readers.**
3. Select **Save alternate text**.

<a id="task-cover-image"></a>

### TASK-COVER-IMAGE — Replace or remove the cover image

**Steps**

**Before you start:** A cover image must already be present.

1. On the NOFO edit page, scroll to **NOFO cover image** and select **Edit**.
2. Select **Replace cover image** and follow the upload form, or select
   **Remove cover image** and confirm in the dialog.

<a id="task-theme"></a>

### TASK-THEME — Change theme, cover style, or icon style

**Steps**

1. On the NOFO edit page, scroll to **NOFO theme options** and select
   **Edit**.
2. Choose the **Theme**, **Cover style**, or **Icon style**.
3. Select **Save theme options**.

For HRSA NOFOs, **Cover style** offers **Text only** and **Standard image**.
An existing **Full coverage with image** cover can also be retained as a legacy
value. New HRSA imports start with **Text only**; choose **Standard image** here
to use an image cover.

**Notes**

- FDA, OASH, and ONC editors see their agency theme on their group’s notices. Choose
  **Text only** or **Standard image** and either **Filled** or **Outlined** icons.
  Bloom editors can select FDA, OASH, and ONC alongside other OpDiv themes.

- New imports that identify SAMHSA start with **Text only**. To use an image
  cover, choose **Standard image** in **Cover style**.

- New Word imports assigned to the CMS group start with **Text only**. Reimporting
  preserves the saved cover style; choose **Standard image** here to use an image
  cover.

- New ACL imports can select **ACL (Default)** from the OpDiv even with a blank
  or placeholder opportunity number. Previously imported records are not
  backfilled: if an ACL NOFO still has **NIH (Light)**, explicitly choose
  **ACL (Default)** here. Reimport preserves the saved theme.

<a id="task-pdf-metadata"></a>

### TASK-PDF-METADATA — Fill in PDF metadata (author, subject, keywords)

Author, subject, and keywords are required by the NOFO metadata guidance.

**Steps**

1. On the NOFO edit page, scroll to **NOFO metadata** and select **Edit**.
   You can also use **Edit NOFO metadata** in the **Check PDF metadata** tab.
2. Fill in **NOFO author**, **NOFO subject**, and **NOFO keywords**.
3. Select **Save metadata**.

<a id="task-basic-info"></a>

### TASK-BASIC-INFO — Change the title, number, related opportunity numbers, deadline, agency, or tagline

New-template `Tagline` and `Tagline:` headings are imported into this existing field, not a
Tagline subsection. Builder also removes a leading standalone `Tagline:`
paragraph from an untitled Step 1 subsection while preserving following content.
See [tagline import and re-import behavior](TAGLINE_IMPORT.md).

**Related opportunity numbers** is optional. When it has text, it appears below
the opportunity number on the cover; when blank, neither the value nor its label
appears. For source Word documents, place related opportunities directly below
the Opportunity Number field. Use one normal paragraph per opportunity when
possible; an explicit Word soft line break is also preserved. Commas remain part
of the text and do not separate values. New NOFOs can edit this field even when
the source does not provide it. Existing NOFOs gain it only after a matching Word
re-import. See [IMPORT-083](IMPORT_RULES.md#import-083--related-opportunities-from-an-unlabeled-word-cover-page-block).

**Steps**

1. On the NOFO edit page, find the field in the **Basic information** table.
2. Select **Edit** in that row.
3. Make the change and save.

<a id="task-deadline-update"></a>

### TASK-DEADLINE-UPDATE — Update the deadline and matching subsection text

**Steps**

1. In **Basic information**, select **Edit** beside **Application deadline**.
2. Enter the new deadline.
3. Review the matching-subsection table, if one appears. Matching rows are
   selected by default; clear any checkbox for text that should not change.
   Imported introductory subsections are included when their text matches.
4. Select **Save application deadline**; its label also indicates selected
   replacements when present.
5. Check the saved deadline and affected subsections, then **Preview PDF**.
   Update differently formatted dates or relative instructions separately.

Matching uses the current deadline's literal text, ignoring case. It does not
interpret dates. Changing the structured field without selected replacements
does not rewrite authored content. Generated introductory deadlines use the
structured field instead.

---

## Checking your work

<a id="task-history-review"></a>

### TASK-HISTORY-REVIEW — Review a NOFO's updates

1. On the NOFO edit page, select **See all updates** beside **Last updated**.
2. Review the latest events. Select **Load More Events** for the next batch.
3. Follow an available comparison link to inspect a subsection's changes.

In the **User** column, an email followed by *(User removed)* is the address
on file when the account was deleted. *User removed* alone means the address
couldn’t be recovered. *User unavailable* means the entry lacks enough
information to identify the user or confirm removal.

An administrator enables the indexed history reader separately after deployment,
backfill and a successful completeness check: in **Django admin → Constance →
Config**, check `DOCUMENT_HISTORY_INDEX_ENABLED` and save. No further deployment
or worker restart is required. Uncheck and save to return to the legacy reader.
Until that cutover, the existing reader can still be slow. With indexed reads,
events use exact timestamp order, then event ID for ties; deleted objects retain
history descriptions but have no live comparison link. Concurrent new edits can
shift offset-based batches. Report a timeout rather than repeatedly reloading.
See [history rollout and limitations](DOCUMENT_HISTORY.md).

<a id="task-preview"></a>

### TASK-PREVIEW — Preview the PDF after making changes

**Steps**

1. On the NOFO edit page, select **Preview PDF**. It opens in a new tab.
2. To download a copy, select **Download PDF**.

When the FY27 PDF Contents layout is enabled, portrait PDFs for NOFOs using
**Before you get started** use two Contents columns by default. The NOFO edit
page shows the current **PDF Contents layout** under **NOFO theme options**. If
longer entries are hard to follow, edit **NOFO theme options**, choose **Single column**
under **PDF Contents layout**, and preview the PDF again. Contents can span
more than one page. The choice does not change HTML or landscape PDFs.

An administrator can turn on **HHS_NOFO_FY27_PDF_CONTENTS_ENABLED** in
**Django admin → Constance → Config** after checking representative exports
with a screen reader and at higher magnification. It is off by default.
Turn it off to return to the prior layout without losing saved choices.

When readability metrics are enabled, a successful **Download PDF** also saves
a PDF-download readability checkpoint, separate from an import, reimport or
manual checkpoint for the same unchanged content. Repeating the same action on
an unchanged measurement does not add another checkpoint. **Preview PDF** and
failed downloads do not save a readability checkpoint. Both successful preview
and download actions record a PDF-generation audit event and use the configured
PDF service. See [TASK-READABILITY-SAVE](#task-readability-save).

<a id="task-readability-save"></a>

### TASK-READABILITY-SAVE — Check readability and keep a snapshot

**Before you start:** readability metrics must be enabled in your environment.
If the panel is absent, this task is unavailable there.

**Steps**

1. On the NOFO edit page, expand **Readability metrics**. Opening it checks the
   current NOFO. If the calculation fails, select **Try again**.
2. Review the results, scope and any **Calculation notes** before interpreting
   the scores.
3. Select **Save these results** to keep a manual checkpoint. Saving checks the
   current NOFO and recalculates if it has changed.
4. Under **Saved snapshots**, expand a checkpoint to see its results. Select
   **See all snapshots** for the full history when that link appears.

If the Word download says the results expired, close and reopen **Readability
metrics** before trying again.

Select **Download metrics as Word**, when available, to keep a separate report
with the NOFO title, opportunity number and a **Document check**. The Word download does not save a
checkpoint.

Import, reimport, manual saving and successful PDF download each save their own
checkpoint once per unchanged measurement. Calculation alone does not save a
manual checkpoint. Historical results remain available after measurement-version
changes; compare version/profile information before treating a score difference
as a content change. Automatic saves are best effort: an import or download can
succeed even if metrics could not be saved. See [readability metrics](readability/READABILITY_METRICS.md).

<a id="task-prepare-clearance"></a>

### TASK-PREPARE-CLEARANCE — Prepare a Word NOFO for HHS and OMB review

**Starting point:** Signed in as a superuser while the [clearance pilot](DOCX_EXPORT.md#prepare-for-clearance-pilot) is on.

One upload gives you a review copy and the clearance readability metrics for
your full NOFO. You don’t need to run the Readability Checker separately.

1. Open **Menu → Clearance**. Review **How we handle your document**
   and follow your agency’s rules for sharing drafts. Choose a finished Word NOFO
   or a GrantSolutions Announcement Module Word export (`.docx`, up to 15 MB).
   You can use a current or earlier template.
2. Select **Prepare for clearance**. Check the opportunity name and number,
   the four metrics, omitted sections, flagged sections and missing language.
   If **Items to review** appears, compare the listed items with your original.
   You can still download the copy. A partial match stays in the
   copy for review when Builder can preserve the full text.
3. Select **Download for Clearance** in production or **View HTML** in dev.
   Check the copy before sharing. Unflagged text isn’t necessarily approved.
   This does not replace the official NOFO Summary Template, send anything
   to reviewers or add a draft to **All NOFOs**.
4. If Word generation fails, close the message and retry the download on
   the results page. After one hour, select **Prepare another NOFO** and
   choose the file again. For import errors, follow the correction steps
   and retry with the corrected file. If Builder cannot preserve your
   program text, check **Basic information** for extra instructions, duplicate
   fields or conflicting values and contact support. Matching fields from
   GrantSolutions appear once in the copy.

If you see **Readability metrics unavailable**, you can still download
the clearance copy. Both workflows include a notice in place of the
metrics table and keep the policy checks. Prepare a new copy later to
retry the calculation, or use Microsoft Word to calculate readability
metrics for the original NOFO.

**Already have a saved NOFO?** If enabled, select **Export Word doc** and
then **Download for Clearance**. This uses your saved revision, not a new upload.

In either workflow, the clearance summary names any subsection kept because
only part of it matched standard language. Review the full text, including
local instructions. The notice alone does not mean the wording changed.

In either workflow, **This NOFO appears to use an earlier template** is a
reminder, not a download restriction. Look for **Template review recommended**
in the clearance summary, even if no sections were flagged. Review changed,
older or missing language and confirm template requirements with your grants
management office. The checks don’t verify every heading, section or its order.

<a id="task-readability-upload"></a>

### TASK-READABILITY-UPLOAD — Check Word or PDF readability without creating a NOFO

**Starting point:** Open the **Readability Checker** at
`/readability-checker/`. The old `/nofos/readability-checker/` link redirects
there. Whether you can upload depends on two operator switches: one opens the
checker to everyone, and the other opens it to signed-in Builder users. If the
page says the checker is unavailable, select **Sign in** in the header and sign in,
then try again. If it's still unavailable, contact the checker operator.

**Steps**

1. Review **Document requirements** and **How we handle your document**.
   Upload only documents you’re authorized to share.
2. Choose one supported text-based HHS NOFO PDF up to 5 MiB or unlocked Word
   `.docx` up to 15 MiB, then
   select **Analyze document**. Legacy `.doc` and macro-enabled formats are not
   supported. For PDFs, keep genuine NOFO identifiers in the first five pages;
   recognition needs two distinct signal types, such as an agency name and an
   opportunity number. Blank templates may not be recognized.
3. Wait for analysis. If an error appears, follow its guidance and submit again.
4. Read **Measurement scope**, reliability information and any **Calculation
   notes**. For Word, **Why “Estimated”?** under Measurement scope explains the
   metric labels. Word conversion may omit text boxes, headers, footers and image text;
   the report lists recognized cover, contents, template instructions and
   Builder metadata it excluded. Other writer notes and unused options may
   still count.
   A Word report without a reliability rating explains the tool's limitation;
   it does not mean a problem was detected in your upload.
5. Select **Download Word**, when available, for a short report with the Tier 2
   clearance metrics, Tier 1 drafting measure, and a **Document check** that
   says whether the tool recognized the upload as a likely HHS NOFO and whether
   it could verify the NOFO template structure. If you are signed in, the
   report also shows the opportunity number and Assistance Listing number
   when the Checker detects them. If you are signed out, the report omits
   both numbers and notes that your document was not saved. GrabzIt
   receives only what appears in the report. You can also select **Copy
   metrics** before leaving the report. Use **Analyze another document** for
   another upload. See [what the Word report includes](DOCX_EXPORT.md#standalone-checker-report-content).

If the Word download says the results expired, select **Analyze another document**
and upload the file again before downloading.


Profiles are selected automatically; there is no profile setting to choose.
Check the report's **Measurement version** when comparing results. Version 0.7.0
changes passive treatment of “as defined by” modifiers; use the same version and
format to compare content revisions.

This upload does not create a NOFO. Ordinary unsaved reports have no retained history; authorized reviewers can explicitly save Word comparisons as described in [TASK-WORD-COMPARISON](#task-word-comparison). When usage recording
is enabled, **How we handle your document** explains that content-free usage/error
records include the attempted file category (PDF, DOCX or unknown) and are kept
without automatic expiration by default; they exclude your
identity, filename, document text and scores. Remove template
instructions and unused options from the copy you upload when they should not
count. Keep instructions applicants need. An in-progress draft can be checked
before publication design, but favorable scores do not establish publication
readiness. Compare drafts with the same content scope.
Word, PDF and saved-Builder scores can differ; use the same format and
analysis method when tracking revisions. Signed-in and signed-out uploads
support the same formats and limits. Saving Word comparisons requires being
signed in and the separate comparison permission.
See [signed-in Readability Checker access](readability/AUTHENTICATED_PDF_READABILITY_PILOT.md).

---

Preview and download require the configured PDF service. The controls are
disabled when the app is accessed through localhost; the local walkthrough
did not generate or verify PDFs.

### TASK-DESIGN-HANDOFF — Import a reviewed design file

An administrator must enable design settings import and grant you the design handoff permission.
Keep the [design settings](design-pilot/DESIGN_HANDOFF.md) with the exact Word
file used for export. If the agent supplied a corrected copy, use that copy.
Otherwise use the original. Review without resaving the file.

1. Open **Import NOFO**.
2. Under **Select NOFO file**, choose the matching Word file. Under
   **Design settings (optional)**, choose the Builder JSON.
3. Select **Import**. The editable draft opens in your current Builder group.
   Check the title and opportunity number in the editor. This import goes
   straight to the draft instead of asking you to confirm them on separate
   screens. When available, the opportunity number fills **Short name** once.
   You can change the short name without changing the public title or number.
   Review import warnings against Word, resolve **Before publishing**
   items and check the final PDF where configured. Nothing is published.

If Builder can't match the files, no draft is created. Check that the Word file
and JSON came from the same run and neither was resaved. If necessary,
rerun the design using the receiving release shown in the error details.
If the builds match, check the Word import options and group defaults.
To import without the design, choose only the Word file.

<a id="design-post-import-review"></a>

### Review the imported design before publication

1. **Compare with Word.** Use the matching source and handoff notes. Check
   heading order, nested requirements, table headers, notes and reporting
   marks. Resolve unclear relationships with the writer before reassigning
   an outcome or changing a requirement.
2. **Finish subsection edits.** Correct confirmed formatting issues in the
   editable draft. Check similar subsections for the same problem. After
   heading changes, use [Check links](#task-link-fix-broken) and follow
   links from the checklist to the intended instructions.
3. **Preview the current PDF** where configured. Check Contents, step openers,
   table continuations, scoring rows and notes. If only HTML is available,
   record which [PDF checks](#task-preview) remain.
4. **Adjust page flow last.** [Add](#task-pagebreak-add) or
   [remove](#task-pagebreak-remove) a subsection break only where it helps.
   Save, preview again and check later pages for new gaps or splits. Repeat
   after further edits. See [when to adjust page breaks](DESIGN_STANDARDS.md#when-to-adjust-page-breaks).

<a id="synthetic-local-design-pilot"></a>

<a id="local-design-pilot"></a>

## AI-assisted NOFO design

Run the agent in an approved, isolated local workspace. It returns design
settings and, when needed, a verified Word copy. You choose when to
[import both files into NOFO Builder](#task-design-handoff--import-a-reviewed-design-file).
You can skip local acceptance. Review the editable draft and final PDF in Builder.
See [local host setup and limitations](design-pilot/DESIGN_PILOT_LOCAL_HOST.md).

### TASK-DESIGN-PILOT-FROM-WORD: Ask an agent to design a Word document

In an up-to-date Builder checkout with development dependencies installed,
open Codex or Claude Code, attach a permitted Word document (up to 15 MiB), and ask:
**“Design my NOFO.”** You can add layout preferences, but don't need to start
with any. Use the [practice file](../nofos/nofos/fixtures/design_pilot/full_fy27_review.docx)
for a first try.

Without a brief, the agent reviews the document before choosing changes.
It can return unchanged settings if it finds no clear improvement.
With [offline print review](design-pilot/DESIGN_PILOT_LOCAL_HOST.md#optional-offline-print-proof)
configured, the agent can check local pagination before and after edits.
Otherwise it continues with HTML. Always review the final PDF in Builder.
The agent can restore clear formatting in a separate Word copy and check
that the changes survive a fresh import. The [Word review](QUALITY_REVIEW_AND_TRIAGE.md#word-formatting-and-readiness)
includes spacing, headings, links, captions, checklists and contacts. The
agent can link a plain email address to itself. It skips issues already
resolved in the import and groups repeated concerns in the handoff.
If only harmless formatting differences remain, use the original Word
file with the settings. The agent leaves editorial decisions
such as missing text, link destinations and pending revisions to you.
Review the change summary and
any questions about wording or conflicting values. Keep the matching
Word file with the settings. Ask for “settings only” to skip Word edits.
If blocked, the agent reports why and can leave a local preview.
That preview is not a file you can import.
[Import both files as an editable draft](#task-design-handoff--import-a-reviewed-design-file)
in a Builder with design settings enabled. Nothing is uploaded by the
agent. You can also open the optional local HTML preview and use the local
login note if asked to sign in. The preview ends when the local server stops;
the exported file stays where it was saved. The preview is not a PDF proof.
See [chat-first setup and limitations](design-pilot/DESIGN_PILOT_LOCAL_HOST.md#start-from-word-in-codex-or-claude-code).

<a id="task-design-pilot-import"></a>

### TASK-DESIGN-PILOT-IMPORT: Import a Word document for design

**Starting point:** `/design-pilot/` on the separately configured localhost
instance. The profile must be started with a private scratch database and no
provider credentials. Sign in with its local account.
This route is unavailable under normal settings. Use only documents permitted
for this workspace and any connected agent client.

**Steps**

1. Under **NOFO Word document**, choose one `.docx` file,
   no larger than 15 MiB.
2. Select **Import candidate**.
3. If an error appears, follow its guidance, choose the corrected file and
   submit again. A retry of the same source checks the existing candidate’s
   integrity and reopens it if valid. If invalid, the upload shows recovery
   guidance without replacing the candidate.
4. On **Review design candidate**, check the source name, conversion
   warnings and saved design-change count.

New candidates use the ordinary Word import rules for content and headings,
including Builder's automatic text and spacing in Steps 1 and 3. They inherit
standard page breaks before **Eligibility** and **Program description** in Step 1
and **Application checklist** in Step 5 when those headings are present.
These defaults do not count as saved design changes. Retrying an existing
candidate does not apply new import defaults to it. The local candidate keeps
its text cover.

<a id="task-design-pilot-review"></a>

### TASK-DESIGN-PILOT-REVIEW: Change presentation and optionally view HTML

**Starting point:** **Review design candidate** after the local import.

**Steps**

1. To change the theme, select **Theme**, enter **Reason for this change** and
   select **Save theme**. Choices follow your current group permissions and
   the candidate's design restrictions, not the OpDiv named in the upload.
   A permitted current legacy theme can be retained, but cannot be selected
   again after changing away from it.
2. To change table widths, choose **Standard** or **Full width** for the
   relevant section, enter a reason and select that section's **Save table width**.
   This applies to every table in that section, not one table.
3. Confirm the saved setting and **Saved design changes** count. Saving an
   unchanged setting does not add a change.
4. Optionally select **View current HTML (opens a new tab)**. It uses Builder's
   existing templates but does not verify PDF pagination. External links are
   inactive in this preview; stored source content remains unchanged.
5. If **Request not saved** appears, use **Return to current candidate**,
   review its latest state and enter the intended change again. An old HTML
   link must also be reopened from the current candidate.

If a local agent applies a [previewed presentation proposal](design-pilot/DESIGN_CANDIDATE_INTERFACE.md#preview-and-apply-a-batch),
reopen this page and review the latest saved changes and HTML. The agent's
preview does not count as your review or acceptance.

When a **Section table border** appears, check the rule and the target table
in current HTML. If you don't want the rule, select **Remove section table
border** and reopen current HTML. Removing the rule restores the original
styles and requires a new review if the previous design was accepted.
If the design has a bundled cover image, return to a text-only cover before
downloading the settings. The settings file does not carry cover images.

When a **Layout stylesheet** appears, check the rules and the rendered result
in current HTML. Select **Remove layout stylesheet** to restore the default
styles if it is not wanted, then review the new revision. Design downloads
carry the structured rules and Builder rebuilds the stylesheet when importing.

To record local acceptance (optional for import), compare the Word file used
for this candidate with **Imported content for review** and **Saved metadata**.
Record the two completed comparisons
under **Findings and next steps**. These are records of checks you performed,
not acknowledgments of missing evidence. Correct failed checks in the source
and reimport; acknowledge only nonblocking warnings after reviewing them.
When the page says **Ready for acceptance**, select **Accept design as complete**.
The page shows who accepted the current version and when. If a design edit
or changed checks invalidate it, review the current version, record the two
comparisons again, and accept again.
Opening HTML or generating a PDF is not required.

You can select **Download design settings** without accepting. If someone has changed
the candidate, reopen its current review page first. Keep this download with
the exact Word file used for this candidate. Downloading does not approve,
transfer, or publish the design.

If the error says the candidate's content changed outside the local design workflow, ask the
developer running it to follow [targeted recovery](design-pilot/DESIGN_PILOT_LOCAL_HOST.md#recover-a-candidate-after-an-outside-content-edit).
Returning to the candidate or uploading the same file will not repair it. The
developer must remove the affected candidate and its associated NOFO before you
upload the same Word file again. This removes that candidate's saved changes.

To reject an unaccepted draft, choose **Discard unaccepted candidate**.
**Cancel and keep candidate** returns without making changes.
**Discard this candidate** removes the local draft and its saved source copy.
Your original Word file is not deleted. Accepted or sealed designs do not offer
this action. If a discard fails, return to review before retrying.

**PDF unavailable** is expected. Acceptance is local and does not transfer or
publish anything. Per-notice cover uploads and production transfer are not part
of this workflow.
The human
login is not an agent credential. Do not use ordinary editor tasks to bypass the
local profile's restrictions. Stopping the server does not erase the scratch
database or the source documents it contains.

<a id="task-design-pilot-access"></a>

### TASK-DESIGN-PILOT-ACCESS: Manage access to one design candidate

**Starting point:** **Review design candidate** on the isolated local workspace,
signed in as that candidate's owner. This action
does not configure or start an agent runtime.

**Steps**

1. Under **Candidate-only agent access**, select **Create agent access** (or
   **Create or replace agent access** when a key is already active).
2. On **Candidate access created**, copy the key only into the approved local
   client. Keep it out of screenshots, URLs, chats, issues and logs. Do not share
   your Builder cookie or give the client broad host/database access.
3. Select **Return to current candidate**. The key is not shown there again;
   the page shows **Active**, the latest expiry and request count instead.
4. To stop access early, select **Revoke agent access** on that candidate.
5. For a lost key, select **Create or replace agent access**. After **Expired**
   or **Request limit reached** appears, select **Create new agent access** to
   reconnect the client. Creating access immediately invalidates the previous key.

The status updates when you load or refresh the review page. **No active access**
means no key has been issued, or access was revoked. **Revoke agent access** is
disabled when access is no longer active. The server enforces expiry and request
limits on every client request even while an older review page remains open.

Access ends after 20 minutes or 100 admitted requests. The client can read this
candidate and request the presentation changes listed in its capabilities. It cannot accept, transfer,
publish or discard a design. See the [interface protocol and limits](design-pilot/DESIGN_CANDIDATE_INTERFACE.md).

<a id="task-design-pilot-findings"></a>

### TASK-DESIGN-PILOT-FINDINGS: Review findings on a design candidate

**Starting point:** **Review design candidate** in the isolated local workspace,
signed in as the candidate owner. Reviewing a finding is not acceptance,
rejection or deletion.

**Steps**

1. Read the **Ready for review** alert and its counts.
   Import processing is complete, but this is not a production NOFO or acceptance.
2. Read each finding's evidence and next step. **Review affected section**
   opens the relevant read-only imported text. The retained Word conversion
   output is also available below the sections. Converted-content comparisons
   are bounded observations, not proof of Word fidelity. Unmatched elements may
   reflect documented import/render changes; reconcile them rather than assume
   they are defects. See [fidelity evidence limits](design-pilot/DESIGN_FIDELITY_EVIDENCE.md).
3. For a nonblocking **Word conversion** warning only, compare the relevant
   source and enter **Why can this warning be acknowledged?** Then select
   **Acknowledge warning**. Confirm the recorded person, time and reason.
4. For blocking findings, follow their next step. Acknowledgment cannot clear
   them. Correct missing information, wording or structure in the source and
   import a revised copy; never guess the intended value.
5. Use the existing theme/table-width controls for presentation corrections.
   Changes invalidate old review evidence. Optionally select **View current HTML
   (opens a new tab)**; **PDF unavailable** is expected and not a blocker.
6. If **Finding decision not saved** appears, review the refreshed findings.
   An unchanged warning keeps your explanation in its form; submit it again only
   after checking the current candidate. If the warning changed or is no longer
   available, the old explanation appears separately for copying and is not
   automatically reused. If **Request not saved** appears instead, copy your
   explanation from the read-only field, select **Return to current candidate**,
   and review the latest checks before retrying. These unsaved drafts remain
   only in the returned page; copy them before leaving or refreshing if needed.

See [review scope and limits](design-pilot/DESIGN_CANDIDATE_REVIEW.md). A clean diagnostic
report is not complete source/content/asset verification or design acceptance.

## Maintaining this page

Labels on this page come from these files. When you change one, update the
matching task in the same pull request.

| UI area | Source |
| --- | --- |
| Synthetic local candidate upload, changes and HTML review | `nofos/nofos/templates/nofos/design_pilot_*.html`; `nofos/nofos/design_pilot_views.py`; [local profile guide](design-pilot/DESIGN_PILOT_LOCAL_HOST.md) |
| NOFO edit page, section tables, warning tabs | `nofos/nofos/templates/nofos/nofo_edit.html` |
| **NOFO actions** menu | `get_nofo_action_links()` in `nofos/nofos/nofo.py` |
| Subsection edit page, conflict recovery, **Other actions** | `nofos/nofos/templates/nofos/subsection_edit.html`; `NofoSubsectionEditView` in `nofos/nofos/views.py` |
| Word import, name/number confirmation, review warnings | `nofos/nofos/templates/nofos/nofo_import*.html`; `nofos/nofos/templates/nofos/includes/word_import_review.html` |
| Blocking import errors and retry/support labels | `nofos/bloom_nofos/templates/import_error.html`; `nofos/bloom_nofos/import_errors.py` |
| Editable introductory content and restrictions | `nofos/nofos/templates/nofos/nofo_edit.html`; `SubsectionEditForm` in `nofos/nofos/forms.py`; `documentation/EDITABLE_INTRODUCTION.md` |
| Deadline matching/replacement | `nofos/nofos/templates/nofos/nofo_edit_application_deadline.html`; `NofoEditApplicationDeadlineView` in `nofos/nofos/views.py` |
| Readability panel and saved checkpoints | `nofos/nofos/templates/nofos/includes/readability_metrics_panel.html`; `nofos/nofos/templates/nofos/includes/readability_saved_snapshots.html`; `documentation/readability/READABILITY_METRICS.md` |
| Standalone Word/PDF upload and report | `nofos/bloom_nofos/templates/pdf_readability.html`; `documentation/readability/AUTHENTICATED_PDF_READABILITY_PILOT.md` |
| Delete confirmation | `nofos/nofos/templates/nofos/subsection_confirm_delete.html` |
| **Configure section** page | `nofos/nofos/templates/nofos/section_detail.html` |
| **Preview PDF** / **Download PDF** | `nofos/bloom_nofos/templates/includes/print_button.html` |
| Table size rules | `add_class_to_table()` in `nofos/nofos/templatetags/utils/__init__.py` |
| Merged-cell tables kept as HTML | `convert_table()` in `nofos/nofos/nofo_markdown.py` |
| Find & Replace, Remove Page Breaks, Theme options | `nofo_find_replace.html`, `nofo_remove_page_breaks.html`, `nofo_edit_theme_options.html` |


<a id="task-word-comparison"></a>

### TASK-WORD-COMPARISON — Compare passive sentence percentages

**Before you start:** an operator must enable comparisons and grant you
**Can save passive sentence comparisons**. Sign in before uploading: the
comparison entry appears only for signed-in users with that permission.

1. Complete [TASK-READABILITY-UPLOAD](#task-readability-upload) with a Word file.
2. On the report, enter **Microsoft Word for Windows passive sentences (%)** for
   that same whole-document copy. Type the percentage or use the number field’s
   increment/decrement controls. Enter zero if its displayed percentage is zero.
3. Select **Save comparison** within 30 minutes. This retains the Readability Checker
   result and entered percentage without refreshing the report. The button shows
   **Saving…**, then the entry controls are replaced by a slim **Comparison saved**
   message showing the saved percentage. Focus moves to that confirmation;
   the field, label, helper text, button and expiry notice are removed.
   There is no next entry page and nothing is saved while typing.
   If a red field error appears, correct the percentage and select **Save
   comparison** again. If the connection fails, retry; the same report will not
   be saved twice. With JavaScript unavailable, the form instead reloads the
   report and shows the existing larger success alert.
4. Metrics viewers can always open **Passive sentence comparisons** from the
   Readability Checker usage page, even when new submissions are disabled. Saved
   results remain visible; an empty page says no comparisons have been saved yet.
   After saving, they can also follow **View passive sentence comparisons**. The table is
   newest first. Expand **View details** in **Calculation version** for profile and
   input-processing identities. Use **View chart data** for exact plotted values.
   **Back to Readability Checker usage** returns to the usage page.

The trend plots Readability Checker minus Microsoft Word for Windows in percentage
points by save date; positive values mean the Readability Checker percentage is
higher. Different documents and calculation versions can affect the trend.
There is no correction or investigation workflow in this MVP; analyze and save a
new run for a new comparison. See the [operator guide](readability/WORD_COMPARISONS.md)
for permissions, retention, deletion and deferred enhancements.
