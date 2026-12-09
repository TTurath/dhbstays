---
name: party-desk
description: Mostaqbal Watan party office desk — drafts a letter, invitation, meeting minutes, event plan, attendance sheet, membership photo sheet or league/match schedule in formal Arabic as Word/PDF. Drafts only; nothing is sent or posted. Use for any party paperwork.
argument-hint: "[letter | minutes | event | photos | league | report] [details]"
---
# Party office desk (drafts only)

Request: $ARGUMENTS

Hand this to `party-office` (with `graphic-designer` for cards and photo sheets):

1. Identify the document type and the facts given (dates, place, names of officials, numbers). Missing
   facts become `[[يُستكمل: …]]` placeholders — never guessed.
2. Produce it in formal Arabic, A4 RTL:
   - letter / invitation → `.docx` + `.pdf`;
   - minutes → attendees, agenda, decisions, actions (owner, due date);
   - event plan → timeline, tasks, budget lines, checklist;
   - membership photos → 4×6 cm grid on A4 with cut marks (PDF);
   - league → groups, round-robin fixtures, venues/times table (xlsx + pdf).
3. Save to `output/party/<YYYY-MM-DD>_<slug>/` (git-ignored) or the owner's Drive folder.
4. Reply with what was made and every placeholder to fill. Never email, post or share it yourself.
