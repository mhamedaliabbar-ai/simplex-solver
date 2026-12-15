"""
simplex.py — Moteur de résolution d'un programme linéaire par la méthode du simplexe.

* Méthode des DEUX PHASES : gère les contraintes <=, >=, = et les seconds membres négatifs
* Variables >= 0, <= 0 ou libres (changement de variable)
* Arithmétique EXACTE (fractions) : aucune erreur d'arrondi
* Chaque itération est enregistrée dans une liste de `step`, réutilisable par la
  console (format_step) ou par une interface graphique.
"""
from dataclasses import dataclass, field
from fractions import Fraction as F


# --------------------------------------------------------------------------- #
#  Structures de données
# --------------------------------------------------------------------------- #
@dataclass
class Problem:
    sense: str        # "max" ou "min"
    c: list           # coefficients de la fonction objectif (n)
    A: list           # matrice des contraintes (m x n)
    ops: list         # "<=", ">=" ou "=" pour chaque contrainte (m)
    b: list           # second membre (m)
    var_types: list   # ">=0", "<=0" ou "libre" pour chaque variable (n)


@dataclass
class Step:
    """Une photo du tableau du simplexe à un instant donné."""
    title: str
    message: str = ""
    labels: list = None    # noms des colonnes (sans la colonne b)
    basis: list = None     # nom de la variable de base de chaque ligne
    rows: list = None      # lignes du tableau : contraintes, puis ligne z
    z_name: str = "z"
    pivot: tuple = None    # (ligne, colonne) du pivot
    ratios: list = None    # rapports b_i / a_ie (None si a_ie <= 0)


@dataclass
class Result:
    status: str                                # "optimal", "unbounded", "infeasible"
    x: list = None                             # valeurs des variables d'origine
    z: F = None                                # valeur optimale de la fonction objectif
    steps: list = field(default_factory=list)  # toutes les itérations
    notes: list = field(default_factory=list)  # remarques (dégénérescence, etc.)
    model: list = field(default_factory=list)  # transformations vers la forme standard


# --------------------------------------------------------------------------- #
#  Outils internes
# --------------------------------------------------------------------------- #
def _snap(T, basis, labels, title, message="", z_name="z", pivot=None, ratios=None):
    return Step(title, message, list(labels), [labels[b] for b in basis],
                [row[:] for row in T], z_name, pivot, ratios)


def _pivot(T, basis, r, c):
    """Pivot de Gauss sur l'élément T[r][c]."""
    p = T[r][c]
    T[r] = [v / p for v in T[r]]
    for i in range(len(T)):
        if i != r and T[i][c] != 0:
            f = T[i][c]
            T[i] = [a - f * b for a, b in zip(T[i], T[r])]
    basis[r] = c


def _iterate(T, basis, labels, phase, z_name, steps, max_iter):
    """Boucle du simplexe (problème de maximisation, ligne z = -c).
    Retourne "optimal" ou "unbounded"."""
    m = len(basis)
    N = len(labels)
    for it in range(max_iter):
        z = T[-1]
        title = f"Phase {phase} - Itération {it}"
        neg = [j for j in range(N) if z[j] < 0]
        if not neg:
            msg = ("Aucun coefficient négatif sur la ligne objectif : l'optimum est atteint."
                   if phase == 2 else
                   "Fin de la phase 1 : plus de coefficient négatif. Si w = 0, on a une "
                   "solution de base admissible (on passe à la phase 2) ; si w > 0, "
                   "le problème est infaisable.")
            steps.append(_snap(T, basis, labels, title, msg, z_name))
            return "optimal"
        # Règle de Dantzig (coût le plus négatif) ; règle de Bland si trop d'itérations
        e = min(neg) if it > 50 else min(neg, key=lambda j: (z[j], j))
        ratios = [T[i][-1] / T[i][e] if T[i][e] > 0 else None for i in range(m)]
        valid = [(r, basis[i], i) for i, r in enumerate(ratios) if r is not None]
        if not valid:
            steps.append(_snap(T, basis, labels, title,
                               f"La colonne de {labels[e]} n'a aucun coefficient > 0 : "
                               "on peut l'augmenter indéfiniment -> problème NON BORNÉ.",
                               z_name))
            return "unbounded"
        rmin = min(v[0] for v in valid)
        l = min((v for v in valid if v[0] == rmin), key=lambda v: v[1])[2]
        msg = (f"Variable entrante : {labels[e]} (coefficient {z[e]} sur la ligne objectif). "
               f"Variable sortante : {labels[basis[l]]} (plus petit rapport θ = {rmin}). "
               f"Pivot = {T[l][e]} (ligne {l + 1}, colonne {labels[e]}).")
        if sum(1 for v in valid if v[0] == rmin) > 1:
            msg += " Égalité sur θ -> solution dégénérée."
        steps.append(_snap(T, basis, labels, title, msg, z_name, (l, e), ratios))
        _pivot(T, basis, l, e)
    raise RuntimeError("Nombre maximal d'itérations atteint.")


