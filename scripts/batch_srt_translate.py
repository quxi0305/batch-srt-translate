from __future__ import annotations

import argparse
import csv
from pathlib import Path
import sys

from srt_utils import (
    SubtitleBlock,
    list_srt_files,
    load_json,
    parse_srt_file,
    relative_stem,
    render_srt,
    save_json,
    write_text,
)


def cmd_plan(args: argparse.Namespace) -> int:
    input_dir = Path(args.input).resolve()
    output_dir = Path(args.output).resolve() if args.output else input_dir / "output"
    languages = [lang.strip() for lang in args.languages.split(",") if lang.strip()]

    if not input_dir.exists():
        raise SystemExit(f"Input folder does not exist: {input_dir}")
    if not languages:
        raise SystemExit("At least one target language is required.")

    srt_files = list_srt_files(input_dir)
    manifest = {
        "input_dir": str(input_dir),
        "output_dir": str(output_dir),
        "source_language": args.source,
        "target_languages": languages,
        "files": [],
    }

    tasks_dir = output_dir / "_tasks"
    tasks_dir.mkdir(parents=True, exist_ok=True)

    for srt_path in srt_files:
        blocks = parse_srt_file(srt_path)
        rel_stem = relative_stem(srt_path, input_dir)
        manifest["files"].append({
            "path": str(srt_path),
            "relative_stem": rel_stem,
            "block_count": len(blocks),
        })

        for lang in languages:
            task = {
                "source_language": args.source,
                "target_language": lang,
                "source_file": str(srt_path),
                "relative_stem": rel_stem,
                "instructions": [
                    "Translate each item.text naturally for subtitle use.",
                    "Do not add or remove items.",
                    "Keep ids unchanged.",
                    "Return translated JSON with the same items array shape.",
                    "Translate text only; never modify timing.",
                ],
                "items": [
                    {
                        "id": block.index,
                        "timing": block.timing,
                        "text": block.text,
                    }
                    for block in blocks
                ],
            }
            task_path = tasks_dir / lang / f"{rel_stem}.json"
            save_json(task_path, task)

    save_json(output_dir / "manifest.json", manifest)
    write_text(
        output_dir / "README-next-step.txt",
        "Translate each JSON file under _tasks/<language>/ and save the translated JSON "
        "with the same relative path under _translated/<language>/, then run apply.\n",
    )

    print(f"Planned {len(srt_files)} SRT files for {len(languages)} target languages.")
    print(f"Manifest: {output_dir / 'manifest.json'}")
    print(f"Tasks: {tasks_dir}")
    return 0


def cmd_apply(args: argparse.Namespace) -> int:
    output_dir = Path(args.output).resolve()
    manifest = load_json(output_dir / "manifest.json")
    input_dir = Path(manifest["input_dir"])
    translated_dir = output_dir / "_translated"

    rows: list[dict[str, str]] = []
    failures = 0

    for file_info in manifest["files"]:
        source_path = Path(file_info["path"])
        rel_stem = file_info["relative_stem"]
        source_blocks = parse_srt_file(source_path)

        for lang in manifest["target_languages"]:
            translated_path = translated_dir / lang / f"{rel_stem}.json"
            out_srt_path = output_dir / lang / f"{rel_stem}.{lang}.srt"

            status = "ok"
            message = ""
            try:
                translated = load_json(translated_path)
                translated_items = translated["items"]
                if len(translated_items) != len(source_blocks):
                    raise ValueError(
                        f"item count mismatch: source={len(source_blocks)} translated={len(translated_items)}"
                    )

                rendered_blocks: list[SubtitleBlock] = []
                for source_block, item in zip(source_blocks, translated_items):
                    if str(item.get("id")) != str(source_block.index):
                        raise ValueError(f"id mismatch at {source_block.index}")
                    text = str(item.get("text", "")).strip()
                    if not text:
                        raise ValueError(f"empty translation at {source_block.index}")
                    rendered_blocks.append(
                        SubtitleBlock(index=source_block.index, timing=source_block.timing, text=text)
                    )

                write_text(out_srt_path, render_srt(rendered_blocks))
            except Exception as exc:
                failures += 1
                status = "failed"
                message = str(exc)

            rows.append({
                "language": lang,
                "source": str(source_path.relative_to(input_dir)),
                "output": str(out_srt_path),
                "status": status,
                "message": message,
            })

    report_path = output_dir / "report.csv"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    with report_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["language", "source", "output", "status", "message"])
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote report: {report_path}")
    if failures:
        print(f"{failures} outputs failed. See report.csv.")
        return 1
    print("All translated SRT files were applied successfully.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Plan and apply batch SRT translations.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    plan = subparsers.add_parser("plan", help="Create translation task JSON files from an SRT folder.")
    plan.add_argument("--input", required=True, help="Folder containing source .srt files.")
    plan.add_argument("--source", required=True, help="Source language name, such as Chinese or English.")
    plan.add_argument("--languages", required=True, help="Comma-separated target language codes or names.")
    plan.add_argument("--output", help="Output folder. Defaults to <input>/output.")
    plan.set_defaults(func=cmd_plan)

    apply = subparsers.add_parser("apply", help="Apply translated JSON files back to SRT files.")
    apply.add_argument("--output", required=True, help="Output folder containing manifest.json and _translated/.")
    apply.set_defaults(func=cmd_apply)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
