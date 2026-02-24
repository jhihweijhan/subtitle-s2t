#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import subprocess
from pathlib import Path

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QListWidget, QTextEdit, QFileDialog, QMessageBox,
    QProgressBar, QFrame, QSizePolicy
)
from PySide6.QtCore import QThread, Signal, Qt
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

/* 滾動條 */
QScrollBar:vertical {
    border: none;
    background: #181825;
    width: 10px;
    border-radius: 5px;
}

QScrollBar::handle:vertical {
    background: #45475a;
    min-height: 20px;
    border-radius: 5px;
}

QScrollBar::handle:vertical:hover {
    background: #585b70;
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


class DropListWidget(QListWidget):
    """自訂支援拖放的列表元件"""
    filesDropped = Signal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setSelectionMode(QListWidget.ExtendedSelection)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.accept()
            # 拖曳時改變邊框顏色以給予反饋
            self.setStyleSheet("border: 2px dashed #a6e3a1;")
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        # 恢復原本的樣式
        self.setStyleSheet("")

    def dropEvent(self, event):
        # 恢復原本的樣式
        self.setStyleSheet("")

        if event.mimeData().hasUrls():
            event.setDropAction(Qt.CopyAction)
            event.accept()
            paths = []
            for url in event.mimeData().urls():
                if url.isLocalFile():
                    paths.append(url.toLocalFile())
            if paths:
                self.filesDropped.emit(paths)
        else:
            event.ignore()


class ConversionThread(QThread):
    log_signal = Signal(str)
    finished_signal = Signal(bool)

    def __init__(self, target_paths):
        super().__init__()
        self.target_paths = target_paths

    def run(self):
        script_path = Path(__file__).parent / "subtitle_s2t.py"
        cmd = [sys.executable, str(script_path)] + self.target_paths

        try:
            startupinfo = None
            if sys.platform == "win32":
                startupinfo = subprocess.STARTUPINFO()
                startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW

            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                startupinfo=startupinfo
            )

            for line in iter(process.stdout.readline, ""):
                if line:
                    self.log_signal.emit(line.strip())

            process.wait()

            if process.returncode == 0:
                self.log_signal.emit("\n✓ 轉換程序已順利完結")
                self.finished_signal.emit(True)
            else:
                self.log_signal.emit(
                    f"\n✗ 轉換發生錯誤 (Code: {process.returncode})")
                self.finished_signal.emit(False)

        except Exception as e:
            self.log_signal.emit(f"執行錯誤: {e}")
            self.finished_signal.emit(False)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Subtitle S2T | 智能簡繁字幕轉換")
        self.resize(750, 550)
        self.setMinimumSize(600, 450)

        # 套用現代深色主題
        self.setStyleSheet(MODERN_STYLE)

        self.target_paths = []
        self.init_ui()

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(30, 30, 30, 30)
        main_layout.setSpacing(20)

        # ====== 頂部 Header ======
        header_layout = QVBoxLayout()
        header_layout.setSpacing(5)

        title_label = QLabel("Subtitle S2T Converter")
        title_label.setObjectName("HeaderTitle")
        header_layout.addWidget(title_label)

        subtitle_label = QLabel("保留時間軸與標記，完美體驗台灣慣用語的繁體字幕轉換。")
        subtitle_label.setObjectName("HeaderSubtitle")
        header_layout.addWidget(subtitle_label)

        main_layout.addLayout(header_layout)

        # ====== 拖放區列 ======
        list_layout = QVBoxLayout()
        list_layout.setSpacing(10)

        list_header_layout = QHBoxLayout()
        list_title = QLabel("待處理清單 (拖放檔案或資料夾至此):")
        list_title.setStyleSheet("font-weight: bold; color: #b4befe;")
        list_header_layout.addWidget(list_title)
        list_header_layout.addStretch()

        # 移除選定按鈕
        self.btn_remove = QPushButton("移除選取")
        self.btn_remove.setStyleSheet("padding: 5px 10px; font-size: 12px;")
        self.btn_remove.clicked.connect(self.remove_selected)
        list_header_layout.addWidget(self.btn_remove)

        # 清空按鈕
        self.btn_clear = QPushButton("全部清空")
        self.btn_clear.setStyleSheet(
            "padding: 5px 10px; font-size: 12px; background-color: #f38ba8; color: #11111b;")
        self.btn_clear.clicked.connect(self.clear_list)
        list_header_layout.addWidget(self.btn_clear)

        list_layout.addLayout(list_header_layout)

        # 拖放清單元件
        self.list_widget = DropListWidget()
        self.list_widget.filesDropped.connect(self.add_dropped_paths)
        list_layout.addWidget(self.list_widget)

        main_layout.addLayout(list_layout, stretch=3)

        # ====== 操作按鈕區 ======
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(15)

        self.btn_add_files = QPushButton("+ 加入檔案")
        self.btn_add_files.clicked.connect(self.add_files)
        btn_layout.addWidget(self.btn_add_files)

        self.btn_add_dir = QPushButton("+ 加入資料夾")
        self.btn_add_dir.clicked.connect(self.add_directory)
        btn_layout.addWidget(self.btn_add_dir)

        btn_layout.addStretch()

        main_layout.addLayout(btn_layout)

        # ====== 日誌區 ======
        log_title = QLabel("執行日誌:")
        log_title.setStyleSheet("font-weight: bold; color: #6c7086;")
        main_layout.addWidget(log_title)

        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setPlaceholderText("準備就緒。將在這裡顯示轉換結果...")
        self.log_text.setFixedHeight(110)
        self.log_text.setStyleSheet(
            "border: none; background-color: #11111b; color: #a6adc8; border-radius: 8px;")
        main_layout.addWidget(self.log_text)

        # ====== 底部控制列 ======
        bottom_layout = QHBoxLayout()
        bottom_layout.setContentsMargins(0, 10, 0, 0)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)  # 未知進度動畫
        self.progress.setVisible(False)
        self.progress.setFixedHeight(4)
        bottom_layout.addWidget(self.progress)

        self.btn_run = QPushButton("⚡ 開始轉換")
        self.btn_run.setObjectName("PrimaryButton")
        self.btn_run.setCursor(Qt.PointingHandCursor)
        self.btn_run.clicked.connect(self.run_conversion)
        bottom_layout.addWidget(self.btn_run)

        main_layout.addLayout(bottom_layout)

    def process_and_add_path(self, p):
        path_obj = Path(p)
        if not path_obj.exists():
            return

        # 避免重複添加
        if p in self.target_paths:
            return

        self.target_paths.append(p)

        # 根據是目錄還是檔案給予不同的標籤顯示
        if path_obj.is_dir():
            display_text = f"📁 {path_obj.name}/  ({path_obj})"
        else:
            display_text = f"📄 {path_obj.name}"

        self.list_widget.addItem(display_text)

    def add_dropped_paths(self, paths):
        for p in paths:
            self.process_and_add_path(p)

    def add_files(self):
        filepaths, _ = QFileDialog.getOpenFileNames(
            self,
            "選擇字幕檔",
            "",
            "Subtitle files (*.srt *.ass);;All files (*.*)"
        )
        for p in filepaths:
            self.process_and_add_path(p)

    def add_directory(self):
        dirpath = QFileDialog.getExistingDirectory(self, "選擇包含字幕的資料夾")
        if dirpath:
            self.process_and_add_path(dirpath)

    def remove_selected(self):
        selected_items = self.list_widget.selectedItems()
        if not selected_items:
            return

        for item in selected_items:
            row = self.list_widget.row(item)
            self.list_widget.takeItem(row)
            if row < len(self.target_paths):
                self.target_paths.pop(row)

    def clear_list(self):
        self.target_paths.clear()
        self.list_widget.clear()
        self.log_text.clear()

    def log(self, message):
        self.log_text.append(message)
        scrollbar = self.log_text.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def set_ui_enabled(self, enabled):
        self.btn_run.setEnabled(enabled)
        self.btn_add_files.setEnabled(enabled)
        self.btn_add_dir.setEnabled(enabled)
        self.btn_clear.setEnabled(enabled)
        self.btn_remove.setEnabled(enabled)
        self.list_widget.setAcceptDrops(enabled)

    def run_conversion(self):
        if not self.target_paths:
            QMessageBox.warning(self, "提示", "請先拖放檔案或點擊加入，才能進行轉換喔！")
            return

        self.set_ui_enabled(False)
        self.progress.setVisible(True)
        self.log_text.clear()
        self.log("➤ 正在啟動轉換程序...")

        self.thread = ConversionThread(self.target_paths)
        self.thread.log_signal.connect(self.log)
        self.thread.finished_signal.connect(self.on_conversion_finished)
        self.thread.start()

    def on_conversion_finished(self, success):
        self.progress.setVisible(False)
        self.set_ui_enabled(True)

        if success:
            QMessageBox.information(
                self,
                "處理完成",
                "🎉 轉換作業已順利結束！\n產生的繁體字幕檔已經保存在原本的目錄中。"
            )


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
