"""A read-only Tkinter view of the solver's decisions."""

import tkinter as tk
from tkinter import ttk

from solver import blockers

INK = "#172c42"
READY = "#007d68"
WAITING = "#8394ab"
STUCK = "#b43b31"
PAPER = "#f3f6f8"


class Viewer:
    def __init__(self, root, board, plan, seed, regenerate):
        self.root = root
        self.regenerate = regenerate
        self.timer = None
        root.title("Grid Arrow Solver")
        root.geometry("980x680")
        root.minsize(700, 480)
        root.configure(bg=PAPER)
        self.heading = tk.Label(root, bg=PAPER, fg=INK, font=("TkDefaultFont", 15, "bold"))
        self.heading.pack(anchor="w", padx=22, pady=(18, 12))
        controls = tk.Frame(root, bg=PAPER)
        controls.pack(side="bottom", fill="x", padx=18, pady=16)
        self.back = ttk.Button(controls, text="이전", command=lambda: self.move(-1))
        self.play = ttk.Button(controls, text="자동 재생", command=self.toggle)
        self.forward = ttk.Button(controls, text="다음", command=lambda: self.move(1))
        for button in (self.back, self.play, self.forward):
            button.pack(side="left", padx=3)
        if seed is not None:
            ttk.Button(controls, text="새 맵", command=self.new).pack(side="right", padx=3)
        self.progress = ttk.Progressbar(controls)
        self.progress.pack(side="left", fill="x", expand=True, padx=16)
        panel = tk.Frame(root, bg=PAPER)
        panel.pack(side="right", fill="y", padx=(0, 18))
        self.status = tk.Label(panel, bg=PAPER, fg=READY, font=("TkDefaultFont", 12, "bold"))
        self.status.pack(anchor="w", pady=(2, 8))
        tk.Label(panel, bg=PAPER, fg=INK, text="화살표   /   앞을 막는 경로").pack(anchor="w", pady=5)
        self.details = tk.Listbox(panel, width=27, height=10, borderwidth=0, highlightthickness=0,
                                  font=("TkDefaultFont", 10), activestyle="none")
        self.details.pack(fill="y", expand=True)
        self.canvas = tk.Canvas(root, bg="white", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=18)
        self.canvas.bind("<Configure>", lambda event: self.draw())
        root.bind("<Left>", lambda event: self.move(-1))
        root.bind("<Right>", lambda event: self.move(1))
        self.reset(board, plan, seed)

    def reset(self, board, plan, seed):
        self.stop()
        self.board, self.plan, self.seed = board, plan, seed
        self.obstacles = blockers(*board)
        self.index = 0
        self.draw()

    def new(self):
        seed = self.seed + 1
        self.reset(*self.regenerate(seed), seed)

    def stop(self):
        if self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer = None
        self.play.config(text="자동 재생")

    def move(self, delta):
        self.stop()
        self.index = min(len(self.plan.rounds), max(0, self.index + delta))
        self.draw()

    def toggle(self):
        if self.timer is not None:
            self.stop()
            return
        if self.index == len(self.plan.rounds):
            self.index = 0
        self.play.config(text="일시 정지")
        self.draw()
        self.timer = self.root.after(850, self.tick)

    def tick(self):
        self.timer = None
        self.index += 1
        self.draw()
        if self.index < len(self.plan.rounds):
            self.timer = self.root.after(850, self.tick)
        else:
            self.stop()

    def draw(self):
        rows, cols, paths = self.board
        total = len(self.plan.rounds)
        removed = {key for group in self.plan.rounds[:self.index] for key in group}
        left = set(paths) - removed
        ready = set(self.plan.rounds[self.index]) if self.index < total else set()
        source = f"Seed {self.seed}" if self.seed is not None else "JSON"
        self.heading.config(text=f"{rows} × {cols}    /    {source}    /    단계 {self.index} of {total}"
                                 f"    /    남은 경로 {len(left)}개")
        self.progress.config(maximum=max(1, len(paths)), value=len(removed))
        self.back.config(state="normal" if self.index else "disabled")
        self.forward.config(state="normal" if self.index < total else "disabled")
        self.play.config(state="normal" if total else "disabled")
        self.details.delete(0, "end")
        self.status.config(text=f"제거 가능 {len(ready)}개" if ready else "진행 불가" if left else "완료",
                           fg=STUCK if left and not ready else READY)
        cv = self.canvas
        cv.delete("all")
        w, h = cv.winfo_width(), cv.winfo_height()
        size = max(0.1, min((w - 30) / cols, (h - 30) / rows))
        x0, y0 = (w - size * (cols - 1)) / 2, (h - size * (rows - 1)) / 2

        def xy(r, c):
            return x0 + c * size, y0 + r * size

        if size >= 12:
            for r in range(rows):
                for c in range(cols):
                    x, y = xy(r, c)
                    cv.create_oval(x-1, y-1, x+1, y+1, fill="#ced7e1", outline="")
        for key in sorted(left, key=lambda k: (k not in ready, k)):
            color = READY if key in ready else WAITING if ready else STUCK
            obstacles = sorted(self.obstacles[key] & left)
            desc = ", ".join(obstacles) or "제거 가능"
            self.details.insert("end", f"  {key}    /    {desc}")
            self.details.itemconfig("end", fg=color if color != WAITING else INK)
            points = [xy(r, c) for r, c in paths[key]]
            stroke = max(1, size * 0.12)
            cv.create_line(*points, fill=color, width=stroke, joinstyle="round",
                           arrow="last", arrowshape=(size*.25, size*.30, size*.14))
            if size >= 18:
                x, y = points[0]
                radius = size * .29
                cv.create_oval(x-radius, y-radius, x+radius, y+radius, fill=color, outline="")
                cv.create_text(x, y, text=key, fill="white",
                               font=("TkDefaultFont", -max(7, int(size * .24)), "bold"))
        if not left:
            cv.create_text(w/2, h/2, text=f"{len(paths)}개 모두 제거", fill=READY,
                           font=("TkDefaultFont", 20, "bold"))


def show(board, plan, seed, regenerate):
    root = tk.Tk()
    Viewer(root, board, plan, seed, regenerate)
    root.mainloop()
