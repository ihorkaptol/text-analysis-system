import csv
import json
import os
import queue
import threading
import sv_ttk
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageTk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from gui_worker import run_parallel
from run_experiments import load_paths, measure

COLUMNS = ("file", "status", "words", "language", "confidence", "time")
HEADINGS = ("Файл", "Статус", "Слів", "Мова", "Впевн., %", "Час, с")
COLORS = {
    "light": {"bg": "#fafafa", "fg": "#1c1c1c", "border": "#d0d0d0", "line": "#1f6f5c", "grid": "#c8c8c8",
              "field": "#ffffff"},
    "dark": {"bg": "#1c1c1c", "fg": "#e6e6e6", "border": "#3a3a3a", "line": "#4cc2a0", "grid": "#4a4a4a",
             "field": "#2b2b2b"},
}


class ImageViewer:
    def __init__(self, parent, path, bg):
        self.image = Image.open(path)
        self.image.load()
        self.window = tk.Toplevel(parent)
        self.window.title(os.path.basename(path))
        self.window.geometry("900x700")
        self.max_scale = min(4.0, 6000 / max(self.image.size))
        self.scale = 1.0
        self.photo = None
        self.item = None
        self.canvas = tk.Canvas(self.window, bg=bg, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<MouseWheel>", self.on_wheel)
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<Double-Button-1>", self.fit)
        self.window.after(50, self.fit)

    def fit(self, event=None):
        w, h = self.canvas.winfo_width(), self.canvas.winfo_height()
        self.scale = min(w / self.image.width, h / self.image.height, 1.0)
        self.render(w / 2, h / 2)

    def render(self, cx, cy):
        size = (max(1, int(self.image.width * self.scale)), max(1, int(self.image.height * self.scale)))
        self.photo = ImageTk.PhotoImage(self.image.resize(size, Image.BILINEAR))
        self.canvas.delete("all")
        self.item = self.canvas.create_image(cx, cy, image=self.photo)

    def on_wheel(self, event):
        factor = 1.25 if event.delta > 0 else 0.8
        new_scale = min(max(self.scale * factor, 0.1), self.max_scale)
        ratio = new_scale / self.scale
        x, y = self.canvas.coords(self.item)
        self.scale = new_scale
        self.render(event.x + (x - event.x) * ratio, event.y + (y - event.y) * ratio)

    def on_press(self, event):
        self.drag_x, self.drag_y = event.x, event.y

    def on_drag(self, event):
        self.canvas.move(self.item, event.x - self.drag_x, event.y - self.drag_y)
        self.drag_x, self.drag_y = event.x, event.y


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
        self.exp_f = None
        self.exp_n_values = [1, 2, 4, 8, 12, 16, 20]
        self._build_toolbar()
        self._build_table()
        self._build_details()
        self._build_experiment()
        icon_path = os.path.join(os.path.dirname(__file__), "assets", "icon.png")
        self.icon = tk.PhotoImage(file=icon_path)
        self.root.iconphoto(True, self.icon)
        sv_ttk.set_theme("light")
        self.root.after(50, self.apply_colors)
        self.notebook.bind("<<NotebookTabChanged>>", self.on_tab_changed)
        for spin in (self.workers_spin, self.repeats_spin):
            spin.bind("<<Increment>>", self.clear_spin_selection)
            spin.bind("<<Decrement>>", self.clear_spin_selection)
            spin.bind("<ButtonRelease-1>", self.on_spin_release)
        self.root.after(100, self.clear_tab_focus)

    def _build_toolbar(self):
        bar = ttk.Frame(self.process_tab, padding=8)
        bar.pack(fill="x")
        ttk.Button(bar, text="Обрати зображення", command=self.choose_files, takefocus=False).pack(side="left")
        self.files_label = ttk.Label(bar, text="Файлів: 0")
        self.files_label.pack(side="left", padx=10)
        ttk.Label(bar, text="Процесів:").pack(side="left")
        self.workers_var = tk.IntVar(value=min(4, os.cpu_count() or 1))
        self.workers_spin = ttk.Spinbox(bar, from_=1, to=os.cpu_count() or 1, textvariable=self.workers_var, width=4)
        self.workers_spin.pack(side="left", padx=(4, 10))
        self.start_button = ttk.Button(bar, text="Старт", command=self.start, takefocus=False)
        self.start_button.pack(side="left")
        ttk.Button(bar, text="Зберегти результат", command=self.save_result, takefocus=False).pack(side="left", padx=10)
        self.theme_button = ttk.Button(bar, text="Темна тема", command=self.toggle_theme, takefocus=False)
        self.theme_button.pack(side="right")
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
        search_bar = ttk.Frame(frame)
        search_bar.pack(fill="x", pady=(0, 6))
        ttk.Label(search_bar, text="Пошук у тексті:").pack(side="left")
        self.search_var = tk.StringVar()
        entry = ttk.Entry(search_bar, textvariable=self.search_var, width=30)
        entry.pack(side="left", padx=(4, 6))
        entry.bind("<Return>", self.search_text)
        ttk.Button(search_bar, text="Знайти", command=self.search_text, takefocus=False).pack(side="left")
        self.search_label = ttk.Label(search_bar, text="")
        self.search_label.pack(side="left", padx=10)
        content = ttk.Frame(frame)
        content.pack(fill="both", expand=True)
        self.details = tk.Text(content, width=1, height=6, wrap="word", relief="flat", borderwidth=0,
                               highlightthickness=1, padx=6, pady=6)
        self.details.pack(side="left", fill="both", expand=True)
        self.details.config(state="disabled")
        side = ttk.Frame(content)
        side.pack(side="right", fill="y", padx=(8, 0))
        self.preview_label = ttk.Label(side, text="Тут з'явиться\nзображення", anchor="center", width=40)
        self.preview_label.pack(fill="both", expand=True)
        self.preview_label.bind("<Double-Button-1>", self.open_viewer)
        ttk.Button(side, text="Збільшити", command=self.open_viewer, takefocus=False).pack(fill="x", pady=(6, 0))
        self.preview_photo = None
        self.details.tag_config("match", background="#ffe58a", foreground="#1c1c1c")
        self.summary_label = ttk.Label(self.process_tab, text="Виберіть зображення для обробки та натисніть Старт",
                                       padding=8)
        self.summary_label.pack(fill="x")

    def _build_experiment(self):
        bar = ttk.Frame(self.experiment_tab, padding=8)
        bar.pack(fill="x")
        ttk.Label(bar, text="Значення N:").pack(side="left")
        self.n_values_var = tk.StringVar(value="1, 2, 4, 8, 12, 16, 20")
        self.n_entry = ttk.Entry(bar, textvariable=self.n_values_var, width=24)
        self.n_entry.pack(side="left", padx=(4, 10))
        ttk.Label(bar, text="Повторів:").pack(side="left")
        self.repeats_var = tk.IntVar(value=3)
        self.repeats_spin = ttk.Spinbox(bar, from_=1, to=5, textvariable=self.repeats_var, width=4)
        self.repeats_spin.pack(side="left", padx=(4, 10))
        self.exp_button = ttk.Button(bar, text="Запустити", command=self.start_experiment, takefocus=False)
        self.exp_button.pack(side="left")
        self.save_csv_button = ttk.Button(bar, text="Зберегти CSV", command=self.save_experiment_csv,
                                          state="disabled", takefocus=False)
        self.save_csv_button.pack(side="left", padx=10)
        self.exp_progress = ttk.Progressbar(self.experiment_tab, mode="determinate")
        self.exp_progress.pack(fill="x", padx=8)

        body = ttk.Frame(self.experiment_tab, padding=8)
        body.pack(fill="both", expand=True)
        self.exp_tree = ttk.Treeview(body, columns=("n", "t", "s", "sa", "e"), show="headings")
        for col, heading in zip(("n", "t", "s", "sa", "e"), ("N", "T, с", "S", "SA", "E")):
            self.exp_tree.heading(col, text=heading)
            self.exp_tree.column(col, width=70, anchor="e")
        self.exp_tree.pack(side="left", fill="y")
        self.exp_tree.bind("<<TreeviewSelect>>", self.on_exp_select)

        self.figure = Figure(figsize=(5, 4), layout="constrained")
        self.ax = self.figure.add_subplot()
        self.canvas = FigureCanvasTkAgg(self.figure, master=body)
        self.canvas.get_tk_widget().pack(side="left", fill="both", expand=True, padx=(8, 0))
        self.canvas.mpl_connect("motion_notify_event", self.on_chart_hover)

        self.exp_label = ttk.Label(self.experiment_tab, padding=8,
                                   text="Набір: 48 зображень з data/dataset. Натисніть Запустити")
        self.exp_label.pack(fill="x")

    def toggle_theme(self):
        sv_ttk.toggle_theme()
        if sv_ttk.get_theme() == "dark":
            self.theme_button.config(text="Світла тема")
        else:
            self.theme_button.config(text="Темна тема")
        self.root.after(50, self.apply_colors)

    def on_tab_changed(self, event):
        self.root.after_idle(self.clear_tab_focus)

    def clear_tab_focus(self):
        for widget in (self.n_entry, self.workers_spin, self.repeats_spin):
            widget.selection_clear()
        self.root.focus_set()

    def clear_spin_selection(self, event):
        self.root.after_idle(event.widget.selection_clear)

    def on_spin_release(self, event):
        if "arrow" in event.widget.identify(event.x, event.y):
            self.root.after_idle(event.widget.selection_clear)

    def apply_colors(self):
        c = COLORS[sv_ttk.get_theme()]
        self.details.config(bg=c["field"], fg=c["fg"], insertbackground=c["fg"],
                            highlightbackground=c["border"], highlightcolor=c["line"])
        self.canvas.get_tk_widget().config(bg=c["bg"])
        self.draw_chart()

    def start_experiment(self):
        if self.running or self.exp_running:
            return
        try:
            n_values = [int(part) for part in self.n_values_var.get().split(",")]
            repeats = int(self.repeats_var.get())
        except (tk.TclError, ValueError):
            messagebox.showerror("Помилка", "N мають бути цілими числами через кому, наприклад 1, 2, 4")
            return
        n_values = sorted(set(n_values))
        if n_values[0] != 1:
            messagebox.showerror("Помилка", "Список має містити N = 1: від нього рахується прискорення")
            return
        try:
            paths = load_paths()
        except FileNotFoundError:
            messagebox.showerror("Немає набору", "Спершу згенеруйте набір: python generate_dataset.py")
            return
        self.exp_running = True
        self.exp_button.config(state="disabled")
        self.save_csv_button.config(state="disabled")
        self.start_button.config(state="disabled")
        self.exp_rows = []
        self.exp_f = None
        self.exp_n_values = n_values
        self.exp_tree.delete(*self.exp_tree.get_children())
        self.exp_progress.config(maximum=len(n_values) * repeats, value=0)
        self.exp_label.config(text=f"Експеримент: {len(paths)} зображень, N = {n_values}, {repeats} прогони...")
        thread = threading.Thread(target=self._experiment_work, args=(paths, n_values, repeats), daemon=True)
        thread.start()
        self.root.after(100, self._poll)

    def _experiment_work(self, paths, n_values, repeats):
        try:
            for n in n_values:
                times = []
                for k in range(repeats):
                    total, ok = measure(paths, n)
                    times.append(total)
                    self.queue.put(("exp_step", (n, k + 1, total)))
                self.queue.put(("exp_row", (n, sum(times) / len(times))))
            self.queue.put(("exp_done", None))
        except Exception as e:
            self.queue.put(("exp_failed", f"{type(e).__name__}: {e}"))

    def save_experiment_csv(self):
        path = filedialog.asksaveasfilename(
            title="Зберегти результати експерименту",
            defaultextension=".csv",
            initialfile="experiment.csv",
            filetypes=[("CSV", "*.csv")],
        )
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(self.exp_rows[0]))
            writer.writeheader()
            writer.writerows(self.exp_rows)
        self.exp_label.config(text=f"Збережено: {path}")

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
            elif kind == "exp_step":
                self.handle_exp_step(*payload)
            elif kind == "exp_row":
                self.handle_exp_row(*payload)
            elif kind == "exp_done":
                self.handle_exp_done()
            elif kind == "exp_failed":
                self.handle_exp_failed(payload)
        if self.running or self.exp_running:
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

    def handle_exp_step(self, n, run, total):
        self.exp_progress.config(value=self.exp_progress["value"] + 1)
        self.exp_label.config(text=f"N = {n}, прогін {run}: {total:.2f} с")

    def handle_exp_row(self, n, t):
        t1 = self.exp_rows[0]["T"] if self.exp_rows else t
        s = t1 / t
        e = s / n
        if self.exp_f is None and n > 1:
            self.exp_f = max(0.0, (n / s - 1) / (n - 1))
        if self.exp_f is None:
            sa = 1.0
        else:
            sa = 1 / (self.exp_f + (1 - self.exp_f) / n)
        self.exp_rows.append({"N": n, "T": t, "S": s, "SA": sa, "E": e})
        self.exp_tree.insert("", "end", iid=str(n), values=(n, f"{t:.2f}", f"{s:.2f}", f"{sa:.2f}", f"{e:.2f}"))
        self.draw_chart()

    def handle_exp_done(self):
        self.exp_running = False
        self.exp_button.config(state="normal")
        self.save_csv_button.config(state="normal")
        self.start_button.config(state="normal")
        best = max(self.exp_rows, key=lambda r: r["S"])
        self.exp_label.config(text=f"Готово. Найбільше прискорення S = {best['S']:.2f} при N = {best['N']}")

    def handle_exp_failed(self, message):
        self.exp_running = False
        self.exp_button.config(state="normal")
        self.start_button.config(state="normal")
        self.exp_label.config(text="Помилка: " + message)
        messagebox.showerror("Помилка експерименту", message)

    def draw_chart(self):
        c = COLORS[sv_ttk.get_theme()]
        ns = [r["N"] for r in self.exp_rows]
        ss = [r["S"] for r in self.exp_rows]
        sas = [r["SA"] for r in self.exp_rows]
        self.ax.clear()
        self.figure.set_facecolor(c["bg"])
        self.ax.set_facecolor(c["bg"])
        self.ax.plot(ns, ns, "--", color="#9aa5a1", label="ідеал S = N")
        self.ax.plot(ns, ss, "o-", color=c["line"], label="виміряно")
        self.ax.plot(ns, sas, ":", color="#d08a2e", label="Амдал")
        self.ax.set_xlabel("N, процесів", color=c["fg"])
        self.ax.set_ylabel("Прискорення S", color=c["fg"])
        n_max = max(self.exp_n_values)
        self.ax.set_xticks(self.exp_n_values)
        self.ax.set_xlim(0, n_max + 1)
        self.ax.set_ylim(0, n_max + 1)
        self.ax.tick_params(colors=c["fg"])
        for spine in self.ax.spines.values():
            spine.set_color(c["grid"])
        self.ax.grid(color=c["grid"], alpha=0.5)
        self.ax.legend(loc="upper left", facecolor=c["bg"], edgecolor=c["grid"], labelcolor=c["fg"])
        self.hover_point, = self.ax.plot([], [], "o", markersize=12, markerfacecolor="none",
                                         markeredgecolor=c["line"], markeredgewidth=2)
        self.tooltip = self.ax.annotate(
            "", xy=(0, 0), xytext=(14, 14), textcoords="offset points", zorder=10,
            multialignment="left", color=c["fg"],
            bbox=dict(boxstyle="round", fc=c["field"], ec=c["line"]))
        self.tooltip.set_visible(False)
        self.tooltip.set_in_layout(False)
        self.hover_n = None
        self.canvas.draw()

    def pixel_distance(self, row, event):
        x, y = self.ax.transData.transform((row["N"], row["S"]))
        return ((x - event.x) ** 2 + (y - event.y) ** 2) ** 0.5

    def find_exp_row(self, n):
        return next(r for r in self.exp_rows if r["N"] == n)

    def on_exp_select(self, event):
        selected = self.exp_tree.selection()
        if selected:
            self.show_point(self.find_exp_row(int(selected[0])))

    def on_chart_hover(self, event):
        if event.inaxes != self.ax or not self.exp_rows:
            self.hide_tooltip()
            return
        nearest = min(self.exp_rows, key=lambda r: self.pixel_distance(r, event))
        if self.pixel_distance(nearest, event) > 20:
            self.hide_tooltip()
            return
        self.show_point(nearest)

    def show_point(self, row):
        if self.hover_n == row["N"]:
            return
        self.hover_n = row["N"]
        right = row["N"] > max(self.exp_n_values) / 2
        top = row["S"] > self.ax.get_ylim()[1] * 0.75
        self.tooltip.xy = (row["N"], row["S"])
        self.tooltip.xyann = (-14 if right else 14, -14 if top else 14)
        self.tooltip.set_ha("right" if right else "left")
        self.tooltip.set_va("top" if top else "bottom")
        self.tooltip.set_text(f"N = {row['N']}\nS = {row['S']:.2f}\n"
                              f"S_A = {row['SA']:.2f}\n"
                              f"T = {row['T']:.2f} с\nE = {row['E']:.2f}")
        self.tooltip.set_visible(True)
        self.hover_point.set_data([row["N"]], [row["S"]])
        self.hover_point.set_visible(True)
        self.canvas.draw_idle()

    def hide_tooltip(self):
        selected = self.exp_tree.selection()
        if selected:
            self.show_point(self.find_exp_row(int(selected[0])))
            return
        self.hover_n = None
        if self.tooltip.get_visible():
            self.tooltip.set_visible(False)
            self.hover_point.set_visible(False)
            self.canvas.draw_idle()

    def set_details(self, text):
        self.details.config(state="normal")
        self.details.delete("1.0", "end")
        self.details.insert("end", text)
        self.details.config(state="disabled")

    def on_select(self, event):
        selected = self.tree.selection()
        if not selected:
            return
        row = self.rows.get(selected[0])
        self.show_preview(selected[0])
        if row is None:
            self.set_details("Цю заявку ще не оброблено.")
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
        self.set_details("\n".join(lines))
        self.search_text()

    def save_result(self):
        selected = self.tree.selection()
        row = self.rows.get(selected[0]) if selected else None
        if row is None:
            messagebox.showwarning("Немає результату", "Виберіть у таблиці оброблене зображення")
            return
        stem = os.path.splitext(row["file"])[0]
        path = filedialog.asksaveasfilename(
            title="Зберегти результат",
            initialfile=f"{stem}.txt",
            defaultextension=".txt",
            filetypes=[("Текст", "*.txt"), ("JSON", "*.json")],
        )
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            if path.lower().endswith(".json"):
                json.dump(row, f, ensure_ascii=False, indent=2)
            else:
                f.write(self.details.get("1.0", "end"))
        self.summary_label.config(text=f"Збережено: {path}")

    def search_text(self, event=None):
        self.details.tag_remove("match", "1.0", "end")  # clear old highlights
        word = self.search_var.get().strip()
        if not word:
            self.search_label.config(text="")
            return
        count = 0
        start = "1.0"
        while True:
            pos = self.details.search(word, start, stopindex="end", nocase=True)
            if not pos:
                break
            end = f"{pos}+{len(word)}c"
            self.details.tag_add("match", pos, end)
            count += 1
            start = end
        self.search_label.config(text=f"Знайдено: {count}")
        if count:
            self.details.see(self.details.tag_ranges("match")[0])

    def show_preview(self, path):
        try:
            image = Image.open(path)
            image.thumbnail((300, 220))
        except OSError:
            self.preview_photo = None
            self.preview_label.config(image="", text="Зображення\nне відкривається")
            return
        self.preview_photo = ImageTk.PhotoImage(image)
        self.preview_label.config(image=self.preview_photo, text="")

    def open_viewer(self, event=None):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Немає зображення", "Виберіть зображення в таблиці")
            return
        try:
            ImageViewer(self.root, selected[0], COLORS[sv_ttk.get_theme()]["bg"])
        except OSError:
            messagebox.showerror("Помилка", "Зображення не відкривається")


if __name__ == "__main__":
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("khnure.textsys.gui")
    except (ImportError, AttributeError):
        pass
    root = tk.Tk()
    app = App(root)
    root.mainloop()
