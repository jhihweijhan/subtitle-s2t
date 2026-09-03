#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import glob
import re
import urllib.parse
from pathlib import Path
from typing import Optional
from opencc import OpenCC


def normalize_and_resolve_path(path_str: str) -> str:
    """將網路路徑 (smb://, \\\\server\\share 等) 解析為本機可存取之路徑"""
    path_str = str(path_str).strip("\"' ").strip()
    if not path_str:
        return ""

    # 處理 file:// 開頭
    if path_str.startswith("file://"):
        parsed = urllib.parse.urlparse(path_str)
        if sys.platform == "win32" and parsed.netloc:
            netpath = parsed.path.lstrip("/").replace("/", "\\")
            return f"\\\\{parsed.netloc}\\{netpath}"
        path_str = urllib.parse.unquote(parsed.path)

    # Windows 環境：將 smb:// 轉為 UNC 路徑 \\server\share
    if sys.platform == "win32":
        if path_str.startswith("smb://"):
            parsed = urllib.parse.urlparse(path_str)
            host = parsed.hostname or ""
            rel_path = urllib.parse.unquote(parsed.path).lstrip("/").replace("/", "\\")
            return f"\\\\{host}\\{rel_path}"
        return os.path.normpath(path_str)

    # Linux / macOS：將 Windows UNC (\\server\share 或 //server/share) 正規化為 smb://
    if path_str.startswith(("\\\\", "//")):
        clean = path_str.lstrip("\\/").replace("\\", "/")
        path_str = f"smb://{clean}"

    # 若為 smb:// 協定，解析對應至本機虛擬掛載目錄 (KIO-FUSE / GVFS)
    if path_str.startswith("smb://"):
        parsed = urllib.parse.urlparse(path_str)
        host = parsed.hostname or ""
        netloc = parsed.netloc or ""
        share_and_path = urllib.parse.unquote(parsed.path).lstrip("/")

        uid = os.getuid() if hasattr(os, "getuid") else 1000

        # 1. 搜尋 KDE KIO-FUSE 掛載點 (/run/user/<uid>/kio-fuse*/smb/)
        for kio_smb in glob.glob(f"/run/user/{uid}/kio-fuse*/smb"):
            try:
                for entry in os.listdir(kio_smb):
                    if entry == netloc or entry == host or entry.endswith(f"@{host}") or entry == host:
                        candidate = os.path.join(kio_smb, entry, share_and_path)
                        if os.path.exists(candidate):
                            return candidate
                        parent = os.path.join(kio_smb, entry)
                        if os.path.exists(parent):
                            return candidate
            except Exception:
                pass

        # 2. 搜尋 GNOME GVFS 掛載點 (/run/user/<uid>/gvfs/smb-share:*)
        gvfs_dir = f"/run/user/{uid}/gvfs"
        if os.path.exists(gvfs_dir):
            try:
                parts = share_and_path.split("/", 1)
                share_name = parts[0]
                sub_path = parts[1] if len(parts) > 1 else ""
                for entry in os.listdir(gvfs_dir):
                    if entry.startswith("smb-share:") and host in entry and (not share_name or f"share={share_name}" in entry):
                        candidate = os.path.join(gvfs_dir, entry, sub_path)
                        if os.path.exists(candidate):
                            return candidate
            except Exception:
                pass

    return path_str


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



