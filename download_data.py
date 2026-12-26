"""Download the Shakespeare and WikiText-2 corpora used by the tutorial."""

import argparse
from io import BytesIO
import json
from pathlib import Path
import random
from urllib.request import Request, urlopen
from zipfile import ZipFile


URL = "https://www.gutenberg.org/ebooks/100.txt.utf-8"
DATA_DIR = Path(__file__).resolve().parent / "data"
OUTPUT_PATH = DATA_DIR / "shakespeare_complete.txt"
WIKITEXT_URL = "https://huggingface.co/datasets/ggml-org/ci/resolve/main/wikitext-2-raw-v1.zip"
WIKITEXT_DIR = DATA_DIR / "wikitext"
WIKITEXT_103_URL = "https://huggingface.co/datasets/mattdangerw/wikitext-103-raw/resolve/main/wikitext-103-raw-v1.zip"
WIKITEXT_103_DIR = DATA_DIR / "wikitext-103"
DOLLY_URL = "https://huggingface.co/datasets/databricks/databricks-dolly-15k/resolve/bdd27f4/databricks-dolly-15k.jsonl"
DOLLY_RAW_PATH = DATA_DIR / "dolly-15k.jsonl"
DOLLY_SAMPLE_PATH = DATA_DIR / "dolly-instructions-1000.jsonl"
FINEWEB_TRAIN_PATH = DATA_DIR / "fineweb-edu-train.txt"
FINEWEB_VAL_PATH = DATA_DIR / "fineweb-edu-val.txt"


def download_fineweb_edu(target_chars: int = 150_000_000, val_chars: int = 2_000_000) -> None:
    if FINEWEB_TRAIN_PATH.exists() and FINEWEB_VAL_PATH.exists():
        print(f"Already downloaded: {FINEWEB_TRAIN_PATH} and {FINEWEB_VAL_PATH}")
        return
    try:
        from datasets import load_dataset
    except ImportError as exc:
        raise SystemExit(
            "Install Hugging Face `datasets` first: python3 -m pip install datasets"
        ) from exc

    print(
        f"Streaming FineWeb-Edu (sample-10BT): {target_chars:,} train chars + {val_chars:,} val chars"
    )
    ds = load_dataset("HuggingFaceFW/fineweb-edu", name="sample-10BT", split="train", streaming=True)
    val_docs: list[str] = []
    train_docs: list[str] = []
    val_len = 0
    train_len = 0
    for row in ds:
        text = row["text"].strip()
        if not text:
            continue
        if val_len < val_chars:
            val_docs.append(text)
            val_len += len(text)
        else:
            train_docs.append(text)
            train_len += len(text)
            if train_len >= target_chars:
                break
    FINEWEB_VAL_PATH.write_text("\n\n".join(val_docs), encoding="utf-8")
    FINEWEB_TRAIN_PATH.write_text("\n\n".join(train_docs), encoding="utf-8")
    print(f"Saved {len(val_docs):,} val docs ({val_len:,} chars) to {FINEWEB_VAL_PATH}")
    print(f"Saved {len(train_docs):,} train docs ({train_len:,} chars) to {FINEWEB_TRAIN_PATH}")


