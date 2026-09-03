#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import glob
import urllib.parse
from pathlib import Path

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QListWidget, QTextEdit, QFileDialog, QMessageBox,
    QProgressBar, QFrame, QSizePolicy, QFormLayout, QComboBox, QLineEdit, QCheckBox,
    QInputDialog
)
from PySide6.QtCore import QThread, Signal, Qt, QSettings, QUrl
from PySide6.QtGui import QFont, QColor, QPalette, QIcon

# --- 現代深色主題 QSS (Qt Style Sheets) ---
MODERN_STYLE = """
/* 全局背景與文字顏色 */
QWidget {
    background-color: #1e1e2e;
    color: #cdd6f4;
    font-family: "Segoe UI", "Microsoft JhengHei", "Noto Sans TC", sans-serif;
}

/* 標題文字 */
#HeaderTitle {
    font-size: 24px;
    font-weight: bold;
    color: #b4befe;
    margin-bottom: 5px;
}

#HeaderSubtitle {
    font-size: 13px;
    color: #a6adc8;
}

/* 面板群組 */
QFrame#PanelFrame {
    background-color: #181825;
    border-radius: 10px;
}

/* 下拉選單與輸入框 */
QComboBox, QLineEdit {
    background-color: #313244;
    border: 1px solid #45475a;
    border-radius: 5px;
    padding: 5px;
    color: #cdd6f4;
    font-size: 13px;
    min-height: 25px;
}

QComboBox:drop-down {
    border: none;
}

QComboBox QAbstractItemView {
    background-color: #313244;
    border: 1px solid #45475a;
    selection-background-color: #45475a;
}

/* 複選框 */
QCheckBox {
    spacing: 5px;
}

QCheckBox::indicator {
    width: 20px;
    height: 20px;
    border-radius: 4px;
    background-color: #313244;
}

QCheckBox::indicator:checked {
    background-color: #89b4fa;
    image: url(check.png); /* 如果有勾選圖標更好，這邊簡單用顏色區分 */
}

/* 按鈕樣式 */
QPushButton {
    background-color: #313244;
    color: #cdd6f4;
    border: none;
    border-radius: 8px;
    padding: 8px 16px;
    font-weight: bold;
    font-size: 14px;
}

QPushButton:hover {
    background-color: #45475a;
}

QPushButton:pressed {
    background-color: #585b70;
}

/* 主按鈕 (開始轉換) */
QPushButton#PrimaryButton {
    background-color: #89b4fa;
    color: #11111b;
    font-size: 16px;
    padding: 10px 24px;
}

QPushButton#PrimaryButton:hover {
    background-color: #74c7ec;
}

QPushButton#PrimaryButton:disabled {
    background-color: #45475a;
    color: #9399b2;
}

/* 拖放清單與日誌框 */
QListWidget, QTextEdit {
    background-color: #181825;
    border: 2px dashed #45475a;
    border-radius: 10px;
    padding: 10px;
    color: #cdd6f4;
    font-size: 13px;
}

QListWidget:focus, QTextEdit:focus {
    border: 2px solid #89b4fa;
}

QListWidget::item {
    padding: 5px;
    border-bottom: 1px solid #313244;
}

QListWidget::item:selected {
    background-color: #313244;
    border-radius: 4px;
}

/* 預覽視窗 */
QTextEdit#PreviewBox {
    background-color: #11111b;
    border: 1px solid #313244;
    font-family: Consolas, monospace;
}

/* 進度條 */
QProgressBar {
    background-color: #181825;
    border: none;
    border-radius: 5px;
    text-align: center;
    color: transparent;
    max-height: 10px;
}

QProgressBar::chunk {
    background-color: #89b4fa;
    border-radius: 5px;
}
"""


from .core import normalize_and_resolve_path


def resolve_url_or_path(item) -> str:
    """統一解析 QUrl 或字串路徑"""
    if isinstance(item, QUrl):
        if item.isLocalFile():
            path_str = item.toLocalFile()
        else:
            path_str = item.toString()
    else:
        path_str = str(item)
    return normalize_and_resolve_path(path_str)


