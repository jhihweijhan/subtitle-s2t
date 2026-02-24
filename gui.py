#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import subprocess
import threading
import sys
import queue
from pathlib import Path


class SubtitleConverterApp(tk.Tk):
    def __init__(self):
        super().__init__()

        self.title("字幕簡轉繁工具 (S2T)")
        self.geometry("640x480")
        self.configure(padx=20, pady=20)
        self.minsize(500, 400)

        # 為了使 GUI 有現代感，使用 clam 主題
        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")

        self.target_paths = []

        self.create_widgets()
        self.msg_queue = queue.Queue()
        self.check_queue()

    def create_widgets(self):
        # 頂部說明
        lbl_title = ttk.Label(
            self, text="選擇字幕檔 (.srt, .ass) 或是包含字幕的資料夾進行轉換", font=("Helvetica", 14))
        lbl_title.pack(anchor="w", pady=(0, 15))

        # 按鈕區塊
        btn_frame = ttk.Frame(self)
        btn_frame.pack(fill="x", pady=(0, 10))

        btn_add_files = ttk.Button(
            btn_frame, text="加入檔案...", command=self.add_files)
        btn_add_files.pack(side="left", padx=(0, 10))

        btn_add_dir = ttk.Button(
            btn_frame, text="加入資料夾...", command=self.add_directory)
        btn_add_dir.pack(side="left", padx=(0, 10))

        btn_clear = ttk.Button(btn_frame, text="清空列表", command=self.clear_list)
        btn_clear.pack(side="left")

        # 列表框
        list_frame = ttk.LabelFrame(self, text="待處理清單")
        list_frame.pack(fill="both", expand=True, pady=(0, 10))

        self.listbox = tk.Listbox(
            list_frame, selectmode="extended", borderwidth=0, highlightthickness=0)
        self.listbox.pack(side="left", fill="both",
                          expand=True, padx=5, pady=5)

        scrollbar = ttk.Scrollbar(
            list_frame, orient="vertical", command=self.listbox.yview)
        scrollbar.pack(side="right", fill="y")
        self.listbox.config(yscrollcommand=scrollbar.set)

        # 狀態顯示
        self.log_text = tk.Text(self, height=6, state="disabled",
                                bg="#f0f0f0", borderwidth=0, font=("Consolas", 10))
        self.log_text.pack(fill="x", pady=(0, 10))

        # 執行區塊
        bottom_frame = ttk.Frame(self)
        bottom_frame.pack(fill="x")

        self.btn_run = ttk.Button(
            bottom_frame, text="開始轉換", command=self.run_conversion)
        self.btn_run.pack(side="right", ipadx=20)

        self.progress = ttk.Progressbar(bottom_frame, mode="indeterminate")

    def log(self, message: str):
        self.msg_queue.put(message)

    def check_queue(self):
        while not self.msg_queue.empty():
            msg = self.msg_queue.get()
            self.log_text.config(state="normal")
            self.log_text.insert(tk.END, msg + "\n")
            self.log_text.see(tk.END)
            self.log_text.config(state="disabled")
        self.after(100, self.check_queue)

    def add_files(self):
        filepaths = filedialog.askopenfilenames(
            title="選擇字幕檔",
            filetypes=[("Subtitle files", "*.srt *.ass"), ("All files", "*.*")]
        )
        for p in filepaths:
            if p not in self.target_paths:
                self.target_paths.append(p)
                self.listbox.insert(tk.END, p)

    def add_directory(self):
        dirpath = filedialog.askdirectory(title="選擇包含字幕的資料夾")
        if dirpath:
            if dirpath not in self.target_paths:
                self.target_paths.append(dirpath)
                self.listbox.insert(tk.END, f"[目錄] {dirpath}")

    def clear_list(self):
        self.target_paths.clear()
        self.listbox.delete(0, tk.END)

    def run_conversion(self):
        if not self.target_paths:
            messagebox.showwarning("警告", "請先加入檔案或資料夾！")
            return

        self.btn_run.config(state="disabled")
        self.progress.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.progress.start()
        self.log("===== 開始轉換 =====")

        # 啟動線程執行指令
        t = threading.Thread(target=self._conversion_thread, daemon=True)
        t.start()

    def _conversion_thread(self):
        # 呼叫外部 script
        script_path = Path(__file__).parent / "subtitle_s2t.py"

        # 決定如何呼叫 python (如果用 uv 啟動，使用 sys.executable 可以取得目前的 python)
        # 若需要依賴虛擬環境的 python，一般會用到 sys.executable。
        # 不過因為我們在同一個環境中，直接使用 sys.executable 呼叫 subtitle_s2t.py 應該是相容的。
        cmd = [sys.executable, str(script_path)] + self.target_paths

        # 若是透過 uv 執行且希望用 uv run 的形式，也可以寫死 ['uv', 'run' ...]，但用 sys.executable 相對可攜。
        try:
            # 建立 subprocess
            # startupinfo 用來避免 Windows 跳出 console 視窗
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

            # 即時讀取輸出
            for line in iter(process.stdout.readline, ""):
                if line:
                    self.log(line.strip())

            process.wait()

            if process.returncode == 0:
                self.log("===== 轉換成功結束 =====")
                self.msg_queue.put("DONE")
            else:
                self.log(f"===== 轉換發生錯誤 (Code: {process.returncode}) =====")
                self.msg_queue.put("ERROR")

        except Exception as e:
            self.log(f"執行錯誤: {e}")
            self.msg_queue.put("ERROR")

    def check_queue(self):
        # Override 檢查隊列，接收完成訊號
        while not self.msg_queue.empty():
            msg = self.msg_queue.get()
            if msg in ("DONE", "ERROR"):
                self.progress.stop()
                self.progress.pack_forget()
                self.btn_run.config(state="normal")
                if msg == "DONE":
                    messagebox.showinfo("完成", "轉換作業已完成！\n產生的檔案將會放置在原目錄下。")
            else:
                self.log_text.config(state="normal")
                self.log_text.insert(tk.END, msg + "\n")
                self.log_text.see(tk.END)
                self.log_text.config(state="disabled")
        self.after(100, self.check_queue)


if __name__ == "__main__":
    app = SubtitleConverterApp()
    app.mainloop()
