---
name: batch-srt-translate
description: Batch translate folders of SRT subtitle files for full drama seasons or multi-episode projects. Use when Codex needs to translate many .srt files into one or more target languages, preserve subtitle indices and timecodes, create language-specific output folders, generate translation task JSON, apply translated JSON back to .srt files, validate outputs, and produce CSV reports. This skill is for pure SRT subtitle files only; it does not burn subtitles into video and does not manage glossaries.
---

# Batch SRT Translate

## Overview

Use this skill for repeatable, folder-based SRT translation work. It keeps SRT structure deterministic with scripts while Codex handles the actual language translation.

The workflow is:

1. Plan the batch from a source folder of `.srt` files.
2. Translate generated JSON task files language by language.
3. Save translated JSON files under `_translated/`.
4. Apply translated JSON back into `.srt` files.
5. Validate output SRT files against the source.

## Folder Shape

Expected source:

```text
DramaSrt/
  EP01.srt
  EP02.srt
  EP03.srt
```

Expected output:

```text
DramaSrt/output/
  manifest.json
  _tasks/<language>/*.json
  _translated/<language>/*.json
  <language>/*.srt
  report.csv
  validation.csv
```

Nested episode folders are supported. The output preserves the same relative folder structure.

## Quick Start

Run the planning step first:

```powershell
$skillDir = "C:\path\to\batch-srt-translate"
python "$skillDir\scripts\batch_srt_translate.py" plan `
  --input "C:\path\to\DramaSrt" `
  --source "Chinese" `
  --languages "en,ja,id"
```

This creates task files under `output/_tasks/<language>/`.

For each task JSON, translate only `items[].text`. Keep:

- `items` count unchanged
- each `id` unchanged
- each `timing` unchanged
- JSON valid UTF-8

Save translated task files to the matching path under `output/_translated/<language>/`.

Then apply the translations:

```powershell
$skillDir = "C:\path\to\batch-srt-translate"
python "$skillDir\scripts\batch_srt_translate.py" apply `
  --output "C:\path\to\DramaSrt\output"
```

Use compact language codes such as `en`, `ja`, `id`, `pt-br`, `es`, or `fr` when the user does not require a different naming convention. These codes become both folder names and filename suffixes.

Finally validate:

```powershell
$skillDir = "C:\path\to\batch-srt-translate"
python "$skillDir\scripts\validate_srt_batch.py" `
  --input "C:\path\to\DramaSrt" `
  --output "C:\path\to\DramaSrt\output" `
  --languages "en,ja,id"
```

## Translation Rules

Translate subtitle text naturally for the target language and keep it concise enough for screen reading.

Preserve the dramatic intent, relationships, and emotion of the source line. Avoid commentary, explanations, Markdown, or translator notes inside subtitle text.

Do not change timing, index values, file names, or task JSON shape.

If a source subtitle has multiple lines, the translated subtitle may use multiple lines when it improves readability. Keep the block as one `items[]` entry.

## Operating Procedure

1. Inspect the source folder path and target languages from the user.
2. Run `batch_srt_translate.py plan`.
3. Translate generated task JSON files in manageable batches.
4. Save each translated JSON under `_translated/<language>/` with the same relative path.
5. Run `batch_srt_translate.py apply`.
6. Run `validate_srt_batch.py`.
7. Report completed languages, output folder, failures, and validation summary.

For large seasons, process one target language at a time. If an interruption happens, resume from untranslated JSON files instead of replanning.

## Failure Handling

If `apply` fails, read `report.csv` and fix the translated JSON listed in failed rows.

If validation fails, read `validation.csv`. Common causes:

- missing output file
- subtitle block count mismatch
- changed subtitle index
- changed timing line
- empty translated text
- replacement character `�`

Fix only the affected translated JSON or SRT output, then rerun apply and validation.

## Resources

- `scripts/batch_srt_translate.py`: create task JSON and apply translated JSON back to SRT.
- `scripts/validate_srt_batch.py`: compare translated SRT files against source timing and indices.
- `scripts/srt_utils.py`: shared SRT parser and renderer.
- `references/config-template.json`: optional batch configuration shape for planning conversations.
