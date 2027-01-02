#!/bin/bash
# Uploads a project's website from OneDrive to its GitHub repository when it has changed.
# Installed outside OneDrive by tools/publish/setup.py, on every Mac the person works from. Whichever Mac is on
# uploads; if two upload the same change, the second finds it already there. One copy serves every project:
#   sync.sh ~/.dashboard-sync/<repository>/config
# The settings file (written by setup.py from the project's publish.json) sets:
#   KIND     dashboard (default): dist/for GitHub upload/index.html, checked against dist/release.json
#            file:    one HTML file, SOURCE (relative to the project), uploaded as index.html
#            combined: one page, SOURCE (index.html of this project), that shows several projects' dashboards: each
#                      PARTS entry "key|project folder" is published as key/index.html once its own release.json matches
#            folders: the folders in MIRROR copied as they are, SITE copied to the top, ZIP_FROM made into ZIP_TO
#   PROJECT, REPO_DIR (this Mac's clone, used only by this script), BRANCH, KEEP (versions kept on GitHub),
#   ARCHIVE (dashboard: where older releases are moved), CHECK (folders: a release.json whose file must match its sha256),
#   QUIET_MIN (folders: wait until nothing has changed for this many minutes).
set -u

CONFIG="$1"
KIND=dashboard; PARTS=(); QUIET_MIN=2; SITE=""; CHECK=""; ZIP_FROM=""; ZIP_TO=""; ZIP_INFO=""; ZIP_VAR=""; MIRROR=()
. "$CONFIG"
HERE="$(cd "$(dirname "$0")" && pwd)"
STATE="$(cd "$(dirname "$CONFIG")" && pwd)"
LOG="$STATE/sync.log"
LOCK="$STATE/lock"
NAME="$(basename "$STATE")"
EXCL=(--exclude .DS_Store --exclude __pycache__ --exclude '*.pyc' --exclude '~$*' --exclude '.~lock*' --exclude '*.tmp'
      --exclude 'Icon?' --exclude '*.fetch')

log() { echo "$(date '+%Y-%m-%d %H:%M:%S') $*" >> "$LOG"; }
# A notification on this Mac when uploads fail twice in a row (one failure may be a passing network problem),
# and one when they work again.
notify() { /usr/bin/osascript -e "display notification \"$1\" with title \"Website upload: $NAME\"" >/dev/null 2>&1; }
fail() {
  log "$1"
  local n; n=$(( $(cat "$STATE/failing" 2>/dev/null || echo 0) + 1 )); echo "$n" > "$STATE/failing"
  [ "$n" = 2 ] && notify "$1 Log: ~/.dashboard-sync/$NAME/sync.log"
  exit 1
}
ok() { if [ -f "$STATE/failing" ]; then [ "$(cat "$STATE/failing")" -ge 2 ] && notify "Uploading again."; rm -f "$STATE/failing"; fi; }
FIX_TOKEN="GitHub refused the upload. The GitHub token on this Mac needs Contents read and write for this repository (python3 tools/publish/setup.py --status explains)."

# One run at a time (mkdir is atomic); drop stale locks older than 30 minutes.
find "$LOCK" -maxdepth 0 -mmin +30 -exec rmdir {} \; 2>/dev/null
mkdir "$LOCK" 2>/dev/null || exit 0
trap 'rmdir "$LOCK"' EXIT

# Let OneDrive finish writing before reading the files.
sleep "${DELAY:-20}"
[ -d "$PROJECT" ] || fail "project folder not found: $PROJECT (is OneDrive running and signed in?)"

# OneDrive may keep files cloud-only, and background jobs are not allowed to download them by themselves (reading fails
# with "Resource deadlock avoided"), so the helpers download them first.
hydrate() { /usr/bin/python3 "$HERE/hydrate.py" "$1" 600 >> "$LOG" 2>&1 || fail "could not download $1 from OneDrive (is OneDrive running and signed in?)"; }

