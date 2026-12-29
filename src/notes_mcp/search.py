"""Keyword search with BM25, written from scratch.

BM25 scores a section higher when it contains the query's words, and more so when those
words are rare in the notes as a whole. Long sections get no advantage for being long.
"""

import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from difflib import get_close_matches

from .markdown import Section

K1 = 1.2  # how quickly repeating a word stops helping
B = 0.75  # how much to correct for section length

WORD = re.compile(r"\w+")
STOP_WORDS = frozenset(
    "a about an and are as at be but by can did do does for from had has have how i if in into is "
    "it its me my of on or our should so that the their them then there these they this to was we "
    "were what when where which who why will with you your".split()
)


@dataclass(frozen=True)
class Options:
    """Each part can be switched off, so eval/run.py can measure what it adds."""

    stemming: bool = True
    fix_typos: bool = True


@dataclass(frozen=True)
class Hit:
    section: Section
    score: float


class SearchIndex:
    def __init__(self, sections: list[Section], options: Options | None = None) -> None:
        self.sections = sections
        self.options = options or Options()
        self.lengths: list[int] = []
        # For each word: which sections contain it, and how many times.
        self.postings: dict[str, dict[int, int]] = defaultdict(dict)

        for number, section in enumerate(sections):
            # The file name and headings say what a section is about, so they are searched too.
            title = f"{section.path.removesuffix('.md')} {section.heading}"
            counts = Counter(self._words(f"{title} {section.text}"))
            self.lengths.append(counts.total())
            for word, count in counts.items():
                self.postings[word][number] = count

        self.average_length = (sum(self.lengths) / len(sections) if sections else 0) or 1

    def search(self, query: str, limit: int = 5) -> list[Hit]:
        scores: dict[int, float] = defaultdict(float)
        for word in set(self._words(query)):
            for match, weight in self._matches(word):
                found_in = self.postings[match]
                rarity = math.log(
                    1 + (len(self.sections) - len(found_in) + 0.5) / (len(found_in) + 0.5)
                )
                for number, count in found_in.items():
                    length = self.lengths[number] / self.average_length
                    frequency = count * (K1 + 1) / (count + K1 * (1 - B + B * length))
                    scores[number] += weight * rarity * frequency

        best = sorted(scores.items(), key=lambda item: (-item[1], item[0]))[:limit]
        return [Hit(self.sections[number], score) for number, score in best]

    def _matches(self, word: str) -> list[tuple[str, float]]:
        """The word itself, or, if no note has it, similar words at half weight."""
        if word in self.postings:
            return [(word, 1.0)]
        if not self.options.fix_typos or len(word) < 4:
            return []
        return [(close, 0.5) for close in get_close_matches(word, self.postings, n=2, cutoff=0.8)]

    def _words(self, text: str) -> list[str]:
        words = [word for word in WORD.findall(text.lower()) if word not in STOP_WORDS]
        return [stem(word) for word in words] if self.options.stemming else words


def stem(word: str) -> str:
    """Cut common English endings, so "batteries" finds "battery" and "watering" finds "water".

    It is rough on purpose. Both the notes and the query go through it, so a stem doesn't have
    to be a real word; it only has to come out the same on both sides.
    """
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    for ending in ("ing", "ed", "es", "s"):
        if word.endswith(ending) and not word.endswith("ss") and len(word) - len(ending) >= 3:
            word = word[: -len(ending)]
            break
    if len(word) > 3 and word[-1] == word[-2] and word[-1] not in "aeiouls":
        word = word[:-1]  # "planned" -> "plann" -> "plan"
    return word.removesuffix("e") if len(word) > 3 else word
