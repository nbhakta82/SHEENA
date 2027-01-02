"""Content of the video "Getting started with SHEENA": chapters, beats, narration and the screens.

Each chapter is a dict: title (shown in the tab row and the chapter list), tab (short label), html (the screen),
beats (list of narration strings; beat n reveals every element with data-step <= n, and highlights data-hl == n).
`say` text can differ from the caption text: a beat may be a (caption, spoken) pair.
"""

# ---------------------------------------------------------------- small components

def badge(who):
    return f'<span class="badge {who}">{"YOU" if who == "you" else "AI"}</span>'


def window(title, main, sidebar=None, cls=""):
    side = f'<div class="win-side">{sidebar}</div>' if sidebar else ""
    return (f'<div class="window {cls}"><div class="win-bar"><i></i><i></i><i></i><span>{title}</span></div>'
            f'<div class="win-body">{side}<div class="win-main">{main}</div></div></div>')


def msg(who, html, step, hl=None):
    h = f' data-hl="{hl}"' if hl else ""
    return f'<div class="msg {who}" data-step="{step}"{h}>{badge(who)}<div class="msg-text">{html}</div></div>'


def inputbox(text, step=1, hl=None, tag=None, placeholder=False):
    h = f' data-hl="{hl}"' if hl else ""
    t = f'<div class="tag" data-only="{hl}">{tag}</div>' if tag and hl else ""
    cls = "ph" if placeholder else ""
    return (f'<div class="input-wrap" data-step="{step}">{t}<div class="input"{h}><span class="{cls}">{text}</span>'
            f'<b class="send">&#x2191;</b></div></div>')


def files(items):
    rows = []
    for name, kind, *rest in items:
        step = f' data-step="{rest[0]}"' if rest else ""
        icon = "&#x1F4C1;" if kind == "d" else "&#x1F4C4;"
        rows.append(f'<div class="file"{step}>{icon} {name}</div>')
    return '<div class="files"><div class="files-h">PROJECT FOLDER</div>' + "".join(rows) + "</div>"


def roles(you, ai, title_you="What you do", title_ai="What the AI does"):
    def col(items, who, title):
        lis = "".join(f'<li data-step="{s}">{t}</li>' for t, s in items)
        return f'<div class="role {who}"><div class="role-h">{badge(who)} {title}</div><ul>{lis}</ul></div>'
    return f'<div class="roles">{col(you, "you", title_you)}{col(ai, "ai", title_ai)}</div>'


def roles_c(you, ai):
    return roles(you, ai).replace('class="roles"', 'class="roles compact"', 1)


def roles_wide(you, ai):
    return roles(you, ai).replace('class="roles"', 'class="roles wide compact"', 1)


def box(x, y, w, h, label, step, below=False, only=True, right=False):
    """A red highlight box over a screenshot, in percent of the image, with a label above (or below) it."""
    attr = f'data-only="{step}"' if only else f'data-step="{step}"'
    pos = "top:100%;margin-top:10px" if below else "bottom:100%;margin-bottom:10px"
    pos += ";right:-4px;left:auto" if right else ""
    return (f'<div class="hbox" {attr} style="left:{x}%;top:{y}%;width:{w}%;height:{h}%">'
            f'<span class="hlab" style="{pos}">{label}</span></div>')


def shot(img, title, marks="", step=None, only=True):
    attr = (f' data-only="{step}"' if only else f' data-step="{step}"') if step else ""
    return (f'<div class="browser"{attr}><div class="win-bar"><i></i><i></i><i></i><span>{title}</span></div>'
            f'<div class="shot"><img src="assets/{img}">{marks}</div></div>')


def two_col(left, right):
    return f'<div class="two"><div class="left">{left}</div><div class="right">{right}</div></div>'


# ---------------------------------------------------------------- chapters
# Narration is spoken by a local neural voice (Kokoro). Keep each beat to two or three plain sentences.
# The screens in assets/screens/ are captures of real SHEENA pages from a test model with made-up inputs
# (draft 0.36, 29 December 2026, taken with capture_screens.py). Never put a real project's screens here: this folder is public.
CH = []
TEST = "A test model with made-up inputs &mdash; the pages are real, the numbers are not"


def scr(name, step, title=TEST):
    return shot(f"screens/{name}.jpg", title, step=step)


def screens(names, you, ai, first=""):
    """Left: one screen per beat (or `first` for beat 1). Right: who does what, revealed beat by beat."""
    left = first + "".join(scr(n, i) for i, n in names)
    return f'<div class="two shots"><div class="left">{left}</div><div class="right">{roles_c(you, ai)}</div></div>'


