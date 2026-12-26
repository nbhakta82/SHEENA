---
name: house-style
description: The house style for everything people look at in the lead's work - web pages and websites, dashboards, forms, figures and diagrams, PDFs and slides - in SHEENA projects and in the lead's other St. Jude Global sites. Use when making or changing any of these, when asked whether something "keeps to the UI rules", "looks like the others" or "conforms", when splitting a long web page into several, and before handing over a picture or a page. Covers where the rules are, the colours, type and page frame, figures, a check that measures instead of judging by eye, and the second look.
---

# House style: pages, figures and websites

One look across the lead's work, so that a dashboard, a form, a diagram and a website read as one family and a reader
learns them once. The rules below are short; each points to the one file that holds the detail. Where this page and
that file differ, the file wins: say so, and correct this page.

Paths are from the SHEENA kit folder (two folders above this file; on the lead's computer
`Microsimulation AI Toolkit/Kit/`). A SHEENA project holds the same tools in its own `tools/`.

## Where the rules are

| What | The one source |
|---|---|
| Colours, typeface, corner radius, shadow | `design/tokens.css` |
| The name, the logo, "Built with SHEENA", the St. Jude Global logo | `design/brand.md` |
| Dashboards: layout, views, footer, review | `design/dashboard.md`, `skills/model-dashboard/SKILL.md` |
| The pages the lead holds up as the standard | `design/reference-dashboards.md` |
| Words on any page or form | `AGENTS.md`, "How to write to people"; `tools/plain.py` |
| Forms and editable PDFs | `tools/form.py`, `tools/fillable_pdf.py`, `playbooks/questions-to-others.md` |
| A diagram drawn from a list, as an example | `tools/draw_process.py` (draws `design/process-map.svg`) |

A site or project with its own brand (a partner's, such as the SJCARES Registry) keeps its colours in a tokens file of
its own with the same roles (titles, links, emphasis, cautions, favourable, text, muted, backgrounds), and follows
everything else here. Check it with `--tokens` (below).

## Colour

- Only colours from the palette. A new colour is added to `tokens.css` with what it is for, never written once into a
  page or a tool. Near-copies (a slightly different navy or grey) are mistakes: use the token.
- Roles: navy for titles and the main series; blue for links, controls and a second series; red for emphasis and the
  thing under discussion; amber for cautions, gaps and placeholders; green for what is favourable or done; teal,
  purple and orange for further series; grey (`--text-muted`) for what is secondary.
- Text must be readable on what is behind it: a contrast of at least 4.5 to 1 (3 to 1 for large text). Green or amber
  words on a pale tint are too faint: use `--green-dark` or `--warn-text`. White words go only on navy, dark green,
  red or muted grey.
- Colour never carries meaning alone: a label, a shape or a line style says the same (for readers who do not see
  colour, and for print in black and white).

## Type

- Open Sans, from the local file in `design/fonts/` (no request to an outside font service). In CSS, `var(--font)`.
- Titles bold; text regular. On screen, text 15 to 16 px and never under 11 px; in a picture never under 9 px; in
  print never under 9 pt.

## The frame of a page or a website

- A white header that stays at the top: the logo (the St. Jude Global logo on white, apart from the SHEENA logo; on a
  dashboard the header names the model instead) and a menu of short links in capitals. The page the reader is on is
  marked in the menu (`aria-current="page"`).
- **The menu can be reached at every width.** On a phone it scrolls sideways or opens from a button; it is never
  simply hidden.
- **Several pages rather than one long one** once a site has more than about five sections, or a reader must scroll
  past things they did not come for: a short home page that says what it is and links to the rest, each page with its
  own menu and a way home, and one shared style sheet that loads `tokens.css`. The models are the SJCARES Registry site
  (`https://nbhakta82.github.io/SJCARES-DHIS2/`, with `setup.html` beside `index.html`) and the SHEENA website. An old
  address with a `#section` still arrives at the right page.
- A small red label in capitals over a navy title; a lead paragraph in grey; white cards with 8 px corners and the soft
  navy shadow; a coloured top or left edge marks a kind of card. A navy footer with the full name and the institution.
- Nothing scrolls sideways at 390 px. The header, tabs and footer leave most of the window to the content: on a
  dashboard, measure their share at 1440, 1024 and 390 px. On a phone a button or link a finger must hit is 40 px high and
  the footer drops the files' fingerprint.
- Evidence tabs follow the results in this order: Methods, Model, Audit, How AI was used. A control that decides what a tab
  shows sits at the top of the tab, not only in the side panel; a long text is read one section at a time with a contents
  list and Previous and Next (`design/dashboard.md`, "A long text view").
- Paths are relative, so the page works from its folder and from its website.

## Figures and diagrams

- SVG, drawn by a script from a list or a table, never by hand, so that it can be drawn again when the list changes.
  The page that shows a figure and the figure say the same (`tools/draw_process.py` checks this for its own).
- A title that says what it shows. One message per figure. Direct labels where they fit; otherwise a key that names
  every colour and mark used, in words a reader new to the work understands.
- Every label inside its box, clear of other labels, and never crossed by a line (a white outline,
  `paint-order: stroke`, where a label must sit on a line). Uncertainty as a range.
- For slides and documents, a PNG at twice the size, made from the SVG.

## Measure; do not judge by eye

Before a picture or a page is handed over:

1. `python tools/check_look.py FILE ...` (an `.svg`, `.html`, `.css`, or a tool's source). It finds colours outside
   the palette and another typeface; and, in a browser, text on text, text spilling out of its box or the picture,
   text too faint or too small, and, on a page at 1440, 1024 and 390 px, a sideways scroll, a menu that cannot be
   reached and a picture that did not load. For a site with its own palette: `--tokens path/to/its-tokens.css`.
   Exit code 0 when nothing is found.
2. A dashboard: also `tools/check_dashboard_layout.py` and the project's dashboard check (`design/dashboard.md`).
3. A printed page: `tools/print_pages.py`, which checks the text of each page.
4. A second look at the picture: a fresh session, on a different AI model where possible, looks at the PNG and says
   what is cut, crossed, faint, unbalanced or unclear; check what it says before acting on it. A page that goes on a
   public website has the review in `playbooks/review.md` first.
5. Say what was measured, what was looked at, and what was not.

## Outside a SHEENA project

The same rules hold for the lead's other pages and websites. Use the checker from the kit:

    python3 "PATH/TO/Kit/tools/check_look.py" index.html setup.html --tokens site-tokens.css

On the lead's Macs this skill is linked, with his other skills, into the folders each assistant reads
(`~/.claude/skills`, `~/.copilot/skills`, `~/.agents/skills`) by the script in his OneDrive folder `AI skills`
(`link-skills.sh`; `--check` shows what each tool can see). On a Mac where a session cannot find it, run that script
once; do not link it by hand. For a dashboard, the lead's `data-dashboard` skill holds his rules for any results page
and comes before this one where they differ.
