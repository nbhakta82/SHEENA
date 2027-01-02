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
| A board's own color, in two styles, as an example to try | `design/board-colorings.html` |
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
  red, muted grey or a board's own deep color (below).
- Colour never carries meaning alone: a label, a shape or a line style says the same (for readers who do not see
  colour, and for print in black and white).

## A board's own color

The lead, December 31, 2026. Dashboards of one family keep one look and differ by one color, so that a reader tells the
boards apart. Navy stays the default. For another board its owner chooses a style and a color from a mock-up with
example numbers; `design/board-colorings.html` shows both styles in four colors. Others may choose differently: every
choice below is open to every board.

- **The board color** is any deep color: white words on it reach 4.5 to 1, and it has a pale tint on which black words
  do. Not red (it means an adverse outcome) and not amber (a caution). Take it from the palette or from St. Jude's own
  pages and give it a token with its role. In the palette now: deep purple `--purple-deep`, dark green `--green-dark`,
  teal `--teal`, deep blue `--title`, with the tints `--purple-tint`, `--green-tint`, `--teal-tint`, `--bg-tint`.
- **Below the banner there are two colors only:** black text (`--black`; notes `--grey`; the track behind a bar
  `--grey-pale`), and the board color for the board's name, the small labels in capitals, the open page, the large
  figures, links and the footer. No second accent and no blue labels.
- **Style A, dark banner:** the banner of the finding is filled with the board color, with white words. No pale tint
  anywhere. A caution's first words are black under a black rule.
- **Style B, pale banner:** the banner is the pale tint of the board color, with black words and the key number in the
  board color; the open page in the menu may carry the tint. The rest as in style A.
- **Red keeps one meaning:** an adverse outcome, or the series under discussion. Ordinary bars take the board color; on
  a green or teal board they are black, because a reader who cannot tell red from green would not tell the bars apart.
- **Green as a board color** no longer says "favorable" on that board: say it in words. A green banner over adverse
  outcomes can read as good news, the dark one more than the pale one; say so once to the owner, who then decides.
- Give the mark of a range on a bar a white edge, so that its lower end shows on a dark bar.
- A project writes its choice once, as roles in its own tokens file (the board color and its tint); its pages read the
  roles and never a color. Measure the contrast of every pairing, and check the page (below) in the chosen style.

## Type

- ARIA Guide pages and mock-ups: St. Jude Sans, the same files and weights as ariaguide.org, with Arial as fallback. Everything else: Open Sans, from the local file in `design/fonts/` (no request to an outside font service). In CSS, `var(--font)`.
- Titles bold; text regular. On screen, text 15 to 16 px and never under 11 px; in a picture never under 9 px; in
  print never under 9 pt.

## Spelling and dates

Every public page from now on is written in American spelling (tumor, center, program, leukemia, pediatric, color,
organization), and its dates are written month, day, year (December 30, 2026). Official names stay as their owners write them (International Society of Paediatric Oncology). Ids in
page addresses and file names are not renamed, so links already sent still work. Ask the lead before changing a page
already published (the lead, 30 December 2026).

## The frame of a page or a website

- A white header that stays at the top: the logo (the St. Jude Global logo on white, apart from the SHEENA logo; on a
  dashboard the header names the model instead; a site that gathers other work: below) and a menu of short links in capitals. The page the reader is on is
  marked in the menu (`aria-current="page"`).
- **The menu can be reached at every width.** On a phone it scrolls sideways or opens from a button; it is never
  simply hidden.
- **Several pages rather than one long one** once a site has more than about five sections, or a reader must scroll
  past things they did not come for: a short home page that says what it is and links to the rest, each page with its
  own menu and a way home, and one shared style sheet that loads `tokens.css`. The models are the SJCARES Registry site
  (`https://nbhakta82.github.io/SJCARES-DHIS2/`, with `setup.html` beside `index.html`) and the SHEENA website. An old
  address with a `#section` still arrives at the right page.
- **A dashboard** takes the look of the lead's childhood cancer burden page and St. Jude Global Observatory (29 December
  2026): a white page, navy rules in place of boxes, shadows and coloured edges, large light headings, large bold
  numbers, and one navy band for each view's finding. No beige. Put `design/observatory-look.css` at the end of the
  page's `<style>`; the details are in `design/reference-dashboards.md`.
- **Every dashboard carries the same three links in a slim strip above its header** (the lead, 31 December 2026,
  after a prototype on four dashboards): St. Jude Global, Observatory, Data library, in that order and with those
  words, at the right, ending where the logo ends. 28 px high on a desktop; 40 px on a phone, where the links spread
  across the width. Pale ground (`--bg`), a hairline under it, 11 px capitals at weight 600 in navy. The links open in
  a new tab. The header's logo stays the dashboard's own (the St. Jude Global logo where it has none). No "Copy link"
  button. The Observatory itself does not carry the strip. The strip and its style: `design/site-links.html`,
  `design/site-links.css`.
- **A site that gathers other work** (a front door to several dashboards, a data library, a catalog of sources)
  takes the look of the St. Jude Global Observatory (`https://nbhakta82.github.io/StJudeGlobalObservatory/`; the
  lead, 29 December 2026: "visually interesting and modern but without looking like AI generated"). Ask the lead
  which look a new site takes. What differs from a dashboard:
  - **Bands, not cards.** Full-width bands, white and a warm paper (`--paper`, rules in `--paper-line`), at most one
    navy band. Items sit under a thin navy rule: no box, no shadow, no colored edge. Corners 4 px. The paper is for
    a website's bands only; a dashboard has no beige.
  - **Light, large headings.** Open Sans at weight 300: page titles 28 to 44 px, the home headline up to 68 px,
    headline numbers 40 to 72 px. Section titles at weight 600. The small red label in capitals over a title stays.
  - **The header.** The site's name at the left in two lines, the second bold; the menu in capitals with a red
    underline on the open page; at the right the hospital's own logo, unaltered, behind a thin rule and linked to
    https://www.stjude.org/. A link to St. Jude Global's website (https://global.stjude.org/en-us/) closes the
    menu and stands in the footer.
  - **One finding first.** The home page opens with one finding: two large numbers side by side, each with its
    source and year. It does not open with a list of what the site holds.
  - **A map of how the work feeds itself**, drawn from a list: a true circle for a loop, round stations on it,
    rectangles off it. Every arrow starts and ends on an edge and meets it squarely; solid for what is in use,
    dotted for what is planned. A box opens a panel beside the map (a strip at the foot on a phone).
  - **Maps of countries** in five classes, `--seq-1` to `--seq-5`. A country without a figure is `--none`, never zero.
  - **The state of the work** is one small amber label in the navy footer, said once.
- **Any other page** (a document, a form, one project's website): a small red label in capitals over a navy title; a
  lead paragraph in grey; white cards with 8 px corners and the soft navy shadow; a coloured top or left edge marks a
  kind of card. A navy footer with the full name and the institution.
- Nothing scrolls sideways at 390 px. The header, tabs and footer leave most of the window to the content: on a
  dashboard, measure their share at 1440, 1024 and 390 px. On a phone a button or link a finger must hit is 40 px high and
  the footer drops the files' fingerprint.
- Evidence tabs follow the results in this order: Methods, Model, Compare models (where there is one), Audit, How AI
  was used. A control that decides what a tab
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
3. A printed page or a report: `tools/print_pages.py`, which makes the web page and the PDF from one text and checks
   the text of each PDF page.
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
