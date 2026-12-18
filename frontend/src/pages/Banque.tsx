import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router-dom";
import { api, LIBELLES_STATUT, LIBELLES_TYPE } from "../api";
import { Champ, classeSaisie, date, Etat, Pastille, Titre } from "../components/ui";

export function Banque() {
  const [filtres, setFiltres] = useState({ q: "", type: "", statut: "", difficulte: "" });
  const requete = useQuery({
    queryKey: ["contenus", filtres],
    queryFn: () => api.contenus(filtres),
  });
  const changer = (cle: keyof typeof filtres) => (e: { target: { value: string } }) =>
    setFiltres({ ...filtres, [cle]: e.target.value });

  return (
    <section>
      <Titre sous="Contenus générés ou importés. Seul un enseignant peut les approuver.">
        Banque de questions
      </Titre>
      <form role="search" className="mb-6 grid gap-4 sm:grid-cols-4" onSubmit={(e) => e.preventDefault()}>
        <Champ libelle="Recherche">
          <input className={classeSaisie} value={filtres.q} onChange={changer("q")} maxLength={200} />
        </Champ>
        <Champ libelle="Type">
          <select className={classeSaisie} value={filtres.type} onChange={changer("type")}>
            <option value="">Tous</option>
            {["qcm", "theorique", "pratique", "fiche_revision"].map((t) => (
              <option key={t} value={t}>{LIBELLES_TYPE[t]}</option>
            ))}
          </select>
        </Champ>
        <Champ libelle="Statut">
          <select className={classeSaisie} value={filtres.statut} onChange={changer("statut")}>
            <option value="">Tous</option>
            {["pending_review", "approved", "needs_revision", "rejected"].map((s) => (
              <option key={s} value={s}>{LIBELLES_STATUT[s]}</option>
            ))}
          </select>
        </Champ>
        <Champ libelle="Difficulté">
          <select className={classeSaisie} value={filtres.difficulte} onChange={changer("difficulte")}>
            <option value="">Toutes</option>
            {["Facile", "Intermédiaire", "Difficile"].map((d) => (
              <option key={d}>{d}</option>
            ))}
          </select>
        </Champ>
      </form>
      <Etat
        chargement={requete.isLoading}
        erreur={requete.error}
        donnees={requete.data}
        vide="Aucun contenu ne correspond à ces filtres."
      >
        {(contenus) => (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <caption className="sr-only">Contenus de la banque</caption>
              <thead className="border-b border-trait text-gris">
                <tr>
                  <th scope="col" className="py-2 pr-4 font-medium">Notion</th>
                  <th scope="col" className="py-2 pr-4 font-medium">Type</th>
                  <th scope="col" className="py-2 pr-4 font-medium">Bloom</th>
                  <th scope="col" className="py-2 pr-4 font-medium">Difficulté</th>
                  <th scope="col" className="py-2 pr-4 font-medium">Vérification</th>
                  <th scope="col" className="py-2 pr-4 font-medium">Statut</th>
                  <th scope="col" className="py-2 font-medium">Créé le</th>
                </tr>
              </thead>
              <tbody>
                {contenus.map((c) => (
                  <tr key={c.content_id} className="border-b border-trait">
                    <td className="py-3 pr-4">
                      <Link className="font-medium underline-offset-2 hover:underline" to={`/banque/${c.content_id}`}>
                        {c.concept || c.content_id}
                      </Link>
                      <span className="chiffres block text-xs text-gris">{c.content_id}</span>
                    </td>
                    <td className="py-3 pr-4">{LIBELLES_TYPE[c.type] ?? c.type}</td>
                    <td className="py-3 pr-4">{c.bloom}</td>
                    <td className="py-3 pr-4">{c.difficulte ?? "—"}</td>
                    <td className="py-3 pr-4">{c.verification ?? "non vérifié"}</td>
                    <td className="py-3 pr-4"><Pastille statut={c.statut} /></td>
                    <td className="chiffres py-3 text-gris">{date(c.cree_le)}</td>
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