# Is a release.json's file complete? Prints the version when its SHA-256 matches, nothing when not yet.
release_ok() {
  local meta="$1" file="$2" version want have
  read -r version want < <(/usr/bin/python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print(d["version"], d["sha256"])' "$meta" 2>>"$LOG")
  have=$(shasum -a 256 "$file" 2>/dev/null | cut -d' ' -f1)
  [ -n "${want:-}" ] && [ "$have" = "$want" ] && echo "$version"
}

VERSION=""
case "$KIND" in
  dashboard)
    SRC="$PROJECT/dist/for GitHub upload/index.html"; META="$PROJECT/dist/release.json"
    [ -f "$META" ] || { log "nothing published yet: $META not found"; exit 0; }
    [ -f "$SRC" ] || fail "source not found: $SRC"
    hydrate "$META"; hydrate "$SRC"
    # Upload only the complete file that tools/publish.py wrote.
    VERSION=$(release_ok "$META" "$SRC") \
      || { log "the file for the website does not match release.json yet (OneDrive still synchronising?); will try again"; exit 0; }
    ;;
  file)
    SRC="$PROJECT/$SOURCE"
    [ -f "$SRC" ] || fail "source not found: $SRC"
    hydrate "$SRC"
    HEADER=""; IFS= read -r HEADER < "$SRC" 2>>"$LOG"
    case "$(echo "$HEADER" | tr 'A-Z' 'a-z')" in "<!doctype html>"*) ;; *) fail "cannot read a complete HTML file from $SRC";; esac
    ;;
  combined)
    SRC="$PROJECT/$SOURCE"
    [ -f "$SRC" ] || fail "source not found: $SRC"
    hydrate "$SRC"
    VERSION=""
    for PART in "${PARTS[@]}"; do
      PDIR="${PART#*|}"
      [ -f "$PDIR/dist/release.json" ] || { log "nothing published yet in $PDIR; will try again"; exit 0; }
      hydrate "$PDIR/dist/release.json"; hydrate "$PDIR/dist/for GitHub upload/index.html"
      V=$(release_ok "$PDIR/dist/release.json" "$PDIR/dist/for GitHub upload/index.html") \
        || { log "the file for the website in $PDIR does not match its release.json yet (OneDrive still synchronising?); will try again"; exit 0; }
      VERSION="$VERSION ${PART%%|*} $V"
    done
    ;;
  folders)
    DIRS=(); for D in "${MIRROR[@]}" ${SITE:+"$SITE"}; do DIRS+=("$PROJECT/$D"); done
    # Still being edited or synchronised? Wait for a pause of QUIET_MIN minutes, for up to 20 minutes (under the lock's
    # 30); giving up at once left a long editing session unpublished, since nothing starts a run when the edits stop.
    recent() { [ "$QUIET_MIN" -gt 0 ] && [ -n "$(find "${DIRS[@]}" -type f -mmin -"$QUIET_MIN" -not -name .DS_Store -not -name '*.fetch' \
                 -not -name '*.pyc' -not -path '*/__pycache__/*' 2>/dev/null | head -1)" ]; }
    WAITED=0
    while recent; do
      [ "$WAITED" -ge 1200 ] && { log "files were still changing after 20 minutes; will try again on the next run"; exit 0; }
      sleep 30; WAITED=$((WAITED + 30))
    done
    /usr/bin/python3 "$HERE/hydrate_all.py" "${DIRS[@]}" >> "$LOG" 2>&1 || fail "could not download the files from OneDrive (is OneDrive running and signed in?)"
    if [ -n "$CHECK" ] && [ -f "$PROJECT/$CHECK" ]; then
      F=$(/usr/bin/python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["file"])' "$PROJECT/$CHECK" 2>>"$LOG")
      VERSION=$(release_ok "$PROJECT/$CHECK" "$(dirname "$PROJECT/$CHECK")/$F") \
        || { log "$F does not match $CHECK yet (OneDrive still synchronising?); will try again"; exit 0; }
    fi
    ;;
  *) fail "unknown KIND=$KIND in $CONFIG";;
esac

cd "$REPO_DIR" || fail "clone not found: $REPO_DIR (run tools/publish/setup.py again)"

# A new, empty repository: send the README committed when it was set up.
git ls-remote --exit-code -q --heads origin "$BRANCH" >/dev/null 2>>"$LOG"
case $? in
  0) ;;
  2) git push -q -u origin "HEAD:$BRANCH" >> "$LOG" 2>&1 && log "pushed the first commit to the empty repository" || fail "$FIX_TOKEN";;
  *) fail "cannot reach GitHub (no network?)";;
esac

# This clone is only used by this script, so GitHub is the source of truth. Resetting also discards any unpushed local
# commit from a failed run, and takes in what another Mac uploaded; the change is recreated below if still needed.
git fetch -q origin "$BRANCH" >> "$LOG" 2>&1 && git reset -q --hard "origin/$BRANCH" >> "$LOG" 2>&1 || fail "git fetch failed"