# 1 Welcome ----------------------------------------------------------
CH.append(dict(tab="Welcome", title="Welcome", kind="title", html="""
<div class="title-page">
  <img class="sjg" src="assets/st-jude-global-logo.png" alt="St. Jude Global">
  <div class="title-main">
    <img class="sheena-big" src="assets/sheena-logo.svg" alt="SHEENA">
    <h1>Getting started with SHEENA</h1>
    <p class="sub">Building, checking and updating decision models with an AI assistant</p>
    <p class="credit">Nickhill Bhakta &middot; St. Jude Global</p>
  </div>
  <div class="toc"><div class="toc-h">CHAPTERS</div>{TOC}</div>
</div>""", beats=[
    "This video shows what it is like to build, check or update a decision model with SHEENA and an AI assistant: what "
    "you say, what you decide, and what you get back. No coding experience is needed.",
]))

# 2 Who does what ----------------------------------------------------
CH.append(dict(tab="Roles", title="Who does what: you decide, the AI builds", html="""<div class="fill">
<div class="split">
  <div class="card big you" data-step="1"><div class="card-h">{YOU} YOU</div>
    <ul><li>Say what you want, in your own words</li><li>Choose the structure from pictures</li>
    <li>Give papers and data, or ask for a search</li><li>Sign each of the five gates</li></ul></div>
  <div class="motto" data-step="1">You <b class="r">decide</b>.<br>The AI <b class="b">builds,<br>checks and explains</b>.</div>
  <div class="card big ai" data-step="1"><div class="card-h">{AI} THE AI ASSISTANT</div>
    <ul><li>Puts each choice to you, with its recommendation</li><li>Writes the code and tables</li>
    <li>Runs the checks; says what it did not check</li><li class="rule">Never supplies a number from memory</li></ul></div>
</div>
<div class="gates" data-step="2">
  <div class="gate"><b>1</b>Question</div><div class="gate"><b>2</b>Structure</div><div class="gate"><b>3</b>Evidence</div>
  <div class="gate"><b>4</b>Validation</div><div class="gate"><b>5</b>Release</div>
  <div class="gate-note">&#x270D; <b>You sign</b> each gate, once.</div>
</div></div>""", beats=[
    "The division of labour is simple. You decide; the AI builds, checks and explains. You bring the clinical and "
    "methods judgement. The assistant does the coding, and it never supplies a number from memory: every value has a "
    "source you can open, or it is a marked placeholder.",
    "The work passes through five gates: the question, the structure, the evidence, validation and release. At each "
    "one, the assistant stops and asks you to sign.",
]))

# 3 Set up -----------------------------------------------------------
start_main = (
    msg("you", "I want to build a new model of screening for condition X.", 1, hl=1)
    + msg("ai", "<span class='work'>&#x2699; Checking this computer: Python &middot; git &middot; disk space &middot; "
          "browser&hellip;</span> <b class='ok'>&#x2713; Ready</b><br>I have opened one short page of choices in your browser.", 1)
    + inputbox("Say what you want, in your own words", 1, placeholder=True)
)
start_side = files([("AGENTS.md", "f"), ("playbooks", "d"), ("templates", "d"), ("tools", "d"), ("design", "d")])
CH.append(dict(tab="Set up", title="Set up: say what you want",
    html=screens([(2, "setup"), (3, "setup-kind")],
                 [("Open the SHEENA folder in your assistant", 1), ("Say what you want", 1),
                  ("Check the choices; press Done", 2), ("Real analysis, or practice project", 3)],
                 [("Checks your computer by itself", 1), ("Recommends each choice", 2),
                  ("Makes the project folder and installs the software", 3)],
                 first=f'<div data-only="1">{window("AI assistant &mdash; SHEENA", start_main, start_side, cls="tall")}</div>'),
    beats=[
        "You need Python, which is free, and an AI assistant that can work inside a folder on your computer, such as "
        "Claude Code or GitHub Copilot in VS Code. Download SHEENA, open its folder in the assistant, and say what you "
        "want in your own words. There is no set phrase to learn.",
        "The assistant checks your computer by itself, then opens one short page in your browser. Each choice has its "
        "recommendation already chosen: what you are doing, the name of the model, and where the project folder goes. "
        "Change what you want and press Done.",
        "One choice matters early. A real analysis has its sources searched for and checked. A practice project, for "
        "teaching or a first sketch, uses your own working values and makes no search. The assistant then makes the "
        "project folder, installs the software and runs the first check.",
    ]))

