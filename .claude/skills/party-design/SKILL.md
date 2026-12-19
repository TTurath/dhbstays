---
name: party-design
description: Makes Mostaqbal Watan party visuals for the owner's unit (أمانة العمل الجماهيري بالقاهرة) — straightens and upscales a team photo without changing faces, then renders a Facebook cover, square post and portrait post as PNG in the party colors (navy #283279, sky #00ADF1, Egyptian flag stripe, stars). Use for party covers, posts or team photos.
argument-hint: "[photo] [title text, names, sizes]"
---
# Party design set

Request: $ARGUMENTS

Hand this to `graphic-designer` (with `party-office` for the wording):

1. Toolkit: `scripts/setup-toolkit.sh --no-system` once (OpenCV, Playwright + Chromium).
2. Photo: look at it, measure one straight vertical edge on each side (wall, window frame) and run
   `.venv-toolkit/bin/python tools/design/party/straighten.py IN.jpg output/party/photo-2x.jpg --left XT,XB --right XT,XB`
   (x where each edge meets the top and the bottom of the original). Only geometry and gentle tone:
   never AI-retouch, swap or reshape faces. Check the result with a grid before going on.
3. Logo: use an official file from the owner when given. Otherwise the public one is
   `File:Future_of_the_Nation.png` on English Wikipedia (299 px, fair use: fine on screen, too small for
   print). Keep logos out of git. With no logo the template leaves a marked "مكان اللوجو" spot.
4. Render: `.venv-toolkit/bin/python tools/design/party/render.py output/party/photo-2x.jpg --logo LOGO.png --out output/party/<date>_<slug>/ --center 0.5`
   Text flags: `--party`, `--u1`, `--u2`, `--city` (empty `--city ""` hides the pill). `--center` moves the
   crop to where the people stand (0 top … 1 bottom). Outputs: 1640×624 cover, 2160² post, 2160×2700 post.
5. Look at every PNG: nobody cut off, text not over faces, Arabic shaped right. Crop out third-party
   signs and car plates where you can.
6. Content stays factual and neutral (names, unit, event, date) — no persuasive political messaging.
   Drafts only: never post or send. Reply with the files and what text can change.
