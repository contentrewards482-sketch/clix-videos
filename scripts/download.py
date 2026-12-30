"""Download the Twitch clips and VOD sections in sources.json into src/.

Skips anything already present and valid (the CI cache restores src/ between
runs), and re-validates every file with ffprobe so a truncated download never
reaches the renderer.
"""
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
SRC.mkdir(exist_ok=True)
cfg = json.loads((ROOT / "sources.json").read_text())

YTDLP = ["yt-dlp", "--no-playlist", "--no-progress", "--no-warnings",
         "--retries", "5", "--fragment-retries", "30", "--socket-timeout", "30"]


def run(cmd, capture=False):
    if capture:
        return subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    print("$", " ".join(str(c) for c in cmd), flush=True)
    return subprocess.run([str(c) for c in cmd]).returncode


def duration(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", path], capture=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def ok(path, minimum=3.0):
    return path.exists() and path.stat().st_size > 100_000 and duration(path) > minimum


def secs(stamp):
    parts = [int(p) for p in stamp.split(":")]
    return parts[-1] + 60 * parts[-2] + (3600 * parts[-3] if len(parts) > 2 else 0)


def fetch(url, out, extra=()):
    cmd = YTDLP + ["-f", "bestvideo[height<=1080]+bestaudio/best[height<=1080]/best",
                   "--merge-output-format", "mp4", *extra, "-o", out, url]
    return run(cmd) == 0


# 1) Twitch viewer clips (already the exact viral moment)
for name, url in cfg["clips"].items():
    out = SRC / f"clip-{name}.mp4"
    if ok(out):
        print(f"have {out.name} ({duration(out):.1f}s)")
        continue
    print(f"fetch clip {name}")
    fetch(url, out)

# 2) VOD sections (fallback / extra context)
for name, (a, b) in cfg["sections"].items():
    out = SRC / f"vod-{name}.mp4"
    span = secs(b) - secs(a)
    if ok(out) and 0.4 * span <= duration(out) <= 3 * span:
        print(f"have {out.name} ({duration(out):.1f}s)")
        continue
    print(f"fetch vod section {name} ({a}-{b})")
    fetch(cfg["vod"], out, ["--download-sections", f"*{a}-{b}", "--force-keyframes-at-cuts"])

missing = []
for name in cfg["clips"]:
    if not ok(SRC / f"clip-{name}.mp4"):
        missing.append(f"clip-{name}")

for p in sorted(SRC.glob("*.mp4")):
    print(f"src: {p.name} {p.stat().st_size / 1e6:.1f} MB {duration(p):.0f}s")

print("MISSING:", ", ".join(missing) if missing else "none")
