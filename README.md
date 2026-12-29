# بحث عربي يجد الكلمة كيفما كُتبت · Arabic search that finds the word however it is written

Search Arabic for الكتاب and you will not find the verse that says بالكتاب.
Search for كتاب and you will not find الكتاب either. The word is the same word;
the letters are not.

This builds four tokenizers, one index each, and measures what each one buys on
55,440 verses of classical Arabic poetry:

| Tokenizer | as written | + wa- | + bi-al- | + -ha | nonsense words |
| --- | --- | --- | --- | --- | --- |
| **exact** — letters only | 69.3% | 0.0% | 0.0% | 0.0% | 0 |
| **folded** — + أ/ا, ة/ه | 68.0% | 0.0% | 0.0% | 0.0% | 0 |
| **prefixes** — + و ب ك ل ال | 50.5% | 47.2% | 47.2% | 0.0% | 0 |
| **suffixes** — + ها هم نا ون ات | 39.7% | 35.7% | 38.0% | 26.2% | 0 |
| **stems + exact** — stem index, exact-form bonus | **67.0%** | 33.5% | 38.0% | 25.8% | 0 |

Numbers are the share of queries whose source verse lands in the top 10, over
2,400 generated queries.

![the ladder](reports/ladder.png)

## The two things this measures, and why both matter

**Exact search does not find a prefixed word. Not rarely: never.** 0 of 600
queries built by attaching و or بال to a word the corpus contains returned the
verse that holds the bare word. No amount of ranking fixes that; the tokenizer
has to change.

**Stripping finds them, and then buries them.** The prefix index retrieves the
right verse for 80% of the prefixed queries, but only 47% of them land in the top
ten — and the exact queries, which were fine, fall from 69% to 50%, because every
stripped match now competes with them.

![the ranking gap](reports/ranking_gap.png)

So the tokenizer decides recall and the ranking decides whether anyone sees it.
A search that only does the first looks broken on the second.

## The fix that works, and what it costs

Index the stem, and score an exact-form match higher. That is the last row of the
table: the exact queries come back to 67% (against 69% for the exact index), and
the new matches stay found.

How much the exact form should weigh is a knob, and the sweep is in
`reports/metrics.json`:

| exact-form bonus | as written | + bi-al- |
| --- | --- | --- |
| 0 (stems only) | 39.7% | 38.0% |
| 1 | 56.2% | 38.0% |
| 2.5 | 66.2% | 38.0% |
| 5 (shipped) | 67.0% | 38.0% |
| 10 | 67.0% | 38.0% |

The prefixed queries do not move at all, and that is the honest part: a stem
match is weaker evidence than an exact match, and no weighting makes it stronger.
Getting those into the top ten needs a signal this project does not have — a
lemma lexicon, or a ranker trained on real queries.

## Nothing breaks on words that do not exist

Every level returns **zero results** for 50 nonsense words, because stripping is
lexicon-guarded: و is removed from "وتمسك" only because "تمسك" is a word the
corpus uses, and the ب stays on "بيت" because "يت" is not. Without that guard,
aggressive stripping turns a search box into a machine that returns poetry for
anything.

## Search it

**https://habiba-mohamed5.github.io/arabic-morph-search/**

The page fetches 8,316 held-out verses and builds all four indexes in the
browser, then shows them side by side for whatever you type. Nothing is
precomputed and there is no server.

## Method

* **Corpus**: 55,440 verses (502,308 words) from
  [PoetryMTEB/ArabicPoetryMeterClassification](https://huggingface.co/datasets/PoetryMTEB/ArabicPoetryMeterClassification),
  the same corpus the meter project uses.
* **Queries** (`evaluate.py`): take a word from a verse, write it the way a person
  might — as-is, with و, with بال, with a pronoun on the end — and ask whether the
  index finds the verse it came from. 600 queries per kind, seed 42.
* **Ranking**: BM25 (k1=1.5, b=0.75) over the tokenized text; the combined index
  adds a fixed bonus per exact-form match.
* **Lexicon**: every word the corpus uses at least twice, folded. 42,175 words.

## Limits, stated plainly

* **These are generated queries, not real ones.** They isolate the tokenizer, and
  they flatter any index: the source verse is always in the corpus by
  construction. A real query log would have misspellings, multi-word phrases, and
  people looking for ideas rather than exact verses.
* **Stripping is not morphology.** و ب ك ل ال are stripped as strings when the
  remainder is a known word. Real Arabic morphology knows that "كتب" is a root and
  that "الكتاب" and "كاتب" are different words built from it; this treats them as
  unrelated unless the lexicon says otherwise.
* **Suffix stripping hurts.** It buys the -ha queries and costs every other
  column, which is why the shipped index stops at stems and leans on the exact
  field rather than stripping further.
* **Stripping the marks merges words that only the marks separate.** Search
  بالكتاب on the live page and the prefix column's first result is a verse about
  الكُتّاب (the scribes), not الكتاب (the book): same letters once the vowels are
  gone, different word. That is the same trade the diacritizer project measured
  from the other side.
* **One register.** Classical poetry, heavily diacritized in the source and
  stripped here. Modern prose and dialect text would need their own evaluation.
* **No relevance judgement.** "The source verse is in the top ten" is a proxy for
  relevance, not relevance.

## Run it

```bash
pip install -r requirements.txt
python download_data.py     # the corpus, with a checksum
python evaluate.py          # the table above, into reports/metrics.json
python report.py            # the two figures
python export_demo.py       # docs/verses.json for the page
python -m http.server -d docs 8000   # then open http://localhost:8000
```

## Tests

```bash
pytest -q
```

18 tests. They pin the parts that would quietly change the result: that the
definite article is stripped only when what remains is a real word, that the ب in
"بيت" is left alone, that exact search cannot reach a prefixed form, that the
stem index can, and that a word that does not exist returns nothing.

## Files

```
morph.py         the four tokenizers, with the lexicon guard
index.py         inverted index and BM25, plus the exact-form field
evaluate.py      query generation, recall, and the nonsense probe
report.py        the two figures
export_demo.py   writes docs/verses.json
docs/            the page, its four indexes, and the JavaScript port
data/            not committed; download_data.py fetches it
```

## Data

| Dataset | Used | License |
| --- | --- | --- |
| [PoetryMTEB/ArabicPoetryMeterClassification](https://huggingface.co/datasets/PoetryMTEB/ArabicPoetryMeterClassification) | 55,440 verses | CC-BY-4.0 |

The corpus is not redistributed here beyond the 8,316 held-out verses the demo
page searches; `data/` is ignored and `download_data.py` fetches the source.

## License

MIT for the code — see `LICENSE`.
