"""Render vertical 1080x1920 clips in the fnprosclips house style.

edits.json describes every clip:
{
  "clips": [
    {
      "out": "01-trio",
      "title": "Clix confirms his new trio",
      "caption": "post caption \\U0001F976 #clix #fortnite",
      "hashtags": "#clix #fortnite",
      "layout": "crop",            # "crop" = full-bleed 9:16, "fill45", "full" = blur pad
      "cx": 0.5,                   # 0..1 horizontal centre of the crop window
      "voice": "en-US-GuyNeural",  # optional voiceover voice
      "vo": "text the narrator says over the 'vo' segments",
      "sfx": true,                 # boom on the open + whoosh on every text beat
      "captions": false,           # optional word-by-word subtitles
      "segments": [
        {"src": "clip-x", "start": 0.0, "end": 3.0},
        {"src": "clip-x", "start": 0.0, "end": 9.0, "duck": true, "vo": true}
      ],
      "beats": [
        {"from": 0.0, "to": 3.2,
         "lines": [["w", "COLD PUT CLIX"], ["y", "IN A BLENDER"]]}
      ]
    }
  ]
}
"w" lines are white, "y" lines are yellow. Segment times are seconds inside
src/<src>.mp4; captions come from transcripts/<src>.json.
"""
import json
import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
TR = ROOT / "transcripts"
OUT = ROOT / "clips"
PREVIEW = ROOT / "preview"
TMP = ROOT / "tmp"
FONTS = ROOT / "assets"
for _d in (OUT, PREVIEW, TMP):
    _d.mkdir(exist_ok=True)

FONT_BIG = "Anton"
FONT_CAP = "DejaVu Sans"
WHITE = r"{\c&H00FFFFFF&}"
YELLOW = r"{\c&H003BE1FF&}"
RED = r"{\c&H003B3BFF&}"


def run(cmd, cwd=None, quiet=False):
    cmd = [str(c) for c in cmd]
    if not quiet:
        print("$", " ".join(cmd)[:180], flush=True)
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-2500:], flush=True)
    return r.returncode


def probe_duration(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(path)],
        capture_output=True, text=True,
    )
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def probe_size(path):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True,
    )
    try:
        w, h = r.stdout.strip().split(",")[:2]
        return int(w), int(h)
    except ValueError:
        return 1920, 1080


def load_words(src):
    p = TR / f"{src}.json"
    if not p.exists():
        return []
    out = []
    for seg in json.loads(p.read_text()):
        for w in seg.get("words", []):
            t = (w.get("word") or "").strip()
            if t:
                out.append({"start": float(w["start"]), "end": float(w["end"]), "word": t})
    return out


def esc(t):
    return t.replace("\\", "").replace("{", "(").replace("}", ")")


