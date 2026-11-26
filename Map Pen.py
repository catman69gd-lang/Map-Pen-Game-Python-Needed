import math
import random
import tkinter as tk
from tkinter import colorchooser

W, H = 1100, 680

# map colours
OCEAN = "#a8dbe9"
GRID = "#8ec6d9"
EQUATOR = "#6aa8c2"
SHALLOW = "#c9ecf2"
LAND = ["#cfe6a5", "#e8dca8", "#b9d98f"]
COLORS = ["#222222", "#d62828", "#1d4ed8", "#16a34a", "#f59e0b", "#7c3aed", "#ffffff"]

# interface colours
BG = "#1f3a4d"        # toolbar / frame
PANEL = "#2c4f66"     # buttons
HOVER = "#3a6684"
TEXT = "#f3efe4"
MUTED = "#9db8c8"
ACCENT = "#f2b84b"    # selected / active
ACCENT_TEXT = "#1f2a33"

FONT = ("Segoe UI", 10)
FONT_BOLD = ("Segoe UI", 10, "bold")
FONT_TITLE = ("Georgia", 16, "bold italic")


class FlatButton(tk.Label):
    """A flat, padded button with hover and active states."""

    def __init__(self, parent, text, command, hint="", status=None, **kw):
        super().__init__(parent, text=text, font=FONT_BOLD, bg=PANEL, fg=TEXT,
                         padx=12, pady=6, cursor="hand2", **kw)
        self.command, self.hint, self.status = command, hint, status
        self.active = False
        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)
        self.bind("<Button-1>", lambda e: self.command())

    def _enter(self, _):
        if not self.active:
            self.config(bg=HOVER)
        if self.status and self.hint:
            self.status.hint(self.hint)

    def _leave(self, _):
        self.config(bg=ACCENT if self.active else PANEL)
        if self.status:
            self.status.hint(None)

    def set_active(self, on):
        self.active = on
        self.config(bg=ACCENT if on else PANEL, fg=ACCENT_TEXT if on else TEXT)


class Swatch(tk.Canvas):
    """Round colour swatch with a ring when selected."""

    def __init__(self, parent, color, command, hint="", status=None):
        super().__init__(parent, width=32, height=32, bg=BG,
                         highlightthickness=0, cursor="hand2")
        self.color, self.hint, self.status = color, hint, status
        self.ring = self.create_oval(2, 2, 30, 30, outline="", width=3)
        self.create_oval(7, 7, 25, 25, fill=color, outline="#6f8a9b")
        self.bind("<Button-1>", lambda e: command(color))
        self.bind("<Enter>", lambda e: status and status.hint(hint))
        self.bind("<Leave>", lambda e: status and status.hint(None))

    def select(self, on):
        self.itemconfig(self.ring, outline=ACCENT if on else "")


class StatusBar(tk.Label):
    def __init__(self, parent):
        super().__init__(parent, anchor="w", bg=BG, fg=MUTED, font=FONT,
                         padx=14, pady=6)
        self.default = ""
        self.config(text=self.default)

    def set_default(self, text):
        self.default = text
        self.config(text=text)

    def hint(self, text):
        self.config(text=text if text else self.default)


def divider(parent):
    tk.Frame(parent, width=1, bg=PANEL).pack(side="left", fill="y", padx=10, pady=8)


