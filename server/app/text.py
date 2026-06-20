"""Text tokenisation and structural (verse/line) helpers.

A single tokeniser is used both when ingesting a song and when rebuilding
context windows for display, so positions always line up. ``\\w`` already
matches Unicode letters (including Hebrew) for ``str`` patterns, so the same
regex works for English and Hebrew lyrics.
"""

import re
from dataclasses import dataclass

WORD_RE = re.compile(r"[\w']+", re.UNICODE)


@dataclass
class Token:
    position: int       # 1-based running index across the whole song
    surface: str        # original surface form (for display)
    word: str           # lower-cased normalised form (stored in WORDS)
    line_number: int    # 1-based line within the song
    char_offset: int    # 0-based char index of the word within its line
    verse_number: int   # 1-based verse (paragraph) number
    position_in_verse: int  # 1-based word index within the verse


def normalise(word: str) -> str:
    return word.lower()


def line_to_verse(text: str) -> dict[int, int]:
    """Map each 1-based line number to its 1-based verse number.

    Verses (paragraphs / "בית") are separated by one or more blank lines.
    """
    mapping: dict[int, int] = {}
    verse = 1
    pending_break = False
    seen_content = False
    for i, line in enumerate(text.split("\n"), start=1):
        if line.strip() == "":
            if seen_content:
                pending_break = True
            continue
        if pending_break:
            verse += 1
            pending_break = False
        seen_content = True
        mapping[i] = verse
    return mapping


def tokenize_song(text: str) -> list[Token]:
    """Tokenise a full song into ordered :class:`Token` records."""
    verses = line_to_verse(text)
    tokens: list[Token] = []
    position = 0
    verse_counters: dict[int, int] = {}
    for line_number, line in enumerate(text.split("\n"), start=1):
        verse_number = verses.get(line_number, 0)
        for match in WORD_RE.finditer(line):
            position += 1
            verse_counters[verse_number] = verse_counters.get(verse_number, 0) + 1
            surface = match.group(0)
            tokens.append(
                Token(
                    position=position,
                    surface=surface,
                    word=normalise(surface),
                    line_number=line_number,
                    char_offset=match.start(),
                    verse_number=verse_number,
                    position_in_verse=verse_counters[verse_number],
                )
            )
    return tokens


def tokenize_words(text: str) -> list[str]:
    """Return just the lower-cased word forms of a string (e.g. a phrase)."""
    return [normalise(m.group(0)) for m in WORD_RE.finditer(text)]


def find_subsequence(haystack: list[str], needle: list[str]) -> list[int]:
    """Return all start indices where ``needle`` occurs in ``haystack``."""
    if not needle or len(needle) > len(haystack):
        return []
    starts: list[int] = []
    first = needle[0]
    n = len(needle)
    for i in range(len(haystack) - n + 1):
        if haystack[i] == first and haystack[i : i + n] == needle:
            starts.append(i)
    return starts


def context_window(tokens: list, index: int, span: int, length: int = 1):
    """Split surrounding surface forms into (before, match, after) lists.

    ``tokens`` is a list with a ``.surface`` attribute; ``index`` is the start
    of the match, ``length`` how many tokens it spans, ``span`` how many
    context words to include on each side.
    """
    before = [t.surface for t in tokens[max(0, index - span):index]]
    match = [t.surface for t in tokens[index:index + length]]
    after = [t.surface for t in tokens[index + length:index + length + span]]
    return before, match, after
