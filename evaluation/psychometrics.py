"""Indicateurs psychométriques d'une passation (lot 15.2).

Une réponse vaut 1 (juste), 0 (fausse) ou None (manquante). Un indicateur
qui ne peut pas être calculé vaut None : il n'est jamais remplacé par 0.
"""

from math import sqrt

EFFECTIF_MIN_DISCRIMINATION = 10


def difficulty_index(item):
    """p = bonnes réponses / réponses valides."""
    valides = [r for r in item if r is not None]
    return sum(valides) / len(valides) if valides else None


def discrimination_index(item, totaux, fraction=0.27):
    """D = réussite du groupe supérieur moins celle du groupe inférieur.

    À score égal, l'ordre de la liste (pseudonymes triés) départage.
    """
    n = len(totaux)
    if n < EFFECTIF_MIN_DISCRIMINATION or len(set(totaux)) == 1:
        return None
    k = max(1, round(fraction * n))
    ordre = sorted(range(n), key=lambda i: -totaux[i])
    haut = difficulty_index([item[i] for i in ordre[:k]])
    bas = difficulty_index([item[i] for i in ordre[-k:]])
    return None if haut is None or bas is None else haut - bas


def pearson(x, y):
    n = len(x)
    if n < 2:
        return None
    mx, my = sum(x) / n, sum(y) / n
    vx = sum((a - mx) ** 2 for a in x)
    vy = sum((b - my) ** 2 for b in y)
    if vx == 0 or vy == 0:
        return None
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / sqrt(vx * vy)


def point_biserial_corrected(item, totaux):
    """Corrélation entre l'item et le total privé de cet item."""
    paires = [(r, t - r) for r, t in zip(item, totaux) if r is not None]
    return pearson([r for r, _ in paires], [t for _, t in paires])


def rangs(valeurs):
    """Rangs moyens en cas d'égalité."""
    ordre = sorted(range(len(valeurs)), key=lambda i: valeurs[i])
    resultat = [0.0] * len(valeurs)
    i = 0
    while i < len(ordre):
        j = i
        while j + 1 < len(ordre) and valeurs[ordre[j + 1]] == valeurs[ordre[i]]:
            j += 1
        for k in range(i, j + 1):
            resultat[ordre[k]] = (i + j) / 2 + 1
        i = j + 1
    return resultat


def spearman(x, y):
    """Corrélation de rang, à partir de trois couples."""
    return pearson(rangs(x), rangs(y)) if len(x) >= 3 else None


def niveau_observe(p):
    if p is None:
        return None
    return "Difficile" if p < 0.30 else "Intermédiaire" if p <= 0.70 else "Facile"


def diagnostic(d):
    if d is None:
        return None
    return "à examiner en priorité" if d < 0 else "à revoir" if d < 0.20 else "satisfaisant"
