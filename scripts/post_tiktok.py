#!/usr/bin/env python3
"""Schedule approved clips to TikTok through Upload-Post (upload-post.com).

Reads autopost/autopost.json: clips marked "approved": true that have not been
posted yet are sent to the Upload-Post API, scheduled at the account's best
publishing hours (from GET /api/uploadposts/best-times, with a sensible
evening-time fallback). Each result is recorded in autopost/autopost.json.

Env:
  UPLOAD_POST_KEY   API key from upload-post.com (repo secret)
  UPLOAD_POST_USER  profile username in Upload-Post (overrides autopost.json)

Usage:
  python scripts/post_tiktok.py            # schedule the next approved clip
  python scripts/post_tiktok.py --count 2  # schedule two approved clips
  python scripts/post_tiktok.py --send-now # post immediately, no scheduling
  python scripts/post_tiktok.py --list     # show the queue and approval state
"""
import argparse
import json
import os
import pathlib
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
CFG = ROOT / "autopost" / "autopost.json"
API = "https://api.upload-post.com"
DEFAULT_HOURS = [12, 17, 19, 20, 21]  # US evening peaks + lunch, used until best-times has data


def call(url, key, data=None, headers=None):
    h = {"Authorization": f"Apikey {key}"}
    if headers:
        h.update(headers)
    r = urllib.request.Request(url, data=data, headers=h)
    try:
        with urllib.request.urlopen(r, timeout=180) as resp:
            return resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        return 0, str(e)


def best_hours(key, user, tz):
    q = urllib.parse.urlencode({
        "platform": "tiktok", "profile_username": user, "timezone": tz, "top": 24,
    })
    status, body = call(f"{API}/api/uploadposts/best-times?{q}", key)
    try:
        data = json.loads(body)
    except Exception:
        data = {}
    if status == 200 and data.get("success"):
        hours = [t["hour"] for t in (data.get("best_times") or []) if isinstance(t.get("hour"), int)]
        if hours:
            print(f"best-times source: {data.get('source')} confidence: {data.get('confidence')}")
            return hours
    print("best-times unavailable, using fallback hours:", status, body[:160])
    return DEFAULT_HOURS


def next_slots(hours, tz, taken, count):
    now = datetime.now(timezone.utc)
    tzinfo = ZoneInfo(tz)
    start = now.astimezone(tzinfo).date()
    slots = []
    for d in range(0, 14):
        cur = start + timedelta(days=d)
        for h in hours:
            local = datetime(cur.year, cur.month, cur.day, h, 0, tzinfo=tzinfo)
            u = local.astimezone(timezone.utc)
            if u <= now + timedelta(minutes=10):
                continue
            if u.strftime("%Y-%m-%dT%H") in taken:
                continue
            slots.append(u)
            if len(slots) >= count:
                return slots
    return slots


def multipart(fields, files):
    boundary = uuid.uuid4().hex
    out = []
    for k, v in fields.items():
        out.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    for k, (fname, content, ctype) in files.items():
        out.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"; '
            f'filename="{fname}"\r\nContent-Type: {ctype}\r\n\r\n'.encode() + content + b"\r\n"
        )
    out.append(f"--{boundary}--\r\n".encode())
    return b"".join(out), f"multipart/form-data; boundary={boundary}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--count", type=int, default=1)
    ap.add_argument("--send-now", action="store_true")
    ap.add_argument("--clip", default="")
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()

    cfg = json.loads(CFG.read_text())
    clips = cfg.setdefault("clips", [])
    posts = cfg.setdefault("posts", [])
    user = os.environ.get("UPLOAD_POST_USER", "").strip() or cfg.get("user", "")
    tz = cfg.get("timezone", "America/New_York")

    done = {p["out"] for p in posts if p.get("status") in ("scheduled", "posted")}

    if args.list:
        for c in clips:
            state = "POSTED" if c["out"] in done else ("APPROVED" if c.get("approved") else "waiting")
            print(f'{state:9} {c.get("virality", "?"):>4} {c["out"]}')
        return

    todo = [c for c in clips if c.get("approved") and c["out"] not in done]
    if args.clip:
        todo = [c for c in todo if c["out"] == args.clip]
    todo = todo[:max(1, args.count)]
    if not todo:
        print("no approved clips waiting — mark clips \"approved\": true in autopost/autopost.json")
        return

    key = os.environ.get("UPLOAD_POST_KEY", "").strip()
    if not key:
        print("UPLOAD_POST_KEY is not set — add it as a repo secret "
              "(Settings → Secrets and variables → Actions → New repository secret)")
        return
    if not user:
        print("no Upload-Post profile username: set autopost.json \"user\" or the UPLOAD_POST_USER secret")
        sys.exit(1)

    taken = {p["scheduled_for"][:13] for p in posts if p.get("scheduled_for")}
    if args.send_now:
        slots = [None for _ in todo]
    else:
        hours = best_hours(key, user, tz)
        slots = next_slots(hours, tz, taken, len(todo))
        if len(slots) < len(todo):
            print("not enough upcoming slots; posting the rest now")
            slots += [None] * (len(todo) - len(slots))

    for clip, slot in zip(todo, slots):
        out = clip["out"]
        video = ROOT / "autopost" / "clips" / f"{out}.mp4"
        if not video.exists():
            print(f"MISSING video {video}")
            sys.exit(1)
        text = clip["caption"].strip() + "\n" + clip.get("hashtags", "").strip()
        fields = {
            "user": user,
            "platform[]": "tiktok",
            "title": text,
            "external_id": out,
        }
        if slot is not None:
            fields["scheduled_date"] = slot.strftime("%Y-%m-%dT%H:%M:%SZ")
            fields["timezone"] = "UTC"
        body, ctype = multipart(fields, {"video": (video.name, video.read_bytes(), "video/mp4")})
        status, resp = call(f"{API}/api/upload", key, data=body, headers={"Content-Type": ctype})
        try:
            data = json.loads(resp)
        except Exception:
            data = {"raw": resp[:400]}
        ok = status in (200, 201, 202) and data.get("success") is not False
        if ok:
            entry = {
                "out": out,
                "status": "scheduled" if slot else "posted",
                "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "scheduled_for": slot.strftime("%Y-%m-%dT%H:%M:%SZ") if slot else None,
                "post_id": data.get("post_id") or data.get("job_id") or data.get("request_id"),
                "response": data,
            }
            posts.append(entry)
            when = slot.astimezone(ZoneInfo(tz)).strftime("%a %d %b %H:%M %Z") if slot else "now"
            print(f"scheduled {out} for {when} -> {data.get('post_id') or data.get('job_id') or data.get('request_id')}")
        else:
            print(f"FAILED {out}: HTTP {status} {json.dumps(data)[:400]}")
            CFG.write_text(json.dumps(cfg, indent=1))
            sys.exit(1)

    CFG.write_text(json.dumps(cfg, indent=1))


if __name__ == "__main__":
    main()
