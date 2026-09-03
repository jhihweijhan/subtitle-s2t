#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re
from pathlib import Path
from typing import Optional
from opencc import OpenCC


def read_text_with_fallback(path: Path, force_encoding: Optional[str] = None) -> str:
    """依照給定或自動偵測進行解碼讀取"""
    if force_encoding and force_encoding.lower() != "auto":
        return path.read_text(encoding=force_encoding, errors="replace")

    encodings = ["utf-8-sig", "utf-8",
                 "gb18030", "big5", "utf-16", "shift_jis"]
    for enc in encodings:
        try:
            return path.read_text(encoding=enc)
        except UnicodeDecodeError:
            continue
    return path.read_text(encoding="utf-8-sig", errors="replace")


def convert_text_preserve_tags(cc: OpenCC, text: str) -> str:
    """轉換文字，但保留 ASS 標記 {\\xxx} 與 HTML 標記 <...>"""
    pattern = re.compile(r"(\{\\.*?\}|<[^>]+>)")
    parts = pattern.split(text)

    converted = []
    for part in parts:
        if not part:
            continue
        if pattern.fullmatch(part):
            converted.append(part)
        else:
            converted.append(cc.convert(part))
    return "".join(converted)


def convert_srt(cc: OpenCC, content: str) -> str:
    time_pattern = re.compile(
        r"^\s*\d{2}:\d{2}:\d{2},\d{3}\s*-->\s*\d{2}:\d{2}:\d{2},\d{3}")
    out_lines = []

    for line in content.splitlines(keepends=True):
        stripped = line.strip()

        if stripped == "" or stripped.isdigit() or time_pattern.match(stripped):
            out_lines.append(line)
            continue

        line_ending = "\n" if line.endswith("\n") else ""
        converted_line = convert_text_preserve_tags(cc, line.rstrip("\r\n"))
        out_lines.append(converted_line + line_ending)

    return "".join(out_lines)


def convert_ass(cc: OpenCC, content: str) -> str:
    out_lines = []
    in_events = False

    for line in content.splitlines(keepends=True):
        raw = line.rstrip("\r\n")
        stripped = raw.strip()

        if stripped.startswith("[") and stripped.endswith("]"):
            in_events = (stripped.lower() == "[events]")
            out_lines.append(line)
            continue

        if not in_events:
            out_lines.append(line)
            continue

        if raw.startswith("Dialogue:") or raw.startswith("Comment:"):
            parts = raw.split(",", 9)
            if len(parts) == 10:
                prefix = ",".join(parts[:9])
                text_part = parts[9]
                converted_text = convert_text_preserve_tags(cc, text_part)
                new_line = prefix + "," + converted_text
                if line.endswith("\n"):
                    new_line += "\n"
                out_lines.append(new_line)
                continue

        out_lines.append(line)

    return "".join(out_lines)


def convert_file(input_path: Path,
                 mode: str = "s2twp",
                 suffix: str = ".zh-TW",
                 encoding: str = "auto",
                 replace_original: bool = False) -> Path:

    if not input_path.exists():
        raise FileNotFoundError(f"找不到檔案：{input_path}")

    ext = input_path.suffix.lower()
    if ext not in {".srt", ".ass"}:
        raise ValueError(f"只支援 .srt 與 .ass 檔案，跳過 {input_path}")

    content = read_text_with_fallback(input_path, force_encoding=encoding)
    cc = OpenCC(mode)

    if ext == ".srt":
        converted = convert_srt(cc, content)
    else:
        converted = convert_ass(cc, content)

    if replace_original:
        output_path = input_path
    else:
        output_path = input_path.with_name(
            f"{input_path.stem}{suffix}{input_path.suffix}")

    output_path.write_text(converted, encoding="utf-8")
    return output_path



