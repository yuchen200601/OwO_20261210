"""Tkinter interface for exploring shared scheduling workloads."""
import tkinter as tk
from tkinter import ttk
from datasets import generate_batches, hand_check_batch, satellite_batches, save_batches
from schedulers import ALGORITHMS


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("CPU 排程比較器")
        self.geometry("1460x850")
        self.statistical_batches = generate_batches()
        save_batches()  # retain the exact shared inputs and seeds beside the program
        self.batches = [hand_check_batch()] + self.statistical_batches + satellite_batches()
        self.batch_var = tk.StringVar(value="第二週｜正常情境")
        self.algorithm_var = tk.StringVar(value="FCFS")
        self._build()
        self.refresh()

    def _build(self):
        top = ttk.Frame(self, padding=10); top.pack(fill="x")
        ttk.Label(top, text="測資 / 情境：").pack(side="left")
        self.batch_box = ttk.Combobox(top, textvariable=self.batch_var,
                                      values=[b["name"] for b in self.batches], state="readonly", width=31)
        self.batch_box.pack(side="left", padx=(0, 15)); self.batch_box.bind("<<ComboboxSelected>>", lambda _: self.refresh())
        ttk.Label(top, text="排程：").pack(side="left")
        self.algo_box = ttk.Combobox(top, textvariable=self.algorithm_var,
                                     values=list(ALGORITHMS), state="readonly", width=14)
        self.algo_box.pack(side="left"); self.algo_box.bind("<<ComboboxSelected>>", lambda _: self.refresh())
        self.info = ttk.Label(top); self.info.pack(side="left", padx=18)

        self.canvas = tk.Canvas(self, height=190, bg="white", highlightthickness=1, highlightbackground="#bbb")
        self.canvas.pack(fill="x", padx=10, pady=5)
        self.canvas.bind("<Configure>", lambda _: self.refresh())

        panes = ttk.Panedwindow(self, orient="horizontal"); panes.pack(fill="both", expand=True, padx=10, pady=5)
        left = ttk.LabelFrame(panes, text="逐筆結果", padding=5); right = ttk.LabelFrame(panes, text="三種排程本批比較", padding=5)
        panes.add(left, weight=3); panes.add(right, weight=2)
        cols = ("job", "type", "arrival", "burst", "priority", "deadline", "completion", "turnaround", "waiting", "response")
        self.rows = ttk.Treeview(left, columns=cols, show="headings", height=17)
        labels = ("工作", "工作類別", "到達", "CPU", "優先權", "期限", "完成", "周轉", "等待", "首次回應")
        widths = (58, 132, 54, 48, 58, 54, 58, 58, 58, 75)
        for c, label, width in zip(cols, labels, widths): self.rows.heading(c, text=label); self.rows.column(c, width=width, anchor="center")
        sy = ttk.Scrollbar(left, orient="vertical", command=self.rows.yview)
        sx = ttk.Scrollbar(left, orient="horizontal", command=self.rows.xview)
        self.rows.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        left.columnconfigure(0, weight=1); left.rowconfigure(0, weight=1)
        self.rows.grid(row=0, column=0, sticky="nsew"); sy.grid(row=0, column=1, sticky="ns"); sx.grid(row=1, column=0, sticky="ew")
        compare_cols = ("algo", "waiting", "turnaround", "response", "urgent_response", "miss_rate")
        self.compare = ttk.Treeview(right, columns=compare_cols, show="headings", height=8)
        compare_labels = ("排程", "平均等待", "平均周轉", "平均回應", "期限工作回應", "逾期比例")
        compare_widths = (90, 78, 78, 78, 112, 82)
        for c, label, width in zip(compare_cols, compare_labels, compare_widths):
            self.compare.heading(c, text=label); self.compare.column(c, width=width, anchor="center")
        self.compare.pack(fill="x")
        ttk.Label(right, text="期限工作回應：只平均有期限工作。\n逾期比例 = 逾期工作數 ÷ 有期限工作數。\n優先權為工作背景資料；這三種排程不依它排序。", justify="left", wraplength=500).pack(anchor="w", pady=10)
        ttk.Button(right, text="查看 15 批總覽", command=self.show_overview).pack(anchor="w")

    def selected(self):
        return next(b for b in self.batches if b["name"] == self.batch_var.get())

    def refresh(self):
        if not hasattr(self, "canvas"): return
        batch = self.selected(); jobs = batch["jobs"]
        deadline_count = sum(j.deadline is not None for j in jobs)
        self.info.config(text=f"情境：{batch['scenario']}   seed={batch['seed']}   工作數={len(jobs)}   有期限={deadline_count}")
        current = ALGORITHMS[self.algorithm_var.get()](jobs)
        for item in self.rows.get_children(): self.rows.delete(item)
        for r in current.results:
            self.rows.insert("", "end", values=(r.job_id, r.task_type or "一般工作", r.arrival, r.burst,
                r.priority if r.priority is not None else "-", r.deadline if r.deadline is not None else "-",
                r.completion, r.turnaround, r.waiting, r.response))
        for item in self.compare.get_children(): self.compare.delete(item)
        for name, fn in ALGORITHMS.items():
            result = fn(jobs); avg = result.averages; due = result.deadline_summary
            urgent_response = "-" if due["average_response"] is None else f"{due['average_response']:.2f}"
            miss_rate = "-" if due["miss_rate"] is None else f"{due['missed']}/{due['count']} ({due['miss_rate']:.1%})"
            self.compare.insert("", "end", values=(name,
                *(f"{avg[k]:.2f}" for k in ("waiting", "turnaround", "response")), urgent_response, miss_rate))
        self.draw(current.segments)

    def draw(self, segments):
        c = self.canvas; c.delete("all")
        if not segments: return
        lo, hi = segments[0].start, segments[-1].end
        width = max(c.winfo_width(), 500) - 40; left = 20; y0, y1 = 46, 112
        scale = width / max(hi - lo, 1)
        palette = ["#a8d8ff", "#ffd6a5", "#caffbf", "#ffadad", "#d7c7ff", "#fdffb6"]
        colors = {}
        for seg in segments:
            x0 = left + (seg.start-lo)*scale; x1 = left + (seg.end-lo)*scale
            color = "#eeeeee" if seg.job_id is None else colors.setdefault(seg.job_id, palette[(int(seg.job_id[1:])-1) % len(palette)])
            c.create_rectangle(x0, y0, x1, y1, fill=color, outline="#555")
            if x1-x0 > 22: c.create_text((x0+x1)/2, (y0+y1)/2, text=seg.job_id or "idle", font=("Segoe UI", 9))
            c.create_line(x0, y1, x0, y1+7, fill="#333")
            c.create_text(x0, y1+18, text=str(seg.start), anchor="n", font=("Segoe UI", 9))
        c.create_line(left+width, y1, left+width, y1+7, fill="#333")
        c.create_text(left+width, y1+18, text=str(hi), anchor="n", font=("Segoe UI", 9))
        c.create_text(left, 20, text="時間刻度", anchor="w", fill="#555")

    def show_overview(self):
        win = tk.Toplevel(self); win.title("15 批總覽"); win.geometry("700x450")
        cols = ("algo", "waiting", "turnaround", "response")
        tree = ttk.Treeview(win, columns=cols, show="headings")
        for c, label in zip(cols, ("排程", "15 批平均等待", "15 批平均周轉", "15 批平均首次回應")):
            tree.heading(c, text=label); tree.column(c, width=160, anchor="center")
        tree.pack(fill="both", expand=True, padx=10, pady=10)
        totals = {name: {k: [] for k in ("waiting", "turnaround", "response")} for name in ALGORITHMS}
        for batch in self.statistical_batches:
            for name, fn in ALGORITHMS.items():
                av = fn(batch["jobs"]).averages
                for key, val in av.items(): totals[name][key].append(val)
        for name in ALGORITHMS:
            vals = [sum(totals[name][k])/len(self.statistical_batches) for k in ("waiting", "turnaround", "response")]
            tree.insert("", "end", values=(name, *(f"{v:.2f}" for v in vals)))
        ttk.Label(win, text="計算方式：每批先取該批工作平均，再對 15 個批次平均。", padding=8).pack(anchor="w")


if __name__ == "__main__":
    App().mainloop()
