"""Keeps an index of the notes folder up to date."""

from pathlib import Path

from .markdown import Section, split_sections
from .search import Hit, SearchIndex


class Library:
    def __init__(self, folder: Path) -> None:
        self.folder = folder.expanduser().resolve()
        if not self.folder.is_dir():
            raise NotADirectoryError(f"{self.folder} is not a folder")
        self._seen: dict[str, tuple[int, int]] = {}  # path -> (modified time, size)
        self._sections: dict[str, list[Section]] = {}
        self._index = SearchIndex([])

    def search(self, query: str, limit: int) -> list[Hit]:
        self.refresh()
        return self._index.search(query, limit)

    def paths(self) -> list[str]:
        self.refresh()
        return sorted(self._sections)

    def sections(self, path: str) -> list[Section] | None:
        """A note's sections, or None if there is no such note.

        This looks the path up in the index and never opens a file by a name the caller gives,
        so a request for "../../.ssh/id_rsa" finds nothing.
        """
        self.refresh()
        return self._sections.get(path)

    def refresh(self) -> None:
        """Re-read only the notes that changed since last time."""
        current = self._scan()
        if current == self._seen:
            return
        for path in self._seen.keys() - current.keys():
            del self._sections[path]
        for path, stamp in current.items():
            if self._seen.get(path) != stamp:
                markdown = (self.folder / path).read_text(encoding="utf-8", errors="replace")
                self._sections[path] = split_sections(path, markdown)
        self._seen = current
        self._index = SearchIndex(
            [section for path in sorted(self._sections) for section in self._sections[path]]
        )

    def _scan(self) -> dict[str, tuple[int, int]]:
        found = {}
        for file in self.folder.rglob("*.md"):
            relative = file.relative_to(self.folder)
            hidden = any(part.startswith(".") for part in relative.parts)
            # A link can point outside the folder, so check where the file really is.
            if hidden or not file.is_file() or not file.resolve().is_relative_to(self.folder):
                continue
            stat = file.stat()
            found[relative.as_posix()] = (stat.st_mtime_ns, stat.st_size)
        return found