# 4 The forms page ---------------------------------------------------
CH.append(dict(tab="Forms", title="Forms and questions: where you are",
    html=screens([(1, "home"), (2, "g1")],
                 [("Open a form to read it or sign it", 1), ("Type your name, tick, and sign", 2)],
                 [("Works in its chat window", 1), ("Asks shorter questions there, the same way", 1),
                  ("Writes the document, the sign-off and the log", 2)]),
    beats=[
        "The gates and the longer lists come to you as pages in your browser, and one page lists every form and says "
        "where you are. Shorter questions are asked in the chat, in plain words, with what each choice changes and a "
        "recommendation.",
        "Every form works the same way. The assistant's recommendation is already chosen, with a reason. You change "
        "anything, add a comment, save a draft, and sign at the bottom when you are content. The form itself writes "
        "the document, your sign-off and the log.",
    ]))

# 5 Gate 1 -----------------------------------------------------------
CH.append(dict(tab="1 Question", title="Gate 1 · The question",
    html=screens([(1, "g1"), (2, "g1-strat")],
                 [("Give one sentence about the question", 1), ("Change any entry; sign", 2)],
                 [("Drafts the whole question from it", 1), ("Leaves the choice open where only you can know", 2)]),
    beats=[
        "At gate one, the assistant drafts the whole question from your one sentence: who decides, who enters the "
        "model, the strategies, the outcomes, the perspective and the time horizon. None of it is a clinical number.",
        "Most entries arrive with a recommendation chosen. Where only you can know the answer, nothing is chosen, and "
        "the assistant says why it left the choice to you. A harder entry carries an example, and you can ask to have "
        "it explained first. When the question is right, you sign.",
    ]))

# 6 Gate 2 -----------------------------------------------------------
CH.append(dict(tab="2 Structure", title="Gate 2 · The structure",
    html=screens([(1, "g2-mat"), (2, "g2"), (3, "g2-opt"), (4, "g2-null")],
                 [("Share a sketch, a paper, or nothing", 1), ("Choose a structure from the pictures", 3),
                  ("Choose the null tests; sign", 4)],
                 [("Shows your sketch as you drew it", 2), ("Draws each option and says what it changes", 3),
                  ("Recommends which tests apply", 4)]),
    beats=[
        "Gate two starts with a question: do you have anything that shows how you picture the model? A photo of a "
        "sketch on paper, a slide, an old model, or nothing at all. No is a fine answer.",
        "If you share a sketch, the assistant shows it back as you drew it, then reviews it the way a second modeller "
        "would.",
        "You then choose between structures, each one drawn, with what it would change and why. Every state and every "
        "move is a row in a simple table, and a check later confirms the code contains exactly these moves.",
        "With the structure, you also choose the null tests. For example: if nobody accepts screening, the result must "
        "equal no screening. The tests you choose run again whenever something they test changes, and are always "
        "reported.",
    ]))

# 7 Gate 3 -----------------------------------------------------------
CH.append(dict(tab="3 Evidence", title="Gate 3 · The evidence",
    html=screens([(1, "src"), (2, "g3"), (3, "g3-ph")],
                 [("Give your papers and data", 1), ("Say whether each reading is correct", 1),
                  ("Approve the table; sign", 2)],
                 [("Says what each file holds and how the model uses it", 1),
                  ("Records the source and the sentence for each value", 2), ("Keeps gaps as placeholders", 3)]),
    beats=[
        "At gate three you give the assistant your papers and data. For each file it says what it found, what the values "
        "are, and how the model uses them. You say whether that reading is correct, or ask it to look for more data.",
        "Every value goes into the parameter table with its source and the sentence it came from. The gate three form "
        "tells you what was confirmed, and what the assistant did with each of your comments.",
        "If a value cannot be found, it stays a clearly marked placeholder, never a guess, and every result that "
        "depends on it says so.",
    ]))

# 8 The parameter page -----------------------------------------------
CH.append(dict(tab="Numbers", title="The parameter page: every number on the picture",
    html=screens([(1, "params"), (2, "params-form"), (3, "newp")],
                 [("See where each number acts", 1), ("Confirm, give a paper, or ask for a search", 2),
                  ("Approve any new parameter", 3)],
                 [("Groups the values by type", 1), ("Shows where each one stands", 1),
                  ("Proposes a new parameter; never adds one itself", 3)]),
    beats=[
        "Once the structure is approved, one page shows every number of the model, grouped by type and placed on the "
        "picture you approved. Each value shows its source, its range, and where it stands: confirmed, a placeholder, "
        "or waiting for you.",
        "Click a type, such as the effects or the costs, and its form opens. For each value you can confirm it, give a "
        "paper, ask the assistant to look for data, or say that something is wrong.",
        "If the model needs a number the table does not have, the assistant proposes it, with where it acts and why it "
        "is needed. Nothing joins the table until you approve it.",
    ]))

