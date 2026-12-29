"""The tokenizer ladder: four ways to decide that two Arabic words are the same word.

Arabic attaches things to words. The conjunction و, the prepositions ب, ك, ل, the
definite article ال, and the object pronouns ها, هم, كم, نا all live on the word
itself, and the same word is written with أ or ا, with ة or ه, with or without
the vowel marks. A search that compares letters misses most of those.

Each level is cumulative:

    0  exact        vowel marks removed, nothing else
    1  folded       + أ إ آ -> ا, ى -> ي, ة -> ه
    2  prefixes     + و ف ب ك ل and ال stripped when what is left is a real word
    3  suffixes     + ها هم كم نا ون ين ات ان ه ي stripped the same way

Stripping is lexicon-guarded on purpose. "بيت" starts with ب, and stripping the
preposition from it would leave "يت"; the guard only strips when the remainder is
a word the corpus actually uses.
"""

from __future__ import annotations

import re

WORD = re.compile(r"[\u0621-\u064A\u0660-\u0669A-Za-z0-9_]+")
MARKS = re.compile(r"[\u064B-\u0652\u0670\u0640]")

PREFIXES = ("وال", "بال", "كال", "فال", "ولل", "لل", "ال", "و", "ف", "ب", "ك", "ل")
SUFFIXES = ("هما", "كما", "هم", "هن", "كم", "كن", "ها", "نا", "ون", "ين", "ات", "ان", "ه", "ي")

FOLD = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ة": "ه"})

LEVELS = {0: "exact", 1: "folded", 2: "prefixes", 3: "suffixes", 4: "stems + exact"}
MIN_STEM = 3


def clean(text: str) -> str:
    return MARKS.sub("", text)


def fold(word: str) -> str:
    return word.translate(FOLD)


def raw_words(text: str) -> list[str]:
    return WORD.findall(clean(text))


def stem(word: str, level: int, lexicon: set[str]) -> str:
    """The key a word is indexed under at this level."""
    key = fold(word) if level >= 1 else word
    if level >= 2:
        for prefix in PREFIXES:
            if key.startswith(prefix) and len(key) - len(prefix) >= MIN_STEM:
                rest = key[len(prefix):]
                if rest in lexicon:
                    key = rest
                    break
    if level >= 3:
        for suffix in SUFFIXES:
            if key.endswith(suffix) and len(key) - len(suffix) >= MIN_STEM:
                rest = key[: -len(suffix)]
                if rest in lexicon:
                    key = rest
                    break
    return key


def tokens(text: str, level: int, lexicon: set[str]) -> list[str]:
    return [stem(w, level, lexicon) for w in raw_words(text)]


def build_lexicon(texts: list[str], min_count: int = 2) -> set[str]:
    """Words the corpus uses at least twice, in folded form."""
    counts: dict[str, int] = {}
    for text in texts:
        for word in raw_words(text):
            key = fold(word)
            counts[key] = counts.get(key, 0) + 1
    return {w for w, n in counts.items() if n >= min_count}
