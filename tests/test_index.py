import index
import morph

DOCS = [
    "تمسك بالقلم المبين",
    "الكتاب خير جليس",
    "قرأت كتابا في العلم",
    "بيت الشعر قديم",
]
LEXICON = morph.build_lexicon(DOCS, min_count=1)


def test_exact_search_finds_the_written_form():
    idx = index.Index(DOCS, 0, LEXICON)
    hits = [doc for doc, _ in idx.search("الكتاب")]
    assert 1 in hits


def test_exact_search_cannot_find_the_prefixed_form():
    idx = index.Index(DOCS, 0, LEXICON)
    assert idx.search("بالكتاب") == []


def test_the_stem_index_finds_it():
    idx = index.Index(DOCS, 2, LEXICON)
    hits = [doc for doc, _ in idx.search("بالكتاب")]
    assert 1 in hits


def test_the_stem_index_also_matches_the_other_prepositions():
    # "وتمسك" is "و" + a word the corpus uses, so the stem index reaches it.
    idx = index.Index(DOCS, 2, LEXICON)
    assert [doc for doc, _ in idx.search("وتمسك")]


def test_a_word_that_does_not_exist_returns_nothing():
    idx = index.Index(DOCS, 3, LEXICON)
    assert idx.search("زقطبم") == []


def test_results_are_ranked_by_score():
    idx = index.Index(DOCS, 2, LEXICON)
    scores = [score for _, score in idx.search("الكتاب")]
    assert scores == sorted(scores, reverse=True)


def test_the_combined_index_prefers_the_exact_form():
    idx = index.Index(DOCS, 4, LEXICON)
    ranked = [doc for doc, _ in idx.search("الكتاب")]
    assert ranked[0] == 1
