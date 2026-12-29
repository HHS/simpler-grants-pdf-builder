# Select all in the subsection toolbar

[Issue #1587](https://github.com/HHS/simpler-grants-pdf-builder/issues/1587) · December 28, 2026 · baseline `dd76aaa0` and `codex/1587-select-all`.

| Tab | Before | After |
| --- | --- | --- |
| Editor | [Source](before-editor.png) | [Source with Select all](after-editor.png) |
| Preview | [Rendered content](before-preview.png) | [Rendered content with Select all](after-preview.png) |

For current implementation guidance, see [Maintaining the subsection editor](../../SUBSECTION_EDITOR.md).

## Follow-up after #1588

The toolbar button shown in the after screenshots was removed following an
iOS report. Tapping the button selected the text without opening the menu,
and tapping the editor cleared the selection. The original emulation below
started by tapping inside the editor first. These screenshots and results
document the earlier implementation.

## Method

Captured the widget in Chromium at 440 CSS pixels (2×) before activation.
The local harness rendered Martor 1.9.2 with Django 5.2, Builder's toolbar
settings, styles and scripts, synthetic Markdown and a local Python Markdown
response. This isolates the widget from the rest of the form and the live service.

To repeat on the subsection edit page, enter a bold heading, a paragraph,
a list and a link. Test empty and short content, then repeat paragraphs until
the final marker is offscreen. Compare both tabs at normal size and fullscreen.
Use distinctive first and last lines to check the selection boundaries.

## Results and limits

- Chromium, Firefox and WebKit passed source and rendered selection, repeat
  activation, empty input, keyboard activation in fullscreen and toolbar
  bounds checks at widths from 320 to 1280 CSS pixels. Right-click events
  remained uncanceled in both tabs before and after the change. This checks
  event handling, not the contents of the operating system menu.
- In Chromium, copy matched the entire source, cut emptied the editor and
  paste replaced the selection. The Preview clipboard HTML retained bold
  text, list items and a link.
- In Chromium Pixel 5 emulation with clipboard permissions, tap in the editor,
  tap **Select all**, open Ace's **…** menu and choose **Paste**. This replaced
  all 251 and 1,144 characters in the two samples. A separate long-press in
  the text cleared selection on release with both Ace's original Select All
  and the new button. Use the menu directly after selecting.
- Still to verify on physical iOS Safari and Android Chrome: long-press,
  selection handles, clipboard prompts, copy, cut and replacement paste.
  Also check desktop Safari and paste into Word or rich-text email.
