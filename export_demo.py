"""Write the verses the page searches over.

The page builds its own index in the browser, so all it needs is the text: 8,316
held-out verses, one JSON array. Building four indexes over them takes under a
second in the browser, and it keeps the page honest: nothing is precomputed in a
way the reader cannot inspect.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).parent
DOCS = ROOT / "docs"


def main() -> None:
    verses = pd.read_parquet(ROOT / "data" / "verses.parquet")
    held_out = verses[verses.split == "test"]["text"].tolist()
    DOCS.mkdir(exist_ok=True)
    (DOCS / "verses.json").write_text(
        json.dumps(held_out, ensure_ascii=False), encoding="utf-8")
    print(f"{len(held_out)} verses, {(DOCS / 'verses.json').stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
