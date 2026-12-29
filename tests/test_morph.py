import morph

LEXICON = {"كتاب", "بيت", "كتب", "مدرسة", "علم"}


def test_marks_come_off():
    assert morph.clean("كِتَابٌ") == "كتاب"


def test_folding_unifies_the_alef_and_the_ta_marbuta():
    assert morph.fold("أحمد") == "احمد"
    assert morph.fold("مدرسة") == "مدرسه"
    assert morph.fold("إسلام") == "اسلام"


def test_level_zero_is_the_word_itself():
    assert morph.stem("الكتاب", 0, LEXICON) == "الكتاب"


def test_folding_only_changes_the_letters_it_names():
    assert morph.stem("الكتاب", 1, LEXICON) == "الكتاب"
    assert morph.stem("مدرسة", 1, LEXICON) == "مدرسه"


def test_the_article_is_stripped_when_what_is_left_is_a_word():
    assert morph.stem("الكتاب", 2, LEXICON) == "كتاب"


def test_a_letter_that_only_looks_like_a_prefix_is_left_alone():
    # بيت starts with ب, but "يت" is not a word, so the ب stays.
    assert morph.stem("بيت", 2, LEXICON) == "بيت"


def test_the_preposition_is_stripped_when_the_rest_is_a_word():
    assert morph.stem("بالكتاب", 2, LEXICON) == "كتاب"
    assert morph.stem("وكتاب", 2, LEXICON) == "كتاب"


def test_suffixes_are_stripped_only_with_the_same_guard():
    assert morph.stem("كتابها", 3, LEXICON) == "كتاب"
    # "مدرستها" would strip to "مدرست", and "مدرست" is not a word, so it stays.
    assert morph.stem("مدرستها", 3, LEXICON) == "مدرستها"


def test_suffix_stripping_never_runs_at_level_two():
    assert morph.stem("كتابها", 2, LEXICON) == "كتابها"


def test_a_word_is_never_stripped_below_three_letters():
    assert morph.stem("وما", 2, LEXICON) == "وما"


def test_lexicon_counts_words_after_folding():
    lexicon = morph.build_lexicon(["الكتاب كتاب", "مدرسة مدرسة"], min_count=2)
    assert "مدرسه" in lexicon
