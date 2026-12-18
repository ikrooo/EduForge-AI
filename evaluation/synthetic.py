"""Réponses simulées par un modèle de Rasch (lot 15.3).

Ces données servent à démontrer les calculs. Elles ne disent rien de
vrais étudiants ni de la qualité des questions.
"""

import random
from math import exp


def simuler_rasch(difficultes, participants, graine):
    """Liste (participant, item, juste) ; P(juste) = 1 / (1 + exp(b - theta))."""
    alea = random.Random(graine)
    lignes = []
    for n in range(1, participants + 1):
        theta = alea.gauss(0, 1)
        for item, b in difficultes.items():
            lignes.append((f"SYN-{n:04d}", item, alea.random() < 1 / (1 + exp(b - theta))))
    return lignes
