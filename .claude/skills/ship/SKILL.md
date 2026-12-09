---
name: ship
description: Ship a finished branch — final checks, push, and open a pull request with the agency checklist. Use when an issue's work has passed review and QA.
argument-hint: "[branch or issue number]"
---
# Ship

Target: $ARGUMENTS

1. Check out the branch. Confirm the working tree is clean and it is not `main`.
2. Run the project's tests, linter and `node scripts/validate.mjs`. Stop and report on any failure.
3. Scan the diff for secrets and personal data (`git diff main...HEAD`). Stop if you find any.
4. Push the branch and open a pull request with `.github/pull_request_template.md` filled in:
   what changed and why, linked issue (`Closes #n`), how it was tested, review/QA verdicts.
5. Do not merge. Merging to `main` needs the owner's OK unless they already gave it for this PR.
6. Report the PR link and anything the owner must do (secrets, settings, manual tests).
