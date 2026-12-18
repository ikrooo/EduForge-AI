"""Exactitude d'un échantillon noté par des évaluateurs (lot 16.2)."""

from collections import Counter
from dataclasses import dataclass
from math import comb

NOTES = ("correct", "incorrect", "non_verifiable", "rejete")


@dataclass(frozen=True)
class AccuracyReport:
    n_generes: int
    n_rejetes: int
    n_retenus: int
    corrects: int
    incorrects: int
    non_verifiables: int
    exactitude: float | None
    borne_inferieure: float | None


def borne_inferieure(corrects, total, confiance=0.95):
    """Borne inférieure unilatérale de Clopper-Pearson.

    Plus petite proportion p pour laquelle observer au moins `corrects`
    réussites garde une probabilité de 1 - confiance.
    """
    if total == 0:
        return None
    if corrects == 0:
        return 0.0
    bas, haut = 0.0, 1.0
    for _ in range(60):
        p = (bas + haut) / 2
        queue = sum(comb(total, k) * p**k * (1 - p) ** (total - k) for k in range(corrects, total + 1))
        bas, haut = (p, haut) if queue < 1 - confiance else (bas, p)
    return (bas + haut) / 2


def accuracy_report(notes) -> AccuracyReport:
    """Un contenu non vérifiable compte au dénominateur ; un rejeté est publié à part."""
    compte = Counter(notes)
    inconnues = set(compte) - set(NOTES)
    if inconnues:
        raise ValueError(f"Note inconnue : {', '.join(sorted(inconnues))}.")
    retenus = compte.total() - compte["rejete"]
    corrects = compte["correct"]
    return AccuracyReport(
        n_generes=compte.total(), n_rejetes=compte["rejete"], n_retenus=retenus,
        corrects=corrects, incorrects=compte["incorrect"], non_verifiables=compte["non_verifiable"],
        exactitude=corrects / retenus if retenus else None,
        borne_inferieure=borne_inferieure(corrects, retenus))


def cohen_kappa(a, b):
    """Accord entre deux évaluateurs ; None si l'accord attendu vaut déjà 1."""
    if len(a) != len(b) or not a:
        raise ValueError("Deux listes non vides de même longueur attendues.")
    n = len(a)
    observe = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    attendu = sum(ca[c] * cb[c] for c in ca) / n**2
    return None if attendu == 1 else (observe - attendu) / (1 - attendu)
