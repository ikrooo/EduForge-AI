import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useMemo, useState } from "react";
import {
  api,
  LIBELLES_TYPE,
  telechargerExport,
  type DemandeExport,
  type FormatExport,
} from "../api";
import { Bouton, Champ, classeSaisie, date, Etat, MessageErreur, Pastille, Titre } from "../components/ui";
import { peutValider, useSession } from "../session";

const FORMATS: Record<FormatExport, { nom: string; corriges: boolean }> = {
  moodle_xml: { nom: "Moodle XML", corriges: true },
  gift: { nom: "GIFT (Moodle)", corriges: true },
  docx: { nom: "Word (DOCX)", corriges: false },
  latex: { nom: "LaTeX", corriges: false },
};

interface Ligne {
  id: string;
  libelle: string;
  type: string;
  statut: string;
}

export function Exports() {
  const { utilisateur } = useSession();
  const enseignant = peutValider(utilisateur);
  const client = useQueryClient();
  const contenus = useQuery({ queryKey: ["contenus", {}], queryFn: () => api.contenus({}) });
  const variantes = useQuery({ queryKey: ["variantes"], queryFn: () => api.variantes() });
  const journal = useQuery({ queryKey: ["exports"], queryFn: api.journalExports });

  const [format, setFormat] = useState<FormatExport>(enseignant ? "moodle_xml" : "docx");
  const [version, setVersion] = useState<"etudiant" | "enseignant">("etudiant");
  const [categorie, setCategorie] = useState("EduForge");
  const [brouillon, setBrouillon] = useState(false);
  const [choisis, setChoisis] = useState<Set<string>>(new Set());

  const lignes = useMemo<Ligne[] | undefined>(() => {
    if (!contenus.data || !variantes.data) return undefined;
    return [
      ...contenus.data.map((c) => ({
        id: c.content_id, libelle: c.concept, type: LIBELLES_TYPE[c.type] ?? c.type, statut: c.statut,
      })),
      ...variantes.data.map((v) => ({
        id: v.variant_id, libelle: v.original_id ?? v.template_id ?? "",
        type: `Variante : ${LIBELLES_TYPE[v.variant_type]}`, statut: v.statut,
      })),
    ].filter((l) => brouillon || l.statut === "approved");
  }, [contenus.data, variantes.data, brouillon]);

  const export_ = useMutation({
    mutationFn: (demande: DemandeExport) => telechargerExport(demande),
    onSuccess: ({ fichier, nom }) => {
      const lien = document.createElement("a");
      lien.href = URL.createObjectURL(fichier);
      lien.download = nom;
      lien.click();
      URL.revokeObjectURL(lien.href);
      client.invalidateQueries({ queryKey: ["exports"] });
    },
  });

  const avecCorriges = FORMATS[format].corriges || version === "enseignant";
  const visibles = lignes?.filter((l) => choisis.has(l.id)) ?? [];

  const basculer = (id: string) =>
    setChoisis((avant) => {
      const apres = new Set(avant);
      if (apres.has(id)) apres.delete(id);
      else apres.add(id);
      return apres;
    });

  return (
    <section>
      <Titre sous="Seuls les contenus approuvés par un enseignant sont exportés, sauf en mode brouillon.">
        Exports
      </Titre>

      <form
        className="mb-10 grid min-w-0 gap-4 border border-trait bg-white p-5 md:grid-cols-2"
        onSubmit={(e) => {
          e.preventDefault();
          export_.mutate({ format, version, categorie, brouillon, contenus: visibles.map((l) => l.id) });
        }}
      >
        <Champ libelle="Format">
          <select className={classeSaisie} value={format} onChange={(e) => setFormat(e.target.value as FormatExport)}>
            {Object.entries(FORMATS).map(([cle, f]) => (
              <option key={cle} value={cle} disabled={f.corriges && !enseignant}>
                {f.nom}{f.corriges && !enseignant ? " (enseignants)" : ""}
              </option>
            ))}
          </select>
        </Champ>
        {FORMATS[format].corriges ? (
          <Champ libelle="Catégorie Moodle">
            <input className={classeSaisie} required maxLength={100} value={categorie} onChange={(e) => setCategorie(e.target.value)} />
          </Champ>
        ) : (
          <Champ libelle="Version">
            <select className={classeSaisie} value={version} onChange={(e) => setVersion(e.target.value as "etudiant" | "enseignant")}>
              <option value="etudiant">Étudiant : sans réponses ni corrigés</option>
              <option value="enseignant" disabled={!enseignant}>Enseignant : avec corrigés</option>
            </select>
          </Champ>
        )}
        <label className="flex items-center gap-2 text-sm md:col-span-2">
          <input type="checkbox" checked={brouillon} onChange={(e) => setBrouillon(e.target.checked)} />
          Inclure les contenus non validés (le fichier portera « BROUILLON, NON VALIDÉ »)
        </label>
        {avecCorriges && (
          <p className="border-l-2 border-orange bg-creme px-3 py-2 text-sm md:col-span-2">
            Ce fichier contient les bonnes réponses : ne le transmettez pas aux étudiants.
            {format === "gift" && " GIFT n'a pas de champ pour le corrigé des questions ouvertes : il est omis."}
          </p>
        )}
        {export_.error && <div className="md:col-span-2"><MessageErreur erreur={export_.error} /></div>}
        <div className="md:col-span-2">
          <Bouton type="submit" disabled={export_.isPending || visibles.length === 0}>
            Exporter {visibles.length} élément{visibles.length > 1 ? "s" : ""}
          </Bouton>
        </div>
      </form>

      <h2 className="mb-3 text-lg font-semibold">Contenus exportables</h2>
      <Etat
        chargement={contenus.isLoading || variantes.isLoading}
        erreur={contenus.error ?? variantes.error}
        donnees={lignes}
        vide={brouillon ? "La banque est vide." : "Aucun contenu approuvé. Cochez « brouillon » pour exporter des contenus non validés."}
      >
        {(donnees) => (
          <div className="mb-10 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <caption className="sr-only">Contenus et variantes à exporter</caption>
              <thead className="border-b border-trait text-gris">
                <tr>
                  <th scope="col" className="py-2 pr-4 font-medium">Choisir</th>
                  <th scope="col" className="py-2 pr-4 font-medium">Identifiant</th>
                  <th scope="col" className="py-2 pr-4 font-medium">Type</th>
                  <th scope="col" className="py-2 pr-4 font-medium">Notion ou origine</th>
                  <th scope="col" className="py-2 font-medium">Statut</th>
                </tr>
              </thead>
              <tbody>
                {donnees.map((l) => (
                  <tr key={l.id} className="border-b border-trait">
                    <td className="py-2 pr-4">
                      <input type="checkbox" aria-label={`Exporter ${l.id}`} checked={choisis.has(l.id)} onChange={() => basculer(l.id)} />
                    </td>
                    <td className="chiffres py-2 pr-4 text-xs">{l.id}</td>
                    <td className="py-2 pr-4">{l.type}</td>
                    <td className="py-2 pr-4">{l.libelle}</td>
                    <td className="py-2"><Pastille statut={l.statut} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Etat>

      <h2 className="mb-3 text-lg font-semibold">Journal des exports</h2>
      <Etat chargement={journal.isLoading} erreur={journal.error} donnees={journal.data} vide="Aucun export pour l'instant.">
        {(entrees) => (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <caption className="sr-only">Exports réalisés</caption>
              <thead className="border-b border-trait text-gris">
                <tr>
                  <th scope="col" className="py-2 pr-4 font-medium">Date</th>
                  <th scope="col" className="py-2 pr-4 font-medium">Compte</th>
                  <th scope="col" className="py-2 pr-4 font-medium">Format</th>
                  <th scope="col" className="py-2 pr-4 font-medium">Version</th>
                  <th scope="col" className="py-2 font-medium">Éléments</th>
                </tr>
              </thead>
              <tbody>
                {entrees.map((e, i) => (
                  <tr key={i} className="border-b border-trait">
                    <td className="chiffres py-2 pr-4 text-gris">{date(e.cree_le)}</td>
                    <td className="py-2 pr-4">{e.utilisateur ?? "compte supprimé"}</td>
                    <td className="py-2 pr-4">{FORMATS[e.format]?.nom ?? e.format}{e.brouillon ? " (brouillon)" : ""}</td>
                    <td className="py-2 pr-4">{FORMATS[e.format]?.corriges ? "enseignant" : e.version}</td>
                    <td className="chiffres py-2 text-xs">{e.contenus.join(", ")}</td>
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
