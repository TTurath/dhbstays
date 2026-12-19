---
name: reel
description: Edits real footage into finished Reels, TikToks, Shorts, stories and feed or YouTube videos — picks the best shots, trims and joins clips, fits 9:16, 4:5, 1:1 or 16:9, burns in Arabic/English captions (auto-transcribed offline with Whisper), adds music that ducks under speech, logo and loudness, and exports MP4 plus a poster. Use for "مونتاج", "ريل", "فيديو", editing phone or videographer clips.
argument-hint: "[clips or Drive/laptop folder] [purpose, length, sizes, music, text]"
---
# Reel / video edit

Brief: $ARGUMENTS

Hand this to `motion-designer` (with `graphic-designer` for thumbnails and title cards):

1. Toolkit once: `scripts/setup-toolkit.sh` (Linux/macOS) or `scripts/setup-toolkit.ps1` (Windows).
   Needs FFmpeg; the scripts install it.
2. Brief check: purpose and platform, length (Reels 15–30 s, stories ≤ 15 s per card, YouTube any),
   sizes (default 9:16), language of captions, music (owner's file or royalty-free with a licence),
   logo, text on screen. Ask only for what is missing and matters.
3. Pick the shots: list the footage with `ffprobe`; for long clips run
   `.venv-toolkit/bin/scenedetect -i CLIP.mp4 detect-adaptive list-scenes save-images` and look at the
   frames. Write the edit list (clip, in, out, why) — show it to the owner first when the piece is longer
   than 30 s or for a client.
4. Cut: `.venv-toolkit/bin/python tools/media/reel.py CLIP@IN-OUT … -o output/motion/<slug>/reel-9x16.mp4`
   - `--size 9:16|4:5|1:1|16:9`, `--fit blur` (default; whole frame over a blurred copy) or `crop`.
   - Captions: `--captions subs.srt`, or `--auto-captions --lang ar` (or `en`; `--model small`, `medium`
     for better Arabic). Read the .srt it writes, fix names and words, then render again with
     `--captions` using the fixed file.
   - `--music track.mp3 --music-volume 0.25` (ducks under speech; `--no-duck` for music only),
     `--logo logo.png`, `--mute-clips`, `--fade 0.3`.
   - Each size is one run; name files by size.
5. Titles, kinetic Arabic type, animated logo or lower-thirds: build them as a HyperFrames (HTML + GSAP)
   composition, render to MP4 and pass it to `reel.py` as a clip. Arabic animates by word or line, never
   per letter.
6. Check before handing over: watch the start, the middle and the end frames; captions inside the safe
   area and spelled right; no one's face cut by the crop; audio not clipping; file < 100 MB (< 15 MB for
   WhatsApp: add `-crf 26` by re-encoding with FFmpeg).
7. Rules: own or licensed footage and music only; faces are never changed with AI; party videos stay
   factual and neutral; guest faces need the owner's OK. Never upload or post — reply with the files,
   the edit list and the caption file.