class DropListWidget(QListWidget):
    filesDropped = Signal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setSelectionMode(QListWidget.ExtendedSelection)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls() or event.mimeData().hasText():
            event.accept()
            self.setStyleSheet("border: 2px dashed #a6e3a1;")
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        self.setStyleSheet("")

    def dropEvent(self, event):
        self.setStyleSheet("")
        paths = []

        if event.mimeData().hasUrls():
            event.setDropAction(Qt.CopyAction)
            event.accept()
            for url in event.mimeData().urls():
                resolved = resolve_url_or_path(url)
                if resolved:
                    paths.append(resolved)

        elif event.mimeData().hasText():
            event.setDropAction(Qt.CopyAction)
            event.accept()
            for line in event.mimeData().text().splitlines():
                line = line.strip()
                if line:
                    resolved = resolve_url_or_path(line)
                    if resolved:
                        paths.append(resolved)

        if paths:
            self.filesDropped.emit(paths)
        else:
            event.ignore()


class ConversionThread(QThread):
    log_signal = Signal(str)
    finished_signal = Signal(bool)

    def __init__(self, target_paths, options):
        super().__init__()
        self.target_paths = list(target_paths)
        self.options = dict(options)

    def run(self):
        from .core import convert_file, normalize_and_resolve_path

        mode = self.options.get("mode") or "s2twp"
        encoding = self.options.get("encoding") or "auto"
        replace = self.options.get("replace", False)
        suffix = self.options.get("suffix") or ".zh-TW"

        success_count = 0
        fail_count = 0

        for path_str in self.target_paths:
            resolved_str = normalize_and_resolve_path(path_str)
            p = Path(resolved_str)
            if not p.exists():
                self.log_signal.emit(f"✗ 找不到檔案或無法存取：{path_str}")
                fail_count += 1
                continue

            if p.is_file():
                if p.suffix.lower() in {".srt", ".ass"}:
                    try:
                        self.log_signal.emit(f"➤ 正在轉換：{p.name} ...")
                        result = convert_file(
                            p, mode=mode, suffix=suffix, encoding=encoding, replace_original=replace
                        )
                        self.log_signal.emit(f"✓ 轉換完成：{result.name}")
                        success_count += 1
                    except Exception as e:
                        self.log_signal.emit(f"✗ 錯誤 ({p.name})：{e}")
                        fail_count += 1
                else:
                    self.log_signal.emit(f"⚠️ 跳過不支援的格式：{p.name}")
            elif p.is_dir():
                sub_files = [f for f in p.iterdir() if f.is_file() and f.suffix.lower() in {".srt", ".ass"}]
                if not sub_files:
                    self.log_signal.emit(f"⚠️ 資料夾內無可轉換的字幕檔案：{p.name}")
                for child in sub_files:
                    if not replace and child.name.endswith(f"{suffix}{child.suffix}"):
                        continue
                    try:
                        self.log_signal.emit(f"➤ 正在轉換：{child.name} ...")
                        result = convert_file(
                            child, mode=mode, suffix=suffix, encoding=encoding, replace_original=replace
                        )
                        self.log_signal.emit(f"✓ 轉換完成：{result.name}")
                        success_count += 1
                    except Exception as e:
                        self.log_signal.emit(f"✗ 錯誤 ({child.name})：{e}")
                        fail_count += 1

        if fail_count == 0 and success_count > 0:
            self.log_signal.emit(f"\n🎉 轉換完成！共順利處理 {success_count} 個檔案。")
            self.finished_signal.emit(True)
        elif success_count > 0:
            self.log_signal.emit(f"\n⚠️ 處理結束：{success_count} 個成功，{fail_count} 個失敗。")
            self.finished_signal.emit(True)
        else:
            self.log_signal.emit(f"\n✗ 轉換未完成或未處理任何有效檔案。")
            self.finished_signal.emit(False)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Subtitle S2T | 智能簡繁字幕轉換")
        self.resize(850, 650)
        self.setMinimumSize(800, 550)

        icon_path = Path(__file__).parent / "assets" / "icon.png"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        # 載入本機設定紀錄
        self.settings = QSettings("S2T_Project", "SubtitleConverter")

        self.setStyleSheet(MODERN_STYLE)
        self.target_paths = []
        self.init_ui()
        self.load_settings()

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(25, 25, 25, 25)
        main_layout.setSpacing(20)

        # ==========================================
        # 左欄：列表、日誌與執行按鈕
        # ==========================================
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 0, 0)

        # Header
        header_layout = QVBoxLayout()
        header_layout.setSpacing(5)

        title_label = QLabel("Subtitle S2T")
        title_label.setObjectName("HeaderTitle")
        header_layout.addWidget(title_label)

        subtitle_label = QLabel("保留時間軸與標記，支援整批資料夾拖放。")
        subtitle_label.setObjectName("HeaderSubtitle")
        header_layout.addWidget(subtitle_label)
        left_layout.addLayout(header_layout)

        # 待處理清單區
        list_header = QHBoxLayout()
        list_header.addWidget(QLabel("待處理清單 (拖放檔案至此):"))
        list_header.addStretch()

        self.btn_clear = QPushButton("全部清空")
        self.btn_clear.setStyleSheet(
            "padding: 5px 10px; font-size: 12px; background-color: #f38ba8; color: #11111b;")
        self.btn_clear.clicked.connect(self.clear_list)
        list_header.addWidget(self.btn_clear)
        left_layout.addLayout(list_header)

        self.list_widget = DropListWidget()
        self.list_widget.filesDropped.connect(self.add_dropped_paths)
        self.list_widget.itemSelectionChanged.connect(
            self.preview_selected_item)
        left_layout.addWidget(self.list_widget, stretch=3)

        btn_layout = QHBoxLayout()
        self.btn_add_files = QPushButton("+ 加入檔案")
        self.btn_add_files.clicked.connect(self.add_files)
        btn_layout.addWidget(self.btn_add_files)

        self.btn_add_dir = QPushButton("+ 加入資料夾")
        self.btn_add_dir.clicked.connect(self.add_directory)
        btn_layout.addWidget(self.btn_add_dir)

        self.btn_add_network = QPushButton("🌐 輸入網路路徑")
        self.btn_add_network.setToolTip("輸入或貼上 SMB / 網路共用路徑 (例如 smb://192.168.1.100/share 或 \\\\server\\share)")
        self.btn_add_network.clicked.connect(self.add_network_path)
        btn_layout.addWidget(self.btn_add_network)

        btn_layout.addStretch()
        left_layout.addLayout(btn_layout)

        # 日誌區
        left_layout.addWidget(QLabel("執行日誌:"))
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setPlaceholderText("準備就緒。將在這裡顯示轉換結果...")
        self.log_text.setFixedHeight(100)
        self.log_text.setStyleSheet(
            "border: none; background-color: #11111b; color: #a6adc8; border-radius: 8px;")
        left_layout.addWidget(self.log_text)

        # 執行列
        bottom_layout = QHBoxLayout()
        bottom_layout.setContentsMargins(0, 10, 0, 0)
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setVisible(False)
        self.progress.setFixedHeight(4)
        bottom_layout.addWidget(self.progress)

        self.btn_run = QPushButton("⚡ 開始轉換")
        self.btn_run.setObjectName("PrimaryButton")
        self.btn_run.setCursor(Qt.PointingHandCursor)
        self.btn_run.clicked.connect(self.run_conversion)
        bottom_layout.addWidget(self.btn_run)
        left_layout.addLayout(bottom_layout)

        main_layout.addWidget(left_panel, stretch=6)

        # ==========================================
        # 右欄：控制面板與預覽
        # ==========================================
        right_panel = QFrame()
        right_panel.setObjectName("PanelFrame")
        right_panel.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(20, 20, 20, 20)
        right_layout.setSpacing(15)

        # 控制面板標題
        settings_title = QLabel("⚙️ 轉換設定")
        settings_title.setStyleSheet(
            "font-size: 16px; font-weight: bold; color: #b4befe;")
        right_layout.addWidget(settings_title)

        form_layout = QFormLayout()
        form_layout.setSpacing(12)

        # 轉換模式
        self.combo_mode = QComboBox()
        self.combo_mode.addItem("簡轉繁 (台灣用語 s2twp)", "s2twp")
        self.combo_mode.addItem("簡轉繁 (標準 s2tw)", "s2tw")
        self.combo_mode.addItem("簡轉繁 (傳統 s2t)", "s2t")
        self.combo_mode.addItem("繁轉簡 (t2s)", "t2s")
        self.combo_mode.currentIndexChanged.connect(self.save_settings)
        form_layout.addRow("轉換模式:", self.combo_mode)

        # 強制編碼
        self.combo_encoding = QComboBox()
        self.combo_encoding.addItems(
            ["自動偵測 (auto)", "utf-8", "utf-8-sig", "gb18030", "big5", "shift_jis"])
        self.combo_encoding.currentIndexChanged.connect(self.save_settings)
        form_layout.addRow("來源編碼:", self.combo_encoding)

        # 覆寫選項
        self.check_replace = QCheckBox("直接覆寫原檔案 (不產生新檔案)")
        self.check_replace.stateChanged.connect(self.toggle_suffix_input)
        self.check_replace.stateChanged.connect(self.save_settings)
        form_layout.addRow("", self.check_replace)

        # 自訂後綴
        self.input_suffix = QLineEdit()
        self.input_suffix.setText(".zh-TW")
        self.input_suffix.textChanged.connect(self.save_settings)
        form_layout.addRow("輸出增加後綴:", self.input_suffix)

        right_layout.addLayout(form_layout)

        # 分隔線
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setStyleSheet("background-color: #313244;")
        right_layout.addWidget(line)

        # 即時預覽區
        preview_title = QLabel("👀 內容預覽 (前 5 行)")
        preview_title.setStyleSheet(
            "font-size: 14px; font-weight: bold; color: #a6e3a1;")
        right_layout.addWidget(preview_title)

        self.preview_box = QTextEdit()
        self.preview_box.setObjectName("PreviewBox")
        self.preview_box.setReadOnly(True)
        self.preview_box.setLineWrapMode(QTextEdit.NoWrap)
        self.preview_box.setPlaceholderText("在左側點選以預覽文字...")
        right_layout.addWidget(self.preview_box)

        main_layout.addWidget(right_panel, stretch=4)

    def load_settings(self):
        """讀取上次儲存的本機設定"""
        mode = self.settings.value("mode", 0, type=int)
        encoding = self.settings.value("encoding", 0, type=int)
        replace = self.settings.value("replace", False, type=bool)
        suffix = self.settings.value("suffix", ".zh-TW", type=str)

        self.combo_mode.setCurrentIndex(mode)
        self.combo_encoding.setCurrentIndex(encoding)
        self.check_replace.setChecked(replace)
        self.input_suffix.setText(suffix)
        self.toggle_suffix_input()

    def save_settings(self):
        """設定異動時寫入磁碟保存"""
        self.settings.setValue("mode", self.combo_mode.currentIndex())
        self.settings.setValue("encoding", self.combo_encoding.currentIndex())
        self.settings.setValue("replace", self.check_replace.isChecked())
        self.settings.setValue("suffix", self.input_suffix.text())

    def toggle_suffix_input(self):
        state = not self.check_replace.isChecked()
        self.input_suffix.setEnabled(state)
        if not state:
            self.input_suffix.setStyleSheet(
                "background-color: #1e1e2e; color: #6c7086;")
        else:
            self.input_suffix.setStyleSheet("")

    def preview_selected_item(self):
        items = self.list_widget.selectedItems()
        if not items:
            self.preview_box.clear()
            return

        # 取得選中列的原始路徑
        idx = self.list_widget.row(items[0])
        if idx >= len(self.target_paths):
            return

        target = Path(self.target_paths[idx])

        if target.is_dir():
            self.preview_box.setPlainText("這是一個資料夾，無法預覽內容。")
            return

        if not target.exists() or target.suffix.lower() not in [".ass", ".srt"]:
            self.preview_box.setPlainText("無法預覽此檔案。")
            return

        # 試著讀取前面幾行
        try:
            # 呼叫 core 中的 fallback 讀取函數
            from .core import read_text_with_fallback
            enc_str = self.combo_encoding.currentText().split(" ")[
                0].replace("自動偵測", "auto")
            content = read_text_with_fallback(target, force_encoding=enc_str)

            lines = content.splitlines()
            preview_text = "\n".join(lines[:8])
            self.preview_box.setPlainText(preview_text)

        except Exception as e:
            self.preview_box.setPlainText(f"預覽錯誤:\n{str(e)}")

    def configure_file_dialog(self, dlg: QFileDialog):
        """設定檔案對話框支援網路路徑與自動掛載目錄"""
        try:
            dlg.setSupportedSchemes(["file", "smb"])
        except Exception:
            pass

        sidebar_urls = dlg.sidebarUrls()
        uid = os.getuid() if hasattr(os, "getuid") else 1000

        # 1. 自動加入 KDE Plasma KIO-FUSE SMB 掛載目錄
        for kio_smb in glob.glob(f"/run/user/{uid}/kio-fuse*/smb/*"):
            if os.path.exists(kio_smb):
                u = QUrl.fromLocalFile(kio_smb)
                if u not in sidebar_urls:
                    sidebar_urls.append(u)
        for kio in glob.glob(f"/run/user/{uid}/kio-fuse*/smb"):
            if os.path.exists(kio):
                u = QUrl.fromLocalFile(kio)
                if u not in sidebar_urls:
                    sidebar_urls.append(u)

        # 2. 自動加入 GNOME GVFS SMB 掛載目錄
        gvfs_dir = f"/run/user/{uid}/gvfs"
        if os.path.exists(gvfs_dir):
            for gvfs_mount in glob.glob(f"{gvfs_dir}/*"):
                if os.path.exists(gvfs_mount):
                    u = QUrl.fromLocalFile(gvfs_mount)
                    if u not in sidebar_urls:
                        sidebar_urls.append(u)

        # 3. 常見本機掛載目錄
        for mnt in ["/mnt", "/media"]:
            if os.path.exists(mnt):
                u = QUrl.fromLocalFile(mnt)
                if u not in sidebar_urls:
                    sidebar_urls.append(u)

        try:
            dlg.setSidebarUrls(sidebar_urls)
        except Exception:
            pass

    def process_and_add_path(self, p):
        resolved = normalize_and_resolve_path(str(p))
        path_obj = Path(resolved)

        if not path_obj.exists():
            self.log(f"⚠️ 無法存取或找不到路徑：{p}")
            return
        if resolved in self.target_paths:
            return

        self.target_paths.append(resolved)
        if path_obj.is_dir():
            display_text = f"📁 {path_obj.name}/  ({resolved})"
        else:
            display_text = f"📄 {path_obj.name}"

        self.list_widget.addItem(display_text)

        # 自動選擇最新加入的一筆，以觸發預覽更新
        new_item = self.list_widget.item(self.list_widget.count() - 1)
        self.list_widget.setCurrentItem(new_item)

    def add_dropped_paths(self, paths):
        for p in paths:
            self.process_and_add_path(p)

    def add_files(self):
        dlg = QFileDialog(self, "選擇字幕檔")
        dlg.setFileMode(QFileDialog.ExistingFiles)
        dlg.setNameFilters(["Subtitle files (*.srt *.ass)", "All files (*.*)"])
        self.configure_file_dialog(dlg)
        if dlg.exec():
            for url in dlg.selectedUrls():
                resolved = resolve_url_or_path(url)
                if resolved:
                    self.process_and_add_path(resolved)

    def add_directory(self):
        dlg = QFileDialog(self, "選擇包含字幕的資料夾")
        dlg.setFileMode(QFileDialog.Directory)
        dlg.setOption(QFileDialog.ShowDirsOnly, True)
        self.configure_file_dialog(dlg)
        if dlg.exec():
            for url in dlg.selectedUrls():
                resolved = resolve_url_or_path(url)
                if resolved:
                    self.process_and_add_path(resolved)

    def add_network_path(self):
        text, ok = QInputDialog.getText(
            self,
            "加入網路路徑",
            "請輸入或貼上 SMB / 網路路徑：\n(支援格式：smb://server/share/路徑 或 \\\\server\\share\\路徑)",
            QLineEdit.Normal,
            ""
        )
        if ok and text.strip():
            resolved = normalize_and_resolve_path(text.strip())
            p = Path(resolved)
            if not p.exists():
                QMessageBox.warning(
                    self,
                    "路徑無法存取",
                    f"無法開啟該網路路徑：\n{text.strip()}\n\n"
                    f"解析路徑：\n{resolved}\n\n"
                    "提示：請確認該網路共用（SMB）已在檔案總管 (Dolphin/Nautilus) 中開啟或連線。"
                )
                return
            self.process_and_add_path(resolved)

    def clear_list(self):
        self.target_paths.clear()
        self.list_widget.clear()
        self.log_text.clear()
        self.preview_box.clear()

    def log(self, message):
        self.log_text.append(message)
        scrollbar = self.log_text.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def set_ui_enabled(self, enabled):
        self.btn_run.setEnabled(enabled)
        self.btn_add_files.setEnabled(enabled)
        self.btn_add_dir.setEnabled(enabled)
        self.btn_add_network.setEnabled(enabled)
        self.btn_clear.setEnabled(enabled)
        self.list_widget.setAcceptDrops(enabled)
        self.combo_mode.setEnabled(enabled)
        self.combo_encoding.setEnabled(enabled)
        self.check_replace.setEnabled(enabled)
        self.input_suffix.setEnabled(
            enabled if not self.check_replace.isChecked() else False)

    def run_conversion(self):
        if not self.target_paths:
            QMessageBox.warning(self, "提示", "請先拖放檔案或點擊加入，才能進行轉換喔！")
            return

        self.set_ui_enabled(False)
        self.progress.setVisible(True)
        self.log_text.clear()
        self.log("➤ 正在套用設定並啟動轉換...")

        options = {
            "mode": self.combo_mode.itemData(self.combo_mode.currentIndex()),
            "encoding": self.combo_encoding.currentText().split(" ")[0].replace("自動偵測", "auto"),
            "replace": self.check_replace.isChecked(),
            "suffix": self.input_suffix.text()
        }

        self.thread = ConversionThread(self.target_paths, options)
        self.thread.log_signal.connect(self.log)
        self.thread.finished_signal.connect(self.on_conversion_finished)
        self.thread.start()

    def on_conversion_finished(self, success):
        self.progress.setVisible(False)
        self.set_ui_enabled(True)

        if success:
            QMessageBox.information(
                self, "處理完成",
                "🎉 轉換作業已順利結束！\n產生的檔案已經保存在目標目錄中。"
            )
        else:
            QMessageBox.warning(
                self, "轉換未完成",
                "⚠️ 轉換過程中發生錯誤或未成功處理檔案，請查看下方日誌以獲取詳細資訊。"
            )


def main():
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "officeworktools.subtitle_s2t.gui.1.0"
            )
        except Exception:
            pass

    app = QApplication(sys.argv)
    icon_path = Path(__file__).parent / "assets" / "icon.png"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    window = MainWindow()

    # 若啟動時帶入檔案參數 (例如從檔案總管拖曳到捷徑、右鍵開啟或命令列指定)
    if len(sys.argv) > 1:
        for arg in sys.argv[1:]:
            window.process_and_add_path(arg)

    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
