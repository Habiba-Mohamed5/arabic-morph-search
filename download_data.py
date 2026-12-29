"""Fetch the poetry corpus and build the verse table the index reads.

The corpus is not redistributed here: the source is one HTTP request away and a
copy in a repository ages badly. Each file's sha256 goes into data/manifest.json.

    python download_data.py
"""

from __future__ import annotations

import hashlib
import json
import urllib.request
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).parent
DATA = ROOT / "data"
BASE = ("https://huggingface.co/datasets/PoetryMTEB/"
        "ArabicPoetryMeterClassification/resolve/main/data/")
SOURCES = {"train.parquet": BASE + "train-00000-of-00001.parquet",
           "test.parquet": BASE + "test-00000-of-00001.parquet"}


def fetch(name: str, url: str) -> dict:
    target = DATA / name
    if not target.exists():
        print(f"downloading {name} ...")
        urllib.request.urlretrieve(url, target)
    digest = hashlib.sha256(target.read_bytes()).hexdigest()
    print(f"{name}: {target.stat().st_size / 1e6:.1f} MB  sha256 {digest[:16]}...")
    return {"name": name, "url": url, "sha256": digest}


def main() -> None:
    DATA.mkdir(exist_ok=True)
    manifest = [fetch(name, url) for name, url in SOURCES.items()]

    frames = []
    for name, split in (("train.parquet", "train"), ("test.parquet", "test")):
        frame = pd.read_parquet(DATA / name)[["id", "verse_part1", "verse_part2", "poem"]]
        frame["split"] = split
        frames.append(frame)
    verses = pd.concat(frames, ignore_index=True)
    verses["text"] = (verses.verse_part1.fillna("") + " " + verses.verse_part2.fillna("")).str.strip()
    verses = verses[verses.text.str.len() > 0].reset_index(drop=True)
    verses[["id", "poem", "split", "text"]].to_parquet(DATA / "verses.parquet", index=False)
    print(f"{len(verses)} verses, {verses.split.value_counts().to_dict()}")
    (DATA / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    main()