case "$KIND" in
  dashboard|file)
    cp "$SRC" index.html; git add index.html ;;
  combined)
    cp "$SRC" index.html; git add index.html
    for PART in "${PARTS[@]}"; do
      mkdir -p "${PART%%|*}"; cp "${PART#*|}/dist/for GitHub upload/index.html" "${PART%%|*}/index.html"; git add "${PART%%|*}/index.html"
    done ;;
  folders)
    for D in "${MIRROR[@]}"; do
      mkdir -p "$D"
      rsync -a --delete "${EXCL[@]}" "$PROJECT/$D/" "$D/" >> "$LOG" 2>&1 || fail "copying $D failed"
      git add -A -- "$D"
    done
    if [ -n "$SITE" ] && [ -d "$PROJECT/$SITE" ]; then
      # The site folder goes to the top of the repository; its README.md stays in OneDrive (the repository has its own).
      rsync -a "${EXCL[@]}" --exclude README.md "$PROJECT/$SITE/" ./ >> "$LOG" 2>&1 || fail "copying $SITE failed"
      (cd "$PROJECT/$SITE" && find . -type f ! -name README.md ! -name .DS_Store ! -name '*.fetch' -print0) | xargs -0 git add --
      touch .nojekyll; git add .nojekyll       # GitHub Pages serves the files as they are
    fi
    if [ -n "$ZIP_FROM" ]; then
      /usr/bin/python3 "$HERE/zip_folder.py" "$ZIP_FROM" "$ZIP_TO" "$ZIP_INFO" "$ZIP_VAR" >> "$LOG" 2>&1 || fail "making $ZIP_TO failed"
      git add -A -- "$(dirname "$ZIP_TO")"
    fi ;;
esac

# The data-use notice (the lead's skill data-use-protection). Only for a project whose publish.json says
# "data_use": "required": tags and a notice on each page, a DATA-USE.md and a "Data use" section in the README. The
# mark is read from publish.json at every run, so it reaches every Mac through OneDrive. A project without the mark
# is uploaded as it always was; if it carries a notice from an earlier time, that is taken off again. The skill's
# installer (install_hook.py) puts a copy of its files beside this script (data-use/). Whenever a marked project's
# notice cannot be put on, checked and staged (also when that copy is missing on this Mac), nothing is uploaded and
# the page on the website stays as it was. Taking the notice off (protect.py strip) gives the uploaded page back
# byte for byte.
DU="$HERE/data-use/scripts/protect.py"
du_stop() { git reset -q --hard "origin/$BRANCH" >> "$LOG" 2>&1; fail "$1, so nothing was uploaded (see the lines above)"; }
du() {  # du site|check|clear : on the pages of this kind of site
  if [ "$KIND" != folders ]; then /usr/bin/python3 "$DU" "$1" .
  elif [ -n "$SITE" ]; then /usr/bin/python3 "$DU" "$1" . --pages-from "$PROJECT/$SITE"
  elif [ "$1" = clear ]; then /usr/bin/python3 "$DU" clear . --pages-from "$STATE/no-site-folder"
  fi
}
# A site that carries this tool's terms file is, or was, a marked one.
DU_WAS=no; grep -q "The current version of this notice is at " DATA-USE.md 2>/dev/null && DU_WAS=yes
DATA_USE=""
if [ -f "$PROJECT/publish.json" ]; then
  if /usr/bin/python3 "$HERE/hydrate.py" "$PROJECT/publish.json" 60 >> "$LOG" 2>&1 \
     && DATA_USE=$(/usr/bin/python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("data_use", ""))' "$PROJECT/publish.json" 2>>"$LOG"); then :
  elif [ "$DU_WAS" = yes ]; then
    du_stop "publish.json could not be read, and this site carries the data-use notice"
  else
    DATA_USE=""      # never marked before: upload as always, as if this step were not there
  fi
fi
if [ "$DATA_USE" = required ]; then
  [ -f "$DU" ] || du_stop "this project needs the data-use notice, but the notice tool is not installed on this Mac (install_hook.py of the skill data-use-protection)"
  # Another Mac whose upload script is older than this step uploads the bare page and leaves the terms file.
  if [ "$DU_WAS" = yes ] && [ -n "$(git ls-files '*.html')" ] && ! git grep -q "data-use:begin" "origin/$BRANCH" -- '*.html' 2>/dev/null; then
    log "WARNING: the website had lost its data-use notice. Another Mac probably uploads with an older script: run tools/publish/setup.py --all and the skill's install_hook.py there"
    notify "Another Mac took the data-use notice off. Update its upload (setup.py --all, install_hook.py)."
  fi
  if /usr/bin/python3 "$DU" skip "$NAME" 2>>"$LOG"; then
    log "publish.json asks for the data-use notice, but the skill lists $NAME as a site without one: no notice put on"
    { du clear && git add -u -- .; } >> "$LOG" 2>&1 || du_stop "the data-use notice could not be taken off this site"
  else
    { du site && /usr/bin/python3 "$DU" repo-files . && du check; } >> "$LOG" 2>&1 || du_stop "the data-use notice could not be put on the pages"
    { git add -u -- . && git add -- DATA-USE.md README.md; } >> "$LOG" 2>&1 || du_stop "the pages with the data-use notice could not be staged"
    # What is committed must be exactly what was checked: nothing changed and unstaged, and the terms file is in.
    { git diff --quiet -- . && git ls-files --error-unmatch DATA-USE.md; } >> "$LOG" 2>&1 || du_stop "the staged files are not the checked files"
  fi