def download_wikitext103() -> None:
    expected_files = ("wiki.train.raw", "wiki.valid.raw", "wiki.test.raw")
    if all((WIKITEXT_103_DIR / name).exists() for name in expected_files):
        print(f"Already downloaded: {WIKITEXT_103_DIR}")
        return
    print(f"Downloading WikiText-103 from {WIKITEXT_103_URL}")
    request = Request(WIKITEXT_103_URL, headers={"User-Agent": "quark-lm-learning-project/1.0"})
    with urlopen(request, timeout=300) as response:
        archive_data = response.read()
    WIKITEXT_103_DIR.mkdir(parents=True, exist_ok=True)
    with ZipFile(BytesIO(archive_data)) as archive:
        for filename in expected_files:
            member = next((name for name in archive.namelist() if name.endswith(filename)), None)
            if member is None:
                raise RuntimeError(f"{filename} was not found in the WikiText-103 archive")
            contents = archive.read(member).decode("utf-8")
            (WIKITEXT_103_DIR / filename).write_text(contents, encoding="utf-8")
            print(f"Saved {len(contents):,} characters to {WIKITEXT_103_DIR / filename}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--wikitext103",
        action="store_true",
        help="also download WikiText-103 (~500 MB raw text) to data/wikitext-103/",
    )
    parser.add_argument(
        "--fineweb-edu",
        action="store_true",
        help="stream a clean FineWeb-Edu sample (train + val) via Hugging Face `datasets`",
    )
    parser.add_argument(
        "--fineweb-chars",
        type=int,
        default=150_000_000,
        help="approximate number of FineWeb-Edu training characters to download (default: 150M)",
    )
    args = parser.parse_args()

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if args.wikitext103:
        download_wikitext103()
    if args.fineweb_edu:
        download_fineweb_edu(target_chars=args.fineweb_chars)
    if not OUTPUT_PATH.exists():
        print(f"Downloading {URL}")
        request = Request(URL, headers={"User-Agent": "tiny-llm-learning-project/1.0"})
        with urlopen(request, timeout=30) as response:
            text = response.read().decode("utf-8")

        start_marker = "*** START OF THE PROJECT GUTENBERG EBOOK"
        end_marker = "*** END OF THE PROJECT GUTENBERG EBOOK"
        start = text.find(start_marker)
        end = text.find(end_marker)
        content_start = 0
        if start >= 0:
            marker_line_end = text.find("\n", start)
            content_start = marker_line_end + 1 if marker_line_end >= 0 else len(text)
        content_end = end if end >= content_start else len(text)
        text = text[content_start:content_end].strip() + "\n"
        OUTPUT_PATH.write_text(text, encoding="utf-8")
        print(f"Saved {len(text):,} characters of Shakespeare to {OUTPUT_PATH}")
    else:
        print(f"Already downloaded: {OUTPUT_PATH}")

    expected_files = ("wiki.train.raw", "wiki.valid.raw", "wiki.test.raw")
    if all((WIKITEXT_DIR / name).exists() for name in expected_files):
        print(f"Already downloaded: {WIKITEXT_DIR}")
    else:
        print(f"Downloading WikiText-2 from {WIKITEXT_URL}")
        request = Request(WIKITEXT_URL, headers={"User-Agent": "tiny-llm-learning-project/1.0"})
        with urlopen(request, timeout=60) as response:
            archive_data = response.read()
        WIKITEXT_DIR.mkdir(parents=True, exist_ok=True)
        with ZipFile(BytesIO(archive_data)) as archive:
            for filename in expected_files:
                member = next((name for name in archive.namelist() if name.endswith(filename)), None)
                if member is None:
                    raise RuntimeError(f"{filename} was not found in the WikiText-2 archive")
                contents = archive.read(member).decode("utf-8")
                (WIKITEXT_DIR / filename).write_text(contents, encoding="utf-8")
                print(f"Saved {len(contents):,} characters to {WIKITEXT_DIR / filename}")

    if DOLLY_SAMPLE_PATH.exists():
        print(f"Already prepared: {DOLLY_SAMPLE_PATH}")
        return
    if not DOLLY_RAW_PATH.exists():
        print(f"Downloading instruction examples from {DOLLY_URL}")
        request = Request(DOLLY_URL, headers={"User-Agent": "tiny-llm-learning-project/1.0"})
        with urlopen(request, timeout=60) as response:
            DOLLY_RAW_PATH.write_bytes(response.read())

    records = [
        json.loads(line)
        for line in DOLLY_RAW_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    sample = random.Random(1337).sample(records, min(1000, len(records)))
    with DOLLY_SAMPLE_PATH.open("w", encoding="utf-8") as output:
        for record in sample:
            prompt = record["instruction"].strip()
            context = record.get("context", "").strip()
            if context:
                prompt += f"\n\nContext:\n{context}"
            row = {"prompt": prompt, "response": record["response"].strip()}
            output.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"Prepared {len(sample):,} instruction examples at {DOLLY_SAMPLE_PATH}")


if __name__ == "__main__":
    main()

