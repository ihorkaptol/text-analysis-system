import os
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from gui_worker import run_parallel

COLUMNS = ("file", "status", "words", "language", "confidence", "time")
HEADINGS = ("Файл", "Статус", "Слів", "Мова", "Впевн., %", "Час, с")


class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Аналіз друкованого тексту")
        self.root.geometry("980x640")
        self.paths = []
        self.rows = {}
        self.queue = queue.Queue()
        self.running = False
        self._build_toolbar()
        self._build_table()
        self._build_details()

    def _build_toolbar(self):
        bar = ttk.Frame(self.root, padding=8)
        bar.pack(fill="x")
        ttk.Button(bar, text="Обрати зображення", command=self.choose_files).pack(side="left")
        self.files_label = ttk.Label(bar, text="Файлів: 0")
        self.files_label.pack(side="left", padx=10)
        ttk.Label(bar, text="Процесів:").pack(side="left")
        self.workers_var = tk.IntVar(value=min(4, os.cpu_count() or 1))
        ttk.Spinbox(bar, from_=1, to=os.cpu_count() or 1, textvariable=self.workers_var,
                    width=4).pack(side="left", padx=(4, 10))
        self.start_button = ttk.Button(bar, text="Старт", command=self.start)
        self.start_button.pack(side="left")
        self.progress = ttk.Progressbar(self.root, mode="determinate")
        self.progress.pack(fill="x", padx=8)

    def _build_table(self):
        frame = ttk.Frame(self.root, padding=8)
        frame.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(frame, columns=COLUMNS, show="headings", height=10)
        for col, heading in zip(COLUMNS, HEADINGS):
            self.tree.heading(col, text=heading)
            self.tree.column(col, width=260 if col == "file" else 90, anchor="w")
        scroll = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

    def _build_details(self):
        frame = ttk.Frame(self.root, padding=8)
        frame.pack(fill="both", expand=True)
        self.details = tk.Text(frame, width=1, height=6, wrap="word", relief="solid", borderwidth=1)
        self.details.pack(fill="both", expand=True)
        self.summary_label = ttk.Label(self.root, text="Виберіть зображення для обробки та натисніть Старт", padding=8)
        self.summary_label.pack(fill="x")

    def choose_files(self):
        paths = filedialog.askopenfilenames(
            title="Оберіть зображення",
            filetypes=[("Зображення", "*.png *.jpg *.jpeg"), ("Усі файли", "*.*")],
        )
        if not paths:
            return
        self.paths = list(paths)
        self.files_label.config(text=f"Файлів: {len(paths)}")
        self.tree.delete(*self.tree.get_children())
        for path in paths:
            self.tree.insert("", "end", iid=path,
                             values=(os.path.basename(path), "у черзі", "", "", "", ""))

    def start(self):
        print("start", self.workers_var.get())

    def on_select(self, event):
        print(self.tree.selection())


if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()