def ts(t):
    t = max(0.0, t)
    h = int(t // 3600)
    m = int(t % 3600 // 60)
    s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def wrap_text(text, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        cand = (cur + " " + w).strip()
        if cur and len(cand) > width:
            lines.append(cur)
            cur = w
        else:
            cur = cand
    if cur:
        lines.append(cur)
    return lines


def chunks_of(words):
    chunks, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        text = " ".join(x["word"] for x in cur).strip()
        last = w["word"].strip()[-1:]
        nxt = words[i + 1] if i + 1 < len(words) else None
        gap = (nxt["start"] - w["end"]) if nxt else 9.0
        if ((last in ".!?" and len(text) >= 6)
                or (last in ",;:?" and len(text) >= 15)
                or len(text) >= 34 or len(cur) >= 6 or gap > 0.5):
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    return chunks


def karaoke_lines(chunk, width=15):
    lines, cur, n = [], [], 0
    for w in chunk:
        add = len(w["word"]) + (1 if cur else 0)
        if cur and n + add > width:
            lines.append(cur)
            cur, n = [], 0
            add = len(w["word"])
        cur.append(w)
        n += add
    if cur:
        lines.append(cur)
    lines = lines[:3]
    out = []
    for line in lines:
        out.append(" ".join(
            r"{\kf" + str(max(1, int(round((w["end"] - w["start"]) * 100))))
            + "}" + esc(w["word"]) for w in line))
    return r"\N".join(out)


HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Big,{big},108,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,9,2,5,0,0,0,1
Style: Flash,{cap},20,&H00FFFFFF,&H00FFFFFF,&H000000FF,&H000000FF,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1
Style: Story,{cap},78,&H00C82878,&H00FFFFFF,&H00FFFFFF,&H00FFFFFF,-1,0,0,0,100,100,0,0,3,22,0,8,40,40,40,1
Style: Cap,{cap},60,&H0000E5FF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,1,0,1,9,3,2,60,60,400,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def beats_of(clip, total):
    beats = clip.get("beats")
    if beats:
        return beats
    hook = (clip.get("hook") or "").strip()
    if not hook:
        return []
    lines = wrap_text(hook, 18)
    out = [["w", l] for l in lines]
    if len(out) > 1:
        out[-1] = ["y", out[-1][1]]
    else:
        out = [["y", out[0][1]]]
    return [{"from": 0.0, "to": total, "lines": out}]


def banner_lines(text, max_w=20):
    """Split a banner headline into 1-2 lines, balanced, never truncating."""
    words = text.split()
    if len(words) < 2 or len(text) <= max_w:
        return [text]
    best = None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        if len(a) <= max_w and len(b) <= max_w:
            score = max(len(a), len(b))
            if best is None or score < best[0]:
                best = (score, [a, b])
    if best:
        return best[1]
    return wrap_text(text, max_w)[:2]


def build_ass(clip, total, words_by_seg):
    lines = [HEADER.format(big=FONT_BIG, cap=FONT_CAP)]
    for beat in beats_of(clip, total):
        start = max(0.0, float(beat.get("from", 0.0)))
        end = min(total, float(beat.get("to", total)))
        if end <= start:
            continue
        text = []
        for colour, line in beat.get("lines", []):
            c = str(colour).lower()
            tag = YELLOW if c.startswith("y") else RED if c.startswith("r") else WHITE
            text.append(tag + esc(str(line)).upper())
        anim = (
            r"{\an5\pos(540,1180)\fscx72\fscy72"
            r"\t(0,110,\fscx105\fscy105)\t(110,190,\fscx100\fscy100)}"
        )
        lines.append(
            f"Dialogue: 2,{ts(start)},{ts(end)},Big,,0,0,0,,{anim}"
            + r"\N".join(text)
        )
        # quick white flash on every new beat so each cut lands harder
        if start < total:
            lines.append(
                f"Dialogue: 0,{ts(start)},{ts(min(total, start + 0.12))},Flash,,0,0,0,,"
                r"{\an7\pos(0,0)\p1\c&HFFFFFF&\alpha&H66&\fad(0,120)}"
                r"m 0 0 l 1080 0 1080 1920 0 1920{\p0}"
            )

    if clip.get("story"):
        st = [esc(s) for s in banner_lines(str(clip.get("story")))]
        col = str(clip.get("color", "#7828C8")).lstrip("#")
        bgr = (col[4:6] + col[2:4] + col[0:2]).upper() if len(col) == 6 else "C82878"
        lines.append(
            f"Dialogue: 3,{ts(0)},{ts(total)},Story,,0,0,0,,"
            "{\\an8\\pos(540,150)\\c&H00" + bgr + "&}" + r"\N".join(st)
        )

    if clip.get("captions", False):
        for off, _dur, words in words_by_seg:
            chunks = chunks_of(words)
            for n, c in enumerate(chunks):
                start = off + c[0]["start"]
                nxt = chunks[n + 1][0]["start"] if n + 1 < len(chunks) else c[-1]["end"] + 0.5
                end = off + min(max(c[-1]["end"], c[0]["start"] + 0.12) + 0.18, nxt)
                if end <= start:
                    end = start + 0.3
                lines.append(
                    f"Dialogue: 1,{ts(start)},{ts(end)},Cap,,0,0,0,,"
                    r"{\an2\pos(540,1390)}" + karaoke_lines(c)
                )
    return "\n".join(lines) + "\n"


def srt_for(words_by_seg):
    out, idx = [], 1
    for off, _dur, words in words_by_seg:
        for i in range(0, len(words), 4):
            cur = words[i:i + 4]
            if not cur:
                continue
            a = off + cur[0]["start"]
            b = off + max(cur[-1]["end"], cur[0]["start"] + 0.2)
            out.append(
                f"{idx}\n{ts(a).replace('.', ',')} --> {ts(b).replace('.', ',')}\n"
                + " ".join(w["word"] for w in cur) + "\n"
            )
            idx += 1
    return "\n".join(out)


def video_graph(layout, cx, w, h, cam_y=64):
    if layout == "crop":
        cw = int(h * 9 / 16 / 2) * 2
        x = int((w - cw) * cx)
        return (
            f"[0:v]crop={cw}:{h}:{x}:0,hqdn3d=1.2:1.2:4:4,"
            "scale=1080:1920:flags=lanczos,unsharp=5:5:0.5:5:5:0,"
            "setsar=1,fps=30,format=yuv420p[v]"
        )
    if layout == "fill45cam":
        # 4:5 gameplay window plus the stream's own cam box pinned top-left,
        # so the reaction is on screen while the big text plays over it.
        return (
            "[0:v]split=3[bg][fg][cam];"
            "[bg]scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,boxblur=38:4,eq=brightness=-0.3:saturation=0.9[bgb];"
            f"[fg]crop=ih*4/5:ih:(iw-ih*4/5)*{cx}:0,hqdn3d=1.2:1.2:4:4,"
            "scale=1080:1350:flags=lanczos,unsharp=5:5:0.45:5:5:0[fgs];"
            "[cam]crop=476:282:4:252,scale=560:-2:flags=lanczos,"
            "drawbox=x=0:y=0:w=iw:h=ih:t=6:color=0xFFFFFF@0.92[camout];"
            "[bgb][fgs]overlay=(W-w)/2:(H-h)/2[base];"
            f"[base][camout]overlay=28:{int(cam_y)},setsar=1,fps=30,format=yuv420p[v]"
        )
    if layout == "fill45":
        return (
            "[0:v]split=2[bg][fg];"
            "[bg]scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,boxblur=38:4,eq=brightness=-0.3:saturation=0.9[bgb];"
            f"[fg]crop=ih*4/5:ih:(iw-ih*4/5)*{cx}:0,hqdn3d=1.2:1.2:4:4,"
            "scale=1080:1350:flags=lanczos,unsharp=5:5:0.45:5:5:0[fgs];"
            "[bgb][fgs]overlay=(W-w)/2:(H-h)/2,setsar=1,fps=30,format=yuv420p[v]"
        )
    return (
        "[0:v]split=2[bg][fg];"
        "[bg]scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,boxblur=38:4,eq=brightness=-0.35:saturation=0.85[bgb];"
        "[fg]scale=1080:1920:force_original_aspect_ratio=decrease,"
        "unsharp=5:5:0.35:5:5:0[fgs];"
        "[bgb][fgs]overlay=(W-w)/2:(H-h)/2,setsar=1,fps=30,format=yuv420p[v]"
    )


def sfx_assets():
    boom, whoosh = TMP / "boom.wav", TMP / "whoosh.wav"
    if not boom.exists():
        run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
             "-i", "sine=frequency=57:duration=0.55",
             "-af", "volume=1.9,afade=t=in:st=0:d=0.004,afade=t=out:st=0.05:d=0.5",
             "-ar", "48000", "-ac", "2", str(boom)], quiet=True)
    if not whoosh.exists():
        run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
             "-i", "anoisesrc=duration=0.32:color=pink:amplitude=0.75",
             "-af", "highpass=f=600,lowpass=f=7000,"
                    "afade=t=in:st=0:d=0.1,afade=t=out:st=0.18:d=0.14,volume=1.1",
             "-ar", "48000", "-ac", "2", str(whoosh)], quiet=True)
    return boom, whoosh


