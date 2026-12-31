"""Score candidate clip windows with kaankuzu1/clip-virality-scorer.

Builds candidate windows from the VOD transcripts in transcripts/vod-*.json,
gives each an upstream virality estimate from a simple keyword heuristic,
then ranks them with clip_scorer.rank_hooks (installed from GitHub in CI) and
writes preview/virality.json — the ranked list the editor picks clips from.
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TR = ROOT / "transcripts"
OUT = ROOT / "preview" / "virality.json"

HYPE = [
    "no way", "what", "wtf", "insane", "crazy", "clip", "clip that", "lmfao",
    "lmao", "bro", "oh my god", "are you serious", "stop", "chill", "actually",
    "best", "trash", "dropped", "snake", "money", "grands", "win", "lost",
    "killed", "1v1", "1v2", "1v3", "ace", "clutch", "cracked", "goat",
    "really", "never", "always",
]


def estimate(text):
    t = text.lower()
    score = 40
    for k in HYPE:
        if k in t:
            score += 4
    score += min(15, t.count("!") * 3) + min(10, t.count("?") * 2)
    if len(text) < 25:
        score -= 10
    return max(0, min(100, score))


def hook_type(text):
    t = text.lower()
    if any(w in t for w in ["no way", "what", "wtf", "oh my god", "are you serious",
                            "lmfao", "lmao", "hah", "bruh"]):
        return "reaction" if len(text) < 60 else "punchline"
    if "?" in text:
        return "setup"
    return "quote"


def main():
    try:
        from clip_scorer import rank_hooks
    except Exception as e:  # scorer missing -> don't fail the build
        print("clip_scorer missing:", e)
        sys.exit(0)

    cands = []
    for f in sorted(TR.glob("vod-q-*.json")):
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
                    "virality_score": estimate(text),
                    "caption_suggestion": " ".join(text.split()[:8]),
                })

    ranked = rank_hooks(cands, recording_duration_s=900)
    out = []
    for i, (hook, score) in enumerate(ranked, 1):
        row = dict(hook)
        row["score"] = score
        row["rank"] = i
        out.append(row)

    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1))
    print("scored", len(out), "candidates ->", OUT)
    for r in out[:40]:
        print(f"{r['rank']:>3} {r['score']:>3} {r['src']:>14} "
              f"{r['start_s']:>6.1f}-{r['end_s']:<6.1f} {r['hook_type']:<10} "
              f"{r['quote'][:95]}")


if __name__ == "__main__":
    main()
