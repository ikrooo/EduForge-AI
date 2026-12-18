import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, LIBELLES_TYPE, TERMINAUX, type Tache } from "../api";
import { Bouton, date, Etat, MessageErreur, Pastille, Titre } from "../components/ui";

const LIBELLES_TACHE: Record<string, string> = {
  analyse: "Analyse",
  generation: "Génération",
  reformulation: "Reformulation",
};

export function Taches() {
  const requete = useQuery({ queryKey: ["taches"], queryFn: api.taches, refetchInterval: 5000 });
  return (
    <section>
      <Titre sous="Analyses, générations et reformulations : une seule s'exécute à la fois.">Tâches</Titre>
      <Etat chargement={requete.isLoading} erreur={requete.error} donnees={requete.data} vide="Aucune tâche lancée.">
        {(taches) => (
          <ul className="divide-y divide-trait border-y border-trait">
            {taches.map((t) => (
              <li key={t.job_id} className="flex flex-wrap items-center justify-between gap-2 py-3">
                <Link to={`/taches/${t.job_id}`} className="font-medium hover:underline">
                  {LIBELLES_TACHE[t.type]} <span className="chiffres text-xs text-gris">{t.job_id}</span>
                </Link>
                <span className="flex items-center gap-3">
                  <span className="chiffres text-xs text-gris">{date(t.cree_le)}</span>
                  <Pastille statut={t.statut} />
                </span>
              </li>
            ))}
          </ul>
        )}
      </Etat>
    </section>
  );
}

/** Suivi en direct : evenements recus par `?apres=<seq>`. */
export function SuiviTache() {
  const { id = "" } = useParams();
  const client = useQueryClient();
  const [evenements, setEvenements] = useState<NonNullable<Tache["evenements"]>>([]);
  const dernier = useRef(0);
  const requete = useQuery({
    queryKey: ["tache", id],
    queryFn: async () => {
      const tache = await api.tache(id, dernier.current);
      return tache;
    },
    refetchInterval: (q) => (q.state.data && TERMINAUX.includes(q.state.data.statut) ? false : 1500),
  });

  useEffect(() => {
    const nouveaux = requete.data?.evenements ?? [];
    if (nouveaux.length) {
      dernier.current = nouveaux[nouveaux.length - 1].seq;
      setEvenements((anciens) => [...anciens, ...nouveaux.filter((e) => e.seq > (anciens.at(-1)?.seq ?? 0))]);
    }
  }, [requete.data]);

  const annulation = useMutation({
    mutationFn: () => api.annuler(id),
    onSuccess: () => client.invalidateQueries({ queryKey: ["tache", id] }),
  });

  return (
    <section>
      <Etat chargement={requete.isLoading} erreur={requete.error} donnees={requete.data} vide="Tâche introuvable.">
        {(t) => {
          const contenu = t.resultat?.content_id as string | undefined;
          return (
            <>
              <Titre sous={<span className="flex items-center gap-2"><Pastille statut={t.statut} /><span className="chiffres text-xs">{t.job_id}</span></span>}>
                {LIBELLES_TACHE[t.type]}
                {typeof t.parametres.type === "string" && ` · ${LIBELLES_TYPE[t.parametres.type] ?? t.parametres.type}`}
              </Titre>
              {!TERMINAUX.includes(t.statut) && (
                <Bouton variante="danger" onClick={() => annulation.mutate()} disabled={annulation.isPending || t.annulation_demandee}>
                  {t.annulation_demandee ? "Annulation demandée" : "Annuler"}
                </Bouton>
              )}
              {annulation.error && <MessageErreur erreur={annulation.error} />}
              {t.erreur && <p role="alert" className="mt-4 border-l-2 border-erreur pl-3 text-erreur">{t.erreur.message}</p>}
              {contenu && (
                <p className="mt-4">
                  {t.resultat?.deja_existant ? "Contenu identique déjà en banque : " : "Contenu enregistré : "}
                  <Link className="font-medium underline" to={`/banque/${contenu}`}>{contenu}</Link>
                </p>
              )}
              {t.type === "reformulation" && t.statut === "succeeded" && (
                <p className="mt-4">
                  {String((t.resultat?.variantes as string[] | undefined)?.length ?? 0)} reformulation(s) enregistrée(s),
                  équivalence non démontrée. <Link className="underline" to="/variantes">Voir les variantes</Link>
                </p>
              )}
              <h2 className="mt-8 mb-3 text-lg font-semibold">Étapes</h2>
              <ol aria-live="polite" className="space-y-1 border-l border-trait pl-4">
                {evenements.map((e) => (
                  <li key={e.seq} className="text-sm">
                    <span className="chiffres text-xs text-gris">{new Date(e.horodatage * 1000).toLocaleTimeString("fr-FR")}</span>{" "}
                    <strong>{e.etape}</strong> {e.message}
                  </li>
                ))}
              </ol>
            </>
          );
        }}
      </Etat>
    </section>
  );
}
