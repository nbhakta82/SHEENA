#!/usr/bin/env python3
"""Set up, on this Mac, the automatic upload of a project's website to GitHub (GitHub Pages).

    python3 tools/publish/setup.py                          set up this project (asks for the repository if publish.json has none)
    python3 tools/publish/setup.py --project FOLDER         set up another project folder (one with a publish.json)
    python3 tools/publish/setup.py --repository OWNER/NAME  name the repository
    python3 tools/publish/setup.py --all                    set up, or repair, every project listed for this OneDrive (a new Mac: run this once)
    python3 tools/publish/setup.py --sign-in                store a GitHub sign-in (account name and token) on this Mac
    python3 tools/publish/setup.py --status [--all]         what is set up, whether GitHub accepts uploads, the last lines of the log
    python3 tools/publish/setup.py --remove                 stop the upload of this project on this Mac (the repository and website stay)

Work from any Mac: run the set-up on each Mac you use (--sign-in once, then --all). Each Mac checks every 30 minutes and
whenever the project's files change, and uploads what is new; whichever Mac is on does it, and when two upload the same
change the second finds it already there. A change made anywhere reaches every Mac through OneDrive.

Before: create an empty repository on GitHub, under your own account or your group's (one per project; public, because
GitHub Pages on a free account publishes only public repositories). Never delete and recreate a repository that is
already set up: GitHub treats the new one as a different repository, so tokens and the website stop working for it.

What a project uploads is set in its publish.json, "kind":
  dashboard (default)  a SHEENA model project: dist/for GitHub upload/index.html, once tools/publish.py has checked it
  file                 one HTML file, "source" (relative to the project), uploaded as index.html
  combined             one page, "source", that shows other projects' dashboards: each of "parts" ({"key", "project"},
                       the project folder as an absolute path or relative to this one) is uploaded as key/index.html
                       whenever that project saves; the page frames "key/"
  folders              the folders in "mirror" copied as they are, "site" copied to the top of the repository, and
                       optionally "zip": {"from", "to", "info", "variable"} made into a download
What it does: records the repository in publish.json and the project in the list for this OneDrive
(OneDrive/Apps/Website uploads/projects.json); clones the repository to ~/<name>; switches on GitHub Pages; installs
the upload in ~/.dashboard-sync/ with a launchd agent; and makes the skill in tools/publish/skill/ available to Claude
Code on this Mac (~/.claude/skills/website-uploads), so any session can check and repair the uploads.
macOS only. Uses only the Python standard library, git and launchctl.
"""
import argparse
import getpass
import json
import os
import shlex
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOME = Path.home()
SYNC = HOME / ".dashboard-sync"
HELPERS = ("sync.sh", "hydrate.py", "hydrate_all.py", "tidy.py", "zip_folder.py")
TEMPLATE = {"name": "", "description": "", "kind": "dashboard", "file": "dashboard", "page": "reports/dashboard.html",
            "repository": "", "keep": 5}


def run(*cmd, cwd=None, data=None):
    # Outside the project by default: its own git set-up (for example a .git file pointing elsewhere) does not matter here.
    return subprocess.run(list(cmd), cwd=cwd or HOME, input=data, capture_output=True, text=True,
                          env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))


def token():
    """The GitHub token stored for git on this Mac, if any (never printed)."""
    r = run("git", "credential", "fill", data="protocol=https\nhost=github.com\n\n")
    fields = dict(line.split("=", 1) for line in r.stdout.splitlines() if "=" in line)
    return fields.get("password") if r.returncode == 0 else None


def api(method, path, tok, body=None):
    req = urllib.request.Request("https://api.github.com" + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json",
                                          "X-GitHub-Api-Version": "2022-11-28"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read() or b"null")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"null")
    except urllib.error.URLError as e:
        return 0, {"message": str(e.reason)}


TOKEN_HELP = ("Make or edit the token at https://github.com/settings/personal-access-tokens (fine-grained). Under Repository\n"
              "access, 'All repositories' is simplest: new projects, and a repository that was recreated, then work without\n"
              "editing the token. If you list repositories one by one instead, add each new one. Permissions: Contents and\n"
              "Pages, read and write. A classic token with the 'repo' scope also works.")


