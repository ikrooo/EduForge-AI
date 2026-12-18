import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import {
  Bar, BarChart, CartesianGrid, ReferenceLine, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis,
} from "recharts";
import { api, type SessionDetail } from "../api";
import { Bouton, Champ, classeSaisie, date, Etat, MessageErreur, Titre } from "../components/ui";
import { peutValider, useSession } from "../session";

const nombre = (v: number | null) =>
  v === null ? "non calculable" : v.toLocaleString("fr-FR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

function Resultats({ session }: { session: SessionDetail }) {
  const points = session.items.filter((i) => i.p !== null && i.d !== null);
  const { effectif, spearman } = session.comparaison;
  return (
    <div className="min-w-0 space-y-10">
      {session.synthetique && (
        <p role="note" className="border-2 border-orange bg-creme px-4 py-3">
          <strong>Données synthétiques.</strong> Réponses simulées par un modèle de Rasch : elles démontrent les
          calculs et ne disent rien d'étudiants réels.
        </p>
      )}
      {session.avertissements.map((a) => (
        <p key={a} className="border-l-2 border-orange bg-creme px-3 py-2 text-sm">{a}</p>
      ))}
      <div className="grid gap-8 lg:grid-cols-2">
        <figure className="min-w-0">
          <figcaption className="mb-2 text-sm font-semibold">Difficulté (p) et discrimination (D) par question</figcaption>
          {points.length ? (
            <div className="h-64" aria-hidden>
              <ResponsiveContainer>
                <ScatterChart margin={{ left: 0, right: 12, top: 8, bottom: 16 }}>
                  <CartesianGrid stroke="var(--color-trait)" />
                  <XAxis type="number" dataKey="p" name="p" domain={[0, 1]} label={{ value: "p : part de bonnes réponses", position: "bottom", offset: 0 }} />
                  <YAxis type="number" dataKey="d" name="D" domain={[-1, 1]} width={40} />
                  <ReferenceLine y={0.2} stroke="var(--color-erreur)" strokeDasharray="4 4" />
                  <Tooltip formatter={(v) => nombre(Number(v))} />
                  <Scatter data={points} fill="var(--color-nuit)" isAnimationActive={false} />
                </ScatterChart>
              </ResponsiveContainer>
            </div>
          ) : <p className="text-gris">Discrimination non calculable : effectif insuffisant ou scores tous égaux.</p>}
          <p className="text-xs text-gris">Sous le trait pointillé (D = 0,20), la question est à revoir.</p>
        </figure>
        <figure className="min-w-0">
          <figcaption className="mb-2 text-sm font-semibold">Distribution des scores</figcaption>
          <div className="h-64" aria-hidden>
            <ResponsiveContainer>
              <BarChart data={session.distribution} margin={{ left: 0, right: 12, top: 8, bottom: 16 }}>
                <CartesianGrid stroke="var(--color-trait)" vertical={false} />
                <XAxis dataKey="score" label={{ value: "Bonnes réponses", position: "bottom", offset: 0 }} />
                <YAxis allowDecimals={false} width={40} />
                <Tooltip />
                <Bar dataKey="effectif" name="Participants" fill="var(--color-nuit)" isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p className="sr-only">{session.distribution.map((e) => `score ${e.score} : ${e.effectif}`).join(", ")}</p>
        </figure>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <caption className="sr-only">Indicateurs par question</caption>
          <thead className="border-b border-trait text-gris">
            <tr>{["Question", "Réponses", "p", "Niveau observé", "Score estimé", "D", "Point-bisérial corrigé", "Lecture"].map((c) => (
              <th key={c} scope="col" className="py-2 pr-4 font-medium">{c}</th>))}</tr>
          </thead>
          <tbody>
            {[...session.items].sort((a, b) => (a.d ?? 2) - (b.d ?? 2)).map((i) => (
              <tr key={i.item} className="border-b border-trait">
                <td className="py-2 pr-4">{i.notion ?? "Variante"}<span className="chiffres block text-xs text-gris">{i.item}</span></td>
                <td className="chiffres py-2 pr-4">{i.reponses}</td>
                <td className="chiffres py-2 pr-4">{nombre(i.p)}</td>
                <td className="py-2 pr-4">{i.niveau_observe ?? "—"}</td>
                <td className="chiffres py-2 pr-4">{i.score_estime === null ? "—" : nombre(i.score_estime)}</td>
                <td className="chiffres py-2 pr-4">{nombre(i.d)}</td>
                <td className="chiffres py-2 pr-4">{nombre(i.point_biserial)}</td>
                <td className="py-2">{i.diagnostic ?? "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="text-sm">
        Difficulté estimée et difficulté observée (1 − p) : corrélation de Spearman{" "}
        <span className="chiffres">{nombre(spearman)}</span>, sur {effectif} question{effectif > 1 ? "s" : ""}.
      </p>
      {session.nombre_rejets > 0 && (
        <details className="text-sm">
          <summary>{session.nombre_rejets} ligne(s) rejetée(s)</summary>
          <ul className="mt-2 list-disc pl-5">
            {session.rejets.map((r, n) => <li key={n}>Ligne {r.ligne} : {r.raison}</li>)}
          </ul>
        </details>
      )}
    </div>
  );
}

function Passations() {
  const client = useQueryClient();
  const sessions = useQuery({ queryKey: ["sessions"], queryFn: api.sessions });
  const [choix, setChoix] = useState<string | null>(null);
  const [titre, setTitre] = useState("");
  const [fichier, setFichier] = useState<File | null>(null);
  const [synthetique, setSynthetique] = useState(false);
  const id = choix ?? sessions.data?.[0]?.session_id ?? null;
  const detail = useQuery({ queryKey: ["session", id], queryFn: () => api.session(id!), enabled: id !== null });
  const onSuccess = (s: SessionDetail) => {
    setChoix(s.session_id);
    client.invalidateQueries({ queryKey: ["sessions"] });
  };
  const importer = useMutation({ mutationFn: () => api.importerSession(titre, fichier!, synthetique), onSuccess });
  const demo = useMutation({ mutationFn: api.demonstration, onSuccess });

  return (
    <>
      <form className="mb-10 grid min-w-0 gap-4 border border-trait bg-white p-5 md:grid-cols-2"
        onSubmit={(e) => { e.preventDefault(); importer.mutate(); }}>
        <Champ libelle="Titre de la passation">
          <input className={classeSaisie} required maxLength={120} value={titre} onChange={(e) => setTitre(e.target.value)} />
        </Champ>
        <Champ libelle="Réponses (CSV : participant;item;reponse)">
          <input className={`${classeSaisie} min-w-0 max-w-full`} type="file" accept=".csv,text/csv" required onChange={(e) => setFichier(e.target.files?.[0] ?? null)} />
        </Champ>
        <p className="text-sm text-gris md:col-span-2">
          Pseudonymes seulement : un fichier avec une colonne nom, prénom, e-mail ou CNE est refusé.
        </p>
        <label className="flex items-center gap-2 text-sm md:col-span-2">
          <input type="checkbox" checked={synthetique} onChange={(e) => setSynthetique(e.target.checked)} />
          Ces réponses sont simulées
        </label>
        {(importer.error ?? demo.error) && <div className="md:col-span-2"><MessageErreur erreur={importer.error ?? demo.error} /></div>}
        <div className="flex flex-wrap gap-3 md:col-span-2">
          <Bouton type="submit" disabled={importer.isPending || !fichier}>Importer</Bouton>
          <Bouton type="button" variante="secondaire" disabled={demo.isPending} onClick={() => demo.mutate()}>
            Créer une démonstration simulée
          </Bouton>
        </div>
      </form>
      <Etat chargement={sessions.isLoading} erreur={sessions.error} donnees={sessions.data} vide="Aucune passation importée.">
        {(liste) => (
          <div className="min-w-0 space-y-8">
            <Champ libelle="Passation affichée">
              <select className={classeSaisie} value={id ?? ""} onChange={(e) => setChoix(e.target.value)}>
                {liste.map((s) => (
                  <option key={s.session_id} value={s.session_id}>
                    {s.titre}, {date(s.cree_le)}, {s.participants} participants{s.synthetique ? " (synthétique)" : ""}
                  </option>
                ))}
              </select>
            </Champ>
            <Etat chargement={detail.isLoading} erreur={detail.error} donnees={detail.data} vide="">
              {(s) => <Resultats session={s} />}
            </Etat>
          </div>
        )}
      </Etat>
    </>
  );
}

export function Analytics() {
  const { utilisateur } = useSession();
  return (
    <section className="min-w-0">
      <Titre sous="Difficulté et discrimination observées après une passation.">Analytics</Titre>
      {peutValider(utilisateur) ? <Passations /> : <p>Réservée aux comptes enseignant et administrateur.</p>}
    </section>
  );
}
