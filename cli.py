"""
cli.py — Interface console du solveur de programmes linéaires (méthode du simplexe).
Lancer :  python cli.py
"""
import sys
from fractions import Fraction as F
from simplex import Problem, solve, format_step


# ---------- saisie ----------
def ask(prompt, parse):
    while True:
        try:
            return parse(input(prompt).strip())
        except (ValueError, ZeroDivisionError):
            print("  Entrée invalide, réessayez.")


def choice(mapping):
    def parse(s):
        if s not in mapping:
            raise ValueError
        return mapping[s]
    return parse


def pos_int(s):
    if int(s) < 1:
        raise ValueError
    return int(s)


def vector(size):
    def parse(s):
        vals = [F(t.replace(",", ".")) for t in s.replace(";", " ").split()]
        if len(vals) != size:
            raise ValueError
        return vals
    return parse


# ---------- affichage du problème ----------
def linear(coefs):
    s = ""
    for j, a in enumerate(coefs):
        if a == 0:
            continue
        mag = abs(a)
        term = f"x{j + 1}" if mag == 1 else f"{mag} x{j + 1}"
        s += (" - " if a < 0 else " + ") + term if s else ("-" if a < 0 else "") + term
    return s or "0"


def show_problem(p):
    print("\nProblème saisi :")
    print(f"  {p.sense} z = {linear(p.c)}")
    for row, op, bi in zip(p.A, p.ops, p.b):
        print(f"    {linear(row)} {op} {bi}")
    sign = {">=0": ">= 0", "<=0": "<= 0", "libre": "libre"}
    print("  " + ", ".join(f"x{j + 1} {sign[t]}" for j, t in enumerate(p.var_types)))


def val(v):
    return str(v) + (f"  (≈ {float(v):.4f})" if v.denominator != 1 else "")


# ---------- programme principal ----------
def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print("=== Résolution d'un programme linéaire - méthode du simplexe ===\n")

    sense = ask("1) Type du problème (1 = maximisation, 2 = minimisation) : ",
                choice({"1": "max", "2": "min"}))
    n = ask("2) Nombre de variables : ", pos_int)
    m = ask("3) Nombre de contraintes : ", pos_int)

    print(f"4) Matrice A : une ligne par contrainte, {n} coefficients séparés par des espaces")
    A = [ask(f"   Ligne {i + 1} : ", vector(n)) for i in range(m)]

    print("5) Type de chaque contrainte (1 = ≤, 2 = ≥, 3 = =)")
    ops = [ask(f"   Contrainte {i + 1} : ", choice({"1": "<=", "2": ">=", "3": "="}))
           for i in range(m)]

    print("6) Positivité de chaque variable (1 = x ≥ 0, 2 = x ≤ 0, 3 = libre)")
    types = [ask(f"   x{j + 1} : ", choice({"1": ">=0", "2": "<=0", "3": "libre"}))
             for j in range(n)]

    b = ask(f"   Second membre b ({m} valeurs) : ", vector(m))
    c = ask(f"   Fonction objectif c ({n} coefficients) : ", vector(n))
    dec = ask("   Tableaux en décimales ? (o/n) : ", choice({"o": True, "n": False}))

    p = Problem(sense, c, A, ops, b, types)
    show_problem(p)
    res = solve(p)

    if res.model:
        print("\nMise sous forme standard :")
        for line in res.model:
            print("  -", line)

    print("\n7) ITÉRATIONS")
    for s in res.steps:
        print("\n" + format_step(s, dec))

    print("\n8) RÉSULTAT")
    if res.status == "optimal":
        print("Solution optimale :")
        for j, v in enumerate(res.x):
            print(f"  x{j + 1} = {val(v)}")
        print(f"  z* = {val(res.z)}")
    elif res.status == "unbounded":
        print("Le problème est NON BORNÉ : pas d'optimum fini.")
    else:
        print("Le problème est INFAISABLE : aucune solution ne vérifie toutes les contraintes.")
    for note in res.notes:
        print("  Remarque :", note)


if __name__ == "__main__":
    main()