# The list of projects for this OneDrive, so that a new Mac can set them all up (--all).
def cloud_root(folder):
    p = Path(folder).resolve()
    for parent in [p, *p.parents]:
        if parent.parent == HOME / "Library" / "CloudStorage":
            return parent
    return None


def registry_file(folder=None):
    root = cloud_root(folder) if folder else None
    if root is None:
        found = sorted((HOME / "Library" / "CloudStorage").glob("OneDrive*/Apps/Website uploads/projects.json"))
        if found:
            return found[0]
        roots = sorted((HOME / "Library" / "CloudStorage").glob("OneDrive*"))
        root = roots[0] if roots else None
    return root / "Apps" / "Website uploads" / "projects.json" if root else None


def registered():
    f = registry_file()
    if not f or not f.exists():
        return []
    root = f.parent.parent.parent
    return [root / p for p in json.loads(f.read_text()).get("projects", [])]


def register(project):
    f = registry_file(project)
    root = cloud_root(project)
    if not f or not root:
        print("(This project is not in a OneDrive folder, so it is not added to the list used by --all.)"); return
    f.parent.mkdir(parents=True, exist_ok=True)
    d = json.loads(f.read_text()) if f.exists() else {}
    d.setdefault("about", "Projects whose websites are uploaded to GitHub automatically. On a new Mac, run "
                          "python3 tools/publish/setup.py --sign-in and then --all from any SHEENA kit; see its README.")
    rel = str(Path(project).resolve().relative_to(root))
    if rel not in d.setdefault("projects", []):
        d["projects"].append(rel)
        f.write_text(json.dumps(d, indent=1) + "\n")
        print(f"Added to the list of projects for this OneDrive: {f}")


def link_skill():
    src, dest = HERE / "skill", HOME / ".claude" / "skills" / "website-uploads"
    if not (src / "SKILL.md").exists():
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.is_symlink() or dest.is_file():
        dest.unlink()
    elif dest.exists():
        shutil.rmtree(dest)
    dest.symlink_to(src)
    print(f"Skill for Claude Code: {dest} -> {src}")


def settings(project):
    s = dict(TEMPLATE)
    f = project / "publish.json"
    if f.exists():
        s.update(json.loads(f.read_text()))
    return s


def save_settings(project, s):
    """Record the repository and name, keeping the rest of publish.json as the person wrote it."""
    f = project / "publish.json"
    raw = json.loads(f.read_text()) if f.exists() else {k: v for k, v in s.items() if k != "kind"}
    raw.update(repository=s["repository"], name=s["name"])
    f.write_text(json.dumps(raw, indent=1) + "\n")


def names(s):
    owner, name = s["repository"].split("/")
    label = f"com.{getpass.getuser()}.dashboard-sync.{name}"
    return owner, name, label, HOME / "Library" / "LaunchAgents" / f"{label}.plist", SYNC / name


def sign_in():
    print("Store a GitHub sign-in on this Mac, used by git and by this set-up.\n" + TOKEN_HELP)
    user = input("GitHub account name: ").strip()
    secret = getpass.getpass("Token (not shown): ").strip()
    if not user or not secret:
        print("Nothing stored."); return 1
    status, me = api("GET", "/user", secret)
    if status != 200:
        print(f"GitHub did not accept the token ({status})."); return 1
    run("git", "credential", "reject", data="protocol=https\nhost=github.com\n\n")
    r = run("git", "credential", "approve", data=f"protocol=https\nhost=github.com\nusername={user}\npassword={secret}\n\n")
    print("Stored." if r.returncode == 0 else "git could not store it: " + r.stderr.strip())
    print(f"Signed in to GitHub as {me['login']}.")
    return r.returncode


