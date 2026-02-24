# 字幕簡轉繁工具

這是一個用 Python 撰寫的字幕轉換工具，能夠將簡體字幕（`.srt` 與 `.ass`）轉換為繁體中文（預設轉換為帶有台灣慣用語的版本）。此工具會自動忽略字幕標記並保留時間軸等屬性。

## 功能

- 支援 `.srt` 與 `.ass` 檔案
- 使用 `OpenCC` 處理簡繁轉換與地區慣用詞（`s2twp`）
- 保留 ASS 的 `{\...}` 標記與 HTML 標記
- 自動偵測檔案編碼（支援 UTF-8, UTF-8-sig, Big5, GBK, UTF-16 等）
- 支援整個資料夾批次轉換
- 支援 Windows 拖放檔案／資料夾轉換（使用 `run_s2t.bat`）

## 安裝

首先需要安裝 `opencc-python-reimplemented`：

```bash
pip install -r requirements.txt
```

## 使用方式

### 命令列使用

```bash
# 單一檔案
python subtitle_s2t.py movie.srt
python subtitle_s2t.py anime.ass

# 整個資料夾
python subtitle_s2t.py /path/to/subtitles/
```

預設會將處理過後的檔案輸出並加上後綴：

- `movie.zh-TW.srt`
- `anime.zh-TW.ass`

### Windows 快速使用

如果你在 Windows 環境下，可以直接把**字幕檔案**或**裝滿字幕的資料夾**拖拉到 `run_s2t.bat` 上放開，程式就會自動列隊進行轉換，並把轉換好的檔案保存在原本資料夾當中。
