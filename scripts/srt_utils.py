from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import json
import re
from typing import Iterable


TIMECODE_RE = re.compile(
    r"^(?P<start>\d{2}:\d{2}:\d{2},\d{3})\s+-->\s+"
    r"(?P<end>\d{2}:\d{2}:\d{2},\d{3})(?P<settings>.*)$"
)


@dataclass
class SubtitleBlock:
    index: str
    timing: str
    text: str

    @property
    def lines(self) -> list[str]:
        return self.text.splitlines()


def read_text(path: Path) -> str:
    data = path.read_bytes()
    for encoding in ("utf-8-sig", "utf-8", "utf-16", "gb18030", "big5"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def normalize_newlines(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def parse_srt_text(text: str) -> list[SubtitleBlock]:
    normalized = normalize_newlines(text).strip("\ufeff\n")
    if not normalized.strip():
        return []

    chunks = re.split(r"\n{2,}", normalized)
    blocks: list[SubtitleBlock] = []

    for chunk in chunks:
        lines = chunk.split("\n")
        if len(lines) < 2:
            continue

        index = lines[0].strip()
        timing = lines[1].strip()
        if not TIMECODE_RE.match(timing):
            raise ValueError(f"Invalid SRT timing line after index {index!r}: {timing!r}")

        subtitle_text = "\n".join(line.rstrip() for line in lines[2:]).strip()
        blocks.append(SubtitleBlock(index=index, timing=timing, text=subtitle_text))

    return blocks


def parse_srt_file(path: Path) -> list[SubtitleBlock]:
    return parse_srt_text(read_text(path))


def render_srt(blocks: Iterable[SubtitleBlock]) -> str:
    parts: list[str] = []
    for block in blocks:
        text = normalize_newlines(block.text).strip()
        parts.append(f"{block.index}\n{block.timing}\n{text}")
    return "\n\n".join(parts).rstrip() + "\n"


def save_json(path: Path, payload: object) -> None:
    write_text(path, json.dumps(payload, ensure_ascii=False, indent=2) + "\n")


def load_json(path: Path) -> object:
    return json.loads(read_text(path))


def list_srt_files(input_dir: Path) -> list[Path]:
    return sorted(
        path for path in input_dir.rglob("*.srt")
        if path.is_file() and "output" not in path.relative_to(input_dir).parts
    )


def relative_stem(path: Path, root: Path) -> str:
    relative = path.relative_to(root)
    return str(relative.with_suffix("")).replace("\\", "/")
