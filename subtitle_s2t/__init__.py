"""subtitle-s2t: 智能字幕簡繁轉換工具"""

from .core import (
    normalize_and_resolve_path,
    read_text_with_fallback,
    convert_text_preserve_tags,
    convert_srt,
    convert_ass,
    convert_file,
)

__version__ = "0.1.0"

__all__ = [
    "normalize_and_resolve_path",
    "read_text_with_fallback",
    "convert_text_preserve_tags",
    "convert_srt",
    "convert_ass",
    "convert_file",
    "__version__",
]
