"""Split Markdown notes into sections, so a search can point at the right part of a long note."""

import re
from dataclasses import dataclass

HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
FENCE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
FRONT_MATTER = re.compile(r"\A---\n.*?\n---\n", re.DOTALL)


@dataclass(frozen=True)
class Section:
    path: str
    """The note's path inside the notes folder, such as "home/router.md"."""
    heading: str
    """The heading and its parents, such as "Router > Reset". Empty above the first heading."""
    text: str


def split_sections(path: str, markdown: str) -> list[Section]:
    """Start a new section at every heading. Text above the first heading is kept too."""
    markdown = FRONT_MATTER.sub("", markdown.replace("\r\n", "\n"))
    sections: list[Section] = []
    parents: list[tuple[int, str]] = []  # (level, title) of the headings we are inside
    lines: list[str] = []
    fence = ""  # the marker of the code block we are inside, if any

    def finish() -> None:
        text = "\n".join(lines).strip()
        if text or parents:
            heading = " > ".join(title for _, title in parents)
            sections.append(Section(path, heading, text))
        lines.clear()

    for line in markdown.split("\n"):
        if marker := FENCE.match(line):
            if not fence:
                fence = marker[1]
            elif marker[1].startswith(fence):
                fence = ""
        # A "# comment" inside a code block is not a heading.
        heading = None if fence else HEADING.match(line)
        if heading:
            finish()
            level = len(heading[1])
            parents = [parent for parent in parents if parent[0] < level]
            parents.append((level, heading[2]))
        else:
            lines.append(line)
    finish()
    return sections