# 9 More data --------------------------------------------------------
CH.append(dict(tab="More data", title="Asking for more data: one paper at a time",
    html=screens([(1, "ev"), (2, "ev-dec")],
                 [("Say how each paper should count", 1), ("Keep, replace, or add a scenario", 2)],
                 [("Searches, and records what it set aside and why", 1),
                  ("Abstracts each paper the same way", 1), ("Recommends; changes nothing until you press Done", 2)]),
    beats=[
        "When you ask for more data on a value, the assistant searches, and records every paper it looked at and why "
        "some were set aside. Each paper it keeps is abstracted the same way: the design, the population, the value, "
        "and what speaks for and against it compared with the value in use. You say how each should count.",
        "Then you decide: keep the value in use, replace it with one of the papers, or keep it and add a scenario. The "
        "assistant makes a proposal, and nothing changes until you press Done.",
    ]))

# 10 Build and check --------------------------------------------------
chk = """
<div class="term" data-step="1"><div class="term-h">python tools/check.py</div>
<div class="ln"><b class="ok">&#x2713;</b> Moves in the engine = moves in the approved diagram</div>
<div class="ln"><b class="ok">&#x2713;</b> No probability below 0 or above 1</div>
<div class="ln"><b class="ok">&#x2713;</b> Every input has a source or is a marked placeholder</div>
<div class="ln"><b class="ok">&#x2713;</b> Same seed gives the same result</div>
<div class="ln" data-step="2" data-hl="2"><b class="bad">&#x2717;</b> Nobody accepts screening = no screening &mdash; <i>failed</i></div>
<div class="ln fix" data-step="2"><span class="ai-t">AI:</span> Found the cause. Fixed. Running again&hellip;</div>
<div class="ln" data-step="2"><b class="ok">&#x2713;</b> Nobody accepts screening = no screening</div>
<div class="ln sum" data-step="2">All checks passed. Version saved.</div></div>"""
CH.append(dict(tab="Build", title="Build and check",
    html=two_col(chk, roles([("Nothing to code", 1), ("Decide where a long run goes", 3)],
                            [("Writes the engine in Python", 1), ("Runs the checks, fixes what fails", 2),
                             ("Saves a version only when the checks pass", 2),
                             ("Estimates the time before a long run", 3)])),
    beats=[
        "The assistant then writes the model in Python and tests it as it goes. You do not need to read the code. The "
        "checks are scripts that run, such as: the code contains exactly the approved moves, and no probability falls "
        "outside zero to one.",
        "When a check fails, which is normal, the assistant finds the cause, fixes it and runs the checks again. Only "
        "the checks a change can affect are run again, and a version can be saved only when they pass.",
        "Before a long run, it estimates the time. If that is more than a few hours, it stops and asks you: run it "
        "here, send it to a computing cluster if you have one, or make it smaller.",
    ]))

# 11 Validation -------------------------------------------------------
CH.append(dict(tab="4 Validate", title="Gate 4 · Validation and the independent review",
    html=screens([(1, "dash-val"), (2, "g4")],
                 [("Judge whether the results make clinical sense", 1), ("Decide each open review finding", 2),
                  ("Read the report; sign", 2)],
                 [("Reports every null test, passed or not", 1), ("Hands the model to an independent reviewer", 2),
                  ("Says what was not done, and why", 2)]),
    beats=[
        "At gate four the assistant shows what was checked. Every null test you chose is listed with its result, "
        "whether it passed or not.",
        "Before you first sign, a fresh session, with a different AI model where possible, reviews the model without the "
        "history of the build. No finding may be left undecided. The form links to the validation report, and lists "
        "plainly what was not done. You read it, and sign.",
    ]))

