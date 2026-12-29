import asyncio
import os
import sys
from pathlib import Path

import pytest
from mcp import Client, StdioServerParameters

from notes_mcp.library import Library
from notes_mcp.server import create_server


@pytest.fixture
def notes(tmp_path: Path) -> Path:
    folder = tmp_path / "notes"
    (folder / "home").mkdir(parents=True)
    (folder / "home/router.md").write_text("# Router\n## Reset\nHold the button.")
    (folder / "long.md").write_text("# Long\n" + "word " * 500)
    (tmp_path / "secret.md").write_text("password")
    return folder


def call(target, tool: str, **arguments):
    async def go():
        async with Client(target) as client:
            result = await client.call_tool(tool, arguments)
            return result.content[0].text, bool(result.is_error)

    return asyncio.run(go())


def test_search_points_at_the_section(notes: Path):
    text, _ = call(create_server(notes), "search_notes", query="reset router")
    assert text.startswith("[1] home/router.md > Router > Reset\nHold the button.")


def test_cut_text_says_so(notes: Path):
    text, _ = call(create_server(notes), "search_notes", query="long")
    assert "more characters]" in text


def test_cannot_read_outside_the_folder(notes: Path):
    (notes / "link.md").symlink_to(notes.parent / "secret.md")
    server = create_server(notes)
    for path in ("../secret.md", str(notes.parent / "secret.md"), "link.md"):
        text, is_error = call(server, "read_note", path=path)
        assert is_error and "password" not in text
    assert "link.md" not in call(server, "list_notes")[0]


def test_changes_show_up_without_a_restart(notes: Path):
    library = Library(notes)
    assert library.search("kettle", 5) == []
    (notes / "kettle.md").write_text("Descale the kettle with vinegar.")
    assert [hit.section.path for hit in library.search("kettle", 5)] == ["kettle.md"]
    (notes / "kettle.md").write_text("Threw it away.")
    os.utime(notes / "kettle.md", ns=(1, 1))
    assert library.search("vinegar", 5) == []
    (notes / "kettle.md").unlink()
    assert library.sections("kettle.md") is None


def test_works_as_a_real_process(notes: Path):
    """Starts the command the way Claude does and talks to it over stdin and stdout."""
    command = str(Path(sys.executable).parent / "notes-mcp")
    text, is_error = call(
        StdioServerParameters(command=command, args=[str(notes)]),
        "read_note",
        path="home/router.md",
    )
    assert not is_error and "Hold the button." in text
