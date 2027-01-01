"""Score candidate clip windows with kaankuzu1/clip-virality-scorer.

Scores both the standalone Twitch clips (transcripts/clip-*.json) and the VOD
sections (transcripts/vod-*.json) named in sources.json, gives each an
upstream virality estimate from a keyword heuristic, then ranks them with
clip_scorer.rank_hooks (installed from GitHub in CI) and writes
preview/virality.json — the ranked list the editor picks clips from.
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR = ROOT / "transcripts"
OUT = ROOT / "preview" / "virality.json"
SOURCES = json.loads((ROOT / "sources.json").read_text())

HYPE = [
    "no way", "what", "wtf", "insane", "crazy", "clip", "clip that", "lmfao",
    "lmao", "bro", "oh my god", "are you serious", "stop", "chill", "actually",
    "best", "trash", "dropped", "snake", "money", "grands", "win", "lost",
    "killed", "1v1", "1v2", "1v3", "ace", "clutch", "cracked", "goat",
    "really", "never", "always", "holy", "damn", "wait", "huh", "serious",
]
LAUGH = ["lmao", "lmfao", "haha", "hah", "laugh", "dying", "bruh", "hehe"]
DRAMA = [
    "drama", "snaked", "snake", "lied", "lying", "hate", "beef", "arguing",
    "called out", "leaked", "delete", "banned", "ban", "contract", "money",
    "thousand", "million", "$", "100k", "20k", "10k", "peterbot", "drake",
    "tfue", "rapid", "cold", "veno", "pollo", "lacy", "faxuty",
]


def estimate(text, dur=20.0):
    t = text.lower()
    score = 66.0
    score += min(12, sum(1 for k in HYPE if k in t) * 3)
    score += min(6, t.count("!") * 2) + min(4, t.count("?") * 1)
    if any(w in t for w in LAUGH):
        score += 4
    score += min(5, sum(1 for k in DRAMA if k in t))
    if 8 <= dur <= 35:
        score += 4
    elif dur < 6:
        score -= 8
    if len(text) < 25:
        score -= 6
    return int(max(0, min(99, round(score))))


def hook_type(text):
    t = text.lower()
    if any(w in t for w in ["no way", "what", "wtf", "oh my god", "are you serious",
                            "lmfao", "lmao", "hah", "bruh"]):
        return "reaction" if len(text) < 60 else "punchline"
    if "?" in text:
        return "setup"
    return "quote"


def clip_candidates():
    cands = []
    views = SOURCES.get("views", {})
    for name in SOURCES.get("clips", {}):
        f = TR / f"clip-{name}.json"
        if not f.exists():
            continue
        try:
            segs = json.loads(f.read_text())
        except Exception:
            continue
        if not segs:
            continue
        text = " ".join(s.get("text", "").strip() for s in segs).strip()
        dur = float(segs[-1].get("end", 0)) - float(segs[0].get("start", 0))
        if len(text) < 12:
            continue
        dur = max(dur, 5.0)
        vs = estimate(text, dur)
        v = int(views.get(name, 0))
        if v >= 20000:
            vs += 12
        elif v >= 5000:
            vs += 8
        elif v >= 500:
            vs += 5
        elif v >= 50:
            vs += 3
        cands.append({
            "id": name,
            "src": f"clip-{name}",
            "start_s": round(float(segs[0].get("start", 0)), 2),
            "end_s": round(float(segs[-1].get("end", 0)), 2),
            "duration_s": round(dur, 1),
            "quote": text[:400],
            "hook_type": hook_type(text),
            "virality_score": min(99, vs),
            "caption_suggestion": " ".join(text.split()[:8]),
        })
    return cands


def vod_candidates():
    cands = []
    for name in SOURCES.get("sections", {}):
        f = TR / f"vod-{name}.json"
        if not f.exists():
            continue
        try:
            segs = json.loads(f.read_text())
        except Exception:
            continue
        for i in range(len(segs)):
            for n in (1, 2, 3):
                if i + n > len(segs):
                    break
                chunk = segs[i:i + n]
                text = " ".join(s.get("text", "").strip() for s in chunk).strip()
                dur = float(chunk[-1].get("end", 0)) - float(chunk[0].get("start", 0))
                if dur < 6 or dur > 45 or len(text) < 30:
                    continue
                cands.append({
                    "id": f"{f.stem}:{i}:{n}",
                    "src": f.stem,
                    "start_s": round(float(chunk[0]["start"]), 2),
                    "end_s": round(float(chunk[-1]["end"]), 2),
                    "duration_s": round(dur, 1),
                    "quote": text[:400],
                    "hook_type": hook_type(text),
                    "virality_score": estimate(text, dur),
                    "caption_suggestion": " ".join(text.split()[:8]),
                })
    return cands


def main():
    try:
        from clip_scorer import rank_hooks
    except Exception as e:  # scorer missing -> don't fail the build
        print("clip_scorer missing:", e)
        sys.exit(0)

    cands = vod_candidates() + clip_candidates()
    ranked = rank_hooks(cands, recording_duration_s=900)
    out = []
    for i, (hook, score) in enumerate(ranked, 1):
        row = dict(hook)
        row["score"] = score
        row["score10"] = round(score / 10, 1)
        row["rank"] = i
        out.append(row)

    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1))
    print("scored", len(out), "candidates ->", OUT)
    for r in out[:40]:
        print(f"{r['rank']:>3} {r['score']:>3} ({r['score10']:.1f}/10) {r['src']:>18} "
              f"{r['start_s']:>6.1f}-{r['end_s']:<6.1f} {r['hook_type']:<10} "
              f"{r['quote'][:85]}")


if __name__ == "__main__":
    main()
