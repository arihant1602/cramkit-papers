#!/usr/bin/env python3
"""Add or remove papers. courses/<id>.json is the record of what this repo holds.

  python3 papers.py sync                 add papers that are new in the CodeChef-VIT archive
  python3 papers.py add FILE --code BCSE202L --title "Data Structures And Algorithms" \\
          --year 2026-2027 --semester Fall --exam CAT-1 --slot A1 [--campus Vellore] [--key]
  python3 papers.py remove PAPER_ID      delete one paper
  python3 papers.py check                compare the JSON with the files on disk

Existing papers are matched by id and never renamed or moved, so links keep working.
sync and add take --dry-run.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE.parent / "codechefvit_papers_archive"
COURSES = HERE / "courses"
EXAMS = ["CAT-1", "CAT-2", "FAT", "Model CAT-1", "Model CAT-2", "Model FAT"]
SEMESTERS = ["Fall", "Winter", "Summer", "Weekend"]


def slug(text, limit=70):
    return re.sub(r"[^A-Za-z0-9.-]+", "_", text).strip("_.")[:limit].strip("_.")


def inside(root, relative):
    """root/relative, refusing anything that would land outside root."""
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()):
        sys.exit(f"unsafe path: {relative}")
    return path


def load():
    courses = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in sorted(COURSES.glob("*.json"))}
    for cid, c in courses.items():
        if c["id"] != cid:
            sys.exit(f"courses/{cid}.json has a different id inside: {c['id']}")
        for p in c["papers"]:
            inside(HERE / "papers", Path(p["path"]).relative_to("papers"))
    return courses


def save(course):
    course["papers"].sort(key=lambda p: (p["exam"], p["slot"] or "", p["id"]))
    course["papers"].sort(key=lambda p: p["year"], reverse=True)
    (COURSES / f"{course['id']}.json").write_text(
        json.dumps(course, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def course_for(courses, code, title):
    """The existing course with this code (or this title, if it has no code), else a new one."""
    for c in courses.values():
        if c["code"] == code and (code or c["title"].lower() == title.lower()):
            return c
    if code and not re.fullmatch(r"[A-Z]{2,8}[0-9]{3,5}[A-Z]?", code):
        sys.exit(f"not a course code: {code!r}")
    if not slug(title):
        sys.exit(f"not a usable title: {title!r}")
    cid = f"{code or 'NO_CODE'}__{slug(title)}"
    if cid in courses:
        sys.exit(f"course id {cid} is already taken")
    courses[cid] = {"id": cid, "code": code, "title": title, "papers": []}
    return courses[cid]


def put(course, source, paper, filename, dry_run):
    if not re.fullmatch(r"[0-9a-f]{24}", paper["id"]):
        sys.exit(f"not a paper id: {paper['id']!r}")
    path = f"papers/{course['id']}/{filename}"
    target = inside(HERE / "papers", f"{course['id']}/{filename}")
    if target.exists():
        sys.exit(f"already exists: {path}")
    with source.open("rb") as f:
        if f.read(4) != b"%PDF":
            sys.exit(f"not a PDF: {source}")
    course["papers"].append({**paper, "bytes": source.stat().st_size, "path": path})
    print(f"  + {path}")
    if dry_run:
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.link(source, target)  # shares disk space with the archive
    except OSError:
        shutil.copyfile(source, target)
    save(course)


def filename(p):
    parts = [p["year"], p["semester"], p["exam"], p["slot"] or "UnknownSlot", p["campus"]]
    return "__".join(slug(x) for x in parts) + ("_AK" if p["answerKey"] else "") + f"__{p['id'][-8:]}.pdf"


def sync(args):
    catalog = json.loads((ARCHIVE / "meta/catalog.json").read_text(encoding="utf-8"))["papers"]
    courses = load()
    have = {p["id"] for c in courses.values() for p in c["papers"]}
    removed = set((HERE / "removed.txt").read_text().split()) if (HERE / "removed.txt").exists() else set()
    added = size = 0
    skipped = []
    for r in catalog:
        if r["_id"] in have or r["_id"] in removed:
            continue
        source = inside(ARCHIVE / "papers", Path(r["local_path"]).relative_to("papers"))
        if r.get("detected_format") != "pdf" or not source.is_file():
            skipped.append(r["local_path"])
            continue
        paper = {
            "id": r["_id"], "exam": r["exam"], "year": r["year"],
            "semester": (r["semester"] or "Unknown").removesuffix(" Semester"),
            "slot": r["slot"], "campus": r["campus"] or "Vellore", "answerKey": bool(r["answer_key_included"]),
        }
        put(course_for(courses, r["course_code"], r["course_title"]), source, paper, filename(paper), args.dry_run)
        added += 1
        size += source.stat().st_size
    for path in skipped:
        print(f"  skipped, not a downloaded PDF: {path}")
    print(f"{added} new papers, {size / 1e6:.1f} MB" + (" (dry run)" if args.dry_run else ""))


def add(args):
    source = Path(args.file).expanduser()
    courses = load()
    pid = hashlib.sha256(source.read_bytes()).hexdigest()[:24]
    if any(p["id"] == pid for c in courses.values() for p in c["papers"]):
        sys.exit("this exact file was already added")
    code = args.code.strip().upper() if args.code else None
    paper = {"id": pid, "exam": args.exam, "year": args.year, "semester": args.semester,
             "slot": args.slot, "campus": args.campus, "answerKey": args.key}
    put(course_for(courses, code, args.title), source, paper, filename(paper), args.dry_run)


def remove(args):
    for course in load().values():
        for p in course["papers"]:
            if p["id"] != args.id:
                continue
            course["papers"].remove(p)
            (HERE / p["path"]).unlink(missing_ok=True)
            if course["papers"]:
                save(course)
            else:
                (COURSES / f"{course['id']}.json").unlink()
            with (HERE / "removed.txt").open("a") as f:
                f.write(p["id"] + "\n")  # so sync does not bring it back
            print(f"removed {p['path']}")
            return
    sys.exit("no paper with that id")


def check(_args):
    courses = load()
    papers = [p for c in courses.values() for p in c["papers"]]
    problems = []
    for p in papers:
        f = HERE / p["path"]
        if not f.is_file():
            problems.append(f"missing file: {p['path']}")
        elif f.stat().st_size != p["bytes"]:
            problems.append(f"wrong size: {p['path']}")
    listed = {p["path"] for p in papers}
    problems += [f"not listed: {f.relative_to(HERE)}" for f in (HERE / "papers").rglob("*.pdf")
                 if f.relative_to(HERE).as_posix() not in listed]
    if len({p["id"] for p in papers}) != len(papers):
        problems.append("duplicate paper ids")
    print("\n".join(problems) or f"ok: {len(courses)} courses, {len(papers)} papers")
    sys.exit(bool(problems))


def year(text):
    m = re.fullmatch(r"(\d{4})-(\d{4})", text)
    if not m or int(m[2]) != int(m[1]) + 1:
        raise argparse.ArgumentTypeError("use an academic year such as 2026-2027")
    return text


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(required=True)
    p = sub.add_parser("sync")
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(run=sync)
    p = sub.add_parser("add")
    p.add_argument("file")
    p.add_argument("--code")
    p.add_argument("--title", required=True)
    p.add_argument("--year", required=True, type=year)
    p.add_argument("--semester", required=True, choices=SEMESTERS)
    p.add_argument("--exam", required=True, choices=EXAMS)
    p.add_argument("--slot")
    p.add_argument("--campus", default="Vellore")
    p.add_argument("--key", action="store_true", help="the PDF includes an answer key")
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(run=add)
    p = sub.add_parser("remove")
    p.add_argument("id")
    p.set_defaults(run=remove)
    sub.add_parser("check").set_defaults(run=check)
    args = ap.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
