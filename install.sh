#!/usr/bin/env bash
set -e

# ==========================================================
# subtitle-s2t 一鍵安裝腳本 (Linux / macOS)
# ==========================================================

REPO_URL="git+https://github.com/OfficeWorkTools/subtitle-s2t.git"
BIN_DIR="$HOME/.local/bin"

echo "=========================================="
echo "  開始安裝 subtitle-s2t 字幕簡轉繁工具"
echo "=========================================="

# 尋找 uv
find_uv() {
    if command -v uv >/dev/null 2>&1; then
        command -v uv
    elif [ -x "$HOME/.local/bin/uv" ]; then
        echo "$HOME/.local/bin/uv"
    elif [ -x "$HOME/.cargo/bin/uv" ]; then
        echo "$HOME/.cargo/bin/uv"
    else
        echo ""
    fi
}

UV_BIN="$(find_uv)"

if [ -z "$UV_BIN" ]; then
    echo "未偵測到 uv，正在自動為您安裝 uv (極速 Python 工具管理器)..."
    if command -v curl >/dev/null 2>&1; then
        curl -LsSf https://astral.sh/uv/install.sh | sh
    elif command -v wget >/dev/null 2>&1; then
        wget -qO- https://astral.sh/uv/install.sh | sh
    else
        echo "錯誤: 系統未安裝 curl 或 wget，無法自動下載 uv。" >&2
        exit 1
    fi

    export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
    UV_BIN="$(find_uv)"
    if [ -z "$UV_BIN" ]; then
        echo "錯誤: uv 安裝完成但無法定位執行檔，請手動確認安裝。" >&2
        exit 1
    fi
fi

# 判斷是否在本地專案目錄中執行
SCRIPT_SOURCE="${BASH_SOURCE[0]:-$0}"
SCRIPT_DIR=""
if [ -f "$SCRIPT_SOURCE" ]; then
    SCRIPT_DIR="$(cd "$(dirname "$SCRIPT_SOURCE")" 2>/dev/null && pwd)"
fi

if [ -n "$SCRIPT_DIR" ] && [ -f "$SCRIPT_DIR/pyproject.toml" ] && [ -d "$SCRIPT_DIR/subtitle_s2t" ]; then
    INSTALL_TARGET="$SCRIPT_DIR"
    echo "📦 偵測到本地專案，將從本地目錄安裝..."
else
    INSTALL_TARGET="$REPO_URL"
    echo "📦 正在從 GitHub 安裝最新版 subtitle-s2t..."
fi

# 透過 uv tool 進行獨立環境安裝
"$UV_BIN" tool install --force "$INSTALL_TARGET"

GUI_BIN="$BIN_DIR/subtitle-s2t-gui"
OS_TYPE="$(uname -s)"

# ==========================================================
# 桌面捷徑、應用程式選單與圖示設定
# ==========================================================
if [ "$OS_TYPE" = "Linux" ]; then
    echo "🎨 正在配置桌面圖示與應用程式選單啟動器..."

    ICON_DIR_SVG="$HOME/.local/share/icons/hicolor/scalable/apps"
    ICON_DIR_PNG="$HOME/.local/share/icons/hicolor/512x512/apps"
    APP_DIR="$HOME/.local/share/applications"
    mkdir -p "$ICON_DIR_SVG" "$ICON_DIR_PNG" "$APP_DIR"

    # 取得圖示檔案
    if [ -n "$SCRIPT_DIR" ] && [ -f "$SCRIPT_DIR/subtitle_s2t/assets/icon.svg" ]; then
        cp "$SCRIPT_DIR/subtitle_s2t/assets/icon.svg" "$ICON_DIR_SVG/subtitle-s2t.svg"
        cp "$SCRIPT_DIR/subtitle_s2t/assets/icon.png" "$ICON_DIR_PNG/subtitle-s2t.png"
    else
        RAW_BASE="https://raw.githubusercontent.com/OfficeWorkTools/subtitle-s2t/master/subtitle_s2t/assets"
        if command -v curl >/dev/null 2>&1; then
            curl -fsSL "$RAW_BASE/icon.svg" -o "$ICON_DIR_SVG/subtitle-s2t.svg" 2>/dev/null || true
            curl -fsSL "$RAW_BASE/icon.png" -o "$ICON_DIR_PNG/subtitle-s2t.png" 2>/dev/null || true
        elif command -v wget >/dev/null 2>&1; then
            wget -qO "$ICON_DIR_SVG/subtitle-s2t.svg" "$RAW_BASE/icon.svg" 2>/dev/null || true
            wget -qO "$ICON_DIR_PNG/subtitle-s2t.png" "$RAW_BASE/icon.png" 2>/dev/null || true
        fi
    fi

    # 建立應用程式選單 .desktop 檔案
    DESKTOP_FILE="$APP_DIR/subtitle-s2t.desktop"
    cat << DESK_EOF > "$DESKTOP_FILE"