def can_push(repo, tok):
    """None when uploads should work; otherwise the reason they will not."""
    code, info = api("GET", f"/repos/{repo}", tok)
    if code != 200:
        return f"the repository {repo} was not found, or this token cannot see it"
    if not info.get("permissions", {}).get("push"):
        return f"this account cannot push to {repo}"
    # A fine-grained token can see a public repository without being allowed to write to it; ask git.
    clone = HOME / repo.split("/")[1]
    if not (clone / ".git").exists():
        return None
    r = run("git", "push", "--dry-run", "-q", f"https://github.com/{repo}.git", "HEAD:refs/heads/website-upload-check", cwd=clone)
    if r.returncode != 0 and ("403" in r.stderr or "denied" in r.stderr.lower()):
        return f"the GitHub token on this Mac is not allowed to write to {repo}"
    return None


def status_report(project):
    s = settings(project)
    print(f"Project: {project}")
    if not s.get("repository"):
        print("  Not set up: publish.json names no repository."); return 1
    owner, name, label, plist, state = names(s)
    print(f"  Repository: https://github.com/{s['repository']}   Website: https://{owner.lower()}.github.io/{name}/")
    loaded = run("launchctl", "print", f"gui/{os.getuid()}/{label}").returncode == 0
    print(f"  Upload on this Mac: {'running, checks every 30 minutes and on changes' if loaded else 'NOT SET UP (run setup.py --all)'}")
    tok = token()
    problem = can_push(s["repository"], tok) if tok else "no GitHub sign-in is stored on this Mac (setup.py --sign-in)"
    print(f"  GitHub accepts uploads from this Mac: {'yes' if not problem else 'NO: ' + problem}")
    if problem and tok:
        print("  " + TOKEN_HELP.replace("\n", "\n  "))
    log = state / "sync.log"
    if log.exists():
        lines = [l for l in log.read_text().splitlines() if not l.startswith("read ")]
        print("  Last lines of the upload log:\n    " + ("\n    ".join(lines[-5:]) if lines else
              "(only routine checks so far: nothing new to upload since this set-up)"))
    return 0 if loaded and not problem else 1


def remove(project):
    s = settings(project)
    owner, name, label, plist, state = names(s)
    run("launchctl", "bootout", f"gui/{os.getuid()}", str(plist))
    if plist.exists():
        plist.unlink()
    print(f"The automatic upload of {s['repository']} is stopped on this Mac. The repository, the website, the clone in "
          f"~/{name} and the log in {state} are left as they are.")
    return 0


def watch_paths(project, s):
    kind = s.get("kind", "dashboard")
    if kind == "file":
        return [project / Path(s["source"]).parent]
    if kind == "combined":
        paths = [project / Path(s["source"]).parent]
        for part in s["parts"]:
            d = (project / part["project"]).resolve()
            paths += [d / "dist", d / "dist" / "for GitHub upload"]
        return paths
    if kind == "folders":
        paths = []
        for d in s.get("mirror", []) + ([s["site"]] if s.get("site") else []):
            top = project / d
            paths += [top] + sorted(p for p in top.iterdir() if p.is_dir() and p.name != "__pycache__") if top.is_dir() else [top]
        if s.get("check"):
            paths.append(project / s["check"])
        return paths
    return [project / "dist", project / "dist" / "for GitHub upload"]


def config_lines(project, s, clone, branch, name):
    kind = s.get("kind", "dashboard")
    c = {"KIND": kind, "PROJECT": str(project), "REPO_DIR": str(clone), "BRANCH": branch, "KEEP": str(int(s.get("keep", 5)))}
    if kind == "dashboard":
        c["ARCHIVE"] = str(HOME / f"{name} archive")
    elif kind == "file":
        c["SOURCE"] = s["source"]
    elif kind == "combined":
        c["SOURCE"] = s["source"]
    else:
        c["SITE"] = s.get("site", "")
        c["CHECK"] = s.get("check", "")
        c["QUIET_MIN"] = str(int(s.get("quiet_minutes", 2)))
        z = s.get("zip") or {}
        c.update({"ZIP_FROM": z.get("from", ""), "ZIP_TO": z.get("to", ""), "ZIP_INFO": z.get("info", ""),
                  "ZIP_VAR": z.get("variable", "")})
    out = "".join(f"{k}={shlex.quote(v)}\n" for k, v in c.items())
    if kind == "combined":
        out += "PARTS=(" + " ".join(shlex.quote(f'{q["key"]}|{(project / q["project"]).resolve()}') for q in s["parts"]) + ")\n"
    if kind == "folders":
        out += "MIRROR=(" + " ".join(shlex.quote(d) for d in s.get("mirror", [])) + ")\n"
    return out


