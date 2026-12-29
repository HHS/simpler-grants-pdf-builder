# Maintaining the NOFO Builder subsection editor

Use this guide to change the toolbar, diagnose Preview differences or update
the editor dependencies. For author instructions, see [Edit a subsection](EDITOR_TASKS.md#task-subsection-edit)
and the [Markdown FAQ](NOFO_BUILDER_FAQ.md#text-editor-and-markdown).

## Where to make a change

| Change | Start here | Scope |
| --- | --- | --- |
| Choose built-in buttons, change enabled features or configure Markdown extensions | [Martor settings](../nofos/bloom_nofos/settings.py) — `MARTOR_TOOLBAR_BUTTONS`, `MARTOR_ENABLE_CONFIGS` and `MARTOR_MARKDOWN_EXTENSIONS` | Shared by Martor widgets. Check other pages before changing defaults. |
| Add a control to the existing subsection edit page | [Edit template](../nofos/nofos/templates/nofos/subsection_edit.html) and [subsection_edit.js](../nofos/bloom_nofos/static/js/nofos/subsection_edit.js) | This page loads the script. The [create page](../nofos/nofos/templates/nofos/subsection_create.html) and [Composer](../nofos/composer/templates/composer/subsection_edit.html) load their own scripts. |
| Change layout, focus or wrapping | [Builder styles](../nofos/bloom_nofos/static/styles.css) — search for `.main-martor--container` and `.subsection-select-all` | Several screens share the container. Scope new styles to the relevant control. |
| Change a warning | [Callout and note controls](../nofos/bloom_nofos/static/js/nofos/callout_choice.js), [word warning](../nofos/bloom_nofos/static/js/nofos/subsection_edit.js) and [server checks](../nofos/nofos/views.py) | Keep initial and live warnings consistent. The server also validates the submitted choices. |
| Change Composer placeholder highlighting | [Composer variable handling](../nofos/bloom_nofos/static/js/composer/martor-curly-variables.js) | Composer adds highlighting and a variable list. Check the [Markdown extension](../nofos/bloom_nofos/markdown_extensions/curly_variables.py) when changing placeholder syntax. |

## How the body moves through the editor

1. **Open.** `NofoSubsectionEditView` renders [SubsectionEditForm](../nofos/nofos/forms.py).
   Its optional `body` field uses Martor. The installed Python package supplies
   the widget markup, including the tabs and toolbar.
2. **Edit.** [Martor's Bootstrap script](../nofos/bloom_nofos/static/martor/js/martor.bootstrap.js)
   starts Ace in Markdown mode with line wrapping. It hides the original textarea
   and copies Ace's value into it on change. Read the current source from Ace.
   For edits, use Ace's editing operations so change listeners and undo continue to work.
3. **Preview.** Martor sends the current source to the [Markdown endpoint](../nofos/bloom_nofos/urls.py)
   on initial load and when the Preview tab is clicked. While the request is
   pending, the pane can still contain the previous response. Martor marks it
   with `martor-preview-stale` and clears that class when it installs a nonempty response.
4. **Save.** Preview leaves the saved record alone. **Save subsection** submits
   the form, including the textarea and version token. The form normalizes
   checkbox glyphs. The view checks for concurrent edits before writing.
   Preserve [conflict recovery](EDITOR_TASKS.md#task-subsection-resolve-conflict)
   when adding controls.

### When Preview differs from the PDF

Compare the Editor source, the rendered Preview and the saved NOFO separately.
For example, the saved view and PDF apply [points column styling](TABLES.md#points-columns)
that the inline Preview skips. If a table looks different, check where the
class first appears before changing the Markdown or the editor CSS.

## How to add a toolbar action

Use **Select all** as a worked example.

1. Find `textarea[name="body"]` in the edit form and use its closest
   `.main-martor` widget. Martor generates a suffix for the field ID.
   Keep the lookup independent of the heading, which can be absent.
2. Insert a named `button` with `type="button"` so it cannot submit the form.
   Select all sits immediately before `.markdown-toggle-maximize`. Check
   for the required elements first. A conflict comparison can have no editor.
3. Check the active pane **when the user activates the control**. Ace can
   initialize after `DOMContentLoaded`. Look up the initialized editor at
   that point or wait for it before subscribing to change events.
4. In Editor, focus Ace and call `editor.selectAll()` to include offscreen
   source. In Preview, call `selectAllChildren(preview)` on the browser
   selection to include only rendered content. Skip blank source and stale
   previews. Keep the action out of the surrounding form and page navigation.
5. Keep the handler on the button. Ace and the browser already manage
   long-press, right-click, selection handles, keyboard shortcuts and clipboard
   commands. A second tap in the text can clear a selection. Test the existing
   **…** menu directly after selecting on touch devices.

## How to check a change

From the repository root, run the focused tests and then the JavaScript suite.

```sh
node --test tests/js/subsection_edit.test.cjs tests/js/callout_choice.test.cjs
node --test tests/js/*.test.cjs
```

The unit tests use stand-ins for the widget. Check the real interaction too.

- Try an unnamed subsection, an empty body, and several screens of mixed HTML
  and Markdown with distinct first and last lines. Verify copy and replacement
  include both markers. Check undo before saving.
- Switch tabs repeatedly. Copy Preview into a rich-text destination and
  check links, lists and emphasis. Confirm the source stays unchanged.
- Check keyboard focus, Enter and Space, fullscreen and narrow layouts.
  Compare partial selection and the contextual menu before and after the change
  on desktop, iOS Safari and Android Chrome. Record which checks used emulation.
- Check [the original Select all screenshots and test notes](review-evidence/1587/README.md)
  for a reproducible example and limits of browser automation.

## Upgrading Martor or Ace

Check the [Python dependency guide](UPDATING_PYTHON_DEPENDENCIES.md) for Martor.
The installed widget and the repository's browser assets can change independently.
The edit template loads [bundled Ace](../nofos/bloom_nofos/static/plugins/js/ace.js)
and [minified Martor JavaScript](../nofos/bloom_nofos/static/martor/js/martor.bootstrap.min.js)
and [CSS](../nofos/bloom_nofos/static/martor/css/martor.bootstrap.min.css).
Editing only an unminified file leaves the served assets unchanged.

Compare the generated markup, selectors, initialization timing and Preview
response handling with the previous version. Search for templates loading
the shared bundle with `git grep -l 'martor.bootstrap.min.js' -- '*.html'`.
Check those screens for regressions, including [Bootstrap typography](UI_PATTERNS.md#typography-when-an-editor-loads-bootstrap).
