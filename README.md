# 字幕簡轉繁工具 (Subtitle S2T)

一個高效、美觀的智慧字幕簡繁轉換工具，能夠將簡體字幕（`.srt` 與 `.ass`）轉換為繁體中文（預設轉換為帶有台灣慣用語的版本）。自動辨識編碼、精準保留特效標記與時間軸，並提供現代深色圖形介面（GUI）與命令列工具（CLI）。

## ✨ 主要功能

- **完整格式支援**：支援 `.srt` 與 `.ass` 字幕檔案。
- **在地化台灣用語**：使用 `OpenCC` 處理簡繁轉換與地區慣用詞（預設 `s2twp`）。
- **特效標籤保護**：智慧保留 ASS 特效代碼（`{\...}`）與 HTML 標籤（`<...>`），不破壞字幕樣式。
- **智慧編碼偵測**：自動偵測多種編碼（UTF-8, UTF-8-sig, Big5, GB18030, GBK, UTF-16, Shift-JIS 等）。
- **批次處理**：支援單檔轉換與資料夾批次快速轉換。
- **網路共用支援 (SMB / NAS)**：支援直接瀏覽、拖放或貼上 SMB 網路路徑（例如 `smb://server/share` 或 `\\server\share`），自動解析本機掛載點。
- **現代深色 GUI**：基於 PySide6 的圖形介面，支援拖放多個檔案/資料夾、即時內容預覽與詳細日誌。
- **全域指令支援**：安裝後可在任何路徑直接使用 `subtitle-s2t` 與 `subtitle-s2t-gui`。
- **一鍵式安裝**：支援透過 GitHub 一鍵 Shell / PowerShell 腳本自動安裝與更新。

---


## 安裝方式

### 🚀 一鍵安裝 (推薦)

安裝腳本會自動配置 Python 獨立環境、註冊全域執行檔，並**自動建立應用程式桌面圖示與選單捷徑**，安裝完成後即可直接點擊啟動！

#### macOS / Linux
開啟終端機執行以下指令：
```bash
curl -fsSL https://raw.githubusercontent.com/OfficeWorkTools/subtitle-s2t/master/install.sh | bash
```
> 若無 `curl`，亦可使用 `wget -qO- https://raw.githubusercontent.com/OfficeWorkTools/subtitle-s2t/master/install.sh | bash`。
> 安裝後會自動註冊至 Linux 應用程式選單，並在桌面建立啟動捷徑（附帶專屬圖示）。

#### Windows (PowerShell)
開啟 PowerShell 執行：
```powershell
irm https://raw.githubusercontent.com/OfficeWorkTools/subtitle-s2t/master/install.ps1 | iex
```
> 安裝後會自動在「桌面」與「開始功能表」建立專屬圖示的捷徑。

#### 手動透過 uv tool 安裝
若系統已安裝 [uv](https://github.com/astral-sh/uv)：
```bash
uv tool install --force git+https://github.com/OfficeWorkTools/subtitle-s2t.git
```

---

## 使用方式

### 圖形介面 (GUI) 使用

本工具提供美觀流暢的現代深色圖形介面（基於 PySide6），支援檔案預覽、拖放多個檔案/資料夾、自訂轉換選項等功能。

- **點擊圖示啟動**：
  - **Linux**：由應用程式列表搜尋「Subtitle S2T 字幕簡轉繁」或點擊桌面圖示直接啟動。
  - **Windows**：點擊桌面或開始功能表的「Subtitle S2T」捷徑。
- **命令列啟動**：
  ```bash
  subtitle-s2t-gui
  ```
- **多種加入檔案方式**：
  - **＋ 加入檔案 / 📁 加入資料夾**：檔案選單已整合 SMB / 網路共用掛載捷徑，可直接選取。
  - **🌐 輸入網路路徑**：可直接貼上 SMB 網路路徑（例如 `smb://192.168.1.100/share/movies` 或 Windows UNC `\\server\share`）。
  - **拖曳放檔**：支援直接從檔案總管（Dolphin / Nautilus / Windows 檔案總管）拖曳本機或網路檔案/資料夾放至清單。
- **Windows 本地綠色版**：雙擊資料夾內的 `run_gui.bat`
- **本地開發環境**：
  ```bash
  uv run subtitle-s2t-gui
  ```

### 命令列 (CLI) 使用

- **已安裝者**：
  ```bash
  # 單一或多個檔案
  subtitle-s2t movie.srt
  subtitle-s2t anime.ass

  # 整個資料夾批次轉換
  subtitle-s2t /path/to/subtitles/
  ```

- **本地開發環境**：
  ```bash
  uv run subtitle-s2t movie.srt
  uv run subtitle-s2t /path/to/subtitles/
  ```

預設會將處理過後的檔案輸出並加上後綴：
- `movie.zh-TW.srt`
- `anime.zh-TW.ass`

進階參數說明：
```text
用法: subtitle-s2t [-h] [-m {s2twp,s2tw,s2t,t2s}] [-s SUFFIX] [-e ENCODING] [--replace] paths [paths ...]

選項:
  -h, --help            顯示說明訊息
  -m, --mode            轉換模式 (預設 s2twp，台灣慣用語；可選 s2tw, s2t, t2s)
  -s, --suffix          輸出檔名後綴 (預設 .zh-TW)
  -e, --encoding        指定來源編碼，不填則為自動偵測 (例如 gb18030, shift_jis)
  --replace             直接覆寫原檔，不另存新檔
```

### Windows 快速拖曳

如果你在 Windows 環境下使用原始碼版本，可以直接把**字幕檔案**或**裝滿字幕的資料夾**拖拉到 `run_s2t.bat` 上放開，程式就會自動進行轉換，並將轉換完成的檔案儲存在原資料夾中。

---

## 更新與移除

透過一鍵安裝或 `uv tool` 安裝的使用者：

- **更新至最新版本**：
  ```bash
  uv tool upgrade subtitle-s2t
  ```
  *(或重新執行一次一鍵安裝指令)*

- **解除安裝**：
  ```bash
  uv tool uninstall subtitle-s2t
  ```
  *(若欲同步清除桌面與選單捷徑：Linux 可執行 `rm -f ~/.local/share/applications/subtitle-s2t.desktop ~/Desktop/subtitle-s2t.desktop`)*


