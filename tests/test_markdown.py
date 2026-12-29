from notes_mcp.markdown import split_sections


def headings(markdown: str) -> list[str]:
    return [section.heading for section in split_sections("a.md", markdown)]


def test_headings_carry_their_parents():
    assert headings("# A\n## B\n### C\n## D\n# E") == ["A", "A > B", "A > B > C", "A > D", "E"]


def test_text_above_the_first_heading_is_kept():
    first, second = split_sections("a.md", "intro\n\n# A\nbody")
    assert (first.heading, first.text) == ("", "intro")
    assert (second.heading, second.text) == ("A", "body")


def test_comments_in_code_blocks_are_not_headings():
    assert headings("# A\n```bash\n# not a heading\n```\n# B") == ["A", "B"]
    assert headings("# A\n````\n```\n# still code\n````\n# B") == ["A", "B"]


def test_front_matter_is_skipped():
    (section,) = split_sections("a.md", "---\ntags: [x]\n---\nhello")
    assert section.text == "hello"


def test_an_empty_note_has_no_sections():
    assert split_sections("a.md", "\n\n") == []
