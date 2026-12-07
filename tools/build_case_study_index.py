"""
Build datasets_and_documentation/case_study_index.csv: one row per case study.

Reads the case-study table in each category README (01_… to 05_…), checks it
against the case-study folders on disk, and records which SQL files each
case study has. Standard library only.

Run from the repository root:
    python tools/build_case_study_index.py

Exits with status 1 if a category table and its folders disagree (a folder
with no table row, or a row pointing at a missing folder), so the index can
also be used as a consistency check before a commit.
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "datasets_and_documentation" / "case_study_index.csv"

# | 01 | [Title](01_folder/) — question | Status |
ROW = re.compile(r"^\|\s*(\d+)\s*\|\s*\[(.+?)\]\((.+?)/?\)\s*(?:[—–-]\s*(.*?))?\s*\|\s*(.+?)\s*\|\s*$")


def main() -> int:
    rows, problems = [], []
    for cat in sorted(p for p in ROOT.iterdir() if p.is_dir() and re.match(r"\d\d_", p.name)):
        listed = set()
        for line in (cat / "README.md").read_text(encoding="utf-8").splitlines():
            m = ROW.match(line)
            if not m:
                continue
            num, title, link, question, status = m.groups()
            folder = cat / link.strip("/")
            listed.add(folder.name)
            if not folder.is_dir():
                problems.append(f"{cat.name}: row {num} links to missing folder {link}")
                continue
            sql = sorted(f.name for f in folder.glob("*.sql"))
            rows.append({
                "category": cat.name,
                "number": num,
                "folder": folder.name,
                "title": title.strip(),
                "business_question": (question or "").strip(),
                "status": status.strip(),
                "path": f"{cat.name}/{folder.name}/",
                "has_analysis_sql": any(s.startswith("analysis") for s in sql),
                "has_validation_sql": any(s.startswith("validation") for s in sql),
                "sql_files": ";".join(sql),
            })
        for folder in sorted(p for p in cat.iterdir() if p.is_dir()):
            if folder.name not in listed:
                problems.append(f"{cat.name}: folder {folder.name} has no row in the category README")

    OUT.parent.mkdir(exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    by_status = {}
    for r in rows:
        key = "Complete" if r["status"].startswith("Complete") else r["status"]
        by_status[key] = by_status.get(key, 0) + 1
    print(f"{len(rows)} case studies written to {OUT.relative_to(ROOT)}")
    for k, v in sorted(by_status.items()):
        print(f"  {k}: {v}")
    missing_val = [r["path"] for r in rows if r["status"].startswith("Complete") and not r["has_validation_sql"]]
    if missing_val:
        print("Complete case studies without a validation*.sql file:")
        for p in missing_val:
            print("  " + p)
    for p in problems:
        print("MISMATCH: " + p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
