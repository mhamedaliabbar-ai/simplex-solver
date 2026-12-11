"""
gui.py — Interface graphique (Tkinter) du solveur de programmes linéaires.
Lancer :  python gui.py        (Tkinter est fourni avec Python, rien à installer)
"""
import tkinter as tk
from tkinter import ttk, messagebox, font as tkfont
from fractions import Fraction as F

from simplex import Problem, solve, fmt
from cli import linear

OPS = {"≤": "<=", "≥": ">=", "=": "="}
TYPES = {"≥ 0": ">=0", "≤ 0": "<=0", "libre": "libre"}

# Couleurs des tableaux
HEAD, ZROW, COL, ROW, PIV = "#e3ebf6", "#fff6dc", "#fff09a", "#cde6ff", "#ffad4d"

# Exemples : (sens, c, A, ops, b, types)
EXAMPLES = {
    "Maximisation classique (≤)":
        ("max", [3, 5], [[1, 0], [0, 2], [3, 2]], ["≤"] * 3, [4, 12, 18], ["≥ 0"] * 2),
    "Minimisation avec contraintes ≥ (2 phases)":
        ("min", [2, 3], [[1, 1], [1, 3]], ["≥", "≥"], [4, 6], ["≥ 0"] * 2),
    "Égalité et variable libre":
        ("max", [1, 2], [[1, 1], [1, -1]], ["=", "≤"], [4, 2], ["≥ 0", "libre"]),
    "Problème non borné":
        ("max", [1, 1], [[1, -1]], ["≤"], [1], ["≥ 0"] * 2),
    "Problème infaisable":
        ("max", [1], [[1], [1]], ["≤", "≥"], [1, 2], ["≥ 0"]),
}


def parse_number(s, what):
    try:
        return F(s.strip().replace(",", "."))
    except (ValueError, ZeroDivisionError):
        raise ValueError(f"{what} invalide : « {s} »") from None


