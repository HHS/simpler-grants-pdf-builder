# NOFO Import Rules Reference

This document catalogs every automatic content rule the NOFO Builder applies when a `.docx` or HTML file is imported (new import, reimport/overwrite, and Composer import all share this pipeline). Each rule is an implicit "if this pattern is found, then the content is changed like this" — heading/list/table repair, footnote-to-endnote conversion, link cleanup, metadata guessing, and so on.

**⚠️ Maintenance requirement:** If your PR adds, removes, or changes behavior in any of the source files below, update the matching rule entry in this document in the same PR (add a new `IMPORT-NNN` entry, edit an existing one, or mark one `status: removed` — never delete an entry outright, so the numbering and history stay stable). See [DEPLOYMENT.md § Updating Import Rules](../DEPLOYMENT.md#updating-import-rules) for the enforced contribution policy.

**Not to be confused with import error *codes*.** The `IMPORT-NNN` IDs here are numbered rule identifiers for content transformations. The `IMPORT-NAME` strings a user sees when an import is blocked (`IMPORT-NO-SECTIONS`, `IMPORT-OPDIV-BLANK`, and so on) are a separate namespace, catalogued in [`IMPORT_ERROR_CODES.md`](IMPORT_ERROR_CODES.md). A rule here can be the *reason* an error code fires; they are not the same registry.

**Source files covered by this document:**
- `nofos/nofos/resumed_lists.py` — decimal list repair for recurring supporting blocks
- `nofos/nofos/typed_bullets.py` — literal bullet group repair during import
- `nofos/nofos/content_processing.py` — framework-independent normalization, section parsing and shared source recognition; existing helpers are reexported by `nofo.py`.
- `nofos/nofos/document_processing.py` — application error translation and DEBUG capture adapter; see [DOCUMENT_PROCESSING.md](DOCUMENT_PROCESSING.md).
- `nofos/nofos/nofo.py` — Word conversion, metadata defaults, persistence and workflow; compatibility entry points forward content processing to the shared core
- `nofos/nofos/utils.py` — `style_map_manager`, the Mammoth DOCX→HTML style-name map
- `nofos/nofos/import_transforms.py` — pre-Mammoth DOCX document transform (`transform_word_document`)
- `nofos/nofos/word_lists.py` — conversion-copy native Word numbering capture and semantic list reconstruction
- `nofos/nofos/nofo_markdown.py` — `NofoMarkdownConverter`, the HTML→Markdown conversion rules
- `nofos/nofos/policy_language.py` — policy-language status detection (feature-flagged)
- `nofos/nofos/pdf_metadata.py` — PDF metadata placeholder normalization
- `nofos/nofos/endnotes.py` — native note repair and bracketed manual endnote detection/linking
- `nofos/nofos/word_endnotes.py` — conversion-copy preservation of explicit Word note cross-references
- `nofos/composer/models.py` — `extract_variables` (Composer-only)

**Format note for automated/AI readers:** Each rule has a stable ID (`IMPORT-NNN`) that never changes or gets reused, even if a rule is later removed (mark it `status: removed` instead). Every rule uses the same five fields in the same order — **Type**, **Trigger**, **Action**, **Source**, **Status** — so a rule's meaning can be extracted reliably without parsing prose. The index table below is a complete, compact summary of every rule; the sections after it give full detail. If you are an AI agent editing import-pipeline code, treat this file as the authoritative rule registry: check it before changing behavior, and update it as part of the same change.

---

## Investigating Word formatting differences

During [Word structure review](QUALITY_REVIEW_AND_TRIAGE.md#word-structure-checks),
compare the original Word structure, imported content and rendered result.
These are checks on existing behavior. They do not authorize additional
automatic transformations.

- **Flat lists (IMPORT-066, IMPORT-020, IMPORT-021).** Distinct numbering
  instances can both resolve to level zero even when their markers and
  indents differ. Check the actual parent and child relationships after
  import. Capture a synthetic example with both an intended sublist and
  unrelated peer bullets before changing the grouping rule.
- **Writer instructions (IMPORT-039, IMPORT-058).** Distinguish a single-cell
  instruction table from a shaded shape or a multi-row table. Record which
  survived in the applicant output. Include adjacent applicant text in any
  reproduction so a cleanup cannot silently remove it.
- **Table cells (IMPORT-022, IMPORT-027, IMPORT-054).** Check the header row,
  spans and points column separately from paragraph retention. Follow two
  or more Word paragraphs in one cell through conversion, stored Markdown
  and HTML. Report the first stage where the boundary disappears, or mark
  it unknown. Check for joined sentences even when all words survived.
- **Indented rows (IMPORT-001).** The checkbox rule covers application
  checklist children. A scoring subtotal does not trigger that rule.
  Record lost indentation separately from a request for new grouping behavior.

## Rule Types

Every rule is tagged with a **Type**, classifying *why* it exists rather than *what it touches* (the section headings below group by subject matter instead — tables, links, footnotes, etc.). This is a judgment call in a few spots — flagged inline where it applies — so treat it as a useful filter, not a strict taxonomy:

- **repair** — fixing malformed or incorrectly-encoded source markup so it matches what it should have been (Word/Google-export artifacts, broken links, empty tags, split paragraphs).
- **conversion** — deliberately choosing or changing a representation for the app's own needs, where the source wasn't "wrong," just different (Word style names → semantic HTML, footnote/endnote formatting decisions, callout-box detection).
- **removal** — content is deleted outright, not reattached or reused elsewhere.
- **extraction** — a value or block of content is pulled out of the document (or derived from surrounding context) and used to populate a separate field, or reattached to a different part of the document structure.
- **validation** — the rule doesn't transform content; it blocks import with an error, or picks a structural default when the source is ambiguous.
- **tagging** — non-visual classification metadata is attached to already-imported content; the content itself is untouched.

A few rules sit right on the boundary between two types — most notably **IMPORT-022** (table-header promotion), which could be read as repair *or* conversion depending on whether you consider Word's flat first row "wrong" in the first place. Those are called out with a parenthetical in their own entry rather than forced into one bucket without comment.

---

## Index

| ID | Type | Category | Summary | Source |
|----|------|----------|---------|--------|
| IMPORT-001 | conversion | DOCX Conversion | Checkbox-row indent detection → "Application Checklist Child" style | `import_transforms.py` |
| IMPORT-066 | conversion | DOCX Conversion | Native Word numbering → source-typed semantic list trees before Markdown storage | `word_lists.py`, `nofo.py` |
| IMPORT-060 | removal | DOCX Conversion | Builder Word import omits only the original body's first Title-styled paragraph | `import_transforms.py`, `nofo.py`, `views.py` |
| IMPORT-002 | conversion | DOCX Conversion | Word heading *character* styles → real `h2`-`h6` | `utils.py` |
| IMPORT-003 | conversion | DOCX Conversion | Word `heading 7`/`heading 8` paragraph styles → synthetic H7/H8 divs | `utils.py` |
| IMPORT-004 | repair | DOCX Conversion | Mis-styled Word bullet/numbered paragraph styles → real nested `ul`/`ol` | `utils.py` |
| IMPORT-005 | conversion | DOCX Conversion | Word emphasis styles, including `Strong1` with explicit overrides → bold | `utils.py`, `import_transforms.py` |
| IMPORT-069 | repair | Emphasis | Redundant nested `<strong>`/`<b>` → one pair of Markdown bold markers | `nofo_markdown.py` |
| IMPORT-006 | conversion | DOCX Conversion | `Placeholder Text` style → visible flagged span | `utils.py` |
| IMPORT-007 | repair | DOCX Conversion | ~30 cosmetic/noise Word styles → suppressed or flattened to plain tags | `utils.py` |
| IMPORT-008 | repair | Text Normalization | Non-breaking space / checkbox glyph variants → unified characters | `nofo.py` |
| IMPORT-009 | repair | Text Normalization | Hardcoded broken grants.gov/cdc.gov URLs → working URLs | `nofo.py` |
| IMPORT-010 | repair | Text Normalization | Metadata field values → NFKC-normalized, control chars stripped, whitespace collapsed | `nofo.py` |
| IMPORT-011 | validation | Heading Structure | `h2` before first `h1` → import blocked with actionable error | `nofo.py` |
| IMPORT-012 | validation | Heading Structure | No `h1` present → section level defaults to `h2` | `nofo.py` |
| IMPORT-071 | removal | Heading Structure | Empty trailing Appendix/Endnotes/Footnotes H1/H2 placeholders → omitted before hierarchy validation | `content_processing.py` |
| IMPORT-013 | repair | Heading Structure | Clean headings and move outgoing web links into body paragraphs | `content_processing.py` |
| IMPORT-014 | conversion | Heading Structure | Auto-generate heading IDs; rewrite internal links to match | `nofo.py` |
| IMPORT-086 | conversion | Heading Structure | Keep subsections with their own parent when section titles repeat | `nofo.py` |
| IMPORT-055 | validation | Heading Structure | Report all over-limit section/subsection names before creating sections | `nofo.py` |
| IMPORT-056 | repair | Heading Structure | Expose headings inside ordinary div wrappers; preserve referenced wrapper targets | `nofo.py` |
| IMPORT-015 | conversion | Footnotes/Endnotes | Missing "Endnotes" heading + trailing footnote list detected → heading synthesized | `nofo.py` |
| IMPORT-016 | conversion | Footnotes/Endnotes | Footnote/endnote `<ol>` → preserved as raw HTML through Markdown conversion | `nofo_markdown.py` |
| IMPORT-017 | conversion | Footnotes/Endnotes | Footnote/endnote `<a>` → wrapped in `<sup>`, preserved as raw HTML | `nofo_markdown.py` |
| IMPORT-049 | conversion | Footnotes/Endnotes | "Footnotes"/"Footnote:"/etc. heading text → canonical "Endnotes" | `nofo.py`, `endnotes.py` |
| IMPORT-050 | conversion | Footnotes/Endnotes | Unambiguous `[N]` reference/citation pairs → forward/return links | `nofo.py`, `endnotes.py` |
| IMPORT-051 | conversion | Footnotes/Endnotes | Manually-linked endnote lists/links → preserved as raw HTML | `nofo_markdown.py` |
| IMPORT-076 | conversion | Footnotes/Endnotes | Explicit Word NOTEREF fields → native citation links | `word_endnotes.py`, `nofo.py` |
| IMPORT-072 | repair | Footnotes/Endnotes | Repeated explicit native links → unique reference IDs and individual return links | `endnotes.py`, `nofo.py` |
| IMPORT-073 | extraction | Footnotes/Endnotes | Standalone title inside first native note → synthesized Endnotes heading | `nofo.py` |
| IMPORT-053 | repair | Footnotes/Endnotes | Duplicated Word custom note mark beside native link → duplicate removed | `nofo.py`, `endnotes.py` |
| IMPORT-068 | repair | Footnotes/Endnotes | Isolated final native-note return-link paragraph → inline backlink after citation | `content_processing.py`, `endnotes.py` |
| IMPORT-064 | conversion | Footnotes/Endnotes | Explicit URL/www/DOI citation text → links inside recognized note targets only | `content_processing.py`, `endnotes.py` |
| IMPORT-084 | repair | Lists | Resumed decimal items with recurring support → one semantic list | `resumed_lists.py` |
| IMPORT-074 | repair | Lists | Literal • / o bullet groups → semantic two-level lists | `typed_bullets.py`, `content_processing.py` |
| IMPORT-018 | repair | Lists | Adjacent same-class lists merged; differing-class lists nested | `nofo.py` |
| IMPORT-019 | repair | Lists | Redundant `<li>`/`<ul>` wrapper levels unwrapped | `nofo.py` |
| IMPORT-020 | conversion | Lists | `<ol start="N≠1">` or list-in-table-cell → kept as raw HTML in Markdown | `nofo_markdown.py` |
| IMPORT-067 | repair | Tables | Consecutive first-column single-item ordered lists → explicit continuing starts | `content_processing.py` |
| IMPORT-021 | conversion | Lists | Custom fixed-indent bullet/number rendering in Markdown | `nofo_markdown.py` |
| IMPORT-052 | repair | Lists | Canonical ACF required-alignment list groups → continuing numbered lists | `nofo.py` |
| IMPORT-070 | repair | Lists | Recognized plain eligibility organization paragraphs → semantic bullets, with conservative no-ops | `content_processing.py` |
| IMPORT-022 | repair *(see note)* | Tables | First table row's `<td>`s → `<th>`s (assumed header row) | `nofo.py` |
| IMPORT-023 | repair | Tables | Multi-row `<thead>` with no `<tbody>` → rows after the first moved to a new `<tbody>` | `nofo.py` |
| IMPORT-024 | conversion | Tables | Single-cell, single-row table → extracted as a callout-box subsection | `nofo.py` |
| IMPORT-025 | conversion | Tables | Callout title (including a standalone first paragraph under Step 1 Basic information) matching "Key facts"/"Key dates"/"Application due date" → forced to `h4`, canonical casing | `content_processing.py` |
| IMPORT-026 | repair | Tables | `<span>` inside table cells → unwrapped | `nofo.py` |
| IMPORT-081 | conversion | Tables | HRSA expense table → full width with equal columns | `nofo_markdown.py` |
| IMPORT-082 | repair | Tables | FY27 Word Key facts labels → bold colon followed by one space | `nofo.py` |
| IMPORT-027 | conversion | Tables | Any cell with `colspan`/`rowspan` ≠ 1 → whole table kept as raw HTML; header width classes auto-assigned | `nofo_markdown.py` |
| IMPORT-057 | repair | Tables | Caption before the first row does not suppress the Markdown table separator | `nofo_markdown.py` |
| IMPORT-054 | conversion | Tables | "Point value"/"Points" header + short point-value cells → header marked `{: .col--points }` (fit-to-content, no-wrap column) | `nofo_markdown.py` |
| IMPORT-078 | repair | Links | File URLs ending in the displayed email address → mailto links | `content_processing.py` |
| IMPORT-028 | repair | Links | Google Docs tracking-redirect URLs → unwrapped to real destination | `nofo.py` |
| IMPORT-029 | repair | Links | Consecutive same-href links merged; whitespace before punctuation trimmed | `nofo.py` |
| IMPORT-030 | repair | Links | Bookmark/heading/table-heading anchor IDs transferred to surviving parent elements | `nofo.py` |
| IMPORT-031 | repair | Cleanup | Empty inline wrapper tags (`em`/`span`/`strong`/`sup`) unwrapped | `nofo.py` |
| IMPORT-032 | removal | Cleanup | Empty block/list-item tags decomposed (removed) | `nofo.py` |
| IMPORT-033 | repair | Images | Missing `alt` attribute → backfilled `alt=""` + marker, preserved as raw HTML | `nofo.py`, `nofo_markdown.py` |
| IMPORT-034 | repair | Images | Image `alt` text double-newlines → single newline | `nofo.py` |
| IMPORT-035 | conversion | Images | Inline image `src` → rewritten to static NOFO-numbered path | `nofo.py` *(not currently wired into the pipeline)* |
| IMPORT-036 | conversion | Emphasis | CSS classes with `font-weight: 700` (&lt;18pt) → wrapped in `<strong>` | `nofo.py` |
| IMPORT-037 | conversion | Emphasis | Literal text "de minimis" → wrapped in `<em>` | `nofo.py` |
| IMPORT-038 | removal | Content Removal | Recognized introductory heading + bounded source body → consumed; Builder new/legacy names supported | `nofo.py` |
| IMPORT-062 | extraction | Content Removal | Capture Builder introductory family and actual Word destinations before consumption | `introductory_page.py` |
| IMPORT-065 | extraction | Introductory Content | Retain editable introduction for qualifying new Word imports; preserve generated records | `introductory_page.py`, `content_processing.py`, `views.py` |
| IMPORT-063 | removal | Content Removal | Consume recognized Metadata source blocks in Builder's incoming content copy after capture | `nofo.py`, `views.py` |
| IMPORT-039 | extraction | Content Removal | "Instructions for NOFO writers" tables → extracted, reattached to matching subsection | `nofo.py` |
| IMPORT-058 | removal | DOCX Conversion | Verified pale-blue instruction text boxes removed before conversion; other fills preserved for review | `word_instruction_boxes.py` |
| IMPORT-040 | repair | Field Merging | Split label/value paragraphs under "Funding details" → merged into one paragraph | `nofo.py` |
| IMPORT-041 | extraction | Metadata Suggestion | Recognized Metadata heading/field block takes precedence over legacy `Label:` scanning; independent Tagline and assistance-listing behavior retained | `nofo.py` |
| IMPORT-059 | extraction | Metadata Suggestion | Builder's Step 1 → Basic information → Tagline heading/paragraph → optional field, source consumed | `nofo.py`, `views.py` |
| IMPORT-079 | removal | Metadata Suggestion | Builder: leading standalone `Tagline:` paragraph in an untitled Step 1 subsection → removed | `content_processing.py` |
| IMPORT-042 | extraction | Metadata Suggestion | OpDiv / opportunity-number prefix → suggested cover theme | `nofo.py` |
| IMPORT-043 | extraction | Metadata Suggestion | Theme prefix → suggested cover style (text-only vs. medium) | `nofo.py` |
| IMPORT-044 | extraction | Metadata Suggestion | New import defaults and SAMHSA Word import/re-import → "Before you begin" page variant | `nofo.py` |
| IMPORT-045 | extraction | Metadata Suggestion | Opportunity number / title substring → suggested cover image | `nofo.py` |
| IMPORT-083 | extraction | Metadata Suggestion | Word cover-page paragraphs directly below `Opportunity Number:` → related opportunities field | `content_processing.py`, `nofo.py` |
| IMPORT-085 | extraction | Metadata Suggestion | New design imports use the opportunity number as the short name | `import_preparation.py` |
| IMPORT-046 | tagging | Non-Visual Tagging | Subsection body vs. canonical policy-language templates → compliance status tag | `policy_language.py` |
| IMPORT-047 | extraction | Non-Visual Tagging | `{Prompt}` / `{List: label}` syntax → Composer content-guide variables | `composer/models.py` |
| IMPORT-048 | repair | Non-Visual Tagging | PDF metadata field is a whole-field `{placeholder}` → normalized to empty | `pdf_metadata.py` |

| IMPORT-075 | repair | Emphasis | Explicit line breaks inside bold/italic text survive Markdown conversion | `nofo_markdown.py` |
| IMPORT-077 | repair | Emphasis | Unwrap isolated bold on trailing punctuation | `content_processing.py` |
| IMPORT-080 | repair + conversion | Emphasis / Callouts | Paragraph-opening applicant note labels → bold `Note…:`; standalone notes → note callout subsections | `note_paragraphs.py`, `content_processing.py` |

---

## DOCX Conversion & Word Style Mapping

Mammoth converts the uploaded `.docx` to HTML using a style-name map (`style_map_manager` in `utils.py`) plus a pre-conversion document transform (`import_transforms.py`) that runs before Mammoth ever sees the document.

### IMPORT-001 — Checkbox-row indent detection
- **Type:** conversion *(arguably repair — see note below)*
- **Trigger:** Within a Word table, a row's first cell's paragraph starts with a checkbox glyph (`¨`, DEL, `☐`, `◻`) and its indent is deeper than a previously-seen checkbox row's indent (visually nested, but not structurally, since Word doesn't encode this as real nesting).
- **Action:** Relabel that paragraph with the `Application Checklist Child` style, which the style map (below) then maps to `<p class="application-list--left-indent">`.
- **Source:** `import_transforms.py::transform_word_document/_transform_table` (`_first_column_checkbox_paragraph`)
- **Status:** active
- **Note:** classified as conversion because it synthesizes new semantic structure (a style Word never had) from a visual cue, rather than fixing markup that was supposed to already encode that structure — but it's a defensible repair reading too, since the intent was clearly a nested list.

### IMPORT-060 — Leading Word Title paragraph omission
- **Type:** removal
- **Trigger:** During a new NOFO Builder Word import or authorized re-import, the first content element in the original Word body is a paragraph whose direct paragraph style has the name `Title` (case-insensitive) and paragraph type. Body-level section properties do not count as content. Text, filename, font formatting, run character styles and styles merely based on Title do not qualify.
- **Action:** Silently omit that one paragraph from an in-memory conversion copy before Mammoth emits HTML. Do not scan past a blank paragraph, table, drawing-containing paragraph or any other content element. Preserve later Title paragraphs and all surrounding content, metadata, headings, tables, links and package parts. A leading empty Title paragraph qualifies; a paragraph containing a drawing, picture or embedded object is kept conservatively. Never infer record metadata from the omitted text. HTML uploads, existing saved records, view/export behavior, re-import permissions/status checks and rollback remain unchanged. Composer, Compare and direct conversion callers retain their existing behavior unless explicitly opted in.
- **Source:** `import_transforms.py::omit_leading_word_title`; opt-in in `nofo.py::parse_uploaded_file_as_html_string` and Builder's tracked import views in `views.py`
- **Status:** active

### IMPORT-066 — Native Word list semantics
- **Type:** conversion
- **Trigger:** An uploaded Word body/table paragraph resolves to supported native numbering: decimal, lower/upper letter, lower/upper Roman or bullet. Resolve paragraph/style-based numbering, based-on inheritance, unique paragraph-style associations, abstract definitions, numbering instances, level overrides, start overrides and linked numbering styles. Explicit disabled numbering remains disabled. Headings and native checkbox paragraphs in table first columns retain their existing conversion/IMPORT-001 path.
- **Action:** Consecutive bullet items at the same resolved level share one list even when Word changes numbering instance (`numId`); ordinary paragraphs and container boundaries still separate lists. Ordered lists retain their instance/restart boundaries. Capture native identity, level, effective marker and ordinal in a per-upload sidecar; mark only conversion-copy paragraphs with temporary styles so Mammoth still converts their rich content. Reconstruct semantic `ol`/`ul` → `li` trees with explicit ordered types and non-one starts. Normalize nonzero initial source levels without empty parent items. At this stage, keep numbering continuation after unrelated prose as separate lists with explicit starts (see IMPORT-084 for the later recurring-block repair); attach only bounded, explicitly indented continuation paragraphs between items of the same numbering instance. Table/container boundaries are not crossed. Source reconstruction precedes legacy repair and IMPORT-052's deliberate ACF normalization. IMPORT-020 preserves complete trees when Markdown would lose semantics; standalone simple lists retain IMPORT-021. Temporary source attributes/styles never become visible markers or stored metadata.
- **Source:** `word_lists.py::prepare_word_lists`, `WordListPlan.restore_html`; integrated by `nofo.py::parse_uploaded_file_as_html_string`
- **Status:** active for explicit Word conversion through shared Builder, Composer and Compare consumers. Source uploads, note ZIP parts and existing saved records are not rewritten. Unsupported/custom compound marker formats and ambiguous numbering associations retain Mammoth's prior path with a nonblocking, content-free list-review advisory; no guessing from typed numbers or inline prose. Builder shows **Check list numbering** after successful new/re-import, with comparison, subsection-edit/save and PDF-review steps. No blocking import-error code is introduced. See [Word list import and editing](WORD_LIST_IMPORT.md).

### IMPORT-002 — Heading character styles → real headings
- **Type:** conversion
- **Trigger:** A Word *run* (character) style named `Heading 2 Char` through `Heading 6 Char` is applied to text (Word sometimes marks a heading via character style rather than paragraph style).
- **Action:** Emit a real `<h2>`-`<h6>` tag instead of a plain `<span>`.
- **Source:** `utils.py::style_map_manager` (`r[style-name='Heading N Char']` rules)
- **Status:** active

### IMPORT-003 — Synthetic H7/H8 headings
- **Type:** conversion
- **Trigger:** Paragraph style `heading 7` or `heading 8` (the app has no native support past `h6`).
- **Action:** `heading 7` → `<div role="heading" aria-level="7">` (recognized elsewhere as `is_h7()`); `heading 8` → `<div class="heading-8">`.
- **Source:** `utils.py::style_map_manager`; consumed by `content_processing.py::is_h7`
- **Status:** active

### IMPORT-004 — Mis-styled bullet/numbered paragraphs → real lists
- **Type:** repair
- **Trigger:** Paragraph styles `Bullet`, `Bullet Level 1`, `List Bullet1`, `Bullet 2`, `Bullet 2 Calibri`, `Bullet 3`, or Mammoth's built-in `p:unordered-list(1-6)` / `p:ordered-list(1-6)` detectors — all cases where Word's list is a flat paragraph style, not real nesting.
- **Action:** Emit properly nested `<ul>`/`<ol>` &gt; `<li>` structures at the correct depth.
- **Source:** `utils.py::style_map_manager`
- **Status:** active

### IMPORT-005 — Emphasis-signaling styles → `<strong>`
- **Type:** conversion
- **Trigger:** Styles `Style Bold`, `Subtle Emphasis`, `Emphasis A`, `Subhead2`, `Intense Reference`, or a Word character style whose exact name is `Strong1` (the style ID may differ). `Strong1` was observed in a GrantSolutions Announcement Module Word export supplied with issue [#1180](https://github.com/HHS/simpler-grants-pdf-builder/issues/1180); that document defines it as bold only. This identifies the observed source, not a guarantee that every Announcement Module export uses the style or an explanation of how the module applies it.
- **Action:** Existing emphasis mappings wrap text in `<strong>` with a style-specific class (e.g. `strong.style-bold`, `strong.subhead`). For `Strong1`, materialize bold only where the run has no explicit bold setting, in an in-memory DOCX conversion copy before Mammoth loses the distinction between absent and disabled bold. Preserve explicit bold on/off (`0`, `false`, `off`) and separately applied italics. Remove only the resolved `Strong1` run-style reference to prevent duplicate wrappers; preserve unrelated formatting, styles, text and the original upload. Apply to main-body/table runs and native footnote/endnote runs through the shared Word conversion used by import/reimport across OpDivs and Composer. No change to existing stored content, HTML upload parsing, or formatting boundaries inside words.
- **Source:** `utils.py::style_map_manager`; `import_transforms.py::normalize_strong1_runs`, invoked by `nofo.py::parse_uploaded_file_as_html_string`
- **Safety boundary:** `Strong1` must directly define only enabled bold (`w:b`, absent value or `1`/`true`/`on`). Word UI metadata is allowed, but inherited/linked styles, additional formatting, disabled bold and unknown style children do not qualify. Leave those definitions and run references untouched on the existing Mammoth conversion/warning path, including existing strict-mode behavior. This is a bounded compatibility rule, not a general Word style resolver; unsupported formatting may still be omitted by Mammoth and needs comparison with Word.
- **Status:** active

### IMPORT-069 — Redundant bold wrappers
- **Type:** repair
- **Trigger:** HTML-to-Markdown conversion encounters a `<strong>` or `<b>` inside another `<strong>` or `<b>`.
- **Action:** Emit bold delimiters only for the outer bold element. This avoids `****text****` rendering as unintended bold/italic with literal asterisks. Preserve text, intentionally nested italics and literal asterisks, including table-header footnote markers. Applies to the shared import Markdown converter; does not rewrite saved Markdown or expand formatting to adjacent unformatted characters.
- **Source:** `nofo_markdown.py::NofoMarkdownConverter.convert_strong/convert_b`
- **Status:** active

### IMPORT-006 — Placeholder text flagged visibly
- **Type:** conversion
- **Trigger:** Style `Placeholder Text` (Word content-control placeholder).
- **Action:** Emit `<span class="placeholder-text">` — kept visible intentionally, as a signal that placeholder text was left in a real document rather than replaced.
- **Source:** `utils.py::style_map_manager`
- **Status:** active

### IMPORT-007 — Cosmetic/noise style suppression
- **Type:** repair
- **Trigger:** ~30 Word run/paragraph styles that are purely cosmetic Word artifacts (e.g. `normaltextrun`, `eop`, `findhit`, `cf01`/`cf11`/`cf21`, `Default`, `contentcontrolboundarysink`, `Body Text Char`, `Table`, `Table Paragraph`, `Normal (Web)`, `No Spacing`, and several `Bulletlevel2`/`customXmlDelRange`/`FootnoteReference`/`ListParagraph`/`v:`/`w:`/`office-word:` prefixes ignored from strict-mode warnings entirely).
- **Action:** Flattened to plain `<span>`/`<p>` (no semantic change) or fully suppressed from the `WORD_IMPORT_STRICT_MODE` warning list — each has a code comment recording why it's safe to ignore. The local design workspace can read the remaining messages through its existing candidate warnings; suppression, ordinary import counts, and strict-mode rejection are unchanged.
- **Source:** `utils.py::style_map_manager` (styles_to_ignore list + the bulk of `add_style` calls)
- **Status:** active

---

## Text & Character Normalization

### IMPORT-008 — Non-breaking space / checkbox glyph unification
- **Type:** repair
- **Trigger:** Raw file content contains `\xa0` or `&nbsp;` (both non-breaking spaces), or the checkbox glyph variants U+2610 (☐), U+00A8 (¨), or U+007F (DEL).
- **Action:** Non-breaking spaces → regular space. Checkbox variants → unified to U+25FB (◻).
- **Source:** `content_processing.py::replace_chars`
- **Status:** active

### IMPORT-009 — Hardcoded broken-link fix
- **Type:** repair
- **Trigger:** Raw content contains one of 3 hardcoded known-broken URLs (`grants.gov/web/grants/search-grants.html`, `grants.gov/web/grants/forms/sf-424-family.html`, `cdc.gov/grants/dictionary/index.html`) — noted as broken because they don't redirect but return HTTP 200.
- **Action:** String-replaced with the correct current URL.
- **Source:** `content_processing.py::replace_links`
- **Status:** active

### IMPORT-010 — Metadata value sanitization
- **Type:** repair
- **Trigger:** Any metadata field value extracted during import (opportunity number, deadline, title, etc.).
- **Action:** Unicode NFKC-normalize, strip all Unicode "control/format/invisible" category characters (including zero-width spaces), collapse whitespace, and trim.
- **Source:** `content_processing.py::sanitize_imported_text`
- **Status:** active

### IMPORT-085 — Short name for new design imports
- **Type:** extraction
- **Trigger:** A local design candidate or a new draft created from Word with matching design settings.
- **Action:** Copy the imported opportunity number to Short name once, leaving the public title unchanged. If the number is empty or is the fallback `NOFO #999`, the local candidate keeps its generic label and the receiving draft keeps a blank short name. Word-only imports, re-imports and subsequent edits are unchanged.
- **Source:** `import_preparation.py::create_imported_nofo`
- **Status:** active

### IMPORT-083 — Related opportunities from an unlabeled Word cover-page block
- **Type:** extraction
- **Trigger:** On a Word import or re-import, one or more nonempty, unlabeled paragraph elements immediately follow the paragraph beginning `Opportunity Number:`.
- **Action:** Store those paragraphs as newline-separated source text in the optional Related opportunity numbers field. Preserve an explicit Word soft line break inside a captured paragraph as a newline as well. The rule stops at a blank paragraph, non-paragraph element, or the next `Label:`-style metadata paragraph. It does not parse opportunity numbers or titles, infer relationships, or inspect a later document section. New records expose the optional field even when this pattern is absent; existing records remain hidden unless a matching Word re-import extracts a value.
- **Source:** `content_processing.py::suggest_nofo_related_opportunities`, called by `nofo.py::suggest_all_nofo_fields`
- **Status:** active

---

## Heading Structure

### IMPORT-011 — Ambiguous heading hierarchy blocks import
- **Type:** validation
- **Trigger:** Document contains an `h2` before its first `h1`.
- **Action:** Import is blocked with a `ValidationError` naming the offending headings, rather than silently picking a heading level and discarding earlier content. The user sees error code `IMPORT-AMBIGUOUS-HEADINGS`.
- **Source:** `content_processing.py::resolve_section_heading_level`; application adapters retain the existing Django validation error and detail fields
- **Guidance:** Only a single final H1 following at least two eligible H2 headings gets a likely Word fix naming the H1 and suggesting Heading 2, conditional on those headings being peer main sections. Blank and table-contained headings do not count. Other ambiguous structures retain neutral guidance; valid leading-H1 hierarchies are unchanged. This is advice only, not an automatic repair.
- **Status:** active

### IMPORT-012 — Default section level
- **Type:** validation
- **Trigger:** Document has no `h1` at all.
- **Action:** Section-level heading defaults to `h2`.
- **Source:** `content_processing.py::resolve_section_heading_level`; application adapters retain the existing Django validation error and detail fields
- **Status:** active

### IMPORT-071 — Empty optional headings at the document tail
- **Type:** removal
- **Trigger:** A trailing run of H1/H2 headings whose complete text is `Appendix`, `Endnotes`, or `Footnotes`, ignoring case, surrounding whitespace, and one optional trailing colon. Only whitespace, comments, ordinary role-free div wrappers, and blank paragraphs/inline formatting/line breaks may follow or separate them.
- **Action:** Remove those headings before choosing the section heading level or running generic cleanup. Stop at any other heading or content, including images, tables, lists, rules, or semantic containers, even if textless. Preserve headings and blank elements containing referenced `id`/`name` bookmarks, and referenced div wrappers. Exact matching excludes `Appendix A`, `Appendices`, singular note names, and spaced `End notes`/`Foot notes`. An empty Appendix immediately before populated Endnotes remains outside this narrow trailing-run rule. Actual Word note lists count as content and retain their normal heading synthesis/link handling. For Endnotes and Footnotes, also stop when the body contains a native note reference link, a positive numeric superscript (with or without brackets), or two distinct bracketed numbers below 1000 at sentence or block endings. A single plain bracketed marker is insufficient. Removed placeholders create no sections or subsections; an upload containing only these placeholders still fails the existing no-sections validation.
- **Source:** `content_processing.py::remove_empty_trailing_optional_headings`, called by `process_document_content` before `resolve_section_heading_level`, with reference detection in `endnotes.py::has_note_reference_evidence`
- **Status:** active on incoming Word/HTML through shared Builder, reimport, Composer, and Compare processing. Import leaves existing saved records and the original Word file unchanged. Editors may add Appendix or Endnotes after import using the existing actions.
- **Origin:** HRSA reported an empty, unnecessary Endnotes heading through the NOFO Builder feedback form. The maintainer traced that report to imported optional headings; see [#1207](https://github.com/HHS/simpler-grants-pdf-builder/issues/1207). Announcement Module retaining an unused heading or exposing an unclear setting is a hypothesis, not a verified cause.

### IMPORT-013 — Heading tag cleanup
- **Type:** repair *(the empty-heading case is a removal)*
- **Trigger:** Any heading (`h1`-`h6`) with links, span wrappers, extra whitespace or no text after cleanup.
- **Web links:** Before flattening the heading, place each distinct labeled HTTP(S) destination in a linked paragraph immediately below it, in source order. Skip exact destinations already linked in the body before the next heading. Do not copy fragment links or empty bookmark anchors.
- **Action:** Unwrap spans, collapse whitespace to single spaces, trim; decompose (remove) the heading entirely if empty.
- **Recovery metadata:** Preserve a search-text version with spaces at manual line breaks in a temporary attribute before cleanup. The section parser consumes that attribute for IMPORT-055 guidance; stored heading text still follows the existing cleanup rule.
- **Source:** `content_processing.py::clean_heading_tags`
- **Status:** active

### IMPORT-014 — Heading ID generation & link rewriting
- **Type:** conversion
- **Trigger:** Every section/subsection heading, on document build.
- **Action:** Auto-generate a slug `id` for each heading; rewrite any internal `href="#old-id"` links in the document to point at the new ids.
- **Source:** `nofo.py::add_headings_to_document`
- **Status:** active

  Builder's consumed source introduction is an exception: IMPORT-062 captures
  its actual destination before normal heading-ID generation and routes inbound
  links to the maintained introductory page's stable anchor.

### IMPORT-086 — Repeated section titles
- **Type:** conversion
- **Trigger:** Builder, Compare or Composer creates sections from a parsed document.
- **Action:** Pair each parsed section with its saved section in creation order, not by title. Repeated titles do not combine sections or move their children. Subsection order remains local to each parent.
- **Source:** `nofo.py::_build_document`
- **Status:** active

### IMPORT-056 — Heading-container normalization
- **Type:** repair
- **Trigger:** An `h1`–`h6` or synthetic H7 heading is nested in an uninterrupted chain of ordinary, role-free `div` wrappers beneath the document body.
- **Action:** Unwrap only those ancestors, preserving content order and heading IDs so sections and subsections are parsed structurally. A wrapper ID is transferred to its first supported heading when that heading has no ID; otherwise links to the wrapper are redirected to the heading's existing ID. Tables, lists, figures, semantic-role containers, synthetic H7 headings themselves, and unrelated wrappers are not flattened. Existing Word heading demotion, table, and callout rules remain unchanged.
- **Source:** `content_processing.py::unwrap_heading_containers`, called by `process_nofo_html`
- **Status:** active

### IMPORT-055 — Long heading validation and recovery
- **Type:** validation
- **Trigger:** Any imported section or subsection name exceeds its model's existing character limit.
- **Action:** Check every name before creating sections and raise one `IMPORT-HEADING-TOO-LONG` error containing all failures. Preserve the source heading level before Builder demotion for recovery guidance, with parent section, counts, a short search snippet and expandable full text. No heading is shortened or restyled automatically. Existing limits and transaction rollback remain unchanged. General warning logs include counts and locations, not heading or parent-section text.
- **Source:** `nofo.py::_build_document`, `get_sections_from_soup`, `get_subsections_from_sections`; shared rendering in `bloom_nofos/error_helpers.py`
- **Status:** active

---

## Footnotes & Endnotes

The example that prompted this document: detecting a footnote/endnote list and formatting it consistently. Covers native Word/Google Docs notes (IMPORT-015 through IMPORT-017 and IMPORT-053) and manually authored bracketed references like `[1]` (IMPORT-049 through IMPORT-051), a separate mechanism documented for authors in [`endnote-import.md`](endnote-import.md).

### IMPORT-015 — Synthesize missing "Endnotes" heading
- **Type:** conversion
- **Trigger:** No heading already reads exactly "Endnotes", **and** either (a) the document ends in an `<hr>` with no `style` attribute (Google Docs export pattern), or (b) a final `<ol>` whose first `<li>` has an `id` starting with `footnote` or `endnote` (docx export pattern).
- **Action:** (a) Repurpose that `<hr>` as an `h1`/`h2` with text "Endnotes"; (b) insert a new `h1`/`h2` "Endnotes" heading immediately before that `<ol>`.
- **Source:** `content_processing.py::add_endnotes_header_if_exists`
- **Status:** active
- **Note:** covers a *missing* heading. See IMPORT-049 for the case where a note-section heading exists but reads "Footnotes"/"Footnote:"/etc. instead of "Endnotes".

### IMPORT-016 — Footnote/endnote list preserved as raw HTML
- **Type:** conversion
- **Trigger:** During HTML→Markdown conversion, an `<ol>` whose first `<li>` has an `id` starting with `footnote`/`endnote`.
- **Action:** Keep the entire list as raw (prettified) HTML rather than converting to Markdown list syntax, and add `tabindex="-1"` to every `<li>`, so ids and structure survive.
- **Source:** `nofo_markdown.py::NofoMarkdownConverter.convert_ol`
- **Status:** active
- **Note:** covers native Word/Google notes specifically. See IMPORT-051 for the equivalent rule covering manually bracket-linked notes. IMPORT-064 creates links in recognized citation text before this existing HTML-preservation step; list preservation itself is unchanged.

### IMPORT-017 — Footnote/endnote reference preserved as raw HTML
- **Type:** conversion
- **Trigger:** During HTML→Markdown conversion, an `<a>` whose `id` starts with `footnote`/`endnote`.
- **Action:** Wrap it in `<sup>` and keep it as raw HTML instead of Markdown link syntax, so the reference displays as a superscript and its id survives.
- **Source:** `nofo_markdown.py::NofoMarkdownConverter.convert_a`
- **Status:** active
- **Note:** covers native Word/Google notes specifically. See IMPORT-051 for the equivalent rule covering manually bracket-linked notes.

### IMPORT-049 — Footnote/Endnote heading text normalization
- **Type:** conversion
- **Trigger:** A heading (`h1`-`h7`, including the synthetic H7 `div`) whose text, ignoring case and an optional trailing colon, reads "endnote", "endnotes", "footnote", or "footnotes".
- **Action:** Rewrite the heading's text to the canonical "Endnotes", so downstream detection (IMPORT-050, IMPORT-051) and the reader both see one consistent heading regardless of which variant the author used. If more than one such heading exists in the document, none are renamed and no bracketed-endnote linking (IMPORT-050) happens at all — the ambiguity is left for the author to resolve rather than guessed at.
- **Source:** `content_processing.py::rename_footnotes_heading_to_endnotes` (via `endnotes.py::is_endnotes_heading`)
- **Status:** active

### IMPORT-050 — Bracketed manual endnote reference/citation linking
- **Type:** conversion
- **Trigger:** The document has exactly one recognized Endnotes heading (after IMPORT-049), and contains a `[N]` marker in body text (a "reference") that unambiguously pairs with a `[N]` marker starting a paragraph under that heading (a "citation"): each number used one or more times as a reference and exactly once as a citation, neither already linked, and not colliding with a native Word/Google note number already in the document.
- **Action:** Wrap the in-body `[N]` marker in a forward link to its citation (rendered as a superscript), give the citation paragraph one shared target id, and append a `↑` return link for each reference with its own unique ID. Numbering gaps or out-of-sequence citations are only advisory and don't block linking an otherwise-valid pair. Anything ambiguous — a missing, duplicate citation, empty, or conflicting marker, or more than one candidate Endnotes heading — is left completely unlinked; NOFO Builder never silently renumbers or guesses at a bracketed reference. Conversion runs on both fresh import and reimport; it never modifies the original source Word file.
- **Source:** `content_processing.py::process_nofo_html` (via `endnotes.py::convert_bracketed_endnotes`, `_inspect`, `_scan`)
- **Status:** active
- **Note:** If note evidence exists only as non-structural text such as a bold "Endnotes" paragraph, the heading warning is associated with that text so the editor can direct the user to the content that needs a structural heading.

- **Ambiguous existing IDs:** If a citation’s existing ID is duplicated elsewhere, leave its references and citation unchanged rather than adding links to that ambiguous destination. The validator reports a grouped destination warning for duplicated IDs on recognized manual citations regardless of ID prefix or incoming links. Unique existing manual citation IDs may be reused.

- **Editor warnings:** Repeated source numbers are counted once for first-appearance numbering and citation order. Conflicting IDs and incoming ambiguous-destination warnings are grouped by ID; independent defects remain visible. Reference-count wording is limited to forward-reference anchors outside the citation section; duplicated citation backlinks use the generic destination message. See [Endnote warnings](ENDNOTE_WARNINGS.md) for exact messages and combinations. Viewing saved content does not repair IDs.

### IMPORT-051 — Manual endnote lists/links preserved as raw HTML in Markdown
- **Type:** conversion
- **Trigger:** During HTML→Markdown conversion: (a) an `<ol>`/`<ul>` contains any element with an `id` starting with `endnote-manual-` (a citation linked by IMPORT-050); (b) an `<a>` whose `id` starts with `footnote`/`endnote` is already wrapped in a `<sup>` (one of IMPORT-050's own generated links).
- **Action:** (a) the whole list is kept as raw HTML instead of Markdown list syntax; (b) the existing `<sup>` wrapper is reused instead of wrapping it again.
- **Source:** `nofo_markdown.py::NofoMarkdownConverter.convert_ol/convert_ul/convert_a`
- **Status:** active
- **Note:** extends IMPORT-016/IMPORT-017 (native notes) to also cover manually bracket-linked ones. IMPORT-064 adds external destination anchors before storage without changing note pairing or raw-list preservation.

### IMPORT-064 — Explicit external destinations in citation text
- **Type:** conversion
- **Trigger:** An explicit HTTP/HTTPS URL, `www.` address or `doi:10.` identifier in the text of a native Word footnote/endnote target (`footnote-N`/`endnote-N`) or a successfully paired manual citation (`endnote-manual-N`).
- **Action:** Wrap only the address in a link, retaining its visible wording and inline formatting across adjacent Word runs. Preserve existing anchors, note IDs, numbering, return links, accessibility attributes and surrounding citation text. Scheme-less `www.` destinations use HTTPS; DOI identifiers use `https://doi.org/`. Preserve query strings, fragments, escaped ampersands and balanced DOI parentheses; leave trailing citation punctuation and unmatched closing delimiters outside the link. Existing anchors, attributes, comments, code, preformatted content, scripts and styles are excluded; hard breaks/images and separate blocks (including divs, blockquotes, sections and headings) never join addresses. Links inside these containers remain within their own block. Citation prose without an explicit address remains unchanged. Repeated processing is idempotent. A duplicated DOI resolver is a separate malformed-source case and is not repaired, whether already linked or plain text.
- **Source:** `endnotes.py::linkify_endnote_citations`, using the existing `_wrap_range` note-marker helper; called by `content_processing.py::process_nofo_html` after bracketed pairing and before Markdown storage.
- **Status:** active on explicit new import/re-import through the shared Builder, Composer and Compare processing path. No saved-record migration, view-time linking, global Markdown URL extension, network destination lookup or original Word-file modification. Unrecognized/ambiguous note structures are not guessed at.

### IMPORT-068 — Isolated native-note return link moved inline
- **Type:** repair
- **Trigger:** A native `<li id="endnote-N">` or `<li id="footnote-N">` with a numeric ID has a final attribute-free paragraph containing exactly one plain-text `↑` link, plus optional whitespace, whose destination is `#endnote-ref-N` or `#footnote-ref-N` respectively. Its immediately preceding child is a paragraph containing text. Notes inside `pre`/`code` are excluded.
- **Action:** Before generic empty-element/link cleanup, move that existing link to the end of the preceding paragraph with a separating space and remove only the now-empty final paragraph. Preserve the link's attributes, all earlier paragraphs, and citation formatting. Leave already-inline links, manual notes, nonnumeric note IDs, mismatched destinations, and final paragraphs containing any additional text, elements, comments, or attributes unchanged. The operation is idempotent and runs only on incoming content through the shared import pipeline; it does not migrate saved records.
- **Source:** `content_processing.py::process_nofo_html` via `endnotes.py::inline_native_note_return_links`
- **Status:** active
- **Evidence limit:** The reported arrow-only paragraph could not be reproduced by importing the supplied Word document with the current converter. This defensive repair targets the reported HTML shape; it does not establish that trailing empty Word paragraphs caused it.

### IMPORT-076 — Preserve explicit Word note cross-references
- **Type:** conversion
- **Trigger:** A Word `NOTEREF` field in the document body resolves through a complete, uniquely named bookmark enclosing exactly one native footnote/endnote reference. The cached result is numeric; supported switches are `\f`, `\h`, and `\* MERGEFORMAT`.
- **Action:** Rewrite a temporary in-memory DOCX copy so Mammoth emits a hyperlink to that native note. Supports simple fields and non-nested complex fields with instructions split across runs within one paragraph. Existing native links supply the canonical visible label during IMPORT-072, including when the cached field number is stale. Unsupported switches, nonnumeric results, nested/incomplete fields, and missing/ambiguous bookmarks retain existing conversion behavior. Typed superscript numbers are never inferred to be links. Source bytes are unchanged.
- **Source:** `word_endnotes.py::preserve_word_note_cross_references`, called by `nofo.py::parse_uploaded_file_as_html_string`
- **Status:** active

### IMPORT-072 — Repeated native note reference links
- **Type:** repair
- **Trigger:** Explicit numeric links to a unique native note `<li>` include an existing native reference ID; native reference labels agree, and their IDs do not collide with unrelated elements.
- **Action:** Keep the citation and its original reference ID, allocate collision-free IDs to additional/missing-ID references, normalize their labels to the native reference label, render them as superscripts, and add any missing individual return links inside the citation. Existing unique IDs and return links survive. Ambiguous targets, conflicting native labels, code/preformatted content, and unrelated ID collisions are unchanged. Runs on import/reimport only and is idempotent. Manual bracketed pairs still require unique numbers. Read-only validation permits repeated native numbers pointing to the same citation, checks unique IDs and reciprocal links, and counts only the first native occurrence for mixed-document numbering.
- **Source:** `endnotes.py::normalize_repeated_native_note_links`, called by `content_processing.py::process_nofo_html`
- **Status:** active

### IMPORT-073 — Extract a native note list title
- **Type:** extraction
- **Trigger:** IMPORT-015 is synthesizing a heading for a native note list, and the first note begins with a standalone paragraph reading References, Endnote(s), or Footnote(s), optionally followed by a colon. That paragraph has no links, images, or ID, and a later sibling contains citation text.
- **Action:** Remove that title paragraph from the first citation and use the synthesized canonical Endnotes heading above the list. Other occurrences of References, existing structural headings, and citation content remain unchanged.
- **Source:** `content_processing.py::add_endnotes_header_if_exists`
- **Status:** active

### IMPORT-053 — Duplicate Word custom note mark removal
- **Type:** repair
- **Trigger:** Mammoth emits a native footnote/endnote link containing a bracketed number such as `[1]` inside a nested superscript, immediately followed within the same outer superscript by the identical bracketed number. This is the HTML shape produced when Word stores a custom note mark with `customMarkFollows=1` and Mammoth renders both the linked reference and its following display text.
- **Action:** Remove the repeated unlinked body marker and the matching custom mark at the start of the native ordered-list citation, leaving one linked body marker, one list number, and the native citation relationship intact. Ignore bracketed custom marks inside native citation targets when analyzing previously stored content, so older imports are not mistaken for manually-authored citations. A bracketed number outside those native-note structures is preserved and continues through normal manual-endnote detection.
- **Source:** `content_processing.py::process_nofo_html` (via `endnotes.py::remove_duplicate_native_note_custom_marks`)
- **Status:** active

---

## List Structure Repair

### IMPORT-084 — Resumed decimal items with recurring support

- **Type:** repair
- **Trigger:** At least three body-level single-item decimal lists numbered 1, 2, 3 and onward. Support begins immediately after each list with the same ordered sequence of two or more distinct colon-labelled fields with values, optionally separated by varying prose, or the same colon-ended lead containing letters or digits followed by a bullet list. Match labels and leads ignoring case and repeated whitespace. A first colon inside a clock time such as `9:00 am registration` or `Join at 1:30 p.m.` does not define a field. A time after a label, as in `Deadline: 9:00 am`, remains a field value.
- **Action:** Check the complete sequence before moving the original items and support into the first list. Earlier groups must end at the last field or bullet tree. Stop there on the final item, leaving later prose outside. Preserve inline markup and nested bullets through IMPORT-020. Skip gaps, restarts, mismatches, nested candidates, reversed lists, item value overrides and lists with IDs. A separate multi-item list ends the run. Never cross headings or tables.
- **Source:** `resumed_lists.py::repair_resumed_lists`, called by `content_processing.py::process_nofo_html` after IMPORT-074.
- **Status:** active in shared Word/HTML import and re-import. Existing saved records are unchanged.

### IMPORT-074 — Literal bullet groups

- **Type:** repair
- **Trigger:** Consecutive paragraph/explicit `<br>` lines containing at least two `•` + whitespace + nonempty-text items. Lowercase `o` + whitespace lines are children only after a root bullet ending in a colon. Non-bullet lines and non-paragraph blocks end the run; blank paragraphs also end it.
- **Action:** Remove literal markers and emit semantic `<ul>`/`<li>` trees with first- and second-level nesting. Preserve wording, inline formatting, links, paragraph attributes, and untouched paragraphs. Skip existing lists, tables, code/pre blocks, paragraphs with images/superscripts, and paragraphs with IDs or descendant IDs. Isolated bullets and standalone `o` groups stay unchanged. Only these two marker forms/levels are inferred; ambiguous indentation and third-level symbols are not guessed. Runs in the shared import/re-import cleanup, including Composer/Compare; does not scan or update saved NOFO records.
- **Source:** `typed_bullets.py::repair_typed_bullets`, called by `content_processing.py::process_nofo_html`
- **Status:** active

### IMPORT-018 — Adjacent list merging/nesting
- **Type:** repair
- **Trigger:** Two adjacent `<ul>`/`<ol>` siblings. If they share the same Mammoth-generated list class, they're siblings that should be one list; if classes differ, the second is meant to be nested under the first.
- **Action:** Same class → merge direct child items into a single list without extracting nested descendants. Different class → nest the second list inside the last `<li>` of the first (recursing into any already-nested list there). Do not reinterpret source-reconstructed Word trees (IMPORT-066), or merge lists across explicit marker/start boundaries.
- **Source:** `content_processing.py::join_nested_lists`
- **Status:** active

### IMPORT-019 — Redundant list-wrapper unwrapping
- **Type:** repair
- **Trigger:** An `<li>` whose only content is a nested `<ul>` (no direct text); or a `<ul>` directly nested inside another `<ul>` with no intervening `<li>`.
- **Action:** Unwrap the redundant wrapper level in legacy content. Source-reconstructed Word trees (IMPORT-066) already have normalized levels and retain their meaningful item boundaries.
- **Source:** `content_processing.py::unwrap_nested_lists`
- **Status:** active

### IMPORT-020 — Numbered-list-start / table-cell lists kept as raw HTML
- **Type:** conversion
- **Trigger:** During Markdown conversion, an `<ol start="N">` where N ≠ 1, a letter/Roman marker, an explicit decimal descendant, paragraph-bearing list items, a reversed/item-value list, adjacent separate lists of either kind (including decimal restarts at 1 and mixed bullet/numbered siblings at any depth), or any list nested inside a `<td>`/`<th>`.
- **Action:** Keep the complete containing list tree as semantic HTML when marker/start semantics require it, including ordered and unordered descendants. Surround raw blocks with blank lines so adjacent Markdown stays separate. Retain adjacent list boundaries as HTML because blank lines between Markdown lists can merge their items, lose restarts or change marker kinds. Only whitespace between sibling lists is skipped when checking adjacency; intervening prose or other elements remain boundaries. Preserve `type`/`start`; remove conversion-only source markers before storage. Table-cell and native/manual endnote preservation remain in force. Simple standalone decimal/bullet lists and simple lists separated by prose still use IMPORT-021. Applies during conversion only, not to existing saved content.
- **Source:** `nofo_markdown.py::NofoMarkdownConverter.convert_ol/convert_ul`
- **Status:** active

### IMPORT-067 — Continue numbered items across table rows
- **Type:** repair
- **Trigger:** Two or more consecutive rows of a table each have at least two cells and a first `<td>` containing only one decimal `<ol>` with one nonempty, unnested `<li>`. Tables with merged cells are excluded.
- **Action:** Add missing `start` attributes, counting from 1 within each run. Preserve explicit numeric starts as authoritative restart anchors, then continue from them. Header/nonmatching rows end the run; tables are independent. Source-reconstructed Word lists (IMPORT-066) remain authoritative and are excluded. Other columns, multi-item/nested/reversed/non-decimal lists, `li[value]`, and malformed starts are unchanged. Applies to the shared Word/HTML import pipeline; existing Markdown preservation (IMPORT-020) retains the starts. HTML has no cross-cell list identity, so this narrow shape is interpreted as a sequence; authors needing independent lists can set each `start="1"` explicitly. This preserves the layout but leaves separate one-item lists for assistive technology; a separate number column is an author-controlled alternative.
- **Source:** `content_processing.py::continue_table_row_numbering`, called by `process_nofo_html`
- **Status:** active

### IMPORT-021 — Custom list rendering in Markdown
- **Type:** conversion
- **Trigger:** Every list item, during Markdown conversion.
- **Action:** Bullet/number and indentation computed with custom fixed-4-space-indent logic rather than markdownify's default (needed for CommonMark-compliant nesting).
- **Source:** `nofo_markdown.py::NofoMarkdownConverter.convert_li`
- **Status:** active

### IMPORT-052 — ACF required-alignment list groups → continuing numbered lists
- **Type:** repair
- **Trigger:** Imported metadata identifies an ACF NOFO by opportunity number or OpDiv (shared name and acronym matching, IMPORT-042); an "Agency priorities" subsection is inside Step 1; its opening content is either a bold paragraph or an immediately nested heading whose exact text is "Required alignment with ACF Vision, Mission, Values, Priorities, and Guiding Principles"; its first prose paragraph begins with the canonical required-alignment language; and three unordered or ordered lists contain the six expected bold principle labels in order (groups of 1, 2, and 3 items).
- **Action:** Normalize only those three `<ul>`/`<ol>` containers as ordered lists starting at 1, 2, and 4, removing explicit source marker types so this existing deliberate repair takes precedence over IMPORT-066. The first list becomes normal Markdown numbering; the latter two retain `<ol start="2">` / `<ol start="4">` through IMPORT-020. All source wording, links, emphasis, headings, and intervening paragraphs remain unchanged. If any agency, hierarchy, title, opening-text, list-count, or label check fails, leave the subsection untouched.
- **Source:** `content_processing.py::repair_acf_required_alignment_lists` (using `is_acf_nofo_metadata`)
- **Status:** active

---

### IMPORT-070 — Missing eligibility organization bullets
- **Type:** repair
- **Trigger:** A body-level H1–H6 heading reads exactly "Types of eligible organizations" within an active, lower-rank "Eligibility" heading. Its first nonblank paragraph matches one of three explicit affirmative introductions: "These types of domestic organizations may apply", "The following types of domestic organizations may apply", or "The following domestic organizations are eligible to apply". Compare case/whitespace (including NBSP), an optional literal asterisk immediately before domestic, and terminal colons/periods only; preserve source text. Immediately following paragraphs must match complete labels in the explicit organization-category vocabulary seeded by issue #1190, including the supplied qualified Unrestricted label. That full label explicitly supports both `‘Additional Information on Eligibility’` (the exact issue wording) and `“Additional Information on Eligibility”` (the separately inspected export wording). These are two reviewed spellings of one category, not general quote/punctuation normalization: straight quotes, mismatched quotes, changed qualification text and added punctuation remain unrecognized. No agency metadata or endpoint assumption is used.
- **Action:** Retag only a wholly recognized consecutive paragraph run as `ul/li`, preserving paragraph attributes, inline content, emphasis, links and bookmarks. Truly blank paragraphs may separate items; never jump over substantive content. A heading, table, document end, the reviewed `“Domestic” means` / `"Domestic" means` / `Domestic means` definition prefix, or exact "Additional information on eligibility" label (optional colon) safely ends the run. Any other unknown paragraph, stray text, comment or unsupported container before that boundary makes the entire candidate a no-op, rather than creating a partial list. Any existing unordered or ordered list anywhere before the targeted heading's next peer/higher heading skips the whole subsection, including mixed-list cases. Unsupported categories, introductions and malformed hierarchy are not inferred or fuzzily matched. Subsets and reordered recognized categories work without State governments or Unrestricted endpoints.
- **Source:** `content_processing.py::repair_eligibility_organization_lists`, called by `process_nofo_html` after existing list repair and before bookmark rescue
- **Status:** active on explicit Word/HTML import and re-import through the shared Builder, Composer and Compare pipeline; idempotent. No ordinary editing/save/render/export repair, saved-record migration, source-file modification or eligibility wording change. The reported Announcement Module omission is requester-reported; the named HRSA-27-033 existing-list fixture was unavailable during this implementation. Synthetic native-bullet and unbulleted sources cover both paths. A separate inspected HRSA-26-747 export remains a deliberate no-op because it contains an unrecognized Others category and a later restriction list. See [validation evidence and limits](review-evidence/1190/README.md).

---

## Table Handling

### IMPORT-022 — First-row header promotion
- **Type:** repair *(the ambiguous case flagged in the Rule Types section above — could also be read as conversion)*
- **Trigger:** A table's first `<tr>` uses `<td>` cells (no header row marked).
- **Action:** Convert that row's cells to `<th>`, treating it as the header row.
- **Source:** `content_processing.py::convert_table_first_row_to_header_row`
- **Status:** active

### IMPORT-023 — Multi-row `<thead>` repair
- **Type:** repair
- **Trigger:** A table has a `<thead>` containing more than one row, no `<tbody>`, and no cell has `rowspan`/`colspan` ≠ 1.
- **Action:** Create a `<tbody>`; move every row after the first into it, converting their `<th>` cells back to `<td>`.
- **Source:** `content_processing.py::convert_table_with_all_ths_to_a_regular_table`
- **Status:** active

### IMPORT-024 — Callout box detection
- **Type:** conversion
- **Trigger:** A table has exactly 1 row and 1 column, and that single cell is either all `<th>` or all `<td>` (not mixed).
- **Action:** Recognized as a "callout box" — the cell becomes a `<div>`-based subsection instead of a normal table.
- **Source:** `content_processing.py::is_callout_box_table`, consumed in `get_subsections_from_sections`
- **Status:** active

### IMPORT-025 — Key callout title normalization
- **Type:** conversion
- **Trigger:** A callout box's (IMPORT-024) heading text, cleaned and cased, reads exactly "key facts", "key dates" or "application due date". Existing recognition of a matching heading/paragraph immediately before a one-cell table also applies; it remains an ordinary, non-callout heading. Under Step 1: Review the Opportunity → Basic information, an exact match in the first standalone paragraph inside the one-cell table also qualifies. Matching ignores casing and normalizes whitespace. Paragraphs containing links, images, or explicit line breaks are excluded from this promotion.
- **Action:** Retitled to canonical capitalization ("Key facts"/"Key dates"/"Application due date") and forced to `h4`. A promoted paragraph becomes the editable callout heading and is removed from the body. Subsequent blocks remain callout content. Keep the supplied deadline title rather than renaming it or synthesizing another box. Preserve date text and links to ordinary Key dates content. New imports and authorized re-imports share this behavior; no saved-record migration or template-date gate. At rendering, named Application due date callouts use the same first-section portrait sidebar as legacy Key dates; their simple date/link body does not receive the legacy colon formatting. Both source boxes, if supplied, remain in source order with no selection or deletion. Plain headings/prose are not floating callouts.
- **Source:** `content_processing.py::get_subsections_from_sections` (`key_callout_titles`)
- **Status:** active

### IMPORT-026 — Table cell span unwrapping
- **Type:** repair
- **Trigger:** A `<span>` inside any `<td>`/`<th>`.
- **Action:** Unwrapped, keeping the text content.
- **Source:** `content_processing.py::clean_table_cells`
- **Status:** active

### IMPORT-082 — FY27 Word Key facts label spacing

- **Type:** repair
- **Trigger:** A Builder Word import or re-import has a recognized Metadata block and a named Key facts callout under Step 1: Review the Opportunity → Basic information.
- **Action:** For bold Opportunity name, Opportunity number, Assistance listing, Cost sharing, and NOFO version labels, keep the colon bold and use one space before any supplied value. Preserve value content and inline markup. The portrait Key facts sidebar renders that space even when a curly-brace placeholder is wrapped in its own HTML tag.
- **Source:** `nofo.py::normalize_fy27_key_facts_spacing`, called by the Builder Word import view.
- **Status:** active

### IMPORT-081 — HRSA expense table widths

- **Type:** conversion
- **Trigger:** A Builder import or reimport identifies the upload as HRSA from the OpDiv or opportunity number via the existing theme suggestion. A two-column table without row spans starts with “Allowable expenses” and “Unallowable expenses,” in that order. Matching treats line breaks as whitespace and ignores capitalization and extra whitespace.
- **Action:** Store the table as editable HTML with full available width, fixed layout, and a 50% width on each column header. Existing column definitions are replaced by those header widths. Editors can change the width classes or replace the table with Markdown after import.
- **Source:** `nofo.py::is_hrsa_nofo_import`, `nofo_markdown.py::NofoMarkdownConverter._format_hrsa_expense_table`, and the Builder new and overwrite import views.
- **Status:** active

### IMPORT-027 — Spanned-cell tables kept as raw HTML + auto width classes
- **Type:** conversion
- **Trigger:** During Markdown conversion, any cell in a table has `colspan`/`rowspan` ≠ "1" (Markdown tables can't express spans).
- **Action:** Whole table kept as raw prettified HTML; header cells get an auto-assigned width CSS class based on column count (3→`w-33`, 4→`w-25`, 5→`w-20`) and specific header text overrides ("Component"→`w-45`, "How to upload/submit..."→`w-40`, "page limit"→`w-15`).
- **Source:** `nofo_markdown.py::NofoMarkdownConverter.convert_table/convert_th`, `get_width_class`
- **Status:** active

### IMPORT-054 — Points columns in scoring tables marked to fit their content
- **Type:** conversion
- **Trigger:** During Markdown conversion, a table with no `colspan`/`rowspan` cells has a column whose first-row header reads like "Point value", "Points", "Points value", "Maximum points" or "Points possible" (case-insensitive, ignoring `*` and `:`), and every non-empty body cell in that column is a short point value ("10 points", "5", "0–10 points", "Up to 5 points", "3 pts").
- **Action:** That header cell gets `col--points` instead of a column-count width class, written into the Markdown as `{: .col--points }`. At render time, `add_class_to_points_columns()` copies the class to the column's body cells, and the CSS shrinks the column to fit and keeps body cells on one line. Users can remove the marker or replace it with a `w-*` class in the editor (a `w-*` class wins if both are present). NOFOs imported before this rule have no marker and are unchanged. See [TABLES.md](TABLES.md).
- **Source:** `nofo_markdown.py::get_width_class`, `templatetags/utils/__init__.py::get_points_column_indexes`
- **Status:** active

### IMPORT-057 — Captioned tables retain their Markdown separator
- **Type:** repair
- **Trigger:** During HTML-to-Markdown conversion, a table row has a `<caption>` as its immediately preceding element sibling.
- **Action:** Exclude that caption only while the upstream row converter determines whether this is the first row, then restore it to the source table. Keep the caption's converted text before the table and retain the existing header inference, empty-header fallback, cell values, width markers, merged-cell HTML fallback and one-cell callout rules. This repairs newly imported tables; existing saved bodies are not changed automatically.
- **Source:** `nofo_markdown.py::NofoMarkdownConverter.convert_tr`
- **Status:** active

---

## Link Handling

### IMPORT-078 — Restore email links stored as file URLs

- **Trigger:** A `file:///` hyperlink without a query or fragment ends in an email address that exactly matches its visible text after trimming whitespace. The final path segment is URL-decoded and can follow a slash or backslash.
- **Action:** Replace the destination with a `mailto:` link to that address. Links with ambiguous labels or destinations still go through normal link validation.
- **Source:** `content_processing.py::repair_file_email_links`

### IMPORT-028 — Google tracking-link unwrapping
- **Type:** repair
- **Trigger:** An `<a href>` starts with `https://www.google.com/url?` (Google Docs export's link-tracking redirect wrapper).
- **Action:** Rewritten to the real destination URL, extracted from the `q=` query parameter.
- **Source:** `content_processing.py::remove_google_tracking_info_from_links`
- **Status:** active

### IMPORT-029 — Consecutive link merging
- **Type:** repair
- **Trigger:** Consecutive `<a>` tags share the same `href` (Word often splits one logical link across multiple runs); separately, whitespace appears between a link and trailing punctuation (`. , ; ! ?`).
- **Action:** Merge the links into one (preserving a single space if whitespace separated them originally); trim the whitespace before trailing punctuation.
- **Source:** `content_processing.py::combine_consecutive_links`
- **Status:** active

### IMPORT-030 — Bookmark/heading/table-heading anchor preservation
- **Type:** repair
- **Trigger:** An empty `<a id="...">` (no text) that is a Word bookmark target, immediately precedes a heading, or immediately precedes a table (as a "table heading" anchor) — these get removed later by empty-tag cleanup (IMPORT-032) unless rescued first.
- **Action:** Transfer the `id` to the adjacent surviving element (next paragraph, parent heading, or paragraph before the table) before the empty anchor is decomposed, and rewrite any existing links pointing at the old id. Broken/unreferenced bookmarks are prefixed (`#__id`, `nb_bookmark_id`) so they're identifiable rather than silently dead.
- **Referenced list items:** Move a unique, referenced non-native `<li id="...">` target to a minimal empty anchor at the start of the item, retained by the Markdown converter. Remove the copied ID from the item so HTML-preserved lists do not emit duplicate targets. Unused and duplicate IDs are not assigned new targets; native Word footnote/endnote IDs retain their existing raw-list behavior and numbering.
- **Source:** `content_processing.py::preserve_bookmark_links`, `preserve_bookmark_targets`, `preserve_heading_links`, `preserve_table_heading_links`
- **Status:** active

  Before normal bookmark rescue, Builder's IMPORT-062 captures bookmarks inside
  or immediately preceding its recognized introductory heading, so consuming
  that source section does not discard the generated page destination.

---

## Whitespace & Empty-Element Cleanup

### IMPORT-031 — Empty inline-wrapper unwrapping
- **Type:** repair
- **Trigger:** An `<em>`, `<span>`, `<strong>`, or `<sup>` with no text content and no image inside.
- **Action:** Unwrapped (tag removed, no content to lose).
- **Source:** `content_processing.py::unwrap_empty_elements`
- **Status:** active

### IMPORT-032 — Empty block/list-item removal
- **Type:** removal
- **Trigger:** A direct child of `<body>`, or any `<li>`/`<p>`, with no text and no `<img>` descendant (and not `<br>`/`<hr>`/`<img>`) — commonly junk left over from PDF-sourced or heavily-edited Word documents.
- **Action:** Decomposed (removed entirely).
- **Image exception:** A standalone body-level `<img>` is itself preserved, just like a paragraph-wrapped image. Existing descriptive, intentionally empty, and missing-alt handling remains unchanged (IMPORT-033/IMPORT-034).
- **Bookmark exception:** Keep a unique, referenced `<a id="…"></a>` in an otherwise empty paragraph so IMPORT-030 can retain the target at its original location, including at the end of the document. Empty paragraphs with only unreferenced or duplicate bookmarks are still removed; missing targets are not created.
- **Source:** `content_processing.py::decompose_empty_tags`
- **Status:** active

---

## Images

### IMPORT-033 — Missing alt-text backfill
- **Type:** repair
- **Trigger:** An `<img>` has no `alt` attribute at all (as opposed to an intentionally empty `alt=""`).
- **Action:** Backfill `alt=""` plus an internal marker attribute (`data-nofo-missing-alt-text`), so missing alt text is visible/greppable rather than silently absent; the Markdown converter then keeps that image as raw HTML instead of `![]()` syntax, since Markdown can't distinguish "backfilled empty" from "originally empty".
- **Source:** `content_processing.py::add_missing_alt_text_to_imgs`; consumed in `nofo_markdown.py::NofoMarkdownConverter.convert_img`
- **Status:** active

### IMPORT-034 — Alt-text whitespace normalization
- **Type:** repair
- **Trigger:** An image's `alt` attribute contains a double newline (`\n\n`).
- **Action:** Collapsed to a single newline.
- **Source:** `content_processing.py::normalize_whitespace_img_alt_text`
- **Status:** active

### IMPORT-035 — Inline image path rewriting
- **Type:** conversion
- **Trigger:** The document has a real (non-default) NOFO opportunity number, and an inline `<img>`'s `src` isn't a base64 data URI.
- **Action:** Rewrite `src` to `/static/img/inline/<nofo-number>/<filename>`.
- **Source:** `nofo.py::replace_src_for_inline_images`
- **Status:** **implemented but not called anywhere in the live import pipeline.** It's fully implemented and unit-tested (`test_nofo.py`), but nothing in `views.py`'s import flow calls it. Confirm with the team whether this is an intentionally paused feature or a regression before relying on it — treat as inactive until confirmed.

---

## Emphasis Detection

### IMPORT-036 — CSS-based bold detection
- **Type:** conversion
- **Trigger:** The document's embedded `<style>` block defines a CSS class with `font-weight: 700` and a font-size under 18pt (18pt+ is assumed to be a heading rather than bold body text) — this is how Google Docs exports encode bold, since it doesn't use semantic tags.
- **Action:** Every element using that class is wrapped in `<strong>`, except elements inside a table's first row (already header cells). Only top-level embedded style rules participate. The parser does not fetch external `@import` URLs; imported rules were not part of the existing class selection.
- **Source:** `content_processing.py::add_strongs_to_soup`, `_get_classnames_for_font_weight_bold`
- **Status:** active

### IMPORT-075 — Preserve explicit breaks in emphasized text
- **Type:** repair
- **Trigger:** A `<br>` inside `<strong>`, `<b>`, `<em>`, or `<i>` outside heading/table-cell inline conversion contexts. Word can include a soft break in the bold run at the end of a contact name.
- **Action:** Preserve the break as raw `<br>` in Markdown so emphasis whitespace trimming cannot discard it. Other breaks and heading/table-cell conversion retain their existing behavior.
- **Source:** `nofo_markdown.py::NofoMarkdownConverter.convert_br`
- **Status:** active

### IMPORT-037 — "De minimis" auto-italicization
- **Type:** conversion
- **Trigger:** The literal text "de minimis" (case-insensitive) appears in a text node outside `<em>`, `<script>`, or `<style>`.
- **Action:** Wrapped in `<em>` — a hardcoded, domain-specific house-style rule. Only text nodes are changed; attributes (including temporary heading search text), comments, and existing emphasis remain untouched.
- **Source:** `content_processing.py::add_em_to_de_minimis`
- **Status:** active

---

### IMPORT-080 — Applicant note labels and note callouts

- **Type:** repair (label) and conversion (standalone notes become note callouts)
- **Trigger:** A Builder import or reimport contains a paragraph beginning with a note label: `Note`, `Notes`, `Please note` or `N.B.`, optionally followed by an audience (`for` plus up to eight words, stopping at a standalone dash) and/or a bracketed audience, then a colon or dash. Examples: `Note:`, `Note -`, `N.B.`, `Note for applicants:`, `Note (competing supplement applicants):`. Matching ignores case and bold, and handles labels split across plain formatting runs. Ordinary sentences (`Note that…`, `Note the following requirements: …`) and embedded labels are not matches.
- **Trigger:** The same label can instead be enclosed by one balanced outer pair of parentheses when it is the entire top-level paragraph and has text after the label, such as `(**NOTE:** Keep a signed copy.)`. Nested parentheses in the note body are allowed, but a paragraph with prose or another parenthesized phrase after the matching closing parenthesis is not a match. The parentheses are not a match when they occur inside surrounding prose, or when the paragraph is in a list item or table cell.
- **Action:**
  - Standardize the label and its separator to a bold `Note:`, or `Note <audience>:` with the audience kept as written apart from whitespace. For a recognized standalone parenthesized note, remove only the outer parentheses. Preserve remaining text and inline markup. Skip prefixes that cross links, bookmarks, breaks, or other structural content before changing delimiters. This applies everywhere, including table cells and list items.
  - If a top-level label has no text after it (a bare `Note:` line), join the next ordinary paragraph into it, skipping empty spacer paragraphs. Do not join a following list, table, heading, empty paragraph or another note label. If the joined paragraph has an `id`, keep it as an empty anchor so links to it still work.
  - A top-level note paragraph that is not between two lists of the same kind becomes its own subsection: `callout_box` on, `callout_style` `note`, no heading. Content after it starts a new unnamed subsection, as after a callout box. Notes in list items, table cells (including 1×1 callout tables) and between items of one list stay ordinary paragraphs.
- **Source:** `note_paragraphs.py::normalize_note_labels` marks standalone notes, and `content_processing.py::get_subsections_from_sections` creates the note subsection. Called by the Builder import path in `content_processing.py`. Compare and Composer do not opt in. The import-only marker is removed before storage and ignored if it appears in uploaded content. When a reimport stops for opportunity-number confirmation, the confirmation step marks standalone notes again before parsing the stored HTML.
- **Limits:**
  - "Between items of one list" means the nearest non-empty siblings on both sides are lists of the same kind. A note between two separate lists of the same kind is not converted; a note between a numbered and a bulleted list is.
  - A bare label line followed by a list, table, heading or another label stays a plain label paragraph.
  - `Note for the following items: …` matches, because "for" plus up to eight words is an audience.
  - Only the word "Note" is normalized: `NOTE FOR HRSA APPLICANTS:` becomes `Note FOR HRSA APPLICANTS:`.
  - Labels whose audience is longer than eight words or eighty bracketed characters, and labels inside links, are not matched.
  - Compare and Composer do not create note subsections, so comparing a Builder NOFO with a Word file can show a note as an added or removed subsection.
  - A note split out of a subsection tagged as policy language can change how that subsection aligns with its policy-language slot. This has not been measured.
- **Status:** active for new imports and reimports (#1437). Saved records are not rewritten: legacy NOFOs keep their notes as ordinary paragraphs, with the bold label, until they are reimported. Notes have no paragraph styling. At render time, `keep_tables_with_following_notes` only keeps a table on the same page as a standalone `Note:` paragraph directly after it.

### IMPORT-077 — Unwrap isolated bold on trailing punctuation

- **Trigger:** A `strong` or `b` run without an anchor contains only a period, comma, question mark, or colon, with optional following whitespace. The mark directly follows text in a sibling text node or inline element.
- **Action:** Unwrap the punctuation run before Markdown conversion. Preserve the mark, whitespace, and any surrounding bold, including an outer bold wrapper around the full sentence.
- **Source:** `content_processing.py::unwrap_bold_trailing_punctuation`.

## Content Extraction & Removal

### IMPORT-038 — "Before you begin" duplicate-section removal
- **Type:** removal
- **Trigger:** A heading (`h1`-`h6`) whose normalized text reads exactly "before you begin" (GrantSolutions Announcement Module exports include this).
- **Action:** Remove that heading and everything after it, up to whichever comes first: the next heading of the same or higher level, a line that looks like a metadata label (e.g. `Opportunity Number:`), or a recognized Metadata heading/field block (IMPORT-041), even at a lower heading level. Preserve that heading so the block remains authoritative during metadata extraction. The removed intro content duplicates the "Before you begin" page NOFO Builder generates itself from its own `before_you_begin` field.
- **Source:** `content_processing.py::decompose_before_you_begin_section`
- **Status:** active

  Builder imports also recognize **Before You Get Started**, before cleanup. Only
  the bounded source introduction is consumed: peer/higher headings, known
  metadata labels, recognized Metadata blocks at any level and notes are
  boundaries. Source body edits do not override maintained registration text.
  Composer/Compare retain their legacy-only cleanup. See
  [introductory-page authoring](INTRODUCTORY_PAGE_IMPORT.md).

  IMPORT-065 opts qualifying new Word records into editable ownership. Their
  source introduction is retained through both cleanup passes rather than
  consumed. Existing generated records, unrecognized new Word imports and new
  HTML imports retain this removal rule.

### IMPORT-062 — Introductory family and destination capture
- **Type:** extraction
- **Trigger:** Builder import with a unique real H1–H6 introductory heading, case/whitespace-insensitive, matching either supported name.
- **Action:** Save `legacy` or `get_started` independently of registration variant; remap unique heading/bookmark destinations to `section--before-you-begin` before consuming the source body. Preserve authored link text. Missing/ambiguous signals use the empty legacy discriminator, not a global upgrade. Conflicting headings/duplicate consumed destinations become plain linked text rather than guessed destinations. Canonical links are retained during import even when the saved variant is None; disabled-page links render as plain text without changing stored bodies, so re-enabling the page restores navigation after re-import. Re-import selects the incoming family and applies the variant rules in IMPORT-044; confirmation carries the family with processed soup. Existing records are not reclassified on view/export; duplication copies the family.
- **Source:** `introductory_page.py::capture_introductory_page`, `views.py::BaseNofoImportView`, `nofo.py::suggest_all_nofo_fields`
- **Status:** active (Builder only)

  Under IMPORT-065, a saved generated record retains its existing family on
  re-import. IMPORT-044 governs its registration variant. Source destinations are still
  captured and remapped. Imported ownership always renders a usable canonical
  destination, including when the retained legacy setting is None. New imports
  continue selecting a family from source; copies retain saved family and mode.

### IMPORT-065 — Editable introductory content
- **Type:** extraction
- **Trigger:** New Builder Word import with a unique Before You Get Started heading, a later Step 1 followed by Basic information, and a recognized trailing Metadata block. Heading hierarchy or introductory wording alone does not qualify. These signals match the locally inspected October 13 cleared master. HTML imports and Composer/Compare do not opt in. Private processing attributes from uploads are cleared before classification.
- **Action:** Persist imported ownership independently of the wording family, retain source introduction through standard transformations, and save a fixed-role introduction before Step 1 at order zero. Real child headings remain editable; opening prose remains headingless. Existing records default to generated ownership, with no backfill, and retain their family, template selection and access on re-import. Imported records retain their mode on re-import; a unique legacy/new introductory name can be safely mapped, while missing/repeated/empty introductions or unmappable prefixes/heading levels block import before overwrite or archival. Recognized leading Metadata is extraction-only. For FY27, omit an exported “Notice of Funding Opportunity” cover only when the application due date, agency, opportunity name and number match the selected Metadata block in order (ignoring case and whitespace). Accept either a text cover or two standalone marks in the expected positions: the configured OpDiv acronym matching the Metadata OpDiv (acronym, full name or full name with its matching parenthetical acronym), then HHS. Match the entire OpDiv field using the spelling normalization in IMPORT-042, never a partial name, opportunity number or theme fallback. Both marks must have matching alt text. A “Table of Contents” paragraph must be followed by internal links, one per paragraph, each repeating a heading followed by a tab and page number. Either part can stand alone. Neither may remove a referenced bookmark. Other nonmetadata content before the introductory heading is rejected for a positively recognized new structure instead of discarded or renamed. Error details name the introductory heading and identify the first unassigned content in document order with a whitespace-normalized excerpt capped at 160 characters (or an image/empty-heading fallback); they distinguish this check from incorrect heading styles. Recovery explains removing template guidance or relocating applicant-facing content and that DCEAF7 table shading does not qualify for Word text-box removal. Cleanup eligibility and ordering are unchanged. Recognized new structures with peer/higher introductory child headings are rejected before generated-text cleanup; error details name the offending heading and levels and explain how to correct Word Styles and reimport. Duplication and successor copies preserve mode and section role.
- **Source:** `introductory_page.py::prepare_editable_introduction`; `content_processing.py::process_document_content`, `get_sections_and_subsections_from_soup`; `views.py::BaseNofoImportView`, `duplicate_nofo`; `models.py::Nofo`, `Section`
- **Status:** active (Builder Word only for first-time selection; authorized re-import of imported ownership can use Word or HTML). See [editable introduction behavior and verification policy](EDITABLE_INTRODUCTION.md).

  The dedicated introduction keeps its reserved heading ID during bookmark
  cleanup. Links to unique Word bookmarks inside the heading or in a
  consecutive run immediately before it resolve to the introduction. Links
  to duplicate bookmark IDs become plain text.

### IMPORT-063 — Builder Metadata source consumption
- **Type:** removal
- **Trigger:** Explicit Builder import/re-import with one or more recognized Metadata blocks under IMPORT-041.
- **Action:** Keep the intact extraction soup for field resolution, validation and the existing number-mismatch confirmation session. Use a separate content copy to resolve main heading level and build sections/subsections, removing every recognized Metadata heading and its bounded field/blank paragraphs. Preserve parent sections, incidental Metadata mentions and all following headings, prose, tables, lists, media and notes. A paragraph with images/media is not a blank separator. Links targeting only consumed IDs become plain text; links with a surviving destination are retained. No hidden subsection is added. Composer/Compare do not opt in; saved records are untouched outside authorized re-import.
- **Optional evidence:** A fresh `metadata_trace` list records detached hashes and processed-HTML element positions at the actual consumption step, including all recognized blocks, first/duplicate mapped labels, retained blanks and flattened dead-target links. Selection remains last-block/first-label. Supported intervening assistance-listing paragraphs contribute to block hashes but not mapped-field events; their independent extraction remains outside this trace. Only the isolated synthetic design host currently persists this sidecar; ordinary imports remain opt-out. It does not trace earlier Word conversion or cleanup and does not establish complete fidelity. See [Metadata provenance](design-pilot/DESIGN_METADATA_PROVENANCE.md).
- **Source:** `content_processing.py::builder_import_content`, `_metadata_block`; `views.py::BaseNofoImportView`, `NofosConfirmReimportView`
- **Status:** active (Builder only)

  Within a recognized block, the four supported assistance-listing label
  paragraphs are consumed alongside mapped fields, even when their feature
  switch is off. They do not recognize a block by themselves or change the
  independent assistance-listing lookup. Unknown labels still end consumption.

### IMPORT-039 — Writer-instructions table extraction
- **Type:** extraction
- **Trigger:** A single-cell table whose text starts with "Instructions for NOFO writers", "Instructions for new NOFO team", "Instructions for template managers" (including combined manager/writer guidance), or matches the pattern `*-specific instructions`.
- **Action:** Extracted (removed) from the document body, then matched by title to the corresponding subsection and reattached there as that subsection's "instructions" field (Composer import only).
- **Source:** `content_processing.py::decompose_instructions_tables`; application attachment remains `nofo.py::add_instructions_to_subsections`
- **Status:** active

### IMPORT-058 — Pale-blue Word instruction-container cleanup
- **Type:** removal
- **Trigger:** A Word text-box container resolves to the verified HHS master fill `DCEAF7` (one RGB level allowed for Word rounding). DrawingML resolves document theme relationships, color mappings and supported luminance/tint/shade transformations; VML reads explicit solid fills. Compatibility copies must agree on color, normalized text and link destinations/anchors; for removal of verified blue boxes only, spaces before commas and full stops are ignored (for example `GrantSolutions ,` and `OpDiv .`). Other text differences remain conflicts; tooltip/history-only differences do not create separate logical boxes. Independent grouped boxes are not deduplicated. This is per-container detection, not date, filename, agency or saved-template classification.
- **Action:** Remove the complete recognized shape or its paired compatibility container from an in-memory DOCX conversion copy, not its enclosing paragraph/run. Preserve adjacent text, bookmarks, links and images. White, unfilled and transparent boxes remain, even with instruction-like wording/styles. Unknown/conflicting fills or compatibility text are retained with a content-free review warning. Supply a conversion-only text copy for retained DrawingML boxes that Mammoth would otherwise ignore; preserve the original uploaded file and other ZIP parts. IMPORT-039 continues unchanged, including removal of recognized old instruction tables regardless of their fill. Non-instructional one-cell tables continue through IMPORT-024/IMPORT-025.
- **Source:** `word_instruction_boxes.py::clean_instruction_boxes`, called by `nofo.py::parse_uploaded_file_as_html_string`; Builder new/re-import views opt in. Composer and Compare retain their existing conversion behavior, including Composer table-guidance extraction/reattachment. No cleanup runs on saved records, views or exports.
- **Status:** active for uploaded Word documents in Builder new imports and authorized re-imports; HTML uploads are unchanged. Only the verified fill pattern is removed. Gradient/pattern fills, unresolved colors, local color-map overrides, partial transparency and unsupported representations are not inferred as instructions. Removing an option label does not remove following alternative NOFO content or resolve duplicate headings. See [compatibility evidence and production procedure](review-evidence/1089/README.md).

---

## Field Merging

### IMPORT-040 — Funding-details label/value merging
- **Type:** repair
- **Trigger:** Under an `h3`/`h4` heading whose text is exactly "Funding details", a `<p>` ending in `:` is immediately followed by another `<p>` whose text doesn't itself end in `:`.
- **Action:** Merge the two paragraphs into one (rejoins a label like "Award ceiling:" that Word had split from its value onto a separate paragraph).
- **Source:** `content_processing.py::merge_funding_details_label_value_paragraphs`
- **Status:** active

---

## Metadata Field Auto-Suggestion

These are heuristic *suggestions* pre-filled into NOFO metadata fields (opportunity number, agency, cover theme, etc.) for a human to confirm/edit — not silent content rewrites, but they follow the same "if pattern found, then value set" structure. All classified `extraction`: a value is derived from the document (or, for IMPORT-044, from the importing user's context) and used to prefill a field.

### IMPORT-041 — Label:value field scanning
- **Type:** extraction
- **SAMHSA cover fallback:** Only without a recognized Metadata block or legacy
  OpDiv label, accept the standalone “Substance Abuse and Mental Health Services
  Administration (SAMHSA)” paragraph followed by NOFO Name, Short Title and
  NOFO Number or Opportunity Number paragraphs immediately before the first
  H1 starting with Step 1. This shared suggestion never assigns an access group.
- **Trigger:** A genuine `h1`–`h6` or synthetic H7 heading reads exactly `Metadata` after whitespace/case normalization and is followed by recognized `Label: value` paragraphs. Otherwise, retain legacy label scanning (`"Opportunity Number:"`, `"Application Deadline:"`, `"Opportunity Name:"`, `"Opdiv:"`, `"Agency:"`, `"Subagency:"`, `"Subagency2:"`, `"Tagline:"`, `"Metadata Author:"`, `"Metadata Subject:"`, `"Metadata Keywords:"`). `Sub Agency` and `Sub Agency 2` are accepted alongside the unspaced legacy spellings.
- **Action:** A recognized block supplies OpDiv, Agency, Subagency, Subagency2, title (Opportunity name), number (Opportunity number), Application Deadline, author (Metadata author), subject (Metadata subject), and keywords (Metadata keywords). Read the whole paragraph including inline formatting, split at the first colon, and sanitize per IMPORT-010. Label case and whitespace are ignored. Blank paragraphs may separate fields; any heading of any level, non-paragraph element, image/media paragraph or non-label prose ends the block. Extraction retains its intact source; Builder consumes recognized blocks only in a separate section-building copy under IMPORT-063. Composer/Compare retain source content. No pagination or filename detection is used.

  **Precedence and defaults.** The last recognized block wins; the first occurrence of a repeated label inside that block wins, including an empty value. Blocks are never combined. Missing or blank mapped fields use the existing empty/default behavior and do not borrow front-page values. The existing title-preservation rule on re-import, required OpDiv validation, and first-import-only theme/cover suggestions remain in force. Without a recognized block, the legacy scanner and guarded next-paragraph OpDiv continuation are unchanged. Tagline and assistance-listing labels keep their separate existing extraction paths. PDF author/subject/keywords alone normalize whole-field curly-brace placeholders per IMPORT-048; other placeholders remain visible for correction. See [Word metadata import](WORD_METADATA_IMPORT.md) for mappings and saved-record behavior.

  **Optional evidence.** The isolated design host binds the IMPORT-063 sidecar to source/conversion hashes and compares directly assessable selected fields with saved destinations. Missing/defaulted source values remain not assessed. PDF fields reuse IMPORT-048; this evidence adds no field grammar, normalization or import behavior. Existing candidates have no reconstructed trace.

  **Builder tagline precedence.** If IMPORT-059 finds a scoped new-format Tagline heading, use that source even when blank. Otherwise retain this legacy `Tagline:` scanner and its underscore-only blank behavior. Composer and Compare keep their existing path.

  **Intervening assistance-listing fields.** The existing Assistance Listing,
  Assistance Listing Number, Federal Assistance Listing and Federal Assistance
  Listing Number labels are allowed inside a block without truncating later
  mapped fields, including when blank. They remain outside the block-owned
  field set: legacy precedence and feature-controlled extraction are unchanged.
  At least one mapped field is still required to recognize a block. Unknown
  labels, prose, media and structural boundaries still end it. IMPORT-063 uses
  the same grammar for bounded source consumption.

  **Tagline exception — underscore-only placeholders.** `Tagline:` alone gets one extra check: if the extracted value is made up entirely of underscores and whitespace (`"Tagline: _________"`, the ruled blank an HHS Word template leaves for a writer to fill in), the tagline is suggested as empty instead. In isolation this step is a **repair**, the same shape as IMPORT-048 for `{placeholder}` PDF metadata values; it's documented here rather than as its own rule because it only ever runs as part of this rule's tagline extraction. IMPORT-010's sanitization keeps underscores — they are ordinary printable characters — so without this the row of underscores would be saved as the tagline and rendered on the NOFO cover. A value that merely *contains* underscores is untouched (`"Apply by ____ to be considered"` imports as written), and no other metadata field treats underscores as blank, so an underscore-only `Agency:` still imports literally. The check lives next to `suggest_nofo_tagline()` rather than in the shared scanner precisely to keep it that narrow.
- **Source:** `content_processing.py::metadata_block_fields`, `recognized_metadata_block`, `_suggest_by_startswith_string`; application field defaults and the remaining `suggest_nofo_*` family stay in `nofo.py` (the pure opportunity-number/OpDiv readers are shared). The tagline exception remains `nofo.py::suggest_nofo_tagline`, `_is_underscore_placeholder`
- **Status:** active

  Builder captures values from the intact extraction source and consumes all
  recognized blocks only in the section-building copy under IMPORT-063.
  Image/media paragraphs end a block rather than acting as blank separators.
  Composer/Compare do not opt into consumption.

### IMPORT-059 — Scoped Basic information tagline extraction
- **Type:** extraction
- **Trigger:** Builder new import or authorized re-import has a real, immediate-child Tagline heading under Basic information, itself immediately within Step 1: Review the Opportunity. Use heading hierarchy with the resolved section level; ignore normal case/whitespace differences and allow one optional trailing colon. Other locations, nested/table headings, headings with additional text and incidental prose do not qualify.
- **Action:** Use only the immediate following paragraph, preserving inline Markdown emphasis and links and applying IMPORT-010 normalization. Consume the source heading and only that paragraph; keep subsequent paragraphs visible in a nameless body subsection rather than merging them into suppressed Basic information metadata. Do not create an empty subsection when no body remains. No immediate paragraph, an empty paragraph, a table/list/heading boundary, or an image-containing paragraph means a blank field; do not search ahead. Preserve image-containing paragraphs. Retain empty Word paragraphs until this decision, then apply normal cleanup. Inline links pass through normal source repairs and the existing generated-heading ID mapping. A present new source, even blank, takes precedence over legacy `Tagline:`. Missing new source uses IMPORT-041. Do not concatenate values, remove curly-brace guidance, enforce a word limit, add punctuation or introduce an alert/error; the field remains optional.
- **Source:** `content_processing.py::extract_basic_information_tagline`, `consume_tagline_paragraph`, `get_subsections_from_sections`; document-build ID mapping remains `nofo.py::add_headings_to_document`. Builder-only opt-in and explicit value transport remain in `views.py`. Links to the consumed heading are redirected to the visible Basic information heading, including blank-source cases.
- **Status:** active only on Builder imports/re-imports. The existing metadata contract re-suggests the tagline from the incoming document (including blank), while preserving the existing identity/theme/cover/page-break rules and transactional rollback. Opportunity-number confirmation carries the explicit source value and an intact parsed source. No migration, backfill, render-time extraction or saved-record cleanup. Composer/Compare do not opt in. See [tagline import and editing](TAGLINE_IMPORT.md).

### IMPORT-079 — Duplicate tagline subsection in Step 1
- **Type:** removal
- **Trigger:** Builder new import or authorized re-import (including opportunity-number confirmation) produces a subsection in a section whose name starts with `Step 1` (case-insensitive), the subsection has no name, and its first substantive body element is a standalone paragraph starting with `Tagline:` (case- and whitespace-insensitive, after IMPORT-010 normalization). Empty paragraphs before it are skipped. Untitled callout-box subsections qualify on the same test.
- **Action:** Remove the matching paragraph and preserve subsequent content. Omit the subsection only if no substantive content remains, then renumber the remaining Step 1 subsections. The Tagline field is unaffected: it is still suggested from the full source by IMPORT-059 or the legacy scanner in IMPORT-041. No warning or alert is shown. Titled subsections, subsections where `Tagline:` is not the first text, text such as `Taglines are…` without the label colon, and sections other than Step 1 are kept.
- **Source:** `content_processing.py::remove_step_1_tagline_subsections`, called by `get_sections_and_subsections_from_soup` when Builder opts in with `consume_scoped_tagline`
- **Status:** active only on Builder imports/re-imports. Composer and Compare do not opt in. No migration, backfill or saved-record cleanup; editors delete an existing duplicate subsection manually. See [tagline import and editing](TAGLINE_IMPORT.md).
- **Origin:** Found during manual QA review of user-imported NOFO records, most recently in a CDC NOFO, where the tagline appeared both in the Tagline field and as an untitled Step 1 subsection; see [#1327](https://github.com/HHS/simpler-grants-pdf-builder/issues/1327).

### IMPORT-042 — Cover theme suggestion
- **Type:** extraction
- **Trigger:** OpDiv name checks use `opdivs.py`: match a full name or standalone acronym within the field, ignoring case and repeated whitespace and treating “and” and “&” alike. A new import belongs to the CDC, FDA, OASH, or ONC group, or OpDiv text or the opportunity-number prefix matches a known agency (`nih`, `hrsa`, `samhsa`, `acl`, `cdc-`, `acf-`, `acl-`, `cms-`, `ihs-`, `rfa-`). CDC is recognized from the full “Centers for Disease Control and Prevention” OpDiv name or a standalone `CDC` OpDiv acronym before other theme checks. ACF is recognized from an `ACF` opportunity-number segment, the full "Administration for Children and Families" OpDiv name, or a standalone `ACF` OpDiv acronym. SAMHSA is recognized from the full "Substance Abuse and Mental Health Services Administration" OpDiv name or a standalone `SAMHSA` OpDiv acronym. IHS is recognized case-insensitively from the full "Indian Health Service" OpDiv name or a standalone `IHS` acronym. ACL is recognized case-insensitively from the full "Administration for Community Living" OpDiv name or a standalone `ACL` acronym; substrings within unrelated words do not qualify.
- **Action:** Suggest the matching portrait theme. A recognized IHS OpDiv selects `portrait-ihs-white` (IHS (Light)) before opportunity-number heuristics, including blank or placeholder numbers and conflicting agency prefixes. Existing NIH, HRSA, SAMHSA and ACL OpDiv checks retain their priority. A recognized ACL OpDiv selects `portrait-acl-white` (ACL Default) before opportunity-number heuristics, including when the number is blank, generic, a template placeholder or has a conflicting agency prefix. Existing NIH, HRSA and SAMHSA OpDiv checks retain their priority. Without a recognized ACL OpDiv, the existing `acl-` number heuristic and other agency rules remain unchanged; unmatched sources still fall back to NIH Light. Author metadata does not select a theme. Apply theme and cover suggestions only on first-time imports. See IMPORT-044 for registration-page variants. No migration or backfill changes previously imported records. CMS is recognized case-insensitively from the full “Centers for Medicare & Medicaid Services” OpDiv name (including “and” in place of “&”) or a standalone `CMS` acronym. A recognized CMS OpDiv selects `portrait-cms-white` (CMS (Light)) before opportunity-number heuristics, including for blank or placeholder numbers. The existing `cms-` opportunity-number rule selects the same theme.
  **ONC.** A new import assigned to the ONC group uses `portrait-onc-navy` regardless of agency labels in the uploaded file. The importing user's group, not document metadata, controls access. Re-import preserves the saved theme.

  **CDC.** A new import assigned to the CDC group uses `portrait-cdc-blue` regardless of the uploaded agency metadata. If the Word OpDiv identifies FDA on a CDC import or CDC on an FDA import, Builder warns the editor to check the document and keeps the group’s default theme. Re-import preserves the saved theme.

  **FDA.** A new import assigned to the FDA group uses `portrait-fda-blue`, even if the upload identifies another agency. For other groups, recognize a standalone `FDA` acronym or the full Food and Drug Administration name in the OpDiv line. The existing CDC OpDiv check runs first. An opportunity number beginning with `RFA`, `PAR`, `PA`, `PAS`, or `RFP` followed by `-FD-`, a two-digit year, and a numeric sequence also suggests FDA when no recognized OpDiv takes precedence. The start-anchored check runs before the existing CDC-number and generic `rfa-` checks; those fallbacks are unchanged. The suggestion does not change access group or reset a saved theme on re-import.

  **OASH.** First imports by OASH users use `portrait-oash-navy`. A standalone OASH acronym or the full Office of the Assistant Secretary for Health name selects the OASH theme before opportunity-number heuristics when no group default applies. CDC, FDA, and OASH imports warn when this metadata check identifies a different one of those agencies. Re-import preserves the saved theme.
- **Source:** `nofo.py::suggest_nofo_theme`, `nofo.py::suggest_all_nofo_fields`, `is_acf_nofo_metadata`
- **Status:** active

### IMPORT-043 — Cover style suggestion
- **Type:** extraction
- **Trigger:** A new import has a theme prefix of `acf-`/`acl-`/`cdc-`/`fda-`/`hrsa-`/`nih-`/`oash-`/`onc-`/`samhsa-`, or it is a new Word import assigned to the CMS group.
- **Action:** On a new import, suggest a text-only cover for those themes, or the "medium" cover for other themes. A new Word import assigned to the CMS group also starts with Text only, regardless of the uploaded document's theme metadata. Re-imports preserve the stored cover style, including when the existing opportunity number is blank or a placeholder. HTML imports and first imports assigned to other groups retain their existing defaults. HRSA theme forms offer "Text only" and "Standard image", plus the record's current legacy "Full coverage with image" cover, if any; loading the form does not update the record.

  **CDC.** The `cdc-` prefix matches every CDC theme — the portrait defaults, the division themes (NCIPC, DGHP, DHP, IOD, ORR), and the retired `landscape-cdc-*` pair — so all of them start on the text-only cover. Unlike HRSA and NIH, CDC's theme form is not restricted: all three cover styles stay selectable, and a CDC writer can switch a NOFO to "Standard image" or "Full coverage with image" at any point. This is a starting value, not a constraint. Existing records are untouched: the suggestion only runs on a first-time import, so CDC NOFOs imported before this changed keep the "medium" cover they were given.
  **FDA.** New FDA-themed notices use Text only. Standard image uses the editor’s per-NOFO upload. Builder skips automatic cover-image suggestions for FDA-themed records.

  **OASH.** New OASH-themed notices use Text only. Standard image uses a per-notice upload. Builder skips automatic cover-image suggestions for OASH.
- **Source:** `nofo.py::suggest_nofo_cover`, `nofo.py::suggest_all_nofo_fields`
- **Status:** active

### IMPORT-044 — "Before you begin" page variant suggestion
- **Type:** extraction
- **Trigger:** A new Builder import, or a Builder Word re-import where the NOFO belongs to the SAMHSA group or the incoming OpDiv identifies SAMHSA by its full name or standalone acronym.
- **Action:** Set `"era"` (**BYB page with eRA**) on Builder Word imports when the NOFO belongs to the SAMHSA group or the incoming OpDiv identifies SAMHSA. This assignment takes precedence over other defaults and replaces the saved choice on re-import. Other new imports on an HRSA theme select `"full"` for the Get started family and `"hrsa"` otherwise. New imports with other themes select `"era"` for an NIH user and `"full"` otherwise. The HRSA variant includes the registration/deadline content and an “Application and funding requirements” heading and paragraph before the final internal-links callout. Its four subsection headings are matching semantic `h3` elements below the page's `h2`. Other re-imports retain their saved variant, including with a blank or placeholder opportunity number.

  **Duplication does not re-suggest anything.** `duplicate_nofo()` clones the record, so a copy carries the saved variant forward whatever it is — a copy of a record imported before the HRSA variant existed still says `"full"`, and gets no HRSA paragraph. That applies equally to the archive snapshot a re-import takes (`is_successor=True`), which must keep the variant the record actually had. Someone can change a copy's variant by hand at `/nofos/<id>/edit/before-you-begin`.

  *Open question:* whether duplicating an HRSA NOFO should move the copy from `"full"` to `"hrsa"`, on the grounds that a duplicate is usually where the next NOFO starts. Deliberately not decided here; the behaviour above is what ships, and `tests_nofos/test_hrsa_byb.py::BeforeYouBeginOnDuplicateTests` pins it.
- **Source:** `nofo.py::suggest_nofo_before_you_begin`, `suggest_all_nofo_fields`; explicit new/re-import context from `views.py`; duplication in `views.py::duplicate_nofo`
- **Status:** active

  The family decision is independent. First-time recognized new-family HRSA
  imports use full before the NIH-group fallback; recognized legacy HRSA imports
  still use hrsa. A retained hrsa variant with the new family renders the new
  full registration body without adding HRSA-only wording.

  Imported-content ownership (IMPORT-065) does not use or expose this generated
  variant. The value remains saved for compatibility; it is not used as the
  ownership discriminator and is not silently reset to None.

### IMPORT-045 — Cover image suggestion
- **Type:** extraction
- **Trigger:** A static cover image file exists matching the opportunity number, or the title contains "pepfar".
- **Action:** Suggest that image, or the hardcoded CDC PEPFAR cover for the "pepfar" case. HRSA re-imports preserve the stored cover image, including an empty value.
- **Source:** `nofo.py::suggest_nofo_cover_image`
- **Status:** active

---

## Non-Visual Classification & Tagging

These rules don't change the visible content, but they run automatically at import time and tag the imported data — worth documenting for the same reason as the content rules above.

### IMPORT-046 — Policy-language compliance tagging
- **Context:** Titled callout boxes do not change heading ancestry. Each revision uses its own scope and parent context. A prior match points to the current slot only in its current parent context. At a historical parent, keep the review flag and report the current required provision as missing unless found elsewhere. A fragment or placeholder match alone never authorizes omission.
- **Legacy templates:** New imports use the introductory family captured by IMPORT-062 before tagging subsections. Check the same references as for current templates, but require a configured, matching parent before omitting any body. A blank parent setting retains otherwise matching wording for review. If a heading remains after all its wording is deleted, clearance still shows the review notice below the heading.
- **Type:** tagging
- **Trigger:** Builder import with `config.HHS_NOFO_POLICY_EXPORT_ENABLED`. Clearance export repeats the same comparison in memory against current content and references; neither pass edits the author's text.
- **Action:** Tag the subsection as `intact`, `may_be_altered`, `matches_prior_version`, `possible_rename` or `none`. A matched current slot counts as present even when flagged. No slot gets credit for an ambiguous match. Missing warnings apply only to required slots.
- **Heading:** For a whole subsection, compare the current slot name and **Approved headings** (one approved alternative per line) ignoring case and repeated or surrounding whitespace. A historical name is not an approved alternative. Set **Parent heading** to the nearest preceding higher-level heading, or the section name for a top-level child. Leave it blank only when location does not matter. An unrecognized heading with a unique exact fixed body under the configured parent signals a possible rename, never approval. This is not a hierarchy or heading-order audit.
- **Body:** Collapse whitespace, line and paragraph breaks; normalize smart quotes, dashes and nonbreaking spaces. Inline styling does not add spaces. Keep case, punctuation, citations, numbers and word boundaries. Compare complete prose variants exactly, without a similarity threshold. Lists (including marker, order and nesting), tables and other non-prose structures stay visible: plain text cannot verify structure. Fragment scopes and `{placeholder}` spans can still identify text within mixed content; do not configure them for whole-body omission.
- **Links:** The default **No links expected** flags linked prose. Select **Optional links** only when neither presence nor destination is governed. **Required link** needs exactly one link with the unique **Required link label** and exact **Approved destination** URL. A missing link, different destination or incomplete configuration stays visible. For locally supplied destinations leave the URL blank for manual review. Multiple required links and variant-specific destinations need separate verification; keep them visible.
- **Pilot configuration:** For [#1546](https://github.com/HHS/simpler-grants-pdf-builder/issues/1546), record current alternatives separately from historical names, parent context and link requirements in the private inventory. Verify those settings on each new revision before enabling omission. Leave uncertain provisions out of the omission set.
- **Source:** `policy_language.py::tag_section`, `detect_policy_language_status` and `refresh_policy_language_tags`; import via `nofo.py::_build_document`.
- **Status:** active, gated behind `config.HHS_NOFO_POLICY_EXPORT_ENABLED`.

See the [policy language guide](POLICY_LANGUAGE.md) for clearance examples and reference maintenance.

### IMPORT-047 — Composer variable extraction
- **Type:** extraction
- **Trigger:** A subsection body (Composer import only) contains `{Prompt text}` or `{List: label}` placeholder syntax.
- **Action:** Parsed into named "variables" (slugified into keys) that content-guide writers fill in later; the subsection's `edit_mode` is set to `"variables"`, `"full"`, or `"locked"` depending on whether variables or the word "insert" are present.
- **Source:** `composer/models.py::extract_variables`, consumed in `nofo.py::_build_document`
- **Status:** active (Composer-only)

### IMPORT-048 — PDF metadata placeholder normalization
- **Type:** repair
- **Trigger:** A suggested PDF metadata value (author/subject/keywords) is a whole-field curly-brace placeholder, e.g. `"{insert author}"`.
- **Action:** Normalized to an empty string rather than importing the literal placeholder text.

  Scope note: this covers the curly-brace placeholder form on the three PDF metadata fields only. The other placeholder form the templates produce — a ruled blank that converts to a run of underscores — is handled separately, and only for the tagline, under IMPORT-041. No single rule normalizes placeholders across every metadata field; each one is opt-in by design, so an unexpected value is left visible for a human to correct rather than silently dropped.
- **Source:** `pdf_metadata.py::normalize_pdf_metadata_value`, consumed by `nofo.py::suggest_nofo_author/subject/keywords`
- **Status:** active

---

## Related, But Out of Scope

The rules above cover **import time** only. A separate, parallel layer of "if pattern, then transform" rules runs at **render/view/export time** instead — every time a NOFO is displayed, edited, or exported to PDF/DOCX, via `nofos/nofos/templatetags/*.py` (e.g. `add_classes_to_tables.py`, `convert_paragraphs_to_hrs.py` turning literal `page-break`/`column-break` paragraph text into styled `<hr>` markers, `replace_unicode_with_icon.py`, `truncate_anchor_links_for_docx.py` truncating bookmark ids to Word's 40-character limit on export, and `add_footnote_ids.py` reformatting footnote reference links for display). If this document's scope is ever widened to "everything automatic," those belong in a sibling document (e.g. `RENDER_EXPORT_RULES.md`), kept clearly separate from import-time behavior since they run on every page view rather than once at upload.

`nofo.py::get_nofo_action_links` is also outside the import pipeline. The Add Appendix menu action creates a fixed, empty section after import; it does not transform an imported Word document and has no `IMPORT-NNN` rule.

The view-time link-checking functions are worth calling out here because they are frequently mistaken for import rules, and because what counts as "broken" changed in [#908](https://github.com/HHS/simpler-grants-pdf-builder/issues/908):

- **`nofo.py::find_internal_link_issues`** separates broken links from links to bookmarks in otherwise blank paragraphs. The latter appear in **Check links** for editorial review, not as broken links or automatic repair candidates.

- **`nofo.py::find_broken_links`** reports links that were *supposed* to resolve inside the NOFO but don't — `#`-fragments with no matching id, root-relative `/…` paths, `bookmark://…`, and `file://…`. These power the "some internal links are broken" warning panel on the edit page.
- **`nofo.py::find_external_links`** reports every link pointing *outside* the NOFO, and powers the "Check external links" page. **Google Docs URLs (`https://docs.google.com/…`) belong here, not in the broken-internal-link panel** — they are ordinary external destinations and are status-checked like any other. Listing them in both places double-counted them and implied a NOFO-internal problem that didn't exist.
  - Links that name **no destination at all** are reported here too, flagged `invalid_destination`, so they render as "no destination / not checked" and are **never requested over HTTP**. Three shapes count: `about:blank` (what Word and Google Docs write for a hyperlink whose target was never filled in), an empty or whitespace-only href (markdown `[text]()` or `[text](   )`, or raw `<a href="">`), and an `<a>` with no href attribute at all. Each is a defect in the source document, not a broken anchor into the NOFO. Two anchors are deliberately *not* reported: one with no visible link text (nothing a designer can see or fix) and an href-less anchor carrying an `id`/`name`, which is a bookmark **target** rather than a link.
  - Editors can save one external destination at a time from the checker when the occurrence can be isolated in the saved subsection. The in-place save rechecks only that URL if status checking was enabled. See [Check external links](EDITOR_TASKS.md#task-link-check-external).

All of that is a *classification* change only: nothing in the `.docx` import pipeline rewrites or removes these links, so none of it gets an `IMPORT-NNN` entry. If you are looking for why a Google Docs link stopped appearing in the broken-links count, this is it — it moved categories, it was not silently dropped.

Two things worth knowing when tracing one of these by hand, because they make the same link look different at different stages:

- **Import flattens some of them.** The HTML→Markdown conversion (`nofo_markdown.py`) drops the `<a>` entirely for an empty or missing href, so `<a href="">Apply here</a>` is stored as the plain text `Apply here`. A whitespace href survives as `[Apply here](   )` and re-parses as `href=""`; `about:blank` survives intact. So an empty/missing href generally reaches a stored body only when it is authored in the editor, not when it arrives from a `.docx`.
- **The editor's sanitizer strips two schemes.** martor's bleach pass allows only `http`, `https` and `mailto`, so in the *rendered* edit page both `about:blank` and `bookmark://…` arrive href-less. The inline highlight (`templatetags/add_classes_to_links.py`) therefore cannot tell which scheme a bare `<a>text</a>` started as, which is why every no-destination link gets the same "Link with no destination" tooltip rather than a scheme-specific one.

The [empty Endnotes deletion confirmation](EDITOR_TASKS.md#task-endnotes-delete) reuses IMPORT-071’s reference check on current saved content. This advisory check does not change the import rule or edit references.

One more view-time rule is worth calling out because it shares detection logic with IMPORT-050/IMPORT-051: **`nofo.py::find_endnote_issues`** reruns the same bracketed-endnote analysis (`endnotes.py::analyze_endnotes`) fresh against a NOFO's *saved* content every time its detail page is viewed, surfacing warnings (missing/duplicate/empty/malformed/conflicting markers, non-sequential numbering, missing return links) without changing stored content or ids. It's what powers the `unconverted_footnotes` warnings shown in the editor — not an import transformation itself, but the reason a NOFO's endnote warnings can change after import without anyone re-importing it. Warning links use the affected rendered subsection when it has an editor anchor; otherwise they fall back to the containing section so every fragment has a target on the edit page.

The saved-content caller opts into a format review within Endnotes sections and
subsections (including nested headings, stopping at the next peer/higher heading).
Headings and their inline formatting/link descendants are not citation blocks;
content following nested headings remains in scope.
It reports the first unrecognized nonempty block per subsection with a bounded
plain-text excerpt. Native note lists with IDs/return links, bracketed manual
citations and continuation blocks, and legacy Google Docs bracketed citations
are accepted; existing relationship checks remain independent. This opt-in
does not run during import conversion or change saving, content or IDs.
