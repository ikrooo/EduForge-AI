import { useMutation } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "../api";
import { Bouton, Champ, classeSaisie, MessageErreur, Titre } from "../components/ui";

const DOMAINES = {
  mathematiques: "Mathématiques",
  python: "Python",
  cybersecurite: "Cybersécurité",
  genie_electrique: "Génie électrique",
  management: "Management",
};

export function Assistant() {
  const [domaine, setDomaine] = useState("python");
  const [passage, setPassage] = useState("");
  const [question, setQuestion] = useState("");
  const reponse = useMutation({ mutationFn: () => api.assistant(domaine, passage, question) });

  return (
    <section className="max-w-3xl">
      <Titre sous="Programme DSPy optimisé : il répond à partir du passage fourni. Sa réponse n'est pas vérifiée.">
        Assistant pédagogique
      </Titre>
      <form
        className="space-y-4"
        onSubmit={(e) => {
          e.preventDefault();
          reponse.mutate();
        }}
      >
        <Champ libelle="Domaine">
          <select className={classeSaisie} value={domaine} onChange={(e) => setDomaine(e.target.value)}>
            {Object.entries(DOMAINES).map(([cle, nom]) => <option key={cle} value={cle}>{nom}</option>)}
          </select>
        </Champ>
        <Champ libelle={`Passage du cours (${passage.length}/12000)`}>
          <textarea className={`${classeSaisie} min-h-40`} required maxLength={12000} value={passage} onChange={(e) => setPassage(e.target.value)} />
        </Champ>
        <Champ libelle="Question">
          <input className={classeSaisie} required maxLength={2000} value={question} onChange={(e) => setQuestion(e.target.value)} />
        </Champ>
        {reponse.error && <MessageErreur erreur={reponse.error} />}
        <Bouton type="submit" disabled={reponse.isPending}>{reponse.isPending ? "Réponse en cours…" : "Demander"}</Bouton>
      </form>
      {reponse.data && (
        <article aria-live="polite" className="mt-8 border-t border-trait pt-4">
          <h2 className="mb-2 text-sm font-semibold tracking-wide text-gris uppercase">Réponse</h2>
          <p className="whitespace-pre-wrap">{reponse.data.reponse}</p>
          {reponse.data.validation_humaine_requise && (
            <p className="mt-3 border-l-2 border-orange bg-creme px-3 py-2 text-sm">
              Validation humaine requise avant tout usage pédagogique.
            </p>
          )}
        </article>
      )}
    </section>
  );
}
