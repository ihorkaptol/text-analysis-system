import os
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from gui_worker import run_parallel

COLUMNS = ("file", "status", "words", "language", "confidence", "time")
HEADINGS = ("Файл", "Статус", "Слів", "Мова", "Впевн., %", "Час, с")


class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Аналіз друкованого тексту")
        self.root.geometry("980x700")
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True)
        self.process_tab = ttk.Frame(self.notebook)
        self.experiment_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.process_tab, text="Обробка")
        self.notebook.add(self.experiment_tab, text="Експеримент")
        self.paths = []
        self.rows = {}
        self.queue = queue.Queue()
        self.running = False
        self.exp_running = False
        self.exp_rows = []
        self._build_toolbar()
        self._build_table()
        self._build_details()
        self._build_experiment()

    def _build_toolbar(self):
        bar = ttk.Frame(self.process_tab, padding=8)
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
        self.progress = ttk.Progressbar(self.process_tab, mode="determinate")
        self.progress.pack(fill="x", padx=8)

    def _build_table(self):
        frame = ttk.Frame(self.process_tab, padding=8)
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
        frame = ttk.Frame(self.process_tab, padding=8)
        frame.pack(fill="both", expand=True)
        self.details = tk.Text(frame, width=1, height=6, wrap="word", relief="solid", borderwidth=1)
        self.details.pack(fill="both", expand=True)
        self.summary_label = ttk.Label(self.process_tab, text="Виберіть зображення для обробки та натисніть Старт",
                                       padding=8)
        self.summary_label.pack(fill="x")

    def _build_experiment(self):
        bar = ttk.Frame(self.experiment_tab, padding=8)
        bar.pack(fill="x")
        ttk.Label(bar, text="Значення N:").pack(side="left")
        self.n_values_var = tk.StringVar(value="1, 2, 4, 8, 12, 16, 20")
        ttk.Entry(bar, textvariable=self.n_values_var, width=24).pack(side="left", padx=(4, 10))
        ttk.Label(bar, text="Повторів:").pack(side="left")
        self.repeats_var = tk.IntVar(value=3)
        ttk.Spinbox(bar, from_=1, to=5, textvariable=self.repeats_var, width=4).pack(side="left", padx=(4, 10))
        self.exp_button = ttk.Button(bar, text="Запустити", command=self.start_experiment)
        self.exp_button.pack(side="left")
        self.save_csv_button = ttk.Button(bar, text="Зберегти CSV", command=self.save_experiment_csv,
                                          state="disabled")
        self.save_csv_button.pack(side="left", padx=10)
        self.exp_progress = ttk.Progressbar(self.experiment_tab, mode="determinate")
        self.exp_progress.pack(fill="x", padx=8)

        body = ttk.Frame(self.experiment_tab, padding=8)
        body.pack(fill="both", expand=True)
        self.exp_tree = ttk.Treeview(body, columns=("n", "t", "s", "e"), show="headings")
        for col, heading in zip(("n", "t", "s", "e"), ("N", "T, с", "S", "E")):
            self.exp_tree.heading(col, text=heading)
            self.exp_tree.column(col, width=70, anchor="e")
        self.exp_tree.pack(side="left", fill="y")

        self.figure = Figure(figsize=(5, 4), layout="constrained")
        self.ax = self.figure.add_subplot()
        self.canvas = FigureCanvasTkAgg(self.figure, master=body)
        self.canvas.get_tk_widget().pack(side="left", fill="both", expand=True, padx=(8, 0))

        self.exp_label = ttk.Label(self.experiment_tab, padding=8,
                                   text="Набір: 48 зображень з data/dataset. Натисніть Запустити")
        self.exp_label.pack(fill="x")

    def start_experiment(self):
        print("experiment", self.n_values_var.get(), self.repeats_var.get())

    def save_experiment_csv(self):
        print("save csv")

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
        if self.running:
            return
        if not self.paths:
            messagebox.showwarning("Немає файлів", "Спершу оберіть зображення")
            return
        try:
            n_workers = int(self.workers_var.get())
        except (tk.TclError, ValueError):
            messagebox.showerror("Помилка", "Кількість процесів має бути цілим числом")
            return
        self.running = True
        self.start_button.config(state="disabled")
        self.rows.clear()
        self.progress.config(maximum=len(self.paths), value=0)
        for path in self.paths:
            self.tree.item(path, values=(os.path.basename(path), "у черзі", "", "", "", ""))
        self.summary_label.config(text=f"Обробка на {n_workers} процесах...")
        thread = threading.Thread(target=self._work, args=(list(self.paths), n_workers), daemon=True)
        thread.start()
        self.root.after(100, self._poll)

    def _work(self, paths, n_workers):
        try:
            total = run_parallel(paths, n_workers, on_result=lambda row: self.queue.put(("result", row)))
            self.queue.put(("done", (total, n_workers)))
        except Exception as e:
            self.queue.put(("failed", f"{type(e).__name__}: {e}"))

    def _poll(self):
        while True:
            try:
                kind, payload = self.queue.get_nowait()
            except queue.Empty:
                break
            if kind == "result":
                self.handle_result(payload)
            elif kind == "done":
                self.handle_done(*payload)
            elif kind == "failed":
                self.handle_failed(payload)
        if self.running:
            self.root.after(100, self._poll)

    def handle_failed(self, message):
        self.running = False
        self.start_button.config(state="normal")
        self.summary_label.config(text="Помилка: " + message)
        messagebox.showerror("Помилка обробки", message)

    def handle_result(self, row):
        self.rows[row["path"]] = row
        values = (row["file"], row["status"], row["words"], row["language"], row["confidence"],
                  f"{row['t_total']:.2f}")
        self.tree.item(row["path"], values=values)
        self.progress.config(value=len(self.rows))

    def handle_done(self, total, n_workers):
        self.running = False
        self.start_button.config(state="normal")
        n = len(self.rows)
        ok = len([r for r in self.rows.values() if r["status"] == "ok"])
        throughput = n / total if total else 0
        self.summary_label.config(
            text=f"Готово: {n} заявок ({ok} ok) на {n_workers} процесах за {total:.2f} с, "
                 f"пропускна здатність {throughput:.2f} заявок/с")

    def on_select(self, event):
        selected = self.tree.selection()
        if not selected:
            return
        row = self.rows.get(selected[0])
        self.details.delete("1.0", "end")
        if row is None:
            self.details.insert("end", "Цю заявку ще не оброблено.")
            return
        stats = row["stats"]
        lines = [f"Файл: {row['file']}   статус: {row['status']}   процес: {row['worker']}"]
        if row['error']:
            lines.append("Помилка: " + row["error"])
        if stats:
            lines.append(f"Слів: {stats['word_count']} (унікальних {stats['unique_word_count']}), "
                         f"речень: {stats['sentence_count']}, середня довжина слова: {stats['avg_word_length']}")
            lines.append("Найчастіші слова: " + ", ".join(f"{w} ({c})" for w, c in row['top_words']))
        lines.append("")
        lines.append(row['text'])
        self.details.insert("end", "\n".join(lines))


if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()