def make_sfx(name, events, total):
    if not events:
        return None
    boom, whoosh = sfx_assets()
    if not boom.exists():
        return None
    inputs, filters, labels = [], [], []
    for i, (kind, t) in enumerate(events):
        inputs += ["-i", str(boom if kind == "boom" else whoosh)]
        ms = int(round(max(0.0, t) * 1000))
        filters.append(f"[{i}:a]adelay={ms}|{ms}[s{i}]")
        labels.append(f"[s{i}]")
    fc = (";".join(filters) + ";" + "".join(labels)
          + f"amix=inputs={len(labels)}:normalize=0:duration=longest[a]")
    out = TMP / f"{name}-sfx.wav"
    code = run(["ffmpeg", "-y", "-v", "error", *inputs,
                "-filter_complex", fc, "-map", "[a]",
                "-t", f"{total:.2f}", "-ar", "48000", "-ac", "2", str(out)], quiet=True)
    return out if code == 0 and out.exists() else None


def make_vo(name, text, voice):
    if not text or not shutil.which("edge-tts"):
        return None
    mp3 = TMP / f"{name}-vo.mp3"
    code = run(["edge-tts", "--voice", voice or "en-US-GuyNeural",
                "--rate=+8%", "--text", text, "--write-media", str(mp3)], quiet=True)
    return mp3 if code == 0 and mp3.exists() else None


