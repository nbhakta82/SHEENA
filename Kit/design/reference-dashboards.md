# Reference dashboards: study them before you build

The colours and type in `tokens.css` are not a design. The design is in three live pages, each with its own role.
**Before writing any dashboard or figure, open all three, look at every tab, and write down what you will borrow.**
Do not work from the tokens alone.

| Reference | Use it for | Address |
|---|---|---|
| **CHEMO dashboards** (the lead's) | Look and feel: layout, type, colour, spacing, filters, cards, footer, tone | https://nbhakta82.github.io/CHEMO-Dashboards/#trk/overview (other tabs: change the part after `#`, for example `#globe/overview`) |
| **Relapsed Hodgkin lymphoma model** (a colleague's) | What a decision-model dashboard shows and lets the reader do: presets, sliders, trajectories, tornado, Markov trace, calibration table | https://sites.google.com/view/p-hodgkin-relapse/full-page-embed |
| **Hodgkin lymphoma late-effects model** (the lead's, from this kit's worked example) | The pattern, not the standard: how a page made with these starters sets out fixed results beside the results a setting selects, labels each view with its run, and uses the side panel | https://nbhakta82.github.io/HodgkinLifeModel/ (it computes in the browser: wait for it, `--wait-text Simulating`) |

The first is the standard for the look and the second for what a model's page holds. The third was made with this
kit, so it shows how the pieces go together and is not a standard for either: where it differs from the first two,
follow them, and a fault seen in it is a finding, not a precedent.

If the lead names a different reference, use that one and record it in `decisions.md`. If a page cannot be opened
(no network, moved), ask the lead for screenshots or the page's source. Do not invent a look from memory.

## How to study a reference

`skills/model-dashboard/capture_dashboard.py` does steps 1 and 2 for any page, a reference or the project's own:
`python skills/model-dashboard/capture_dashboard.py ADDRESS_OR_FILE --out work/ref/NAME --widths 1440,1024,390` clicks
every tab (inside a frame too), screenshots each at each width, and writes each tab's text and its controls. A page
that computes in the browser is waited for with `--wait-text`. `skills/model-dashboard/SKILL.md` has the checklist to
go through with the captures and the order of work.

1. **Open it in a real browser** and click every tab and control. Headless Chrome through Playwright works
   (`channel="chrome"` if its own browser cannot be downloaded). The editor's built-in browser may refuse local files.
2. **Screenshot every tab** at 1440 pixels wide. Keep the images with the project's working files, not in the SHEENA folders.
3. **Read what the page does, not only what it looks like**: computed font family, sizes and weights; the colours in
   use; card padding and gaps; how a chart is sized; what the filters do; what the footer says.
4. **List the components** you will reuse (see the traits below) and the ones you will not, with a reason.
5. **Build the first version, then screenshot yours at the same width and compare side by side.** Fix every
   difference you cannot defend: fonts that did not load, text that changes size from chart to chart, tables cut
   off at the edge, raw markup on screen, uneven gaps. Screenshot yours at 390 pixels wide as well, as a phone shows it.
6. **Record in `decisions.md`** which reference was used, what was borrowed, and anything the lead chose to do differently.

## Traits of the CHEMO look to match

- **Header.** White, the title in bold navy capitals, a one-line subtitle, a 3 px navy rule below, then a thin band
  with the scope and a small tinted pill for the state of the work.
- **Tabs.** Uppercase, letter-spaced, one red underline on the open tab.
- **Filters.** A panel on the left with "Reset all". On the CHEMO pages, controls that do not apply to the open tab
  are dimmed. For a model dashboard the lead chose otherwise: a setting that does not apply is not shown
  (`dashboard.md`, "The settings panel").
- **Hero.** A navy gradient block with a one-sentence message and outline buttons, a red line under it.
- **Cards.** White, thin border, light shadow; title in the card-title blue, one sentence under it saying how to
  read it; a round "save image" button at the top right. Headline numbers sit in cards with a coloured top border.
- **Type.** One typeface (Open Sans, embedded in the page). Body 12 to 14 px, card titles 17 px, headline numbers
  34 px. Never scale a chart's text with its width: draw each chart at the width of its card.
- **Footer.** A fixed navy bar with the caution, the state of the work, the version number and the engine fingerprint.
- **Tone.** Plain labels, units on every number. The caution is always visible in the footer bar and is said once
  (`dashboard.md`); it is not repeated on charts and tables.

## What the second reference teaches about content

Presets for the main scenarios; a few sliders with ranges the lead has set; the decision structure drawn; patient
or cohort trajectories; late events by age; a tornado chart and subgroups; the state trace; a calibration table
against published values. Take the ideas that suit the question. Anything that recalculates needs the parity test
in `dashboard.md`, and anything run live is labelled exploratory.

## Why this page exists

The first Hodgkin dashboard was built from the tokens and the notes, without opening the CHEMO pages. It came out with
charts stretched to the width of the card (text from 11 to 30 px), a font that was named but never loaded, raw table
markup on screen and a table cut off at the edge. The lead had to ask for a redo. Looking first would have avoided it.
