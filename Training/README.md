# Getting started with SHEENA — introductory video

For clinicians and health economists with a modelling background and little or no experience of code or AI tools.
9 minutes 5 seconds, 16 chapters, narrated, with captions (version 5, 29 December 2026, SHEENA draft 0.37). Its screens are real SHEENA pages
captured from made-up test models (`source/capture_screens.py` takes them into `source/assets/screens/`): the pages are real, the numbers are not. Never put a
real project's screens there: this folder is public.

| File | What it is |
|---|---|
| `SHEENA-Getting-Started-player.html` | Open this to watch. The video with a clickable chapter list and captions. `#ch5` at the end of the address opens chapter 5 |
| `SHEENA-Getting-Started.mp4` | The video. Chapters are built in (QuickTime: View > Show Chapters; VLC and IINA list them too); captions can be switched on |
| `SHEENA-Getting-Started-chapters.txt` | Chapter start times, ready to paste into a YouTube or Stream description |
| `SHEENA-Getting-Started.srt`, `.vtt` | Captions |
| `source/` | Everything needed to rebuild it |

## Changing the video

The words and screens are in `source/scenes.py` (one block per chapter: the screen and the narration, one sentence group
per step). The look is in `source/style.css`, which uses SHEENA's colours (`assets/tokens.css`) and Open Sans.
Then run, from the `Training` folder:

    python source/build_video.py

It needs Google Chrome and the Python packages `playwright` and `imageio-ffmpeg`. The narration is Kokoro, an
open-source neural voice that runs on this computer (voice "af_heart"; nothing is sent online). It needs Python 3.10+
with `kokoro-onnx` and `soundfile`, and its two model files; see `source/tts_kokoro.py`. To try another voice, listen to
`source/voice-samples/` and change `VOICE` in `source/build_video.py`. Intermediate files go to
`~/Library/Caches/sheena-video-build`, outside OneDrive.
`python source/build_video.py --frames` renders only the still screens, to look at them before building the video.

The assistant window in chapter 3 is an illustrative drawing, not a screenshot of a particular app; every other screen
is a capture of a made-up test model. On this Mac the video is built with
`~/Library/Caches/sheena-video-build/venv39/bin/python source/build_video.py`.

## On GitHub

This folder, `../Kit/` and `../Website/` (the page at https://nbhakta82.github.io/SHEENA/, with the kit as a .zip
to download) are uploaded automatically to https://github.com/nbhakta82/SHEENA, as set in `../publish.json`
(kind "folders"). The upload is the kit's own (`Kit/tools/publish/`), the same one that uploads the Hodgkin and CHEMO
dashboards, and runs on every Mac where `setup.py --all` has been run. It waits until nothing has changed for
2 minutes, and sends the video only when it matches `release.json`, which `build_video.py` writes last (raising the
version number whenever the video changes). GitHub keeps the newest 10 versions.
`python3 ../Kit/tools/publish/setup.py --status --all` shows whether it is working; the log is
`~/.dashboard-sync/SHEENA/sync.log`.

Developed by Nickhill Bhakta, St. Jude Global. Questions: talk to Nickhill Bhakta.
