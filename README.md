# 字幕簡轉繁工具 (Subtitle S2T)

高效、精準的智慧字幕簡繁轉換工具（支援 `.srt` 與 `.ass`），精準保留時間軸與樣式標籤，自動辨識編碼，預設轉換為台灣繁體慣用詞彙。提供深色圖形介面（GUI）與命令列工具（CLI）。

![Subtitle S2T 介面截圖](assets/screenshot.png)

## ✨ 特色亮點

- **格式與標籤保護**：支援 `.srt` 與 `.ass`，完整保留樣式代碼（`{\...}`）與 HTML 標籤。
- **在地化用語**：以 `OpenCC` 預設轉換為台灣常用詞彙（`s2twp`），亦可切換標準繁體或繁轉簡。
- **智慧編碼辨識**：自動識別 UTF-8、Big5、GB18030、GBK 等多種編碼。
- **批次處理與網路磁碟**：支援多檔/整個資料夾拖放，並支援 SMB / NAS 網路共用路徑。

---

## 🚀 安裝方式

安裝腳本會自動配置獨立 Python 虛擬環境、註冊全域指令，並**自動在桌面與應用程式選單建立捷徑（附帶專屬圖示）**，安裝後即可直接點擊圖示啟動！

### 1. macOS / Linux (一鍵安裝)

開啟終端機執行：

```bash
curl -fsSL https://raw.githubusercontent.com/OfficeWorkTools/subtitle-s2t/master/install.sh | bash
```

> **備註**：
> - 若系統無 `curl`，亦可使用：
>   ```bash
>   wget -qO- https://raw.githubusercontent.com/OfficeWorkTools/subtitle-s2t/master/install.sh | bash
>   ```
> - 安裝後會自動註冊至系統應用程式列表，並於桌面建立啟動圖示。

### 2. Windows (PowerShell 一鍵安裝)

開啟 PowerShell 執行：

```powershell
irm https://raw.githubusercontent.com/OfficeWorkTools/subtitle-s2t/master/install.ps1 | iex
```

> **備註**：
> - 安裝後會自動在「桌面」與「開始功能表」建立專屬圖示捷徑。

### 3. 手動透過 uv tool 安裝 (全平台)

若系統已安裝 [uv](https://github.com/astral-sh/uv)：

```bash
uv tool install --force git+https://github.com/OfficeWorkTools/subtitle-s2t.git
```

---

## 📖 使用方式

### 圖形介面 (GUI)
- **啟動方式**：
  - 點擊桌面或應用程式選單的「Subtitle S2T」圖示。
  - 在終端機直接輸入 `subtitle-s2t-gui`。
  - Windows 綠色免安裝版：雙擊資料夾內的 `run_gui.bat`。
- **加入檔案**：
  - 支援將字幕檔或資料夾直接**拖曳**進清單。
  - 點擊「**+ 加入檔案**」或「**+ 加入資料夾**」。
  - 點擊「**🌐 輸入網路路徑**」貼上 SMB / NAS 共用路徑（如 `smb://192.168.1.100/share` 或 Windows UNC `\\server\share`）。
- **轉換**：在右側面板設定轉換模式、編碼與輸出後綴，確認後點擊「**⚡ 開始轉換**」。

### 命令列 (CLI)
```bash
# 單一或多個檔案轉換（預設輸出 *.zh-TW.srt / *.zh-TW.ass）
subtitle-s2t movie.srt anime.ass

# 整個資料夾批次轉換
subtitle-s2t /path/to/subtitles/
```

#### 常用參數
| 參數 | 說明 | 預設值 |
| :--- | :--- | :--- |
| `-m, --mode` | 轉換模式 (`s2twp`, `s2tw`, `s2t`, `t2s`) | `s2twp` (台灣慣用詞) |
| `-s, --suffix` | 輸出檔名後綴 | `.zh-TW` |
| `-e, --encoding` | 指定來源編碼 (如 `gb18030`, `big5`) | 自動偵測 (`auto`) |
| `--replace` | 直接覆寫原檔案 (不另存新檔) | 關閉 |

> **Windows 捷徑用法**：在 Windows 環境下，亦可直接將字幕檔或資料夾拖拉到 `run_s2t.bat` 圖示上自動執行轉換。

---

## 🔄 更新與解除安裝

透過一鍵安裝或 `uv tool` 安裝的使用者：

- **更新至最新版本**：
  ```bash
  uv tool upgrade subtitle-s2t
  ```
  *(或重新執行一次上述的一鍵安裝指令)*

- **解除安裝**：
  ```bash
  uv tool uninstall subtitle-s2t
  ```
  *(Linux 若欲同步清除捷徑：`rm -f ~/.local/share/applications/subtitle-s2t.desktop ~/Desktop/subtitle-s2t.desktop`)*

