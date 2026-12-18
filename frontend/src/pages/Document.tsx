import { useMutation, useQuery } from "@tanstack/react-query";
import { Sparkles } from "lucide-react";
import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { api, ErreurAPI, LIBELLES_TYPE, type Difficulte, type TypeContenu } from "../api";
import { Bouton, Champ, classeSaisie, Etat, MessageErreur, Titre } from "../components/ui";

export function Document() {
  const { id = "" } = useParams();
  const naviguer = useNavigate();
  const document = useQuery({ queryKey: ["document", id], queryFn: () => api.document(id) });
  const objectifs = useQuery({
    queryKey: ["objectifs", id],
    queryFn: async () => {
      try {
        return (await api.objectifs(id)).objectifs;
      } catch (erreur) {
        if (erreur instanceof ErreurAPI && erreur.code === "analyse_absente") return [];
        throw erreur;
      }
    },
  });
  const [reglages, setReglages] = useState({
    objectif: 0,
    type: "qcm" as TypeContenu,
    difficulte: "Intermédiaire" as Difficulte,
    corrections_max: 2,
  });
  const analyse = useMutation({
    mutationFn: (relancer: boolean) => api.analyser(id, relancer),
    onSuccess: (tache) => naviguer(`/taches/${tache.job_id}`),
  });
  const generation = useMutation({
    mutationFn: () => api.generer({ document_id: id, ...reglages }),
    onSuccess: (tache) => naviguer(`/taches/${tache.job_id}`),
  });

  return (
    <section>
      <Etat chargement={document.isLoading} erreur={document.error} donnees={document.data} vide="Support introuvable.">
        {(d) => (
          <Titre sous={`${d.format.toUpperCase()} · ${d.sections ?? "?"} sections · ${d.mots ?? "?"} mots`}>
            {d.nom}
          </Titre>
        )}
      </Etat>

      <div className="grid gap-8 lg:grid-cols-[1fr_22rem]">
        <section aria-labelledby="titre-objectifs">
          <h2 id="titre-objectifs" className="mb-3 text-lg font-semibold">Objectifs d'apprentissage</h2>
          <Etat
            chargement={objectifs.isLoading}
            erreur={objectifs.error}
            donnees={objectifs.data}
            vide="Ce support n'a pas encore été analysé. L'analyse extrait les objectifs, les notions et le niveau de Bloom."
          >
            {(liste) => (
              <ol className="space-y-2">
                {liste.map((o) => (
                  <li key={o.index} className="border-l-2 border-trait pl-3">
                    <span className="chiffres text-xs text-gris">#{o.index} · {o.bloom} · {o.source_id}</span>
                    <p>{o.objectif}</p>
                    <p className="text-sm text-gris">Notion : {o.concept}</p>
                  </li>
                ))}
              </ol>
            )}
          </Etat>
          <div className="mt-4 flex flex-wrap gap-3">
            <Bouton variante="secondaire" onClick={() => analyse.mutate(false)} disabled={analyse.isPending}>
              Analyser le support
            </Bouton>
            {(objectifs.data?.length ?? 0) > 0 && (
              <Bouton variante="secondaire" onClick={() => analyse.mutate(true)} disabled={analyse.isPending}>
                Relancer l'analyse
              </Bouton>
            )}
          </div>
          {analyse.error && <div className="mt-3"><MessageErreur erreur={analyse.error} /></div>}
        </section>

        <form
          aria-labelledby="titre-studio"
          className="space-y-4 border border-trait bg-white p-5"
          onSubmit={(e) => {
            e.preventDefault();
            generation.mutate();
          }}
        >
          <h2 id="titre-studio" className="text-lg font-semibold">Studio de génération</h2>
          <Champ libelle="Objectif">
            <select
              className={classeSaisie}
              value={reglages.objectif}
              onChange={(e) => setReglages({ ...reglages, objectif: Number(e.target.value) })}
              disabled={!objectifs.data?.length}
            >
              {objectifs.data?.map((o) => (
                <option key={o.index} value={o.index}>#{o.index} {o.objectif.slice(0, 70)}</option>
              ))}
            </select>
          </Champ>
          <Champ libelle="Type de contenu">
            <select
              className={classeSaisie}
              value={reglages.type}
              onChange={(e) => setReglages({ ...reglages, type: e.target.value as TypeContenu })}
            >
              {(["qcm", "theorique", "pratique", "fiche_revision"] as const).map((t) => (
                <option key={t} value={t}>{LIBELLES_TYPE[t]}</option>
              ))}
            </select>
          </Champ>
          <Champ libelle="Difficulté visée">
            <select
              className={classeSaisie}
              value={reglages.difficulte}
              onChange={(e) => setReglages({ ...reglages, difficulte: e.target.value as Difficulte })}
            >
              {["Facile", "Intermédiaire", "Difficile"].map((d) => <option key={d}>{d}</option>)}
            </select>
          </Champ>
          <Champ libelle="Corrections automatiques au plus">
            <input
              className={classeSaisie}
              type="number"
              min={0}
              max={3}
              value={reglages.corrections_max}
              onChange={(e) => setReglages({ ...reglages, corrections_max: Number(e.target.value) })}
            />
          </Champ>
          {generation.error && <MessageErreur erreur={generation.error} />}
          <Bouton type="submit" disabled={generation.isPending || !objectifs.data?.length}>
            <Sparkles aria-hidden className="size-4" /> Générer
          </Bouton>
          <p className="text-xs text-gris">
            Le contenu généré reste en attente : il doit être relu et approuvé par un enseignant.
          </p>
        </form>
      </div>
    </section>
  );
}
