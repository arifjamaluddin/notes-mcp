import pytest

from notes_mcp.markdown import Section
from notes_mcp.search import SearchIndex, stem


def index(**notes: str) -> SearchIndex:
    return SearchIndex([Section(f"{name}.md", "", text) for name, text in notes.items()])


def found(search: SearchIndex, query: str) -> list[str]:
    return [hit.section.path for hit in search.search(query)]


def test_rare_words_matter_more_than_common_ones():
    notes = index(a="coffee coffee grinder", b="coffee kettle", c="coffee cup", d="tea")
    assert found(notes, "coffee kettle")[0] == "b.md"


def test_headings_and_file_names_are_searched():
    notes = SearchIndex([Section("home/boiler.md", "Low pressure", "Open the valve.")])
    assert found(notes, "boiler") == found(notes, "pressure") == ["home/boiler.md"]


def test_typos_still_find_the_note():
    assert found(index(a="postgres backup", b="pizza"), "postgers") == ["a.md"]


def test_no_match_and_empty_queries_return_nothing():
    notes = index(a="hello")
    assert found(notes, "zebra") == found(notes, "") == found(notes, "how do i") == []
    assert found(SearchIndex([]), "hello") == []


@pytest.mark.parametrize(
    ("one", "other"),
    [("batteries", "battery"), ("watering", "water"), ("planned", "plan"), ("notes", "note"),
     ("boxes", "box"), ("sizes", "size")],
)  # fmt: skip
def test_word_forms_share_a_stem(one: str, other: str):
    assert stem(one) == stem(other)


def test_short_and_double_s_words_are_left_alone():
    assert [stem(word) for word in ("glass", "red", "bus")] == ["glass", "red", "bus"]