def parse_problem(sense, c, A, ops, b, types):
    """Convertit les chaînes saisies en Problem ; lève ValueError avec un message clair."""
    return Problem(
        sense,
        [parse_number(s, f"Coefficient c{j + 1}") for j, s in enumerate(c)],
        [[parse_number(s, f"Coefficient a{i + 1}{j + 1}") for j, s in enumerate(row)]
         for i, row in enumerate(A)],
        [OPS[o] for o in ops],
        [parse_number(s, f"Second membre b{i + 1}") for i, s in enumerate(b)],
        [TYPES[t] for t in types])


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Simplexe — résolution d'un programme linéaire")
        self.geometry("1100x760")
        self.minsize(820, 600)
        self.mono = tkfont.nametofont("TkFixedFont").copy()
        self.mono.configure(size=11)
        self.result, self.idx = None, 0
        self.sense = tk.StringVar(value="max")
        self.nvar, self.ncon = tk.IntVar(value=2), tk.IntVar(value=3)
        self.dec = tk.BooleanVar(value=False)
        self._build_top()
        self._build_problem_area()
        self._build_result_area()
        self.make_grid(2, 3)
        self.bind("<Left>", lambda e: self.goto(self.idx - 1))
        self.bind("<Right>", lambda e: self.goto(self.idx + 1))

    # ------------------------------------------------------------------ haut
    def _build_top(self):
        bar = ttk.Frame(self, padding=8)
        bar.pack(fill="x")
        ttk.Button(bar, text="Résoudre", command=self.on_solve).pack(side="right", padx=4)
        ttk.Button(bar, text="Effacer", command=lambda: self.make_grid(self.nvar.get(), self.ncon.get())
                   ).pack(side="right")
        ttk.Label(bar, text="Type :").pack(side="left")
        ttk.Radiobutton(bar, text="Maximiser", variable=self.sense, value="max").pack(side="left", padx=4)
        ttk.Radiobutton(bar, text="Minimiser", variable=self.sense, value="min").pack(side="left", padx=(0, 14))
        ttk.Label(bar, text="Variables :").pack(side="left")
        ttk.Spinbox(bar, from_=1, to=10, width=3, textvariable=self.nvar).pack(side="left", padx=(4, 10))
        ttk.Label(bar, text="Contraintes :").pack(side="left")
        ttk.Spinbox(bar, from_=1, to=10, width=3, textvariable=self.ncon).pack(side="left", padx=(4, 10))
        ttk.Button(bar, text="Créer la grille", command=self.on_resize).pack(side="left", padx=4)
        ex = ttk.Combobox(bar, values=list(EXAMPLES), state="readonly", width=30)
        ex.set("Charger un exemple…")
        ex.bind("<<ComboboxSelected>>", lambda e: self.load_example(ex.get()))
        ex.pack(side="left", padx=10)

    def _build_problem_area(self):
        box = ttk.LabelFrame(self, text=" Problème ", padding=8)
        box.pack(fill="x", padx=8)
        self.grid_frame = ttk.Frame(box)
        self.grid_frame.pack(anchor="w")

    # -------------------------------------------------------- saisie en grille
    def make_grid(self, n, m, raw=None):
        for w in self.grid_frame.winfo_children():
            w.destroy()
        g = self.grid_frame
        self.e_c, self.e_A, self.e_b = [], [], []
        self.c_type, self.c_op = [], []
        ttk.Label(g, text="").grid(row=0, column=0)
        for j in range(n):
            ttk.Label(g, text=f"x{j + 1}", font=("TkDefaultFont", 10, "bold")).grid(row=0, column=j + 1)
        ttk.Label(g, text="type", font=("TkDefaultFont", 10, "bold")).grid(row=0, column=n + 1)
        ttk.Label(g, text="b", font=("TkDefaultFont", 10, "bold")).grid(row=0, column=n + 2)

        ttk.Label(g, text="Objectif (c)").grid(row=1, column=0, sticky="w", padx=(0, 8))
        for j in range(n):
            e = ttk.Entry(g, width=7, justify="center")
            e.grid(row=1, column=j + 1, padx=2, pady=2)
            self.e_c.append(e)
        ttk.Label(g, text="Variable").grid(row=2, column=0, sticky="w")
        for j in range(n):
            cb = ttk.Combobox(g, values=list(TYPES), width=6, state="readonly", justify="center")
            cb.set("≥ 0")
            cb.grid(row=2, column=j + 1, padx=2, pady=2)
            self.c_type.append(cb)
        for i in range(m):
            ttk.Label(g, text=f"Contrainte {i + 1}").grid(row=3 + i, column=0, sticky="w")
            row = []
            for j in range(n):
                e = ttk.Entry(g, width=7, justify="center")
                e.grid(row=3 + i, column=j + 1, padx=2, pady=2)
                row.append(e)
            self.e_A.append(row)
            op = ttk.Combobox(g, values=list(OPS), width=3, state="readonly", justify="center")
            op.set("≤")
            op.grid(row=3 + i, column=n + 1, padx=2)
            self.c_op.append(op)
            eb = ttk.Entry(g, width=7, justify="center")
            eb.grid(row=3 + i, column=n + 2, padx=2)
            self.e_b.append(eb)
        self.nvar.set(n)
        self.ncon.set(m)
        if raw:
            self.fill(raw)

    def read_raw(self):
        get = lambda e: e.get()
        return (self.sense.get(), [get(e) for e in self.e_c],
                [[get(e) for e in r] for r in self.e_A], [get(o) for o in self.c_op],
                [get(e) for e in self.e_b], [get(t) for t in self.c_type])

    def fill(self, raw):
        sense, c, A, ops, b, types = raw
        self.sense.set(sense)
        put = lambda e, v: (e.delete(0, "end"), e.insert(0, str(v)))
        for j, e in enumerate(self.e_c):
            if j < len(c): put(e, c[j])
        for j, cb in enumerate(self.c_type):
            if j < len(types): cb.set(types[j])
        for i in range(len(self.e_A)):
            if i >= len(A): break
            for j, e in enumerate(self.e_A[i]):
                if j < len(A[i]): put(e, A[i][j])
            self.c_op[i].set(ops[i])
            put(self.e_b[i], b[i])

    def on_resize(self):
        try:
            n, m = int(self.nvar.get()), int(self.ncon.get())
            assert 1 <= n <= 10 and 1 <= m <= 10
        except (tk.TclError, ValueError, AssertionError):
            messagebox.showerror("Dimensions", "Choisissez entre 1 et 10 variables / contraintes.")
            return
        self.make_grid(n, m, self.read_raw())

    def load_example(self, name):
        sense, c, A, ops, b, types = EXAMPLES[name]
        self.make_grid(len(c), len(A), (sense, c, A, ops, b, types))
        self.on_solve()

    # ------------------------------------------------------------- résultats
    def _build_result_area(self):
        nav = ttk.Frame(self, padding=(8, 8, 8, 0))
        nav.pack(fill="x")
        self.b_first = ttk.Button(nav, text="⏮", width=3, command=lambda: self.goto(0))
        self.b_prev = ttk.Button(nav, text="◀ Précédent", command=lambda: self.goto(self.idx - 1))
        self.lbl_step = ttk.Label(nav, text="Aucune résolution", width=34, anchor="center",
                                  font=("TkDefaultFont", 10, "bold"))
        self.b_next = ttk.Button(nav, text="Suivant ▶", command=lambda: self.goto(self.idx + 1))
        self.b_last = ttk.Button(nav, text="⏭", width=3, command=lambda: self.goto(10 ** 6))
        for w in (self.b_first, self.b_prev, self.lbl_step, self.b_next, self.b_last):
            w.pack(side="left", padx=2)
        ttk.Checkbutton(nav, text="Afficher en décimales", variable=self.dec,
                        command=self.render).pack(side="right")

        self.msg = ttk.Label(self, text="", wraplength=1040, justify="left", padding=(10, 6))
        self.msg.pack(fill="x")

        holder = ttk.Frame(self)
        holder.pack(fill="both", expand=True, padx=8)
        self.canvas = tk.Canvas(holder, highlightthickness=0, height=230)
        hs = ttk.Scrollbar(holder, orient="horizontal", command=self.canvas.xview)
        vs = ttk.Scrollbar(holder, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=hs.set, yscrollcommand=vs.set)
        hs.pack(side="bottom", fill="x")
        vs.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.table = tk.Frame(self.canvas)
        self.canvas.create_window((0, 0), window=self.table, anchor="nw")
        self.table.bind("<Configure>",
                        lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))

        legend = ttk.Label(self, padding=(10, 2), foreground="#555",
                           text="Légende : orange = pivot · jaune = colonne entrante · "
                                "bleu = ligne sortante · fond crème = ligne objectif")
        legend.pack(fill="x")
        self.summary = tk.Text(self, height=9, wrap="word", font=self.mono, relief="flat",
                               bg="#f6f6f6", padx=10, pady=6)
        self.summary.pack(fill="x", padx=8, pady=(2, 8))
        self.summary.configure(state="disabled")
        self._update_nav()

    def on_solve(self):
        try:
            p = parse_problem(*self.read_raw())
        except ValueError as err:
            messagebox.showerror("Saisie invalide", str(err))
            return
        try:
            self.result = solve(p)
        except RuntimeError as err:
            messagebox.showerror("Résolution", str(err))
            return
        self.idx = 0
        self.render()
        self.show_summary(p)

    def goto(self, k):
        if self.result:
            self.idx = max(0, min(k, len(self.result.steps) - 1))
            self.render()

    def _update_nav(self):
        n = len(self.result.steps) if self.result else 0
        st = lambda b, ok: b.state(["!disabled"] if ok else ["disabled"])
        st(self.b_first, self.idx > 0)
        st(self.b_prev, self.idx > 0)
        st(self.b_next, self.idx < n - 1)
        st(self.b_last, self.idx < n - 1)

    def render(self):
        for w in self.table.winfo_children():
            w.destroy()
        self._update_nav()
        if not self.result or not self.result.steps:
            return
        s = self.result.steps[self.idx]
        d = self.dec.get()
        self.lbl_step.config(text=f"{s.title}   ({self.idx + 1}/{len(self.result.steps)})")
        self.msg.config(text=s.message)

        head = ["Base"] + s.labels + ["b"] + (["θ"] if s.ratios else [])
        pr, pc = s.pivot if s.pivot else (-1, -1)
        body = []
        for i, row in enumerate(s.rows):
            last = i == len(s.rows) - 1
            cells = [s.z_name if last else s.basis[i]] + [fmt(v, d) for v in row]
            if s.ratios:
                cells.append("" if last else ("–" if s.ratios[i] is None else fmt(s.ratios[i], d)))
            body.append(cells)
        widths = [max(len(r[k]) for r in [head] + body) + 2 for k in range(len(head))]

        def cell(i, j, text, bg, bold=False):
            f = (self.mono.actual("family"), 11, "bold") if bold else self.mono
            tk.Label(self.table, text=text, bg=bg, font=f, width=widths[j], relief="solid", bd=1,
                     padx=4, pady=3, anchor="center").grid(row=i, column=j, sticky="nsew")

        for j, h in enumerate(head):
            cell(0, j, h, HEAD, True)
        for i, row in enumerate(body):
            last = i == len(body) - 1
            for j, text in enumerate(row):
                bg = ZROW if last else "white"
                if j == 0:
                    bg = ZROW if last else HEAD
                elif i == pr and j - 1 == pc:
                    bg = PIV
                elif j - 1 == pc:
                    bg = COL
                elif i == pr:
                    bg = ROW
                cell(i + 1, j, text, bg, bold=(j == 0 or (i == pr and j - 1 == pc)))

    def show_summary(self, p):
        r = self.result
        lines = [f"Problème : {p.sense} z = {linear(p.c)}"]
        lines += [f"   {linear(row)} {op} {bi}" for row, op, bi in zip(p.A, p.ops, p.b)]
        if r.model:
            lines += ["", "Mise sous forme standard :"] + [f"   - {m}" for m in r.model]
        lines.append("")
        if r.status == "optimal":
            lines.append("SOLUTION OPTIMALE : " + ",  ".join(
                f"x{j + 1} = {v}" for j, v in enumerate(r.x)) + f"   →   z* = {r.z}")
        elif r.status == "unbounded":
            lines.append("Le problème est NON BORNÉ : il n'y a pas d'optimum fini.")
        else:
            lines.append("Le problème est INFAISABLE : aucune solution ne vérifie toutes les contraintes.")
        lines += [f"Remarque : {n}" for n in r.notes]
        self.summary.configure(state="normal")
        self.summary.delete("1.0", "end")
        self.summary.insert("1.0", "\n".join(lines))
        self.summary.configure(state="disabled")


if __name__ == "__main__":
    App().mainloop()
