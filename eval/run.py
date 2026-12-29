"""Measure search quality: uv run python eval/run.py

Each query in queries.json names the one section that should come back. The script switches off
one part of the search at a time, to show what that part is worth.
"""

import json
from pathlib import Path

from notes_mcp.markdown import split_sections
from notes_mcp.search import Options, SearchIndex
from notes_mcp.server import label

HERE = Path(__file__).parent

VARIANTS = {
    "Everything on": Options(),
    "No stemming": Options(stemming=False),
    "No typo fixing": Options(fix_typos=False),
    "Plain BM25 (both off)": Options(stemming=False, fix_typos=False),
}


def main() -> None:
    notes = HERE / "notes"
    sections = [
        section
        for file in sorted(notes.rglob("*.md"))
        for section in split_sections(file.relative_to(notes).as_posix(), file.read_text("utf-8"))
    ]
    cases = json.loads((HERE / "queries.json").read_text("utf-8"))
    known = {label(s.path, s.heading) for s in sections}
    if unknown := [case["expect"] for case in cases if case["expect"] not in known]:
        raise SystemExit(f"queries.json names sections that don't exist: {unknown}")

    print(f"{len(cases)} queries over {len(sections)} sections\n")
    print("| Search | Right section first | In the top 3 |\n| --- | --- | --- |")
    for name, options in VARIANTS.items():
        index = SearchIndex(sections, options)
        ranks = [rank(index, case["query"], case["expect"]) for case in cases]
        first = sum(r == 1 for r in ranks)
        top3 = sum(r is not None and r <= 3 for r in ranks)
        print(f"| {name} | {first} of {len(cases)} | {top3} of {len(cases)} |")

    index = SearchIndex(sections)
    print("\nMissed by the full search:")
    for case in cases:
        place = rank(index, case["query"], case["expect"])
        if place is None or place > 3:
            print(f"- {case['query']!r} should find {case['expect']}")


def rank(index: SearchIndex, query: str, expect: str) -> int | None:
    found = [label(h.section.path, h.section.heading) for h in index.search(query, limit=10)]
    return found.index(expect) + 1 if expect in found else None


if __name__ == "__main__":
    main()
