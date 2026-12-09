---
name: motion
description: Makes a motion-graphics piece — reel, story, animated logo, promo or explainer video with Arabic/English kinetic type — from a brief: storyboard first, then build with HyperFrames/GSAP or Canva video, render MP4 in the needed sizes. Use for any video or animation request.
argument-hint: "[what, for whom, length, sizes]"
---
# Motion piece

Brief: $ARGUMENTS

Hand this to `motion-designer`:

1. Brief check: purpose, audience, length (default 15 s), sizes (default 9:16 + 1:1), language, brand
   assets (logo, colours, fonts from the owner's Canva brand kit or Drive), music/voice-over.
2. Storyboard: numbered beats with seconds, on-screen text, motion and transition. Show it to the
   owner and wait for OK when the piece is longer than 20 s or for a client.
3. Build: HyperFrames composition (HTML + GSAP) by default; Canva video if the owner wants to edit it
   later. Arabic animated by word/line, never per letter.
4. Render MP4 (H.264) per size + poster frame; FFmpeg for resize, captions and compression (<15 MB for
   WhatsApp). Save to `output/motion/<slug>/`.
5. Reply with the files, the storyboard and what to change for v2. Do not publish anywhere.
