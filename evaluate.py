"""What each rung of the ladder buys, measured on queries with a known answer.

A query is built from a verse: take a word the verse contains, then write it the
way a person might - with و attached, with بال attached, with a pronoun on the
end. The verse that contains the bare word is the right answer, and the question
is whether the index finds it.

That is deliberately not a recall benchmark on real user queries; it isolates the
one thing the tokenizer decides. The nonsense probe covers the other side: a word
that does not exist should return nothing, and a tokenizer that strips too much
starts returning whatever is left of it.
"""

from __future__ import annotations

import json
import random
from pathlib import Path

import pandas as pd

import index
import morph

ROOT = Path(__file__).parent
REPORTS = ROOT / "reports"
DATA = ROOT / "data"

SEED = 42
SAMPLE = 600
TOP_K = 10
NONSENSE = 50


def queries(documents: list[str], lexicon: set[str]) -> list[dict]:
    """One query per sampled verse, plus the verse it must find."""
    rng = random.Random(SEED)
    rows = []
    for doc_id, text in enumerate(documents):
        words = [w for w in morph.raw_words(text) if len(w) >= 4 and morph.fold(w) in lexicon]
        if not words:
            continue
        word = rng.choice(words)
        folded = morph.fold(word)
        variants = [("as written", word)]
        variants.append(("with و", "و" + word))
        if not folded.startswith("ال"):
            variants.append(("with بال", "بال" + word))
        variants.append(("with ها", word + "ها"))
        for kind, query in variants:
            rows.append({"doc_id": doc_id, "kind": kind, "query": query, "word": word})
    rng.shuffle(rows)
    per_kind: dict[str, list[dict]] = {}
    for row in rows:
        bucket = per_kind.setdefault(row["kind"], [])
        if len(bucket) < SAMPLE:
            bucket.append(row)
    return [row for bucket in per_kind.values() for row in bucket]


def nonsense_words(lexicon: set[str]) -> list[str]:
    rng = random.Random(SEED)
    letters = "ابتثجحخدذرزسشصضطظعغفقكلمنهوي"
    made = []
    while len(made) < NONSENSE:
        word = "".join(rng.choice(letters) for _ in range(rng.randint(5, 7)))
        if word not in lexicon:
            made.append(word)
    return made


def main() -> None:
    verses = pd.read_parquet(DATA / "verses.parquet")
    documents = verses.text.tolist()
    lexicon = morph.build_lexicon(documents)
    rows = queries(documents, lexicon)
    nonsense = nonsense_words(lexicon)
    print(f"{len(documents)} documents, {len(lexicon)} words, {len(rows)} queries")

    results = {"documents": len(documents), "lexicon": len(lexicon), "levels": {}}
    for level in sorted(morph.LEVELS):
        idx = index.Index(documents, level, lexicon)
        per_kind: dict[str, dict] = {}
        for row in rows:
            ranked = idx.search(row["query"], 10_000)
            found = ranked[:TOP_K]
            hit = any(doc_id == row["doc_id"] for doc_id, _ in found)
            retrieved = any(doc_id == row["doc_id"] for doc_id, _ in ranked)
            rank = next((i + 1 for i, (doc_id, _) in enumerate(found) if doc_id == row["doc_id"]), None)
            bucket = per_kind.setdefault(row["kind"], {"n": 0, "hits": 0, "rr": 0.0, "results": 0, "retrieved": 0})
            bucket["n"] += 1
            bucket["hits"] += int(hit)
            bucket["retrieved"] += int(retrieved)
            bucket["rr"] += 1 / rank if rank else 0.0
            bucket["results"] += len(found)
        for bucket in per_kind.values():
            bucket["recall"] = bucket["hits"] / bucket["n"]
            bucket["found"] = bucket["retrieved"] / bucket["n"]
            bucket["mrr"] = bucket["rr"] / bucket["n"]
            bucket["mean_results"] = bucket["results"] / bucket["n"]
        noise = [len(idx.search(word, TOP_K)) for word in nonsense]
        results["levels"][str(level)] = {
            "name": morph.LEVELS[level],
            "terms": len(idx.postings),
            "by_query": per_kind,
            "nonsense_mean_results": sum(noise) / len(noise),
            "nonsense_with_results": sum(1 for n in noise if n) / len(noise),
        }
        summary = {k: (round(v["recall"], 3), round(v["found"], 3)) for k, v in per_kind.items()}
        print(level, morph.LEVELS[level], "(recall@10, found)", summary,
              "nonsense", round(results["levels"][str(level)]["nonsense_mean_results"], 2))

    # How much an exact-form match should outrank a stem match. This is the knob
    # that decides whether the combined index keeps the ranking it had.
    sweep = {}
    for weight in (0.0, 1.0, 2.5, 5.0, 10.0):
        idx = index.Index(documents, 4, lexicon, exact_weight=weight)
        bucket = {"as written": [0, 0], "with بال": [0, 0]}
        for row in rows:
            if row["kind"] not in bucket:
                continue
            ranked = idx.search(row["query"], TOP_K)
            bucket[row["kind"]][0] += any(doc_id == row["doc_id"] for doc_id, _ in ranked)
            bucket[row["kind"]][1] += 1
        sweep[str(weight)] = {kind: v[0] / v[1] for kind, v in bucket.items()}
        print("exact_weight", weight, {k: round(v, 3) for k, v in sweep[str(weight)].items()})
    results["exact_weight_sweep"] = sweep

    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "metrics.json").write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