class MapPencil:
    def __init__(self, root):
        self.root = root
        root.title("Map Pencil")
        root.configure(bg=BG)
        self.color = COLORS[0]
        self.size = 4
        self.eraser = False
        self.strokes = []      # list of lists of canvas item ids
        self.current = None
        self.last = None

        # ----- status bar (created first so buttons can use it) -----
        self.status = StatusBar(root)

        # ----- toolbar -----
        bar = tk.Frame(root, bg=BG)
        bar.pack(fill="x", padx=12, pady=(10, 4))

        tk.Label(bar, text="Map Pencil", font=FONT_TITLE, bg=BG, fg=ACCENT).pack(
            side="left", padx=(0, 6))
        divider(bar)

        self.swatches = {}
        for c in COLORS:
            s = Swatch(bar, c, self.set_color, "Draw with this colour", self.status)
            s.pack(side="left", padx=1)
            self.swatches[c] = s
        FlatButton(bar, "Custom colour", self.pick_color,
                   "Pick any colour you like", self.status).pack(side="left", padx=(8, 0))
        divider(bar)

        tk.Label(bar, text="Size", font=FONT, bg=BG, fg=TEXT).pack(side="left", padx=(0, 6))
        self.scale = tk.Scale(bar, from_=1, to=20, orient="horizontal", length=120,
                              command=self.set_size, showvalue=False, bg=BG,
                              fg=TEXT, troughcolor=PANEL, activebackground=ACCENT,
                              highlightthickness=0, bd=0, sliderrelief="flat",
                              sliderlength=18, width=12)
        self.scale.set(self.size)
        self.scale.pack(side="left")
        self.preview = tk.Canvas(bar, width=44, height=44, bg=BG, highlightthickness=0)
        self.preview.pack(side="left", padx=(4, 0))
        divider(bar)

        self.eraser_btn = FlatButton(bar, "Eraser", self.toggle_eraser,
                                     "Rub out your lines (shortcut: E)", self.status)
        self.eraser_btn.pack(side="left", padx=2)
        FlatButton(bar, "Undo", self.undo,
                   "Take back your last line (Ctrl+Z)", self.status).pack(side="left", padx=2)
        FlatButton(bar, "Clear lines", self.clear,
                   "Remove all your drawing but keep the map", self.status).pack(side="left", padx=2)
        FlatButton(bar, "New map", self.new_map,
                   "Roll a fresh world (shortcut: N)", self.status).pack(side="left", padx=2)

        # ----- canvas in a framed "table" -----
        frame = tk.Frame(root, bg="#17303f", padx=3, pady=3)
        frame.pack(padx=12, pady=6)
        self.canvas = tk.Canvas(frame, width=W, height=H, bg=OCEAN,
                                highlightthickness=0, cursor="pencil")
        self.canvas.pack()
        self.status.pack(fill="x", padx=0, pady=(0, 4))

        self.canvas.bind("<ButtonPress-1>", self.start)
        self.canvas.bind("<B1-Motion>", self.draw)
        self.canvas.bind("<ButtonRelease-1>", self.stop)
        root.bind("<Control-z>", lambda e: self.undo())
        root.bind("n", lambda e: self.new_map())
        root.bind("N", lambda e: self.new_map())
        root.bind("e", lambda e: self.toggle_eraser())
        root.bind("E", lambda e: self.toggle_eraser())
        root.bind("[", lambda e: self.scale.set(self.size - 1))
        root.bind("]", lambda e: self.scale.set(self.size + 1))
        root.resizable(False, False)

        self.refresh_ui()
        self.new_map()

    # ---------- map ----------
    def new_map(self):
        self.clear()
        self.canvas.delete("map")
        self.canvas.create_rectangle(0, 0, W, H, fill=OCEAN, outline="", tags="map")
        # grid (latitude / longitude)
        for x in range(0, W + 1, 110):
            self.canvas.create_line(x, 0, x, H, fill=GRID, tags="map")
        for y in range(0, H + 1, 85):
            self.canvas.create_line(0, y, W, y, fill=GRID, tags="map")
        self.canvas.create_line(0, H // 2, W, H // 2, fill=EQUATOR, dash=(6, 4), tags="map")
        # continents + islands
        for _ in range(random.randint(5, 7)):
            cx, cy = random.randint(120, W - 120), random.randint(110, H - 110)
            self.blob(cx, cy, random.randint(70, 160))
        for _ in range(random.randint(8, 14)):
            cx, cy = random.randint(30, W - 30), random.randint(30, H - 30)
            self.blob(cx, cy, random.randint(12, 35))
        # compass rose
        cx, cy = W - 80, H - 80
        self.canvas.create_oval(cx - 38, cy - 38, cx + 38, cy + 38, outline="#3b3b3b", tags="map")
        self.canvas.create_polygon(cx, cy - 42, cx - 8, cy, cx + 8, cy, fill="#b91c1c", tags="map")
        self.canvas.create_polygon(cx, cy + 42, cx - 8, cy, cx + 8, cy, fill="#3b3b3b", tags="map")
        self.canvas.create_text(cx, cy - 54, text="N", font=("Georgia", 12, "bold"), tags="map")
        self.canvas.tag_lower("map")

    def blob(self, cx, cy, r):
        n = 18
        phase = [random.uniform(0.6, 1.35) for _ in range(n)]
        pts, halo = [], []
        for i in range(n):
            a = 2 * math.pi * i / n
            rr = r * phase[i]
            dx, dy = math.cos(a) * rr * 1.2, math.sin(a) * rr * 0.85
            pts += [cx + dx, cy + dy]
            halo += [cx + dx * 1.12, cy + dy * 1.12]
        # shallow water ring first, then the land on top
        self.canvas.create_polygon(halo, smooth=True, fill=SHALLOW, outline="", tags="map")
        self.canvas.create_polygon(pts, smooth=True, fill=random.choice(LAND),
                                   outline="#7a9a55", width=2, tags="map")

    # ---------- interface state ----------
    def refresh_ui(self):
        for c, s in self.swatches.items():
            s.select(not self.eraser and c == self.color)
        self.eraser_btn.set_active(self.eraser)
        self.preview.delete("all")
        r = max(self.size, 2) / 2 + (self.size * 0.5 if self.eraser else 0)
        r = min(r, 20)
        if self.eraser:
            self.preview.create_oval(22 - r, 22 - r, 22 + r, 22 + r, outline=TEXT, dash=(3, 2))
        else:
            self.preview.create_oval(22 - r, 22 - r, 22 + r, 22 + r,
                                     fill=self.color, outline="#6f8a9b")
        tool = "Eraser" if self.eraser else "Pencil"
        self.status.set_default(
            f"{tool}, size {self.size}.   Draw on the map with the left mouse button.   "
            "Keys: E eraser, [ ] size, Ctrl+Z undo, N new map")

    # ---------- pencil ----------
    def set_color(self, c):
        self.color = c
        self.eraser = False
        self.canvas.config(cursor="pencil")
        self.refresh_ui()

    def pick_color(self):
        c = colorchooser.askcolor(color=self.color)[1]
        if c:
            self.set_color(c)

    def set_size(self, v):
        self.size = int(float(v))
        if hasattr(self, "preview"):
            self.refresh_ui()

    def toggle_eraser(self):
        self.eraser = not self.eraser
        self.canvas.config(cursor="circle" if self.eraser else "pencil")
        self.refresh_ui()

    def start(self, e):
        self.current = []
        self.last = (e.x, e.y)
        self.segment(e.x, e.y)

    def draw(self, e):
        if self.last:
            self.segment(e.x, e.y)

    def segment(self, x, y):
        x0, y0 = self.last
        if self.eraser:
            # eraser removes any pencil lines it touches
            r = self.size * 2
            for item in self.canvas.find_overlapping(x - r, y - r, x + r, y + r):
                if "stroke" in self.canvas.gettags(item):
                    self.canvas.delete(item)
            self.last = (x, y)
            return
        item = self.canvas.create_line(x0, y0, x + 0.01, y + 0.01, fill=self.color,
                                       width=self.size, capstyle="round",
                                       joinstyle="round", tags="stroke")
        self.current.append(item)
        self.last = (x, y)

    def stop(self, e):
        if self.current:
            self.strokes.append(self.current)
        self.current, self.last = None, None

    def undo(self):
        while self.strokes:
            s = self.strokes.pop()
            alive = [i for i in s if self.canvas.type(i)]
            if alive:
                for i in alive:
                    self.canvas.delete(i)
                return

    def clear(self):
        self.canvas.delete("stroke")
        self.strokes.clear()


if __name__ == "__main__":
    root = tk.Tk()
    MapPencil(root)
    root.mainloop()
