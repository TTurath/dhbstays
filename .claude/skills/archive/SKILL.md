---
name: archive
description: Organizes and archives a folder (local, Google Drive or OneDrive) — reads every file, OCRs scans, renames to the standard pattern, files it under the right division and year, flags duplicates and builds a searchable INDEX.xlsx. Never deletes. Use for "organize my files", "archive this", or a messy folder.
argument-hint: "[folder path or Drive/OneDrive folder] [division if known]"
---
# Archive a folder

Target: $ARGUMENTS

Hand this to `office-admin`:

1. Inventory: list every file (name, type, size, date, hash). Report counts by type.
2. Read each file (text, PDF, Office, image EXIF; OCR `ara+eng` for scans) enough to know its date,
   division (DHB Stays · Cairo-Uni · Party · Trading · Inbox), type and topic.
3. Propose the new layout `<Division>/<Year>/<YYYY-MM-DD>_<topic>_<type>_v<n>.<ext>` as a table
   (old path → new path). For more than 50 files, show the table and wait for the owner's OK.
4. Apply: copy/move and rename, never delete; duplicates (same hash) go to `99_Inbox/_to-delete/`.
5. Write `INDEX.xlsx` in the archive root: file, date, division, type, summary, tags, original path.
6. Report counts: read, renamed, moved, duplicates, failed (with reasons).
