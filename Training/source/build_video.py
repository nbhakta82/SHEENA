"""Build the video "Getting started with SHEENA".

    python build_video.py            # voice, frames, video, captions, chapters, player
    python build_video.py --frames   # only re-render the frames (to look at them)
    python build_video.py --frames --draft   # the same before the voice exists: timings from the word count

Needs: Google Chrome; the Python packages playwright and imageio-ffmpeg; and for the voice, a Python 3.10+ with
kokoro-onnx and soundfile (set SHEENA_TTS_PYTHON to it) and the Kokoro model files in SHEENA_KOKORO_DIR
(default ~/Library/Caches/sheena-video-build/kokoro). See tts_kokoro.py. The voice runs locally; nothing is sent online.
Screens are HTML in SHEENA's colours (assets/tokens.css) and typeface (Open Sans), rendered by headless Chrome.
Edit the words and screens in scenes.py and the look in style.css, then run this again.
"""
import hashlib, html, json, os, re, subprocess, sys, wave
from pathlib import Path

import imageio_ffmpeg
from playwright.sync_api import sync_playwright

import scenes

SRC = Path(__file__).resolve().parent
OUT = SRC.parent                       # Training/
WORK = Path.home() / "Library" / "Caches" / "sheena-video-build"   # intermediate files, outside OneDrive
NAME = "SHEENA-Getting-Started"
VOICE, SPEED = "af_heart", 1.0          # Kokoro voice; samples of others are in voice-samples/
TTS_PY = os.environ.get("SHEENA_TTS_PYTHON", str(Path.home() / "Library" / "Caches" / "sheena-video-build" / "venv" / "bin" / "python"))
KOKORO = os.environ.get("SHEENA_KOKORO_DIR", str(Path.home() / "Library" / "Caches" / "sheena-video-build" / "kokoro"))
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
W, H, FPS = 1920, 1080, 25


def ff(*args):
    r = subprocess.run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error", *map(str, args)], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stderr)


def beats_of(ch):
    return [(b, b) if isinstance(b, str) else b for b in ch["beats"]]