# --------------------------------------------------------------------------- #
#  Résolution
# --------------------------------------------------------------------------- #
def solve(p: Problem, max_iter=500) -> Result:
    n, m = len(p.c), len(p.A)
    steps, notes, model = [], [], []

    # 1) Variables de décision : x >= 0 / x <= 0 / x libre
    cols, labels = [], []                    # cols : (indice d'origine, signe)
    for j, t in enumerate(p.var_types):
        k = j + 1
        if t == ">=0":
            cols.append((j, 1)); labels.append(f"x{k}")
        elif t == "<=0":
            cols.append((j, -1)); labels.append(f"x{k}'")
            model.append(f"x{k} <= 0  ->  on pose x{k} = -x{k}' avec x{k}' >= 0")
        else:
            cols += [(j, 1), (j, -1)]; labels += [f"x{k}+", f"x{k}-"]
            model.append(f"x{k} libre  ->  on pose x{k} = x{k}+ - x{k}- avec x{k}+, x{k}- >= 0")

    # 2) Objectif : on se ramène toujours à une maximisation
    sg = 1 if p.sense == "max" else -1
    cc = [F(sg) * s * F(p.c[j]) for j, s in cols]
    if p.sense == "min":
        model.append("min z  <=>  max z' avec z' = -z")

    # 3) Contraintes : second membre >= 0
    rows, ops, rhs = [], [], []
    for i in range(m):
        row = [s * F(p.A[i][j]) for j, s in cols]
        bi, op = F(p.b[i]), p.ops[i]
        if bi < 0:
            row, bi = [-v for v in row], -bi
            op = {"<=": ">=", ">=": "<=", "=": "="}[op]
            model.append(f"Contrainte {i + 1} multipliée par -1 (second membre négatif)")
        rows.append(row); ops.append(op); rhs.append(bi)

    # 4) Variables d'écart (e) puis artificielles (a)
    ns = len(labels)
    extra = [(f"e{i + 1}", i, 1 if op == "<=" else -1)
             for i, op in enumerate(ops) if op in ("<=", ">=")]
    first_art = ns + len(extra)
    extra += [(f"a{i + 1}", i, 1) for i, op in enumerate(ops) if op in (">=", "=")]
    N = ns + len(extra)
    labels += [e[0] for e in extra]
    T = [row + [F(0)] * (N - ns) + [rhs[i]] for i, row in enumerate(rows)]
    basis = [None] * m
    for k, (_, i, coef) in enumerate(extra):
        T[i][ns + k] = F(coef)
        if coef == 1:                 # écart de "<=" ou artificielle : variable de base
            basis[i] = ns + k
    arts = list(range(first_art, N))

    # 5) PHASE 1 : on cherche une solution de base admissible
    if arts:
        z = [F(0)] * (N + 1)
        for j in arts:
            z[j] = F(1)
        for i in range(m):
            if basis[i] in arts:
                z = [a - b for a, b in zip(z, T[i])]
        T.append(z)
        _iterate(T, basis, labels, 1, "-w", steps, max_iter)
        if T[-1][-1] != 0:
            notes.append("Phase 1 terminée avec w > 0 : les contraintes sont incompatibles.")
            return Result("infeasible", steps=steps, notes=notes, model=model)
        i = 0                          # on chasse les artificielles restées en base (à 0)
        while i < len(basis):
            if basis[i] in arts:
                piv = next((j for j in range(first_art) if T[i][j] != 0), None)
                if piv is None:
                    notes.append(f"Contrainte redondante (ligne de {labels[basis[i]]}) : supprimée.")
                    del T[i]; del basis[i]
                    continue
                _pivot(T, basis, i, piv)
                steps.append(_snap(T, basis, labels, "Phase 1 - Nettoyage",
                                   f"Artificielle à 0 remplacée par {labels[piv]} dans la base.",
                                   "-w", (i, piv)))
            i += 1
        T.pop()                                        # ancienne ligne objectif
        T = [row[:first_art] + [row[-1]] for row in T]
        labels = labels[:first_art]

    # 6) PHASE 2 : optimisation de la vraie fonction objectif
    z_name = "z" if p.sense == "max" else "-z"
    z = [-v for v in cc] + [F(0)] * (len(labels) - len(cc)) + [F(0)]
    for i, bj in enumerate(basis):
        if z[bj] != 0:
            f = z[bj]
            z = [a - f * b for a, b in zip(z, T[i])]
    T.append(z)
    status = _iterate(T, basis, labels, 2, z_name, steps, max_iter)
    if status == "unbounded":
        return Result("unbounded", steps=steps, notes=notes, model=model)

    # 7) Lecture de la solution
    val = [F(0)] * len(labels)
    for i, bj in enumerate(basis):
        val[bj] = T[i][-1]
    x = [F(0)] * n
    for k, (j, s) in enumerate(cols):
        x[j] += s * val[k]
    zopt = T[-1][-1] * sg
    if any(T[i][-1] == 0 for i in range(len(basis))):
        notes.append("Solution de base dégénérée (une variable de base est nulle).")
    # Optima multiples : variable hors base à coût réduit nul qu'on peut faire entrer
    # avec un pas > 0. On ignore le "jumeau" x+/x- d'une variable libre déjà en base
    # (x+ et x- représentent la même valeur de x).
    twin = {k: k2 for k, (j, s) in enumerate(cols)
            for k2, (j2, s2) in enumerate(cols) if j2 == j and s2 == -s}
    free = []
    for k in range(len(labels)):
        if k in basis or T[-1][k] != 0 or twin.get(k) in basis:
            continue
        steps_k = [T[i][-1] / T[i][k] for i in range(len(basis)) if T[i][k] > 0]
        if not steps_k or min(steps_k) > 0:
            free.append(labels[k])
    if free:
        notes.append("Coût réduit nul pour " + ", ".join(free) +
                     " (hors base) -> il existe d'autres solutions optimales.")
    return Result("optimal", x, zopt, steps, notes, model)