def render_clip(clip):
    name = clip["out"]
    final = OUT / f"{name}.mp4"
    parts, words_by_seg, seg_starts, cursor = [], [], [], 0.0
    vo_start = None

    for i, seg in enumerate(clip["segments"]):
        src = SRC / f"{seg['src']}.mp4"
        if not src.exists():
            print(f"MISSING SOURCE {src}")
            return False
        src_dur = probe_duration(src)
        a = float(seg.get("start", 0.0))
        b = float(seg.get("end", src_dur))
        if src_dur:
            b = min(b, src_dur)
        words = load_words(seg["src"])
        if clip.get("snap", True) and words and a > 0:
            inside = [w for w in words if w["start"] <= a + 0.05 and w["end"] > a]
            if inside:
                a = inside[0]["start"]
            else:
                after = [w["start"] for w in words if a <= w["start"] <= a + 0.3]
                if after:
                    a = min(after)
        dur = max(0.5, b - a)
        inner = [
            dict(w, start=max(0.0, w["start"] - a), end=max(0.0, w["end"] - a))
            for w in words
            if w["end"] > a + 0.05 and w["start"] < b - 0.05
        ]
        words_by_seg.append((cursor, dur, inner))
        seg_starts.append(cursor)
        if seg.get("vo") and vo_start is None:
            vo_start = cursor
        cursor += dur

        sw, sh = probe_size(src)
        if clip.get("story"):
            n_lines = len(banner_lines(str(clip.get("story"))))
            cam_y = 300 if n_lines == 1 else 420
        else:
            cam_y = 64
        graph = video_graph(clip.get("layout", "crop"), float(clip.get("cx", 0.5)), sw, sh, cam_y)
        af = ("volume=0.16,aresample=48000" if seg.get("duck")
              else "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000")
        part = TMP / f"{name}-{i}.mp4"
        cmd = [
            "ffmpeg", "-y", "-v", "error",
            "-ss", f"{a:.3f}", "-t", f"{dur:.3f}", "-i", src,
            "-filter_complex", graph, "-map", "[v]", "-map", "0:a:0?",
            "-af", af,
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-pix_fmt", "yuv420p", "-r", "30",
            "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart", str(part),
        ]
        if run(cmd) != 0 or not part.exists():
            print(f"segment failed: {name} #{i}")
            return False
        parts.append(part)
        print(f"  segment {name} #{i}: {a:.2f}->{a + dur:.2f} ({dur:.1f}s)", flush=True)

    total = cursor
    ass = TMP / f"{name}.ass"
    ass.write_text(build_ass(clip, total, words_by_seg))
    (PREVIEW / f"{name}.srt").write_text(srt_for(words_by_seg))
    lst = TMP / f"{name}.txt"
    lst.write_text("".join(f"file '{p.name}'\n" for p in parts))

    sfx = None
    if clip.get("sfx", True):
        events = [("boom", 0.0)]
        for t in seg_starts[1:]:
            events.append(("boom", t))
        for beat in beats_of(clip, total):
            b = float(beat.get("from", 0.0))
            if b > 0.5:
                events.append(("whoosh", b - 0.15))
        sfx = make_sfx(name, events, total)

    vo = make_vo(name, clip.get("vo"), clip.get("voice")) if clip.get("vo") else None

    inputs = ["-f", "concat", "-safe", "0", "-i", lst.name]
    if vo:
        inputs += ["-i", str(vo)]
    if sfx:
        inputs += ["-i", str(sfx)]

    fc = [
        f"[0:v]scale=1140:2028:flags=bicubic,"
        "crop=1080:1920:x=(iw-ow)/2+sin(t*1.8)*5:y=(ih-oh)/2+cos(t*1.4)*4,"
        f"ass={ass.name}:fontsdir={FONTS},format=yuv420p[v]"
    ]
    amap = []
    if vo:
        idx = 1
        ms = int(round((vo_start or 0.0) * 1000))
        fc.append(f"[{idx}:a]adelay={ms}|{ms},volume=1.25[vo]")
        amap.append("[vo]")
        idx += 1
    elif sfx:
        pass
    if sfx:
        idx = 2 if vo else 1
        fc.append(f"[{idx}:a]volume=1.35[fx]")
        amap.append("[fx]")
    fc.append("[0:a]" + "".join(amap)
              + f"amix=inputs={1 + len(amap)}:duration=first:normalize=0,alimiter=limit=0.95[a]")

    cmd = [
        "ffmpeg", "-y", "-v", "error", *inputs,
        "-filter_complex", ";".join(fc),
        "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "30", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(final.resolve()),
    ]
    if run(cmd, cwd=TMP) != 0 or not final.exists():
        print(f"final mux failed: {name}")
        return False
    thumb = OUT / f"{name}.jpg"
    run(["ffmpeg", "-y", "-v", "error", "-ss", "0.6", "-i", final,
         "-frames:v", "1", "-q:v", "3", thumb], quiet=True)
    for p in parts:
        p.unlink(missing_ok=True)
    print(f"done {name}: {total:.1f}s, vo={'y' if vo else 'n'}, "
          f"sfx={'y' if sfx else 'n'}, {final.stat().st_size / 1e6:.1f} MB", flush=True)
    return True


def main():
    cfg = json.loads((ROOT / "edits.json").read_text())
    only = sys.argv[1:] or None
    ok, manifest = True, []
    for clip in cfg.get("clips", []):
        if only and clip["out"] not in only:
            continue
        if not render_clip(clip):
            ok = False
            continue
        manifest.append({
            "out": clip["out"],
            "title": clip.get("title", ""),
            "hook": clip.get("title", ""),
            "virality": clip.get("virality", ""),
            "caption": clip.get("caption", ""),
            "hashtags": clip.get("hashtags", ""),
            "seconds": round(sum(float(s["end"]) - float(s.get("start", 0))
                                 for s in clip["segments"]), 1),
            "file": f"clips/{clip['out']}.mp4",
            "thumb": f"clips/{clip['out']}.jpg",
            "srt": f"preview/{clip['out']}.srt",
        })
    if not only:
        (PREVIEW / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print(f"rendered {len(manifest)} clip(s)", flush=True)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
