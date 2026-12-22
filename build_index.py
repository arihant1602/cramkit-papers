#!/usr/bin/env python3
"""Build the slim index from the archive catalog.

index.json             every course: id, code, title, number of papers
courses/<id>.json      that course's papers, newest first
Paths are relative to the repo root.
"""
import json
import re
import shutil
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE.parent / "codechefvit_papers_archive"
SAFE_PATH = re.compile(r"papers/[\w.-]+/[\w.-]+\.pdf", re.ASCII)


def dump(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def main():
    catalog = json.loads((ARCHIVE / "meta/catalog.json").read_text(encoding="utf-8"))
    groups = defaultdict(list)
    for p in catalog["papers"]:
        path = p["local_path"]
        if not SAFE_PATH.fullmatch(path) or not (HERE / path).is_file():
            raise SystemExit(f"bad or missing file: {path}")
        groups[p["course_folder"]].append(p)

    shutil.rmtree(HERE / "courses", ignore_errors=True)
    courses = []
    for cid, papers in groups.items():
        first = papers[0]
        course = {"id": cid, "code": first["course_code"], "title": first["course_title"]}
        papers.sort(key=lambda p: (p["exam"], p["slot"] or "", p["_id"]))
        papers.sort(key=lambda p: p["year"], reverse=True)
        dump(HERE / "courses" / f"{cid}.json", {
            **course,
            "papers": [{
                "id": p["_id"],
                "exam": p["exam"],
                "year": p["year"],
                "semester": p["semester"].removesuffix(" Semester"),
                "slot": p["slot"],
                "campus": p["campus"],
                "answerKey": bool(p["answer_key_included"]),
                "bytes": p["size_bytes"],
                "path": p["local_path"],
            } for p in papers],
        })
        courses.append({**course, "count": len(papers)})

    courses.sort(key=lambda c: (c["code"] is None, c["code"] or "", c["title"]))
    dump(HERE / "index.json", {"version": 1, "courses": courses})
    print(f"{len(courses)} courses, {sum(c['count'] for c in courses)} papers, "
          f"index.json {(HERE / 'index.json').stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