# --------------------------------------------------------------------------- #
#  Affichage texte d'une itération
# --------------------------------------------------------------------------- #
def fmt(v, decimals=False):
    return f"{float(v):.3f}" if decimals else str(v)


def format_step(s: Step, decimals=False) -> str:
    out = [f"=== {s.title} ==="]
    if s.message:
        out.append(s.message)
    head = ["Base"] + s.labels + ["b"] + (["θ"] if s.ratios else [])
    body = []
    for i, row in enumerate(s.rows):
        last = i == len(s.rows) - 1
        cells = [s.z_name if last else s.basis[i]]
        for j, v in enumerate(row):
            t = fmt(v, decimals)
            cells.append(f"[{t}]" if s.pivot == (i, j) else t)
        if s.ratios:
            cells.append("" if last else ("-" if s.ratios[i] is None else fmt(s.ratios[i], decimals)))
        body.append(cells)
    w = [max(len(r[k]) for r in [head] + body) for k in range(len(head))]
    line = lambda r: " | ".join(c.ljust(w[k]) if k == 0 else c.rjust(w[k]) for k, c in enumerate(r))
    out.append(line(head))
    out += [line(r) for r in body[:-1]]
    out.append("-+-".join("-" * x for x in w))
    out.append(line(body[-1]))
    return "\n".join(out)
