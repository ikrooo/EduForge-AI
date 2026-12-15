import dspy


class PedagogicalQA(dspy.Signature):
    """
    Repondre correctement a une question pedagogique
    en utilisant le passage du cours fourni.

    Respecter le domaine et les consignes de la question.
    Ne pas inventer de donnees ou de formules.

    Fournir uniquement la reponse finale concise.
    Pour un calcul, utiliser une expression mathematique
    explicite et respecter les unites demandees.
    """

    domain: str = dspy.InputField(
        desc="Domaine pedagogique."
    )

    passage: str = dspy.InputField(
        desc="Passage de reference du cours."
    )

    question: str = dspy.InputField(
        desc="Question pedagogique a traiter."
    )

    answer: str = dspy.OutputField(
        desc="Reponse finale exacte et concise."
    )
