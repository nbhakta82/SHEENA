# Independent review of a dashboard

Give this page to a fresh AI session that runs a different AI model from the one that built the dashboard, or to a
colleague, with a frozen copy: the page and the files its numbers come from, copied to a folder outside the project at
one moment, so that the review is of one version and a later rebuild cannot change what it read. File the review with a
table of each claim, how it was tested, what was done, and what was not (a claim that could not be reproduced is not
acted on). The reviewer has not seen the conversation that built the page. When and by whom: `design/dashboard.md`,
"Independent review by another AI".

## Instructions to the reviewer

You are reviewing the dashboard of a decision model as its readers will meet it: a clinician or a policy maker who has
not seen the model, on a desktop and on a phone. You are looking for what would mislead them, stop them or lose them:
a number that is wrong, a statement the model does not support, a control that does not do what it says, a view that
cannot be understood without the methods, a page that looks unfinished.

You have the built page (`reports/dashboard.html`; where the project has a `publish.json`, the page it names), the files it was built from
(`runs/`, `reports/`, `inputs/`), the builder (`dashboard/build.py`), the rules for dashboards (`design/dashboard.md`),
the reference pages, with what each is a reference for (`design/reference-dashboards.md`) and the checklist of what a model's dashboard
should have (`skills/model-dashboard/SKILL.md`, step 2). A file named here that the project does not have is a point to
report, not a reason to stop.

Do not edit the project, rebuild the page or change a file the page is built from. Keep what you make (captures,
scratch scripts) in `work/review/`. Write your report to `work/review/report.md` before you give it as your answer, so
that it is not lost if your session ends first.

**First, see the page.** Capture it and look at every picture:

    python skills/model-dashboard/capture_dashboard.py reports/dashboard.html --out work/review/own --widths 1440,1024,390 --full

This gives the whole of every view at each width, as the page first opens; a tall view comes as tiles
(`NN-VIEW-WIDTH-p1.png`, `-p2` ...) no taller than 1,200 px, and on a phone the views are opened from the page's "View"
menu where it has one. Take your own pictures of what it does not
show: a view with a setting changed, the side panel opened on a phone. If the reference pages can be opened, capture
them the same way and set the pictures side by side: each one's landing view and its top-level tabs; go a level
deeper only for a kind of view the page under review also has. Then open the page
in a browser you can drive and use every control. Say at the top of your report what you could do: opened the page in
a browser or not; saw the pictures or not; reached the reference pages or not. If you could not see the pictures,
review from the text of each tab and the page's data, and mark every point about look or layout "not seen". In some
assistant software, opening a picture has ended the session: write what you have found to `work/review/report.md`
before you open the first picture, and if a session has ended that way, do not try again; review from the text
(`AGENTS.md`, "Looking at a picture can end the session").

Work through these in order and report what you find for each. Say at the end what the page's own check **cannot see** (a check that
lists planted faults says what it caught, and what it cannot: it does not press cards, a phone's list or links), and a check that
found nothing to test must have failed, not passed. A change made after the review, at the lead's word, is listed as not
reviewed.

1. **Accuracy.** Expect the numbers to be right and **test the words** (a review of one page found every recomputed number
   agreeing and the faults in labels, denominators, who decided, and what a test shows). For every label, name what its
   number is the share of; for every "every", "all", "none", "only", "no ... uses", find the file that makes it true; for every
   claim about a test, name the criterion and the quantity that fails. For each view: take the headline cards, one row of each table and the largest and smallest value of
   each chart, and find each in the file the side panel names. Read every sentence that holds a number, a count or
   the words "every", "all", "none", "only": is it true of the files? Does each label say what its number is (the
   strategy, the unit, per patient or in all, discounted or not)? Does the side panel name the run the numbers come
   from, and does the run log hold that run with that number of patients and draws? Are the open findings and
   placeholders it names the ones the files hold? Does the footer's version agree with `versions.csv`?
2. **Bugs.** Use every control on every view: each tab, each setting at each of its values, "Reset all", each button
   in the hero, the link in the footer, "Download this table", "Save image", and the three links in the strip above the header. Does each do what it says,
   and does the view change when a setting changes? Open what was downloaded or saved: is it what was on screen
   (a chart with its colours and its legend, a table with its rows)? Change a setting, then reload the page and open
   the copied link in a new window: does each show the same view with the same setting?
   Measure navigation, without pictures: after each kind of move (a tab, a section's Next, a link in the text, a link in
   a picture), does Back return to where the reader came from, and Forward again? Does the keyboard reach and use every
   control (Tab, Enter, the arrow keys on tabs)? Where does focus go after a move? Does the address name the view and each
   setting? Is a list item that goes somewhere a link (it opens in a new tab) and not a button? Does a tab name its panel
   (`aria-controls`)?
   Does anything give a browser error, draw nothing, overlap, or show a code, a placeholder or raw markup? Try the
   extremes: the longest label, the largest and the smallest value, the scenario with the most changes.
