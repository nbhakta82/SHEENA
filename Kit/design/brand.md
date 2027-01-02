# SHEENA: name, logo and look

## The name

**SHEENA** — **S**imulation support for **H**ealth economics **E**vidence to **E**nable **N**ew **A**nalyses for
health interventions and policy.

- Write it in capitals: SHEENA. Spell out the full name once, the first time it appears in a document, a slide deck
  or a methods section; after that, SHEENA alone.
- SHEENA is the toolkit. A model built with it keeps its own name (the one the lead chose at the start, recorded in
  `STATUS.md`). Write "the Hodgkin lymphoma model, built with SHEENA", not "the SHEENA model".
- Credit: developed by Nickhill Bhakta, St. Jude Global, St. Jude Children's Research Hospital.

## Logo

`sheena-logo.svg` (and the tile alone, `sheena-mark.svg`, for small spaces): a navy tile with three health states joined by the moves between them (the red state is the one
under discussion), the word SHEENA in bold navy capitals, a short red rule, and the full name in muted text.

- Use it on title slides, the README and the cover of reports. Keep clear space of at least half the tile's height
  around it. Do not recolour it, stretch it or put it on a busy background.
- On a dashboard, do not put the logo in the header (the header names the model). The footer bar ends with a small
  "Built with SHEENA" mark in muted text. It is not a caution and appears once.
- Where the work is shown as St. Jude Global work, the St. Jude Global logo goes on the title page, on white, apart
  from the SHEENA logo. Use the institution's own logo file; do not redraw it. A website that gathers other work
  carries the hospital's logo at the right of its header (`skills/house-style/SKILL.md`).

## Colour and type

All colours and the typeface are in `tokens.css`, taken from the CHEMO dashboards; see `reference-dashboards.md`.
How to use them on any page, figure or website, and the check that measures it (`tools/check_look.py`):
`skills/house-style/SKILL.md`.

| Use | Token | Value |
|---|---|---|
| Titles, headers, the primary series | `--navy` | #002856 |
| Links, controls, second series | `--blue` | #1f6dc9 |
| Emphasis, the series under discussion | `--red` | #D11947 |
| Cautions, gaps, placeholders | `--amber` | #e0a100 |
| Favourable | `--green` | #12a244 |
| Green words, and green on a pale background | `--green-dark` | #0d6b33 |
| Further series (calibrated values; values the lead gave) | `--teal` / `--purple` / `--orange` | #145a6e / #712d91 / #a24a00 |
| A board's own color: deep purple (dark green is `--green-dark`; any deep color may be added) | `--purple-deep` | #4b2884 |
| On a board with its own color: text / notes / the track behind a bar | `--black` / `--grey` / `--grey-pale` | #1a1a1a / #4d4d4d / #e6e6e6 |
| Arrows and lines that are not the subject | `--line` | #8a97ab |
| Body text / muted text | `--text` / `--text-muted` | #1b2a41 / #5d6b82 |
| Page / soft background | `--bg` / `--bg-soft` | #f4f6fa / #e8edf4 |
| A website's alternate bands, and rules on them (never on a dashboard) | `--paper` / `--paper-line` | #f6f4ef / #e2ded3 |
| Countries on a map, five classes, lowest to highest | `--seq-1` to `--seq-5` | #dbe9f9, #a9cdf5, #5f9fe0, #1f6dc9, #002856 |
| A country with no figure | `--none` | #ecebe6 |

Typeface: Open Sans (`fonts/`), regular for text. Pages and documents: bold capitals for titles, rounded cards (8 px),
soft navy shadow. Dashboards: titles as written, navy rules in place of boxes and shadows, a navy band for the finding
(`observatory-look.css`, `reference-dashboards.md`). A site that gathers other work: `skills/house-style/SKILL.md`,
"The frame of a page or a website".

## Teaching material

`../Training/` (beside the kit folder, when present) holds the introductory video "Getting started with SHEENA" and its
chaptered player. It is built in these colours and this typeface.