elif [ "$DU_WAS" = yes ] && [ -f "$DU" ]; then
  # No longer marked: take this tool's notice and terms off again (a terms file it did not write is left alone).
  { du clear && git add -u -- .; } >> "$LOG" 2>&1 || du_stop "the data-use notice could not be taken off this site"
fi

git diff --cached --quiet && { ok; exit 0; }

case "$KIND" in
  dashboard) MSG="Update dashboard from OneDrive ($VERSION)" ;;
  file) MSG="Update dashboard from OneDrive" ;;
  combined) MSG="Update the combined page from OneDrive (${VERSION# })" ;;
  folders)
    PARTS=()
    for D in "${MIRROR[@]}"; do
      git diff --cached --quiet -- "$D" && continue
      if [ -n "$CHECK" ] && [ "${CHECK%%/*}" = "$D" ]; then PARTS+=("$D v$VERSION"); else PARTS+=("$D"); fi
    done
    EXC=(); for D in "${MIRROR[@]}"; do EXC+=(":!$D"); done; [ -n "$ZIP_TO" ] && EXC+=(":!$(dirname "$ZIP_TO")")
    [ -n "$(git diff --cached --name-only -- . "${EXC[@]}")" ] && PARTS+=("website")
    [ ${#PARTS[@]} = 0 ] && PARTS+=("download")
    MSG="Update from OneDrive ($(IFS=,; echo "${PARTS[*]}" | sed 's/,/, /g'))" ;;
esac
git commit -q -m "$MSG" -m "$(git diff --cached --stat | tail -40)" || fail "commit failed"

# Keep only the newest KEEP commits: the oldest kept commit becomes the new root and the
# newer ones are replayed on top of it with the same trees and messages.
TRIMMED=0
if [ "$(git rev-list --count HEAD)" -gt "$KEEP" ]; then
  COMMITS=($(git rev-list --reverse HEAD | tail -n "$KEEP"))
  PARENT=$(git log -1 --format=%B "${COMMITS[0]}" | git commit-tree "${COMMITS[0]}^{tree}")
  for C in "${COMMITS[@]:1}"; do
    PARENT=$(git log -1 --format=%B "$C" | git commit-tree "$C^{tree}" -p "$PARENT")
  done
  git reset -q --hard "$PARENT"
  TRIMMED=1
fi

if [ "$TRIMMED" = 1 ]; then
  git push -q --force-with-lease origin "$BRANCH" >> "$LOG" 2>&1
else
  git push -q origin "$BRANCH" >> "$LOG" 2>&1
fi
if [ $? = 0 ]; then
  log "pushed from $(scutil --get ComputerName 2>/dev/null || hostname): $MSG (history: $(git rev-list --count HEAD) commits)"
  ok
else
  # Another Mac may have uploaded the same change a moment earlier: then there is nothing left to do.
  git fetch -q origin "$BRANCH" >> "$LOG" 2>&1
  if [ "$(git rev-parse "HEAD^{tree}")" = "$(git rev-parse "origin/$BRANCH^{tree}" 2>/dev/null)" ]; then
    log "already uploaded from another computer: $MSG"; git reset -q --hard "origin/$BRANCH"; ok
  elif grep -qE "403|denied|Authentication failed|could not read Username" <(tail -5 "$LOG"); then
    fail "$FIX_TOKEN"
  else
    fail "push failed (see the lines above); will try again"
  fi
fi

# Free the space used by the dropped versions locally.
if [ "$TRIMMED" = 1 ]; then
  git reflog expire --expire=now --all && git gc -q --prune=now >> "$LOG" 2>&1
fi

# Dashboards: keep the newest KEEP numbered copies in the project's releases/ folder; move older ones off OneDrive.
if [ "$KIND" = dashboard ]; then
  /usr/bin/python3 "$HERE/tidy.py" "$PROJECT/releases" "$KEEP" "$ARCHIVE" >> "$LOG" 2>&1 \
    || log "could not move older releases out of OneDrive (see above)"
fi