# 12 Release ----------------------------------------------------------
CH.append(dict(tab="5 Release", title="Gate 5 · The release",
    html=screens([(1, "g5-prod"), (2, "dash"), (3, "dash-sens"), (4, "dash-unc"), (5, "report")],
                 [("Read the products as a critical reader would", 1), ("Approve the results and the wording; sign", 4)],
                 [("Builds the dashboard, the workbook and the methods text", 1),
                  ("Says which run each number comes from", 2), ("Saves and publishes the release", 4),
                  ("Gives reports as a web page and a PDF", 5)]),
    beats=[
        "Gate five is the release. The form links to each product for you to read: a results workbook, a methods "
        "section, a dashboard, the time report and the record of the work.",
        "The dashboard is one file that opens in any browser. Every view says which run its numbers come from, and "
        "the footer says what they still depend on. Here the footer says that the inputs are made up.",
        "One tab shows which inputs move the result most, and the scenarios.",
        "Another shows the uncertainty: a thousand probabilistic draws, and how often each strategy comes out best. "
        "When you approve the results and their wording, you sign. Signing makes the release by itself: the "
        "documents are rebuilt, saved and published.",
        "Every report meant for you opens as a web page, with the question at the top and the answer first, and is "
        "kept as a PDF too.",
    ]))

# 13 After a signature ------------------------------------------------
CH.append(dict(tab="Changes", title="Signed once: what a change means",
    html=screens([(1, "g1"), (2, "g5-confirm"), (3, "home")],
                 [("Say what you want to change", 1), ("Confirm the changes when you sign Gate 5", 2),
                  ("After release: sign again only if the model changes", 3)],
                 [("Asks again only for a fundamental change", 1), ("Lists what Gate 5 confirms", 2),
                  ("Stops checking and asking after the release", 3)]),
    beats=[
        "Each gate is signed once. Before the release, only a fundamental change asks for a gate again: the question, "
        "the structure, how the model calculates, or which model is the one of record.",
        "Everything else is asked in the chat, recorded, and confirmed when you sign Gate 5. Its page lists what your "
        "signature confirms.",
        "After the release, nothing is signed or checked again unless the model or its inputs change. Then the change "
        "is checked, and you sign Gate 5 once more.",
    ]))

# 14 Existing models --------------------------------------------------
CH.append(dict(tab="Old models", title="Auditing or updating an existing model",
    html=screens([(1, "b-legacy"), (2, "b-g4"), (3, "b-find")],
                 [("Supply the originals; say which version was published", 1), ("Decide each finding", 3)],
                 [("Reads the old files; never edits them", 1), ("Rebuilds and reproduces the old results first", 2),
                  ("Builds each approved correction as a switch", 3)]),
    beats=[
        "You can also start from an existing model, in TreeAge, R or Excel. The assistant copies the original files, "
        "unchanged, reads them without a TreeAge licence, and draws the structure as it reads it. You say whether that "
        "is the model.",
        "Before anything changes, the model is rebuilt and made to reproduce the original results, patient by patient "
        "where the files allow.",
        "Each apparent problem becomes a numbered finding, with what correcting it would change. You decide each one. "
        "Approved corrections are switches, off by default, so the original can always be run again.",
    ]))

# 15 The record -------------------------------------------------------
rec_cards = [
    ("The activity log", "Every message you write, every decision, check, run and saved version, in order, with the time."),
    ("The conversation", "The whole exchange with the assistant is kept with each saved version."),
    ("The decisions", "What was decided, the options considered, the reason, and who decided."),
    ("The time report", "How long each analysis took, and what larger ones would need."),
    ("Where were we?", "Start any session with these words. The assistant reads where the work stands first."),
    ("What did you not check?", "Ask it before you trust a result."),
]
CH.append(dict(tab="Record", title="The record of the work",
    html='<div class="cheat">' + "".join(
        f'<div class="pc" data-step="{1 if i < 4 else 2}"><div class="pc-h">{h}</div><div class="pc-t">{t}</div></div>'
        for i, (h, t) in enumerate(rec_cards)) + "</div>",
    beats=[
        "Every project keeps its own record. The activity log holds each message you write and each decision, check "
        "and run, with the time. The whole conversation is kept with each saved version, and a report on how AI was "
        "used is built from these records. You can hand it to a co-author, a journal or a reviewer.",
        "Two sentences are worth keeping. Start each session by asking: where were we? And before you trust a result, "
        "ask: what did you not check?",
    ]))

# 16 Questions --------------------------------------------------------
CH.append(dict(tab="Questions", title="Questions", kind="title", html="""
<div class="title-page end">
  <img class="sjg" src="assets/st-jude-global-logo.png" alt="St. Jude Global">
  <div class="title-main">
    <img class="sheena-big" src="assets/sheena-logo.svg" alt="SHEENA">
    <h1>Questions?</h1>
    <p class="ask">Talk to <b>Nickhill Bhakta</b></p>
    <p class="next">Download SHEENA, open the folder in your assistant, and say what you want.</p>
  </div>
</div>""", beats=["SHEENA is a draft, and it changes often. If you have questions, talk to Nickhill Bhakta."]))
