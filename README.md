# CramKit papers

Previous-year question papers for VIT courses: 3,623 PDFs across 575 courses.

Collected from [Papers by CodeChef-VIT](https://papers.codechefvit.com/) on 22 December 2026.
Credit for gathering them goes to CodeChef-VIT and the students who uploaded them.
This is an unofficial copy. It is not affiliated with VIT or CodeChef-VIT, and
rights in the papers stay with their owners. To have something removed, open an issue.

## Layout

- `index.json`: every course, with its paper count and a breakdown by exam, year, semester, campus and answer key
- `courses/<id>.json`: that course's papers, newest first
- `papers/<id>/<year>__<semester>__<exam>__<slot>__<campus>[_AK]__<short id>.pdf` (`_AK` = answer key included)

Paths in the JSON are relative to the repo root.

Add papers under new filenames instead of replacing files: Git keeps every old
version, and the repo is already large. `build_index.py` regenerates the JSON from
the original archive's catalog, which is not in this repo.
