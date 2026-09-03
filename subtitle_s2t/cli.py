#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
from pathlib import Path
from .core import convert_file, normalize_and_resolve_path


def main():
    parser = argparse.ArgumentParser(description="字幕簡繁/繁簡轉換工具")
    parser.add_argument("paths", nargs="+", help="檔案或包含字幕檔的資料夾路徑 (支援本機與 SMB 網路路徑)")
    parser.add_argument("-m", "--mode", default="s2twp", choices=["s2twp", "s2tw", "s2t", "t2s"],
                        help="轉換模式 (預設 s2twp，台灣慣用語)")
    parser.add_argument("-s", "--suffix", default=".zh-TW",
                        help="輸出檔名的後綴 (預設 .zh-TW，覆寫使用 --replace)")
    parser.add_argument("-e", "--encoding", default="auto",
                        help="強制來源編碼，不填則為自動偵測 (如 gb18030, shift_jis)")
    parser.add_argument("--replace", action="store_true", help="覆寫原檔，不加入後綴")

    args = parser.parse_args()

    for path_str in args.paths:
        resolved_str = normalize_and_resolve_path(path_str)
        p = Path(resolved_str)
        if not p.exists():
            print(f"錯誤：找不到檔案或無法存取路徑 ({path_str})")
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
