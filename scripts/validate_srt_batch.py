from __future__ import annotations

import argparse
import csv
from pathlib import Path
import sys

from srt_utils import parse_srt_file


def validate_pair(source: Path, translated: Path) -> tuple[bool, str]:
    source_blocks = parse_srt_file(source)
    translated_blocks = parse_srt_file(translated)

    if len(source_blocks) != len(translated_blocks):
        return False, f"block count mismatch: source={len(source_blocks)} translated={len(translated_blocks)}"

    for source_block, translated_block in zip(source_blocks, translated_blocks):
        if source_block.index != translated_block.index:
            return False, f"index mismatch at source {source_block.index}: translated {translated_block.index}"
        if source_block.timing != translated_block.timing:
            return False, f"timing mismatch at index {source_block.index}"
        if not translated_block.text.strip():
            return False, f"empty translated text at index {source_block.index}"
        if "\ufffd" in translated_block.text:
            return False, f"replacement character found at index {source_block.index}"

    return True, ""


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate translated SRT files against source SRT files.")
    parser.add_argument("--input", required=True, help="Source SRT folder.")
    parser.add_argument("--output", required=True, help="Output folder containing language subfolders.")
    parser.add_argument("--languages", required=True, help="Comma-separated target language codes.")
    args = parser.parse_args()

    input_dir = Path(args.input).resolve()
    output_dir = Path(args.output).resolve()
    languages = [lang.strip() for lang in args.languages.split(",") if lang.strip()]
    rows: list[dict[str, str]] = []
    failures = 0

    for source in sorted(input_dir.rglob("*.srt")):
        if "output" in source.relative_to(input_dir).parts:
            continue
        rel = source.relative_to(input_dir)
        rel_stem = rel.with_suffix("")
        for lang in languages:
            translated = output_dir / lang / rel_stem.parent / f"{rel_stem.name}.{lang}.srt"
            if not translated.exists():
                ok, message = False, "missing output file"
            else:
                ok, message = validate_pair(source, translated)
            if not ok:
                failures += 1
            rows.append({
                "language": lang,
                "source": str(rel),
                "translated": str(translated),
                "status": "ok" if ok else "failed",
                "message": message,
            })

    report_path = output_dir / "validation.csv"
    with report_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["language", "source", "translated", "status", "message"])
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote validation report: {report_path}")
    if failures:
        print(f"{failures} validation failures.")
        return 1
    print("All translated SRT files passed validation.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
