"""Transcribe every src/*.mp4 with word timestamps (faster-whisper small.en).

Writes transcripts/<stem>.json (segments + words) and transcripts/<stem>.txt
(human-readable). Files that already exist are skipped, so the transcripts
committed to the repo are reused on later runs.
"""
import json
import os
import pathlib
import sys

from faster_whisper import WhisperModel

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
OUT = ROOT / "transcripts"
OUT.mkdir(exist_ok=True)

PROMPT = (
    "Clix, Cold, Rapid, Joshreyli, Fortnite, FNCS, zone wars, unreal, bruda, "
    "duo, trio, tournament, stream, snaked, Faxuty, Peterbot, 2v2, realistics"
)

todo = [f for f in sorted(SRC.glob("*.mp4")) if not (OUT / f"{f.stem}.json").exists()]
if not todo:
    print("transcripts up to date")
    sys.exit(0)

model = WhisperModel(os.environ.get("WHISPER_MODEL", "small.en"),
                     device="cpu", compute_type="int8", cpu_threads=4)


def collect(segments):
    data = []
    for s in segments:
        data.append({
            "start": round(s.start, 2),
            "end": round(s.end, 2),
            "text": s.text.strip(),
            "words": [
                {"start": round(w.start, 2), "end": round(w.end, 2),
                 "word": w.word, "prob": round(getattr(w, "probability", 1.0), 2)}
                for w in (s.words or [])
            ],
        })
        print(f"[{s.start:7.2f} -> {s.end:7.2f}] {s.text.strip()}", flush=True)
    return data


def transcribe(f):
    try:
        segments, _info = model.transcribe(
            str(f), language="en", beam_size=5, word_timestamps=True,
            vad_filter=True, condition_on_previous_text=True, initial_prompt=PROMPT,
        )
        return collect(segments)
    except Exception as e:
        print("word alignment failed, retrying without timestamps:", e, flush=True)
        segments, _info = model.transcribe(
            str(f), language="en", beam_size=5, word_timestamps=False,
            vad_filter=True, condition_on_previous_text=False, initial_prompt=PROMPT,
        )
        data = []
        for s in segments:
            toks = s.text.strip().split()
            words = []
            if toks:
                step = (s.end - s.start) / len(toks)
                for i, t in enumerate(toks):
                    words.append({"start": round(s.start + i * step, 2),
                                  "end": round(s.start + (i + 1) * step, 2),
                                  "word": " " + t, "prob": 1.0})
            data.append({"start": round(s.start, 2), "end": round(s.end, 2),
                         "text": s.text.strip(), "words": words})
            print(f"[{s.start:7.2f} -> {s.end:7.2f}] {s.text.strip()}", flush=True)
        return data


for f in todo:
    print(f"\n=== {f.name} ===", flush=True)
    data = transcribe(f)
    (OUT / f"{f.stem}.json").write_text(json.dumps(data, indent=1))
    (OUT / f"{f.stem}.txt").write_text(
        "\n".join(f"[{s['start']:7.2f} -> {s['end']:7.2f}] {s['text']}" for s in data) + "\n"
    )
    print(f"wrote transcripts/{f.stem}.txt", flush=True)
