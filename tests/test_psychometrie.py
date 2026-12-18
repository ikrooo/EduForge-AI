"""Étape 15 : import des réponses, indicateurs, données synthétiques."""

import pytest

from evaluation.psychometrics import (
    difficulty_index,
    discrimination_index,
    point_biserial_corrected,
    spearman,
)
from evaluation.responses import FichierRefuse, parse_responses_csv
from evaluation.synthetic import simuler_rasch


# --- 15.1 : import ---

@pytest.mark.parametrize("donnees", [
    "participant;item;reponse\nE1;Q1;A\nE2;Q1;b\n".encode(),
    "participant,item,reponse\nE1,Q1,A\nE2,Q1,b\n".encode("utf-8-sig"),
])
def test_separateur_et_bom(donnees):
    resultat = parse_responses_csv(donnees)
    assert resultat.lignes == [("E1", "Q1", "A"), ("E2", "Q1", "b")]
    assert resultat.rejets == []


def test_vide_manquant_et_doublon_signale():
    resultat = parse_responses_csv(
        b"participant;item;reponse\nE1;Q1;\nE1;Q1;A\nE2;;A\nE3;Q1\n")
    assert resultat.lignes == [("E1", "Q1", None)]
    assert [(r["ligne"], r["raison"]) for r in resultat.rejets] == [
        (3, "doublon"), (4, "participant ou item absent"), (5, "colonnes manquantes")]


@pytest.mark.parametrize("colonne", ["nom", "Prénom", "EMAIL", "cne"])
def test_colonne_personnelle_refusee(colonne):
    with pytest.raises(FichierRefuse, match="personnelle"):
        parse_responses_csv(f"participant;item;reponse;{colonne}\nE1;Q1;A;x\n".encode())


@pytest.mark.parametrize("donnees", [
    b"", b"a;b\n1;2\n", b"participant;item;reponse\n", "participant;item;r\xe9".encode("latin-1")])
def test_fichier_inexploitable(donnees):
    with pytest.raises(FichierRefuse):
        parse_responses_csv(donnees)


# --- 15.2 : indicateurs (exemples du plan) ---

def test_difficulte_ignore_les_manquants():
    assert difficulty_index([1, 1, 1, 0, None]) == 0.75
    assert difficulty_index([None, None]) is None


def test_discrimination_groupes_27_pourcent():
    assert discrimination_index([1] * 5 + [0] * 5, list(range(10, 0, -1))) == 1.0


def test_discrimination_petit_effectif_ou_totaux_egaux():
    assert discrimination_index([1, 0, 1], [3, 2, 1]) is None
    assert discrimination_index([1, 0] * 10, [4] * 20) is None


def test_item_constant():
    assert point_biserial_corrected([1] * 20, list(range(20))) is None


def test_score_restant_constant():
    assert point_biserial_corrected([1, 0] * 10, [5, 4] * 10) is None


def test_point_biserial_valeur_calculee_a_la_main():
    # restes 3,2,1,0 : r = cov / (sd sd) = 0,5 / (0,5 * 1,1180) = 0,8944
    assert point_biserial_corrected([1, 1, 0, 0], [4, 3, 1, 0]) == pytest.approx(0.8944, abs=1e-4)


def test_spearman():
    assert spearman([1, 2, 3], [10, 20, 90]) == pytest.approx(1)
    assert spearman([1, 2, 3], [3, 2, 1]) == pytest.approx(-1)
    assert spearman([1, 2], [1, 2]) is None
    assert spearman([1, 1, 1], [1, 2, 3]) is None


# --- 15.3 : Rasch ---

def test_rasch_reproductible_et_ordonne():
    b = {"facile": -2.0, "moyen": 0.0, "difficile": 2.0}
    a = simuler_rasch(b, 400, 7)
    assert a == simuler_rasch(b, 400, 7) != simuler_rasch(b, 400, 8)
    p = {i: difficulty_index([int(c) for _, x, c in a if x == i]) for i in b}
    assert p["facile"] > p["moyen"] > p["difficile"]
