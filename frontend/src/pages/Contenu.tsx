import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, ShieldCheck } from "lucide-react";
import { useState, type ReactNode } from "react";
import { Link, useParams } from "react-router-dom";
import { api, LIBELLES_TYPE, type ContenuDetail, type StatutSQL } from "../api";
import {
  Bouton,
  Champ,
  classeSaisie,
  date,
  Etat,
  MessageErreur,
  Pastille,
  Titre,
} from "../components/ui";
import { peutValider, useSession } from "../session";

type Dict = Record<string, unknown>;

function Bloc({ titre, children }: { titre: string; children: ReactNode }) {
  return (
    <section className="border-t border-trait pt-3">
      <h2 className="mb-2 text-sm font-semibold tracking-wide text-gris uppercase">{titre}</h2>
      <div className="space-y-2 text-sm">{children}</div>
    </section>
  );
}

function Texte({ valeur }: { valeur: unknown }) {
  if (valeur === undefined || valeur === null || valeur === "") return null;
  const texte = typeof valeur === "string" ? valeur : JSON.stringify(valeur, null, 2);
  const code = texte.includes("\n") && /def |print\(|=|```/.test(texte);
  return code ? (
    <pre className="chiffres overflow-x-auto border border-trait bg-white p-3 text-xs whitespace-pre-wrap">{texte}</pre>
  ) : (
    <p className="whitespace-pre-wrap">{texte}</p>
  );
}

function Enonce({ contenu }: { contenu: Dict }) {
  const c = (contenu.content ?? {}) as Dict;
  const options = ["a", "b", "c", "d"].filter((l) => c[`option_${l}`]);
  return (
    <>
      <Texte valeur={c.title} />
      <Texte valeur={c.question ?? c.statement ?? c.summary} />
      {options.length > 0 && (
        <ol className="space-y-1">
          {options.map((l) => (
            <li key={l} className={c.correct_answer === l.toUpperCase() ? "font-semibold text-valide" : ""}>
              {l.toUpperCase()}. {String(c[`option_${l}`])}
              {c.correct_answer === l.toUpperCase() && " (bonne réponse)"}
            </li>
          ))}
        </ol>
      )}
      {Array.isArray(c.key_points) && (
        <ul className="list-disc pl-5">
          {(c.key_points as unknown[]).map((p, i) => <li key={i}>{String(p)}</li>)}
        </ul>
      )}
      {c.expected_answer !== undefined && (
        <>
          <p className="font-medium">Réponse attendue</p>
          <Texte valeur={c.expected_answer} />
        </>
      )}
      {c.solution_code !== undefined && <Texte valeur={c.solution_code} />}
      {c.explanation !== undefined && (
        <>
          <p className="font-medium">Explication</p>
          <Texte valeur={c.explanation} />
        </>
      )}
    </>
  );
}

function Critique({ id }: { id: string }) {
  const requete = useQuery({ queryKey: ["critiques", id], queryFn: () => api.critiques(id) });
  return (
    <Etat
      chargement={requete.isLoading}
      erreur={requete.error}
      donnees={requete.data}
      vide="Aucun avis du critique : contenu importé ou antérieur à la génération par l'API."
    >
      {(avis) =>
        avis.map((a) => (
          <div key={a.review_id} className="space-y-1">
            <p>
              Décision : <strong>{a.decision}</strong>
              {typeof a.critique.score === "number" && (
                <span className="chiffres"> · score {String(a.critique.score)}/100</span>
              )}
            </p>
            <Texte valeur={a.critique.feedback ?? a.critique.summary} />
          </div>
        ))
      }
    </Etat>
  );
}


function Validation({ contenu }: { contenu: ContenuDetail }) {
  const client = useQueryClient();
  const [statut, setStatut] = useState<StatutSQL>("approved");
  const [commentaire, setCommentaire] = useState("");
  const [forcer, setForcer] = useState(false);
  const verification = useMutation({
    mutationFn: () => api.verifier(contenu.content_id),
    onSuccess: () => client.invalidateQueries({ queryKey: ["contenu", contenu.content_id] }),
  });
  const revue = useMutation({
    mutationFn: () => api.valider(contenu.content_id, statut, commentaire, forcer),
    onSuccess: () => {
      setCommentaire("");
      client.invalidateQueries();
    },
  });

  return (
    <Bloc titre="Validation enseignant">
      <Bouton variante="secondaire" onClick={() => verification.mutate()} disabled={verification.isPending}>
        <ShieldCheck aria-hidden className="size-4" />
        {verification.isPending ? "Vérification…" : "Relancer la vérification scientifique"}
      </Bouton>
      {verification.error && <MessageErreur erreur={verification.error} />}
      <form
        className="grid gap-3 sm:grid-cols-2"
        onSubmit={(e) => {
          e.preventDefault();
          revue.mutate();
        }}
      >
        <Champ libelle="Décision">
          <select className={classeSaisie} value={statut} onChange={(e) => setStatut(e.target.value as StatutSQL)}>
            <option value="approved">Approuver</option>
            <option value="needs_revision">Demander une révision</option>
            <option value="rejected">Rejeter</option>
          </select>
        </Champ>
        <Champ libelle="Commentaire (obligatoire)">
          <input className={classeSaisie} required maxLength={2000} value={commentaire} onChange={(e) => setCommentaire(e.target.value)} />
        </Champ>
        <label className="flex items-center gap-2 text-sm sm:col-span-2">
          <input type="checkbox" checked={forcer} onChange={(e) => setForcer(e.target.checked)} />
          Forcer l'approbation malgré un rapport non concluant (tracé dans l'historique)
        </label>
        {revue.error && <div className="sm:col-span-2"><MessageErreur erreur={revue.error} /></div>}
        <Bouton type="submit" disabled={revue.isPending} className="sm:col-span-2 sm:justify-self-start">
          Enregistrer la décision
        </Bouton>
      </form>
    </Bloc>
  );
}

export function Contenu() {
  const { id = "" } = useParams();
  const { utilisateur } = useSession();
  const requete = useQuery({ queryKey: ["contenu", id], queryFn: () => api.contenu(id) });

  return (
    <section>
      <Link to="/banque" className="mb-4 inline-flex items-center gap-1 text-sm text-gris hover:text-nuit">
        <ArrowLeft aria-hidden className="size-4" /> Banque
      </Link>
      <Etat chargement={requete.isLoading} erreur={requete.error} donnees={requete.data} vide="Contenu introuvable.">
        {(c) => {
          const brut = c.contenu as Dict;
          const source = (brut.content ?? {}) as Dict;
          return (
            <>
              <Titre
                sous={
                  <span className="flex flex-wrap items-center gap-2">
                    <Pastille statut={c.statut} />
                    {LIBELLES_TYPE[c.type] ?? c.type} · {c.bloom} · {c.difficulte ?? "difficulté non estimée"}
                    <span className="chiffres text-xs">{c.content_id}</span>
                  </span>
                }
              >
                {c.concept}
              </Titre>
              <div className="grid gap-8 lg:grid-cols-2">
                <div className="space-y-6">
                  <Bloc titre="Énoncé">
                    <Enonce contenu={brut} />
                  </Bloc>
                  <Bloc titre="Passage source">
                    <p className="text-gris">
                      {String(brut.source_file ?? source.source_file ?? "Source inconnue")}
                      {brut.source_number !== undefined && `, ${brut.source_type === "slide" ? "diapositive" : "page"} ${String(brut.source_number)}`}
                    </p>
                    <Texte valeur={brut.evidence ?? source.evidence ?? "Aucun extrait enregistré."} />
                  </Bloc>
                </div>
                <div className="space-y-6">
                  <Bloc titre="Avis du critique">
                    <Critique id={c.content_id} />
                  </Bloc>
                  <Bloc titre="Rapport scientifique">
                    {c.rapport ? (
                      <>
                        <p>
                          <Pastille statut={c.rapport.statut === "verified" ? "approved" : c.rapport.statut} />{" "}
                          {c.rapport.statut} · {c.rapport.methode} · {date(c.rapport.verifie_le)}
                          {!c.rapport.a_jour && <strong className="text-erreur"> · périmé (contenu modifié)</strong>}
                        </p>
                        <Texte valeur={c.rapport.explication} />
                      </>
                    ) : (
                      <p className="text-gris">Aucun rapport : lancez la vérification.</p>
                    )}
                    {c.anomalies_bloquantes.map((a, i) => (
                      <p key={i} className="border-l-2 border-erreur pl-3">
                        <strong>{a.gravite}</strong> · {a.critere} : {a.description}
                      </p>
                    ))}
                  </Bloc>
                  {c.rapport_difficulte && (
                    <Bloc titre="Difficulté estimée">
                      <p>
                        <span className="chiffres">{c.rapport_difficulte.score.toFixed(2)}</span> ·{" "}
                        {c.rapport_difficulte.difficulte_estimee}
                        {!c.rapport_difficulte.alignee && " · écart avec la difficulté demandée"}
                      </p>
                      <Texte valeur={c.rapport_difficulte.recommandation} />
                    </Bloc>
                  )}
                  {peutValider(utilisateur) ? (
                    <Validation contenu={c} />
                  ) : (
                    <Bloc titre="Validation enseignant">
                      <p className="text-gris">Réservée aux comptes enseignant et administrateur.</p>
                    </Bloc>
                  )}
                  <Bloc titre="Historique">
                    {c.historique.length === 0 ? (
                      <p className="text-gris">Aucune décision.</p>
                    ) : (
                      <ul className="space-y-1">
                        {c.historique.map((r) => (
                          <li key={r.review_id}>
                            <span className="chiffres text-xs text-gris">{date(r.created_at)}</span> {r.reviewer} :{" "}
                            {r.previous_status} → {r.new_status} — {r.comment}
                          </li>
                        ))}
                      </ul>
                    )}
                  </Bloc>
                </div>
              </div>
            </>
          );
        }}
      </Etat>
    </section>
  );
}
