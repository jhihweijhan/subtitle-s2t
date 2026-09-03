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

# 檢查 PATH
case ":$PATH:" in
    *":$BIN_DIR:"*) IN_PATH=1 ;;
    *) IN_PATH=0 ;;
esac

echo ""
echo "=========================================="
echo "  🎉 subtitle-s2t 安裝成功！"
echo "=========================================="
echo "可使用的指令："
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