def setup(project, repo_arg=None, interactive=True):
    s = settings(project)
    kind = s.get("kind", "dashboard")
    print(f"\n== {s.get('name') or project.name} ({kind})")

    # 1 the repository and the account
    repo = (repo_arg or s.get("repository") or "").strip().strip("/")
    if not repo and interactive:
        print("Which GitHub repository should this project's website go to? Create it first on github.com: empty, public,\n"
              "under your own account or your group's. One repository per project.")
        repo = input("Repository (OWNER/NAME): ").strip().strip("/")
    repo = repo.replace("https://github.com/", "").removesuffix(".git")
    if repo.count("/") != 1:
        print("Give the repository as OWNER/NAME, for example jsmith/MyModelDashboard."); return 1
    tok = token()
    if not tok:
        print("No GitHub sign-in is stored on this Mac. Run: python3 tools/publish/setup.py --sign-in"); return 1
    code, me = api("GET", "/user", tok)
    if code != 200:
        print("The GitHub sign-in stored on this Mac was refused (expired?). Run: python3 tools/publish/setup.py --sign-in"); return 1
    code, info = api("GET", f"/repos/{repo}", tok)
    if code != 200:
        print(f"Signed in as {me['login']}, but the repository {repo} was not found or this token cannot see it.\n"
              "Create it on github.com (empty, public), or let the token use it.\n" + TOKEN_HELP); return 1
    repo, branch = info["full_name"], info.get("default_branch") or "main"
    s["repository"] = repo
    if not s.get("name"):
        s["name"] = info["name"]
    save_settings(project, s)
    owner, name, label, plist, state = names(s)
    site = f"https://{owner.lower()}.github.io/{name}/"

    # 2 the clone used by the upload
    clone = HOME / name
    url = f"https://github.com/{repo}.git"
    if (clone / ".git").exists():
        origin = run("git", "remote", "get-url", "origin", cwd=clone).stdout.strip()
        if origin.removesuffix(".git").lower() != url.removesuffix(".git").lower():
            print(f"{clone} is a clone of {origin}, not of {repo}. Move it away and run this again."); return 1
    elif clone.exists():
        print(f"{clone} exists and is not a clone of {repo}. Move it away and run this again."); return 1
    else:
        r = run("git", "clone", "-q", url, str(clone))
        if r.returncode != 0:
            print("git clone failed:\n" + r.stderr.strip()); return 1
    run("git", "config", "user.name", me["login"], cwd=clone)
    run("git", "config", "user.email", f"{me['id']}+{me['login']}@users.noreply.github.com", cwd=clone)
    if run("git", "rev-parse", "--verify", "HEAD", cwd=clone).returncode != 0:
        (clone / "README.md").write_text(
            f"# {s['name']}\n\n{s.get('description') or 'Website of a project built with SHEENA.'}\n\n"
            f"Website: {site}\n\nThe files here are uploaded automatically from the project folder. Only the newest "
            f"{s.get('keep', 5)} versions are kept.\n")
        for cmd in (["git", "checkout", "-q", "-b", branch], ["git", "add", "README.md"],
                    ["git", "commit", "-q", "-m", "Start the website repository"]):
            r = run(*cmd, cwd=clone)
            if r.returncode != 0:
                print(f"{' '.join(cmd)} failed:\n" + r.stderr.strip()); return 1
    problem = can_push(repo, tok)
    print(f"Signed in to GitHub as {me['login']}. " + (f"{repo} accepts uploads from this Mac." if not problem else
          f"WARNING: {problem}. The upload is installed anyway and starts working once that is fixed.\n" + TOKEN_HELP))

    # 3 GitHub Pages
    code, pages = api("GET", f"/repos/{repo}/pages", tok)
    if code == 200:
        print(f"GitHub Pages is on: {pages.get('html_url', site)}")
    else:
        code, pages = api("POST", f"/repos/{repo}/pages", tok, {"source": {"branch": branch, "path": "/"}})
        print(f"GitHub Pages switched on: {site}" if code in (200, 201) else
              f"GitHub Pages is not on, and this token may not switch it on. Do it once by hand: https://github.com/{repo}/settings/pages,\n"
              f"Source 'Deploy from a branch', branch {branch}, folder / (root), Save.")

    # 4 the upload and its launchd agent
    (SYNC / "bin").mkdir(parents=True, exist_ok=True)
    for f in HELPERS:
        shutil.copy2(HERE / f, SYNC / "bin" / f)
    state.mkdir(parents=True, exist_ok=True)
    if kind == "dashboard":
        (project / "dist" / "for GitHub upload").mkdir(parents=True, exist_ok=True)
    (state / "config").write_text("# Written by tools/publish/setup.py from publish.json; run it again after changing publish.json\n"
                                  + config_lines(project, s, clone, branch, name))
    esc = lambda t: t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    watch = "".join(f"    <string>{esc(str(p))}</string>\n" for p in watch_paths(project, s))
    plist.parent.mkdir(parents=True, exist_ok=True)
    plist.write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>{esc(label)}</string>
  <key>ProgramArguments</key>
  <array>
    <string>/bin/bash</string>
    <string>{esc(str(SYNC / 'bin' / 'sync.sh'))}</string>
    <string>{esc(str(state / 'config'))}</string>
  </array>
  <key>WatchPaths</key>
  <array>
{watch}  </array>
  <key>StartInterval</key>
  <integer>1800</integer>
  <key>ThrottleInterval</key>
  <integer>60</integer>
  <key>RunAtLoad</key>
  <true/>
