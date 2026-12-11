# Solveur de programmes linéaires — méthode du simplexe

Application Python qui résout un programme linéaire par la méthode du simplexe
et affiche **chaque itération** du tableau. Disponible en console et avec une
interface graphique (Tkinter).

## Fonctionnalités
- Méthode des **deux phases** : contraintes ≤, ≥ et =, seconds membres négatifs
- Variables ≥ 0, ≤ 0 ou libres
- **Arithmétique exacte** (fractions) : aucune erreur d'arrondi
- Détection des problèmes **non bornés**, **infaisables**, des solutions
  **dégénérées**, des optima multiples et des contraintes redondantes
- Interface graphique : navigation pas à pas dans les tableaux (pivot, colonne
  entrante et ligne sortante colorés), affichage en décimales, 5 exemples intégrés

## Structure
- `simplex.py` : moteur de résolution
- `cli.py` : interface console
- `gui.py` : interface graphique Tkinter

## Utilisation
Python 3 requis, aucune dépendance à installer (Tkinter est fourni avec Python).

```
python cli.py    # version console
python gui.py    # version graphique
```

## Aperçu
![Interface graphique](screenshot.png)

## Auteur
Mhamed Ali Abbar — Génie Informatique, Université Centrale
