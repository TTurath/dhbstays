---
name: study
description: Turns Faculty of Agriculture (Cairo University) course material into a study pack — summary, key terms Arabic/English, flashcards CSV for Anki, practice questions with answers and a revision plan to the exam date. Use with a lecture file, a Drive folder or a course name.
argument-hint: "[course or file/folder] [exam date]"
---
# Study pack

Input: $ARGUMENTS

Hand this to `study-coach` with the input and these steps:

1. Collect the material: files given, or search Google Drive / OneDrive for the course name. Read PDFs,
   slides and scans (OCR Arabic+English if needed). List what was read.
2. Write to `output/study/<course-slug>/`:
   - `summary.md` (and `.docx` if asked): one page per lecture, key terms bold with the English term;
   - `flashcards.csv`: `front,back,tag` (import into Anki);
   - `questions.md`: 10 MCQ, 5 true/false with correction, 3 essay questions, answers at the end;
   - `plan.md`: day-by-day revision to the exam date (Africa/Cairo), heavier topics first, two full
     reviews before the exam.
3. Reply with the counts, the weakest-covered topics and the plan's first three days.

Never invent facts beyond the material; mark gaps as «محتاج مرجع».
