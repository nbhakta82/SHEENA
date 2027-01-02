---
name: website-uploads
description: Set up, check and repair the automatic upload of a project's website (dashboard, toolkit, video) from OneDrive to GitHub Pages, on every Mac the person works from. Use when a website or dashboard did not update, when starting a new project that should have a website, when setting up a new or home computer, when GitHub refuses uploads (403, token), or before touching a project's GitHub repository by hand.
---

# Website uploads from OneDrive to GitHub

Each project with a website has a `publish.json` in its OneDrive folder and its own public GitHub repository with
GitHub Pages switched on. On **every Mac the person works from**, a background job (launchd, installed by
`tools/publish/setup.py` of the SHEENA kit) checks every 30 minutes, whenever the project's files change, and at
login, and uploads anything new. Whichever Mac is on does it; when two upload the same change, the second logs
"already uploaded from another computer". Edits made on any computer reach the others through OneDrive.

The list of projects for this OneDrive is `OneDrive/Apps/Website uploads/projects.json` (folders relative to the
OneDrive root). The SHEENA kit is in `Microsimulation AI Toolkit/Kit/`; below, `setup.py` means
`python3 "<that kit>/tools/publish/setup.py"`.

## First: look before changing anything

1. `setup.py --status --all`: for each project, whether the upload runs on this Mac, whether GitHub accepts uploads
   from this Mac, and the last lines of its log.
2. The full log is `~/.dashboard-sync/<repository name>/sync.log`. Lines starting `read` are routine.
3. Compare with GitHub: `git -C ~/<repository name> fetch -q && git -C ~/<repository name> log --oneline -5 origin/main`.

Tell the person in plain words what you found before fixing it.

## Common causes and fixes

| Log or status says | Cause | Fix |
|---|---|---|
| `GitHub refused the upload`, `403`, `Permission ... denied` | The token on this Mac may not write to that repository: a fine-grained token that lists repositories one by one and does not list it, or a repository that was deleted and recreated (GitHub treats it as new), or an expired token | The person edits the token at https://github.com/settings/personal-access-tokens: Repository access "All repositories" (simplest) or add the repository; Contents and Pages read and write. An expired token: `setup.py --sign-in` with a new one. Then `launchctl kickstart gui/$(id -u)/com.$USER.dashboard-sync.<name>` |
| `NOT SET UP` for a project on this Mac | New computer, or the project was added on another Mac | `setup.py --all` |
| `No GitHub sign-in is stored on this Mac` | New computer | `setup.py --sign-in`, then `setup.py --all` |
| `does not match release.json yet` | OneDrive still synchronising a large file | Nothing; the next run uploads it |
| `could not download ... from OneDrive` | OneDrive not running or signed out | Ask the person to open OneDrive |
| Nothing in the log for a long time | The Mac was asleep or off, or the job is not loaded | `setup.py --status --all`; the job also runs at login |
| Website still old though the log says pushed | GitHub Pages is still publishing (1 to 2 minutes), or Pages is off | Wait; check https://github.com/OWNER/NAME/settings/pages |
| `the data-use notice could not be put on the pages`, `the notice tool is not installed on this Mac`, or `WARNING: the website had lost its data-use notice` | The project is marked `"data_use": "required"` in its `publish.json`, and this Mac or another one cannot put the notice on | Skill `data-use-protection`, "The upload": `install_hook.py` on this Mac; `setup.py --all` and `install_hook.py` on the Mac with the older upload |

The person sees a macOS notification when a project's uploads fail twice in a row, and another when they work again.

## Rules

- **Never delete and recreate a repository that is set up**, and never rewrite its history from a session. Recreating
  breaks every token that lists it and switches off its website. To start the history afresh, ask the person first;
  the upload already keeps only the newest versions.
- **Do not upload a project's website by hand.** Change the files in OneDrive; the upload sends them. The clones in
  `~/<repository name>` belong to the upload, which resets them to GitHub on every run. The one exception is a file
  that exists only in the repository (its README.md): commit and push that in the clone.
- Tokens are never printed, written to files or sent anywhere except GitHub.
- Run `setup.py` again after changing a `publish.json`.

## A new project with a website

1. The person creates an empty public repository on github.com (their account or their group's).
2. Write `publish.json` in the project folder. Kinds:
   - `"kind": "dashboard"`: a SHEENA model project (`tools/publish.py` writes `dist/release.json` and the page).
   - `"kind": "file", "source": "path/to/page.html"`: one HTML file, uploaded as `index.html`.
   - `"kind": "folders", "mirror": ["A", "B"], "site": "Website", "check": "B/release.json",
     "zip": {"from": "A", "to": "downloads/A.zip", "info": "downloads/a.js", "variable": "A_INFO"}`: folders
     copied as they are, a site folder copied to the top, a download made from a folder.
   - Also `"repository": "OWNER/NAME"`, `"name"`, `"description"`, `"keep"` (versions kept on GitHub, default 5).
3. `setup.py --project "<project folder>"`. It adds the project to the list, so other Macs pick it up with `--all`.
4. Remind the person to run `setup.py --all` on their other Macs (or do it the next time a session runs there).

## A new computer

On a Mac signed in to the same OneDrive: `setup.py --sign-in` (GitHub account name and token), then `setup.py --all`.
That installs every listed project and this skill.
