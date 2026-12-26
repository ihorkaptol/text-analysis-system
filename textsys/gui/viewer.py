import os
import tkinter as tk

from PIL import Image, ImageTk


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
        self.photo = ImageTk.PhotoImage(self.image.resize(size, Image.BILINEAR), master=self.window)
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