3. **Clarity.** For each view, say in one sentence what a reader who has not seen the model would take from it, and
   whether that is what the model says. Does every card have a title that states what it shows and a sentence on how
   to read it? Is every code, abbreviation and column heading understandable without the methods? Where some results
   are fixed and others follow a setting, is it plain which is which? Beside each setting that changes a strategy or
   picks a scenario, does the page say what the comparison holds fixed that the model cannot see? Is there a sentence
   a reader could take as a claim about patients or policy that the model does not make? Is the caution said once,
   in the footer, in words a reader will understand?
4. **Look and feel.** Against the reference pages and `design/dashboard.md`: one typeface, text of one size from chart
   to chart, the header, the tabs, the cards, the footer on one line at 1440 px, even spacing, colours from the
   palette, charts whose labels can be read and are not cut or crossed, tables that are not cut at the edge. Name
   what looks unfinished or unlike the rest of the page.
5. **On a phone and a tablet** (390 px and 1024 px): does anything scroll sideways that should not, does the footer
   take much of the screen, can the tabs and the settings be reached and used with a finger, are the charts and
   tables still readable?
6. **If the page calculates** (a live view: sliders, a "Run" button, a comparison of the reader's own strategies).
   A live result comes from a second copy of the model in the page, so review it as a second model.
   - *Its numbers.* For three settings of your own choosing, one at an extreme of a slider, run the project's engine
     with the same settings and the same number of simulated patients (`engine/`, as the methods describe; do not
     edit it) and compare with what the page shows. Say what you ran and how close they were; a difference larger
     than the chance error the page states is a finding.
   - *Its edges.* Read the engine's rules for the quantities the live view draws, and try the combinations where a rule
     changes what happens (a level at or below a threshold, a rate of zero): the chart and its notes must follow the
     engine there too, not only at the usual settings.
   - *Its controls.* Try to break each: the smallest and largest value, a value typed where one is expected to be
     dragged, two controls that contradict each other, a control moved while a run is in progress, the run
     repeated. Does the page refuse, warn, or show a wrong number? Does a result stay on screen after the settings
     that made it have changed?
   - *What a reader would take it for.* Is every live result labelled as exploratory, with its number of simulated
     patients and its chance error? Could a live number be taken for an audited one (the same card style with no
     label, a live result in a chart beside audited results)? When the settings match an audited scenario, does the
     page say whether the two agree?
   - *Its uncertainty.* If the page draws parameter uncertainty when asked: does it say how many draws, that every
     strategy saw the same draws, and what was drawn and what was held fixed?
7. **What is missing.** A view, a comparison or a sentence a reader of this model would look for and not find (the
   checklist in `skills/model-dashboard/SKILL.md` lists the usual ones). Keep these apart from the faults above: they
   are for the lead to choose.

8. **Before the page goes public** (when the review comes before the page's first upload to a website, or the page is
   already online). Found on pages that went online before such a review (the hemophilia B pages, December 2026):
   - *What the page says about itself.* The state of the work, the version and any "released" statement match the
     signed release (`reports/release.md`) and the version the page was built for; a page never says it was released
     for a later version than the one signed.
   - *Every view, not only the first.* The line that says which run and which settings the numbers come from is right
     on each view; a view that shows another run says so.
   - *A control that changes the question.* A switch of site, population or model says what changed; it does not
     silently change the question while the headline stays the same.
   - *What a reader takes away.* Each download keeps what the screen shows about its numbers: the run, the settings,
     and which values are placeholders. A link to a document goes to a copy the reader can open, never a path inside
     the project.
   - *The top of the screen.* Measure the share of the window taken by the header, bands, tabs and footer at 1440,
     1024 and 390 px, and say whether the first result can be seen on a phone without scrolling.
   - *What the file holds.* Nothing in the page file that should not be public: no individual record, no private note,
     no path on the lead's computer, no name the lead has not agreed to show.

Report findings in order of the harm to a reader: a wrong number first, then a statement that misleads, a control
that fails, a view that cannot be understood, and last what only looks wrong. For each: what is wrong; where (the
view, the card, the width); what you saw or ran that shows it (the picture's file, the command, the line of the file
it disagrees with); and how sure you are. Say what you did not review.

A finding about look or feel names the reference page or the rule in `design/dashboard.md` it departs from, or the
reader it would mislead. Do not report matters of taste, and do not redesign the page.
