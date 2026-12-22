# Updating the papers

This public repo holds the PDFs that CramKit shows under Papers. `courses/<id>.json` records
what is here. CramKit does not read that JSON from GitHub: it bundles its own copy, so **every
change here needs the CramKit steps below, or students won't see it.**

Sibling folders this expects:

- `../codechefvit_papers_archive`: local download of papers.codechefvit.com (not in Git)
- `../cramkit-notes`: the CramKit app

## 1. Change the papers

**"Get the latest papers"**

    python3 ../codechefvit_papers_archive/fetch_catalog.py
    WORKERS=4 python3 ../codechefvit_papers_archive/download_papers.py
    python3 papers.py sync --dry-run
    python3 papers.py sync

Read the dry run before the real one. Expect tens of papers, or a few hundred after an exam
season. If it lists thousands, the source has changed its ids: stop and tell the user.
The fetch overwrites the archive's catalog, and the downloader only fetches what is missing.

**"Add this PDF"**: open the PDF and read the course code, title, year, semester, exam and slot
from its header. Ask the user about anything it doesn't show. Don't guess.

    python3 papers.py add FILE --code BCSE202L --title "Data Structures And Algorithms" \
      --year 2026-2027 --semester Fall --exam CAT-1 --slot A1

Add `--key` if it includes answers, and `--campus Chennai` if it isn't Vellore. If the course
already exists, its existing title is kept.

**"Remove this paper"**: `python3 papers.py remove PAPER_ID`. The id is the last part of the
paper's CramKit URL. Removed ids go in `removed.txt`, so sync won't bring them back. The PDF
stays in Git history. For a legal takedown, tell the user that history must be rewritten too.

## 2. Publish this repo

    python3 papers.py check
    git add -A && git commit -m "Add CAT-1 papers, Fall 2026-27" && git push

- GitHub drops large pushes on a slow connection. Above about 80 MB of new PDFs, commit in
  chunks of about 80 MB and push them one at a time.
- Push before deploying CramKit, or it will list papers that aren't online yet.
- Never replace a PDF in place. Git keeps every version, and the repo is already over 3 GB.
  Remove the paper and add the corrected file.
- Don't commit `r2/`: it is git-ignored and may hold keys.

## 3. Update CramKit

    cd ../cramkit-notes
    node scripts/sync-papers.mjs
    npx tsc --noEmit

That rewrites `src/data/papers.json`. Check that its totals match `papers.py check`, then open
one new paper at `/dev/dashboard-preview?tool=papers&course=<course id>&paper=<paper id>` on the
dev server. A PDF opened before it was pushed can show an error for about 5 minutes.

Commit only `src/data/papers.json`, since that repo often has unrelated uncommitted work.
Ask the user before pushing or deploying it.