# ------------------------------------------------------------------ voice
def voice():
    (WORK / "voice").mkdir(parents=True, exist_ok=True)
    plan, jobs = [], []
    items = [(ci, bi, cap, spoken) for ci, ch in enumerate(scenes.CH) for bi, (cap, spoken) in enumerate(beats_of(ch))]
    for *_, spoken in items:
        key = hashlib.sha1(f"kokoro{VOICE}{SPEED}{spoken}".encode()).hexdigest()[:16]
        wav = WORK / "voice" / f"{key}.wav"
        if not wav.exists():
            jobs.append({"text": spoken, "out": str(wav)})
    draft = "--draft" in sys.argv          # no voice yet: frames and timings from the word count (about 2.6 words a second)
    if jobs and draft:
        for j in jobs:
            n = int(24000 * max(1.5, len(j["text"].split()) / 2.6))
            with wave.open(j["out"].replace(".wav", ".draft.wav"), "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(bytes(2 * n))
    elif jobs:
        (WORK / "jobs.json").write_text(json.dumps(jobs))
        subprocess.run([TTS_PY, str(SRC / "tts_kokoro.py"), KOKORO, VOICE, str(SPEED), str(WORK / "jobs.json")], check=True)
    for ci, bi, cap, spoken in items:
            ch = scenes.CH[ci]
            key = hashlib.sha1(f"kokoro{VOICE}{SPEED}{spoken}".encode()).hexdigest()[:16]
            wav = WORK / "voice" / f"{key}.wav"
            if draft and not wav.exists():
                wav = WORK / "voice" / f"{key}.draft.wav"
            with wave.open(str(wav)) as w:
                dur = w.getnframes() / w.getframerate()
            first, last = bi == 0, bi == len(ch["beats"]) - 1
            lead = 0.7 if first else 0.2
            tail = 1.1 if last else 0.5
            if ci == 0 and first:
                lead = 1.5
            if ci == len(scenes.CH) - 1 and last:
                tail = 4.0
            frames_n = int(-(-(lead + dur + tail) * FPS // 1))          # whole frames, so timings are exact
            plan.append(dict(ch=ci, beat=bi, cap=cap, wav=str(wav), audio=dur, lead=lead, dur=frames_n / FPS))
    t = 0.0
    for p in plan:
        p["start"] = t
        t += p["dur"]
    return plan, t


# ------------------------------------------------------------------ frames
def page(ci, progress):
    ch = scenes.CH[ci]
    n = len(scenes.CH)
    body = ch["html"].replace("{YOU}", scenes.badge("you")).replace("{AI}", scenes.badge("ai"))
    toc = '<div class="toc-g">' + "".join(f'<span><b>{i + 1}</b>{c["tab"]}</span>' for i, c in enumerate(scenes.CH)) + "</div>"
    body = body.replace("{TOC}", toc)
    head = (f'<!doctype html><html><head><meta charset="utf-8"><base href="{SRC.as_uri()}/">'
            f'<link rel="stylesheet" href="style.css"></head>')
    script = """<script>
const s = +location.hash.slice(1) || 1;
document.querySelectorAll('[data-step]').forEach(e => { if (+e.dataset.step > s) e.classList.add('hidden'); });
document.querySelectorAll('[data-only]').forEach(e => { if (+e.dataset.only !== s) e.style.display = 'none'; });
document.querySelectorAll('[data-hl]').forEach(e => { if (+e.dataset.hl === s) e.classList.add('hl'); });
</script>"""
    if ch.get("kind") == "title":
        return f'{head}<body class="title">{body}<div class="title-bar"></div>{script}</body></html>'
    tabs = "".join(
        f'<span class="{"cur" if i == ci else "done" if i < ci else ""}"><i>{i + 1}</i>{c["tab"]}</span>'
        for i, c in enumerate(scenes.CH))
    hdr = (f'<header><img class="hlogo" src="assets/sheena-mark.svg">'
           f'<div class="ttl"><h1>{ch["title"]}</h1><p>Getting started with SHEENA &middot; Chapter {ci + 1} of {n}</p></div>'
           f'<div class="legend">{scenes.badge("you")} you decide &nbsp; {scenes.badge("ai")} the AI builds and checks</div></header>')
    foot = ('<footer><span><b>SHEENA</b> &nbsp;Simulation support for Health economics Evidence to Enable New Analyses</span>'
            f'<span>Illustrative screens &mdash; your app may look slightly different &nbsp;&middot;&nbsp; Chapter {ci + 1} of {n}</span></footer>')
    prog = f'<div class="progress" style="width:{progress * 100:.2f}%"></div>'
    return f'{head}<body>{hdr}<div class="tabs">{tabs}</div><main>{body}</main>{prog}{foot}{script}</body></html>'


def frames(plan, total):
    (WORK / "html").mkdir(parents=True, exist_ok=True)
    (WORK / "frames").mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome")
        pg = b.new_page(viewport={"width": W, "height": H})
        for x in plan:
            f = WORK / "html" / f"ch{x['ch'] + 1:02d}_b{x['beat'] + 1}.html"
            f.write_text(page(x["ch"], (x["start"] + x["dur"]) / total))
            pg.goto(f.as_uri() + f"#{x['beat'] + 1}")
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(120)
            x["png"] = str(WORK / "frames" / f"ch{x['ch'] + 1:02d}_b{x['beat'] + 1}.png")
            pg.screenshot(path=x["png"])
        b.close()


# ------------------------------------------------------------------ captions and chapters
def srt_time(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def chunks(text, limit=96):
    out = []
    for s in re.split(r"(?<=[.?!:])\s+", text.strip()):
        while len(s) > limit:
            cut = s.rfind(", ", 0, limit)
            cut = cut + 1 if cut > 30 else s.rfind(" ", 0, limit)
            out.append(s[:cut].strip()); s = s[cut:].strip()
        if s:
            out.append(s)
    return out


def captions(plan):
    lines, i = [], 1
    for x in plan:
        parts = chunks(x["cap"])
        total = sum(len(c) for c in parts)
        t = x["start"] + x["lead"]
        for c in parts:
            d = x["audio"] * len(c) / total
            lines.append(f"{i}\n{srt_time(t)} --> {srt_time(t + d)}\n{c}\n"); i += 1
            t += d
    return "\n".join(lines)


def chapters(plan, total):
    starts = {}
    for x in plan:
        starts.setdefault(x["ch"], x["start"])
    out = []
    for ci, ch in enumerate(scenes.CH):
        end = starts.get(ci + 1, total)
        out.append(dict(n=ci + 1, title=html.unescape(ch["title"]), tab=html.unescape(ch["tab"]), start=starts[ci], end=end))
    return out


def clock(t):
    t = int(t)
    return f"{t // 60}:{t % 60:02d}"


# ------------------------------------------------------------------ video
def video(plan, total, chs):
    clips = WORK / "clips"; clips.mkdir(exist_ok=True)
    listing = []
    for x in plan:
        c = clips / (Path(x["png"]).stem + ".mp4")
        vf = "format=yuv420p"
        if x["beat"] == 0:
            vf = "fade=t=in:st=0:d=0.45:color=white," + vf
        ff("-loop", "1", "-framerate", FPS, "-i", x["png"], "-frames:v", round(x["dur"] * FPS), "-vf", vf,
           "-c:v", "libx264", "-preset", "medium", "-tune", "stillimage", "-crf", "20", "-r", FPS, c)
        listing.append(f"file '{c}'")
    # one continuous voice track: each beat's voice placed at its exact start, silence between
    rate = 24000
    track = bytearray(int(round(total * rate)) * 2)
    for x in plan:
        with wave.open(x["wav"]) as w:
            assert w.getframerate() == rate and w.getnchannels() == 1 and w.getsampwidth() == 2
            data = w.readframes(w.getnframes())
        at = int(round((x["start"] + x["lead"]) * rate)) * 2
        track[at:at + len(data)] = data[:len(track) - at]
    with wave.open(str(WORK / "voice.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(bytes(track))
    (WORK / "list.txt").write_text("\n".join(listing))
    ff("-f", "concat", "-safe", "0", "-i", WORK / "list.txt", "-c", "copy", WORK / "joined.mp4")

    meta = [";FFMETADATA1", "title=Getting started with SHEENA", "artist=Nickhill Bhakta, St. Jude Global",
            "comment=SHEENA: Simulation support for Health economics Evidence to Enable New Analyses for health interventions and policy"]
    for c in chs:
        meta += ["[CHAPTER]", "TIMEBASE=1/1000", f"START={int(c['start'] * 1000)}", f"END={int(c['end'] * 1000)}",
                 f"title={c['n']}. {c['title']}"]
    (WORK / "meta.txt").write_text("\n".join(meta) + "\n")
    srt = OUT / f"{NAME}.srt"
    ff("-i", WORK / "joined.mp4", "-i", WORK / "voice.wav", "-i", WORK / "meta.txt", "-i", srt,
       "-map", "0:v", "-map", "1:a", "-map", "3", "-map_metadata", "2", "-map_chapters", "2",
       "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-c:s", "mov_text",
       "-metadata:s:s:0", "language=eng", "-movflags", "+faststart", OUT / f"{NAME}.mp4")


def player(chs):
    items = "".join(f'<li data-t="{c["start"]:.2f}"><b>{c["n"]}</b><span>{html.escape(c["title"])}</span><em>{clock(c["start"])}</em></li>'
                    for c in chs)
    tpl = (SRC / "player_template.html").read_text()
    (OUT / f"{NAME}-player.html").write_text(tpl.replace("{ITEMS}", items).replace("{NAME}", NAME)
                                             .replace("{CHAPTERS_JSON}", json.dumps([c["start"] for c in chs])))
    # The same chapters for the SHEENA website (Website/index.html), as a script so it also works from a local file.
    js = [{"n": c["n"], "title": c["title"], "start": round(c["start"], 2), "clock": clock(c["start"])} for c in chs]
    (OUT / f"{NAME}-chapters.js").write_text("window.SHEENA_CHAPTERS = " + json.dumps(js, indent=1) + ";\n")


def poster():
    """The title card as a JPEG, shown on the website before the video starts."""
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(WORK / "frames" / "ch01_b1.png"), "-vf", "scale=1280:-2",
                    "-q:v", "3", str(OUT / f"{NAME}-poster.jpg")], check=True)


def release(total, chs):
    """Write release.json last: the GitHub upload (~/.sheena-sync) only sends a video whose SHA-256 matches it,
    so a half-synchronised file is never uploaded. Each build is a new version number."""
    meta = OUT / "release.json"
    old = json.loads(meta.read_text()) if meta.exists() else {}
    mp4 = OUT / f"{NAME}.mp4"
    sha = hashlib.sha256(mp4.read_bytes()).hexdigest()
    version = old.get("version", 0) + (sha != old.get("sha256"))
    meta.write_text(json.dumps({"version": version, "file": mp4.name, "sha256": sha, "length": clock(total),
                                "chapters": len(chs)}, indent=2) + "\n")


def main():
    plan, total = voice()
    frames(plan, total)
    if "--frames" in sys.argv:
        print(f"{len(plan)} frames; {clock(total)} long"); return
    chs = chapters(plan, total)
    srt = captions(plan)
    (OUT / f"{NAME}.srt").write_text(srt)
    (OUT / f"{NAME}.vtt").write_text("WEBVTT\n\n" + re.sub(r"(\d\d:\d\d:\d\d),(\d\d\d)", r"\1.\2", srt))
    video(plan, total, chs)
    (OUT / f"{NAME}-chapters.txt").write_text("\n".join(f"{clock(c['start'])} {c['n']}. {c['title']}" for c in chs) + "\n")
    player(chs)
    poster()
    release(total, chs)
    print(f"Done: {OUT / (NAME + '.mp4')} ({clock(total)}), {len(chs)} chapters, {len(plan)} scenes")


if __name__ == "__main__":
    main()
