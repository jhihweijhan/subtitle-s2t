#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import re
import sys
import argparse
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


def main():
    parser = argparse.ArgumentParser(description="字幕簡繁/繁簡轉換工具")
    parser.add_argument("paths", nargs="+", help="檔案或包含字幕檔的資料夾路徑")
    parser.add_argument("-m", "--mode", default="s2twp", choices=["s2twp", "s2tw", "s2t", "t2s"],
                        help="轉換模式 (預設 s2twp，台灣慣用語)")
    parser.add_argument("-s", "--suffix", default=".zh-TW",
                        help="輸出檔名的後綴 (預設 .zh-TW，覆寫使用 --replace)")
    parser.add_argument("-e", "--encoding", default="auto",
                        help="強制來源編碼，不填則為自動偵測 (如 gb18030, shift_jis)")
    parser.add_argument("--replace", action="store_true", help="覆寫原檔，不加入後綴")

    args = parser.parse_args()

    for path_str in args.paths:
        p = Path(path_str)
        if not p.exists():
            continue

        if p.is_file():
            if p.suffix.lower() in {".srt", ".ass"}:
                try:
                    result = convert_file(
                        p, args.mode, args.suffix, args.encoding, args.replace)
                    print(f"轉換完成：{result.name}")
                except Exception as e:
                    print(f"錯誤 ({p.name})：{e}")
        elif p.is_dir():
            for child in p.iterdir():
                if child.is_file() and child.suffix.lower() in {".srt", ".ass"}:
                    # 若不是覆寫模式，跳過已轉換後綴的檔案防呆
                    if not args.replace and child.name.endswith(f"{args.suffix}{child.suffix}"):
                        continue
                    try:
                        result = convert_file(
                            child, args.mode, args.suffix, args.encoding, args.replace)
                        print(f"轉換完成：{result.name}")
                    except Exception as e:
                        print(f"錯誤 ({child.name})：{e}")


if __name__ == "__main__":
    main()
