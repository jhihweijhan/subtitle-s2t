#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import re
import sys
from pathlib import Path
from typing import Optional
from opencc import OpenCC

# 簡體轉繁體（可改成 s2twp 讓用詞更偏台灣）
# s2t: Simplified Chinese -> Traditional Chinese
# s2twp: Simplified Chinese -> Traditional Chinese (Taiwan phrases)
cc = OpenCC("s2twp")


def read_text_with_fallback(path: Path) -> str:
    """自動偵測常見編碼讀取檔案"""
    encodings = ["utf-8-sig", "utf-8", "gb18030", "big5", "utf-16"]
    for enc in encodings:
        try:
            return path.read_text(encoding=enc)
        except UnicodeDecodeError:
            continue
    # 若全失敗，用 utf-8-sig 並忽略錯誤
    return path.read_text(encoding="utf-8-sig", errors="replace")


def convert_text_preserve_tags(text: str) -> str:
    """
    轉換文字，但保留常見標記內容：
    - ASS 標記：{\\xxx}
    - HTML 標記：<...>
    只轉換標記外的文字。
    """
    pattern = re.compile(r"(\{\\.*?\}|<[^>]+>)")
    parts = pattern.split(text)

    converted = []
    for part in parts:
        if not part:
            continue
        # 若是標記，原樣保留
        if pattern.fullmatch(part):
            converted.append(part)
        else:
            converted.append(cc.convert(part))
    return "".join(converted)


def convert_srt(content: str) -> str:
    """轉換 SRT"""
    time_pattern = re.compile(
        r"^\s*\d{2}:\d{2}:\d{2},\d{3}\s*-->\s*\d{2}:\d{2}:\d{2},\d{3}"
    )

    out_lines = []
    for line in content.splitlines(keepends=True):
        stripped = line.strip()

        if stripped == "":
            out_lines.append(line)
            continue

        if stripped.isdigit():
            out_lines.append(line)
            continue

        if time_pattern.match(stripped):
            out_lines.append(line)
            continue

        line_ending = "\n" if line.endswith("\n") else ""
        converted_line = convert_text_preserve_tags(line.rstrip("\r\n"))
        out_lines.append(converted_line + line_ending)

    return "".join(out_lines)


def convert_ass(content: str) -> str:
    """轉換 ASS"""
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
                converted_text = convert_text_preserve_tags(text_part)
                new_line = prefix + "," + converted_text
                if line.endswith("\n"):
                    new_line += "\n"
                out_lines.append(new_line)
                continue

        out_lines.append(line)

    return "".join(out_lines)


def convert_file(input_path: Path, output_path: Optional[Path] = None) -> Path:
    if not input_path.exists():
        raise FileNotFoundError(f"找不到檔案：{input_path}")

    ext = input_path.suffix.lower()
    if ext not in {".srt", ".ass"}:
        raise ValueError(f"只支援 .srt 與 .ass 檔案，跳過 {input_path}")

    # 使用自動探測編碼讀取
    content = read_text_with_fallback(input_path)

    if ext == ".srt":
        converted = convert_srt(content)
    else:
        converted = convert_ass(content)

    if output_path is None:
        # 修改輸出檔名格式為 xxx.zh-TW.srt
        output_path = input_path.with_name(
            f"{input_path.stem}.zh-TW{input_path.suffix}")

    # 強制輸出為 UTF-8
    output_path.write_text(converted, encoding="utf-8")
    return output_path


def process_path(p: Path):
    if p.is_file():
        if p.suffix.lower() in {".srt", ".ass"} and not p.name.endswith(".zh-TW.srt") and not p.name.endswith(".zh-TW.ass"):
            try:
                result = convert_file(p)
                print(f"轉換完成：{result.name}")
            except Exception as e:
                print(f"錯誤 ({p.name})：{e}")
    elif p.is_dir():
        for child in p.iterdir():
            if child.is_file() and child.suffix.lower() in {".srt", ".ass"}:
                if not child.name.endswith(".zh-TW.srt") and not child.name.endswith(".zh-TW.ass"):
                    try:
                        result = convert_file(child)
                        print(f"轉換完成：{result.name}")
                    except Exception as e:
                        print(f"錯誤 ({child.name})：{e}")


def main():
    if len(sys.argv) < 2:
        print("用法：")
        print(
            "  python subtitle_s2t.py <input.srt|input.ass|directory> [output_path]")
        sys.exit(1)

    # 支援多個檔案/資料夾拖曳進來 (Windows)
    for path_str in sys.argv[1:]:
        p = Path(path_str)
        if not p.exists():
            continue

        process_path(p)


if __name__ == "__main__":
    main()
