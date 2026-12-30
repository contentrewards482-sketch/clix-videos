# CLIP RULES — read this first when making the next batch

Rules distilled from the best Clix clipping pages (TikTok @fnprosclips —
190K, 32.9M likes; Instagram @clixdailyclips_07 and the other daily Clix
reel pages) and from Clix's official clipping briefs (Reach Clipping /
Content Rewards, Dec 2026). Full research: `Clix-Viral-Clip-Playbook.md`
in the chat scratchpad.

## ⚠️ NEXT BATCH: the format change must be ON THE VIDEO, not the caption

The 30 Dec batch only got new post captions — the videos themselves were
left the same. The user wants the **on-video edit** changed next time.
Do these in `scripts/render.py` (and the workflow where noted) BEFORE
rendering the next batch — not the captions:

1. **Story line burned on the video.** Put the caption's line 1 ("Clix
   wanted Lacy's honest opinion. He got it 😭") on screen as a small
   header strip (white, black outline, ~64 px, top or bottom of the safe
   area, semi-transparent black pill). The big Anton text stays his quote.
2. **Emoji on screen.** Add `fonts-noto-color-emoji` to the CI apt install
   (`.github/workflows/clips.yml`) and allow a `["e", "😭"]` beat line that
   renders the emoji large next to/under the quote. Test once before batch.
3. **Quote presentation.** Big line wrapped in quotation marks, white for
   the setup, yellow (or red `["r", …]`) for the punch word — keep only
   1–3 words per line, max 3 lines, Anton 108 px, stroke 9.
4. **Zoom punch + shake per beat.** On every beat: quick 1.0→1.07→1.0 scale
   punch (decay ~0.25 s) and a tiny shake on the boom; keep the white flash
   and the whoosh that are already there.
5. **Sound.** Keep bass boom (frame 0 + segment starts) and whoosh on every
   beat. Add a second higher "hit" when the yellow line lands if time.
6. Cam-overlay layout (`fill45cam`), 1080×1920, 7–30 s, original audio only.
7. Then the caption stays the 3-line formula below (already done).

Everything below already works and stays:

## Every clip

1. **Hook in frame 0.** First text beat on screen at 0:00 with the bass hit +
   flash. No intro, no wind-up — the brief says "start on the best moment,
   with no slow intro".
2. **One moment per clip.** One quote / one reaction / one play. 7–30 s
   (aim 8–15 s for the "hype" ones).
3. **Text = his exact words in quotes**, white line + yellow punchline,
   swapped every few seconds with whoosh + flash.
4. **Camera on screen** — `fill45cam` when the stream has the cam box,
   `fill45` when it's full-webcam talk, `crop`/`full` rarely.
5. **Original audio only** — no music bed, no narrator, no TTS.
6. **Title must tell the story** (white badge over the card + manifest title):
   "Clix: \"…\" — what happened".
7. **SFX**: bass boom on the open, whoosh on each beat — already in
   render.py, keep `"sfx": true`.

## Caption template (copy this exactly)

```
<who + what + sting> 😭
<question to the viewer> 👇
Fan clips page. Credit: Clix
```
`caption` in edits.json = the 3 lines above (no hashtags).
`hashtags` in edits.json = `#clix #fortnite …` (the copy button joins them).

Good question lines used on the pages: "Would you hold it?", "Would you open
it?", "Rate it out of 10 👇", "Did he do all 100?", "Was it worth it?",
"Would you use a folding phone?", "Is Lacy right about the trio?"

Emoji punctuation: 😭 (funny), 😳 (shock), 🥀 (sad/cold), 💔.

## What to clip (in order of how well it does on those pages)

1. Funny / embarrassing reactions
2. Jaw-drop discoveries & IRL stunts
3. Streamer social moments (Lacy, Cold, Rapid, other creators)
4. Rage / drama one-liners (keep the caption neutral — see below)
5. Insane plays / clutches (with the reaction)
6. Money & contract opinions (Peterbot $20K / orgs / visas)

## Safety / approval rules from Clix's own campaigns

- Clix is the main focus; no reposts, no bots, no collab posts.
- **Keep it positive — clips that make Clix look bad or bait drama get
  rejected even when they perform.** Don't write rage-bait captions.
- No other logos on screen (sponsor logo only inside a sponsored campaign,
  e.g. `#bwwpartner` on a BWW stream).
- English captions; account stays in the gaming/clipping niche.

## Pipeline (how to run the next batch)

1. Read the new VOD's page → note title/duration/id; list Clix's viewer clips
   for that video via Twitch GQL (`user(login:"clix"){clips(first:100,
   criteria:{period:LAST_WEEK,sort:VIEWS_DESC})}`) to find the hot offsets.
2. `sources.json` = new VOD + 3-min sections around each hot clip + the clips
   themselves. Clear `edits.json` + old `clips/`, commit & push `render`.
3. CI downloads + transcribes (base.en) and commits `transcripts/`.
4. Read `transcripts/vod-*.txt` + `preview/*.srt` (exact times!), write the
   clips into `render/edits.json` (beats use the words he actually says —
   check the SRT/word timings), commit & push `render`.
5. CI renders into `render/clips/` and `render/preview/manifest.json`.
6. Copy new `clips/*`, `preview/manifest.json`, `index.html` from `render/`
   into `Clix Clips/` (delete old manifest first), then
   `publish_preview repository "Clix Clips"`.
7. Preview URL: https://clix-clips-926r--preview.freemilk.app/index.html

## Recommended posting order

Short hype cuts first (8–15 s, punchline at 0:00) → then the bigger drama /
story clips → finish with the funny IRL ones. One clip per idea, never a
"part 1".
