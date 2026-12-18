"""Étape 16 : exactitude, accord entre évaluateurs, recopie du prompt."""

import json

import pytest

from agents.generation_schemas import GeneratedExercise, GeneratedQCM
from config import RESULTS_DIR
from evaluation.accuracy import accuracy_report, borne_inferieure, cohen_kappa
from evaluation.campaign import reponse_calculee
from tools.content_checks import check_content


def qcm(identifiant):
    items = json.loads((RESULTS_DIR / "generated_questions.json").read_text(encoding="utf-8"))
    return GeneratedQCM.model_validate(next(i for i in items if i["question_id"] == identifiant))


def exercice_pratique(**contenu):
    items = json.loads((RESULTS_DIR / "generated_exercises.json").read_text(encoding="utf-8"))
    charge = next(i for i in items if i["question_type"] == "pratique")
    charge["content"].update(contenu)
    return GeneratedExercise.model_validate(charge)


@pytest.mark.parametrize("corrects, borne", [(100, 0.970), (99, 0.953), (97, 0.924), (95, 0.898)])
def test_bornes_publiees_dans_le_plan(corrects, borne):
    assert borne_inferieure(corrects, 100) == pytest.approx(borne, abs=6e-4)


def test_borne_aux_limites():
    assert borne_inferieure(0, 10) == 0
    assert borne_inferieure(0, 0) is None


def test_non_verifiable_compte_au_denominateur():
    notes = (["correct"] * 95 + ["incorrect"] * 3 + ["non_verifiable"] * 2 + ["rejete"] * 20)
    r = accuracy_report(notes)
    assert (r.n_generes, r.n_rejetes, r.n_retenus) == (120, 20, 100)
    assert (r.corrects, r.incorrects, r.non_verifiables) == (95, 3, 2)
    assert r.exactitude == 0.95
    assert r.borne_inferieure == pytest.approx(0.898, abs=6e-4)


def test_aucun_contenu_retenu_et_note_inconnue():
    assert accuracy_report(["rejete"]).exactitude is None
    with pytest.raises(ValueError, match="inconnue"):
        accuracy_report(["presque"])


def test_kappa():
    assert cohen_kappa(list("aabb"), list("aabb")) == 1
    # accord observé 0,5 ; accord attendu 0,5
    assert cohen_kappa(list("aabb"), list("abab")) == 0
    assert cohen_kappa(list("aa"), list("aa")) is None
    with pytest.raises(ValueError):
        cohen_kappa(["a"], [])


def test_recopie_de_l_exemple_du_prompt_signalee():
    problemes = check_content(qcm("QCM-7314016d06cf"))
    assert any("exemple du prompt" in p.description for p in problemes)


def test_question_originale_non_signalee():
    for identifiant in ("QCM-7f72b0f7e736", "QCM-1dfad8555cb8"):
        assert not any("exemple du prompt" in p.description for p in check_content(qcm(identifiant)))


def test_reponse_calculee_par_la_sandbox():
    item = exercice_pratique(solution_code="print(2 + 3)", expected_answer="6")
    corrige, change = reponse_calculee(item)
    assert (corrige.content.expected_answer, change) == ("5", True)
    assert item.content.expected_answer == "6"


def test_reponse_inchangee_si_le_programme_echoue():
    item = exercice_pratique(solution_code="print(1 / 0)", expected_answer="6")
    assert reponse_calculee(item) == (item, False)