</dict>
</plist>
""")
    domain = f"gui/{os.getuid()}"
    run("launchctl", "bootout", domain, str(plist))
    r = run("launchctl", "bootstrap", domain, str(plist))
    if r.returncode != 0:
        print("launchctl could not start the upload:\n" + r.stderr.strip()); return 1
    print(f"Upload installed on this Mac: {label}. It checks now, every 30 minutes, and whenever the files change "
          f"(log: {state / 'sync.log'}).\nWebsite: {site}")
    register(project)
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", help="the project folder (default: the project this kit is in)")
    ap.add_argument("--repository", help="OWNER/NAME of the GitHub repository for this project's website")
    ap.add_argument("--all", action="store_true", help="every project in OneDrive/Apps/Website uploads/projects.json")
    ap.add_argument("--sign-in", action="store_true"); ap.add_argument("--status", action="store_true")
    ap.add_argument("--remove", action="store_true")
    a = ap.parse_args()
    if sys.platform != "darwin":
        print("This set-up is for macOS (it uses launchd). See playbooks/7-report.md for other computers."); return 1
    if a.sign_in:
        return sign_in()
    projects = registered() if a.all else [Path(a.project).expanduser().resolve() if a.project else HERE.parent.parent]
    if a.all and not projects:
        print(f"No projects are listed yet ({registry_file()}). Set one up first with --project FOLDER."); return 1
    missing = [p for p in projects if not p.is_dir()]
    for p in missing:
        print(f"Not found on this Mac (is OneDrive running and synchronised?): {p}")
    projects = [p for p in projects if p.is_dir()]
    if a.status:
        return max([status_report(p) for p in projects] + [1 if missing else 0])
    if a.remove:
        return max(remove(p) for p in projects)
    results = [setup(p, None if a.all else a.repository, interactive=not a.all) for p in projects]
    link_skill()
    return max(results + [1 if missing else 0])


if __name__ == "__main__":
    sys.exit(main())
