import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, LIBELLES_TYPE, type ResultatVariantes, type Tache } from "../api";
import { Bouton, Champ, classeSaisie, date, Etat, MessageErreur, Pastille, Titre } from "../components/ui";

function Equivalence({ valeur, type }: { valeur: boolean | null; type: string }) {
  if (type !== "semantic") return <span className="text-gris">—</span>;
  return valeur ? (
    <span className="text-valide">démontrée</span>
  ) : (
    <span className="font-medium text-erreur">équivalence non démontrée</span>
  );
}

export function Variantes() {
  const client = useQueryClient();
  const naviguer = useNavigate();
  const liste = useQuery({ queryKey: ["variantes"], queryFn: () => api.variantes() });
  const modeles = useQuery({ queryKey: ["modeles"], queryFn: api.modeles });
  const [original, setOriginal] = useState({ id: "", type: "option_shuffle" as "option_shuffle" | "semantic", nombre: 3, graine: 42 });
  const [numerique, setNumerique] = useState({ modele: "", nombre: 3, graine: 42 });

  const creation = useMutation({
    mutationFn: () => api.creerVariantes(original.id.trim(), original.type, original.nombre, original.graine),
    onSuccess: (r: ResultatVariantes | Tache) => {
      if ("job_id" in r) naviguer(`/taches/${r.job_id}`);
      else client.invalidateQueries({ queryKey: ["variantes"] });
    },
  });
  const numeriques = useMutation({
    mutationFn: () => api.numeriques(numerique.modele || modeles.data?.[0]?.template_id || "", numerique.nombre, numerique.graine),
    onSuccess: () => client.invalidateQueries({ queryKey: ["variantes"] }),
  });

  const resultat = (r: ResultatVariantes | Tache | undefined) =>
    r && "creees" in r ? (
      <p role="status" className="text-sm text-valide">
        {r.creees} créée(s), {r.existantes} déjà présente(s). Elles restent à valider.
      </p>
    ) : null;

  return (
    <section>
      <Titre sous="Versions multiples d'un contenu. Toute variante reste un brouillon jusqu'à sa validation.">
        Variantes
      </Titre>
      <div className="mb-10 grid gap-6 lg:grid-cols-2">
        <form
          className="min-w-0 space-y-3 border border-trait bg-white p-5"
          onSubmit={(e) => {
            e.preventDefault();
            creation.mutate();
          }}
        >
          <h2 className="text-lg font-semibold">À partir d'un contenu</h2>
          <Champ libelle="Identifiant du contenu original">
            <input className={classeSaisie} required maxLength={100} placeholder="QCM-…" value={original.id} onChange={(e) => setOriginal({ ...original, id: e.target.value })} />
          </Champ>
          <Champ libelle="Type">
            <select className={classeSaisie} value={original.type} onChange={(e) => setOriginal({ ...original, type: e.target.value as "option_shuffle" | "semantic" })}>
              <option value="option_shuffle">Permutation des propositions (QCM)</option>
              <option value="semantic">Reformulation de l'énoncé (Ollama)</option>
            </select>
          </Champ>
          <div className="grid grid-cols-2 gap-3">
            <Champ libelle="Nombre">
              <input className={classeSaisie} type="number" min={1} max={10} value={original.nombre} onChange={(e) => setOriginal({ ...original, nombre: Number(e.target.value) })} />
            </Champ>
            <Champ libelle="Graine">
              <input className={classeSaisie} type="number" min={0} value={original.graine} onChange={(e) => setOriginal({ ...original, graine: Number(e.target.value) })} />
            </Champ>
          </div>
          {creation.error && <MessageErreur erreur={creation.error} />}
          {resultat(creation.data)}
          <Bouton type="submit" disabled={creation.isPending}>Créer les variantes</Bouton>
        </form>

        <form
          className="min-w-0 space-y-3 border border-trait bg-white p-5"
          onSubmit={(e) => {
            e.preventDefault();
            numeriques.mutate();
          }}
        >
          <h2 className="text-lg font-semibold">Variantes numériques</h2>
          <Champ libelle="Modèle paramétrique">
            <select className={classeSaisie} value={numerique.modele} onChange={(e) => setNumerique({ ...numerique, modele: e.target.value })}>
              {modeles.data?.map((m) => (
                <option key={m.template_id} value={m.template_id}>{m.domaine} · {m.concept}</option>
              ))}
            </select>
          </Champ>
          <div className="grid grid-cols-2 gap-3">
            <Champ libelle="Nombre">
              <input className={classeSaisie} type="number" min={1} max={10} value={numerique.nombre} onChange={(e) => setNumerique({ ...numerique, nombre: Number(e.target.value) })} />
            </Champ>
            <Champ libelle="Graine">
              <input className={classeSaisie} type="number" min={0} value={numerique.graine} onChange={(e) => setNumerique({ ...numerique, graine: Number(e.target.value) })} />
            </Champ>
          </div>
          <p className="text-xs text-gris">Les réponses sont calculées dans un processus isolé, jamais par le modèle.</p>
          {numeriques.error && <MessageErreur erreur={numeriques.error} />}
          {resultat(numeriques.data)}
          <Bouton type="submit" disabled={numeriques.isPending || !modeles.data?.length}>Générer</Bouton>
        </form>
      </div>

      <Etat chargement={liste.isLoading} erreur={liste.error} donnees={liste.data} vide="Aucune variante.">
        {(variantes) => (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <caption className="sr-only">Variantes de la banque</caption>
              <thead className="border-b border-trait text-gris">
                <tr>
                  <th scope="col" className="py-2 pr-4 font-medium">Variante</th>
                  <th scope="col" className="py-2 pr-4 font-medium">Type</th>
                  <th scope="col" className="py-2 pr-4 font-medium">Origine</th>
                  <th scope="col" className="py-2 pr-4 font-medium">Équivalence</th>
                  <th scope="col" className="py-2 pr-4 font-medium">Statut</th>
                  <th scope="col" className="py-2 font-medium">Créée le</th>
                </tr>
              </thead>
              <tbody>
                {variantes.map((v) => (
                  <tr key={v.variant_id} className="border-b border-trait">
                    <td className="chiffres py-3 pr-4 text-xs">{v.variant_id}</td>
                    <td className="py-3 pr-4">{LIBELLES_TYPE[v.variant_type]}</td>
                    <td className="py-3 pr-4">
                      {v.original_id ? <Link className="underline" to={`/banque/${v.original_id}`}>{v.original_id}</Link> : v.template_id}
                    </td>
                    <td className="py-3 pr-4"><Equivalence valeur={v.equivalence_demontree} type={v.variant_type} /></td>
                    <td className="py-3 pr-4"><Pastille statut={v.statut} /></td>
                    <td className="chiffres py-3 text-gris">{date(v.cree_le)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Etat>
    </section>
  );
}