[Desktop Entry]
Version=1.0
Type=Application
Name=Subtitle S2T 字幕簡轉繁
GenericName=字幕簡繁轉換工具
Comment=智能簡繁字幕轉換工具 (支援 .srt 與 .ass)
Exec=$GUI_BIN %F
Icon=subtitle-s2t
Terminal=false
Categories=AudioVideo;Utility;TextTools;
Keywords=subtitle;s2t;簡轉繁;字幕;srt;ass;
MimeType=text/x-ssa;text/x-ass;application/x-subrip;
StartupWMClass=subtitle-s2t-gui
DESK_EOF
    chmod +x "$DESKTOP_FILE"

    # 若存在桌面資料夾，同步放置桌面捷徑
    DESKTOP_DIR="$HOME/Desktop"
    if [ -d "$DESKTOP_DIR" ]; then
        cp "$DESKTOP_FILE" "$DESKTOP_DIR/subtitle-s2t.desktop"
        chmod +x "$DESKTOP_DIR/subtitle-s2t.desktop"
        if command -v gio >/dev/null 2>&1; then
            gio set "$DESKTOP_DIR/subtitle-s2t.desktop" metadata::trusted true 2>/dev/null || true
        fi
    fi

    # 嘗試更新桌面資料庫與快取
    if command -v update-desktop-database >/dev/null 2>&1; then
        update-desktop-database "$APP_DIR" 2>/dev/null || true
    fi
    if command -v gtk-update-icon-cache >/dev/null 2>&1; then
        gtk-update-icon-cache -f -t "$HOME/.local/share/icons/hicolor" 2>/dev/null || true
    fi

elif [ "$OS_TYPE" = "Darwin" ]; then
    APP_BUNDLE="$HOME/Applications/Subtitle S2T.app"
    mkdir -p "$APP_BUNDLE/Contents/MacOS"
    cat << MAC_EOF > "$APP_BUNDLE/Contents/MacOS/Subtitle S2T"
#!/bin/bash
exec "$GUI_BIN" "\$@"
MAC_EOF
    chmod +x "$APP_BUNDLE/Contents/MacOS/Subtitle S2T"
    cat << PLIST_EOF > "$APP_BUNDLE/Contents/Info.plist"
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleExecutable</key>
    <string>Subtitle S2T</string>
    <key>CFBundleIdentifier</key>
    <string>org.officeworktools.subtitles2t</string>
    <key>CFBundleName</key>
    <string>Subtitle S2T</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
</dict>
</plist>
PLIST_EOF
fi

# 檢查 PATH
case ":$PATH:" in
    *":$BIN_DIR:"*) IN_PATH=1 ;;
    *) IN_PATH=0 ;;
esac

echo ""
echo "=========================================="
echo "  🎉 subtitle-s2t 安裝成功！"
echo "=========================================="
echo "已為您建立應用程式啟動器與圖示："
if [ "$OS_TYPE" = "Linux" ]; then
    echo "  - 應用程式選單：已註冊「Subtitle S2T 字幕簡轉繁」"
    if [ -d "$HOME/Desktop" ]; then
        echo "  - 桌面啟動捷徑：$HOME/Desktop/subtitle-s2t.desktop"
    fi
elif [ "$OS_TYPE" = "Darwin" ]; then
    echo "  - 應用程式啟動器：$HOME/Applications/Subtitle S2T.app"
fi
echo ""
echo "終端機可使用的指令："
echo "  subtitle-s2t <檔案或資料夾>   (命令列簡繁轉換)"
echo "  subtitle-s2t-gui              (啟動深色圖形介面)"
echo ""
echo "常用維護指令："
echo "  更新：uv tool upgrade subtitle-s2t"
echo "  移除：uv tool uninstall subtitle-s2t"

if [ "$IN_PATH" -eq 0 ]; then
    echo ""
    echo "⚠️  注意：$BIN_DIR 尚未包含在您的 PATH 中。"
    echo "請在目前終端機執行："
    echo "  export PATH=\"\$HOME/.local/bin:\$PATH\""
    echo "或將上述指令加入 ~/.bashrc 或 ~/.zshrc 以便永久生效。"
fi
echo "=========================================="
