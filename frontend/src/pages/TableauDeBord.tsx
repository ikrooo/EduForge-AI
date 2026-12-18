import { useQuery } from "@tanstack/react-query";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api, LIBELLES_STATUT, type TableauDeBord as Donnees } from "../api";
import { Etat, Titre } from "../components/ui";

const STATUTS = ["pending_review", "approved", "needs_revision", "rejected"];

function Chiffre({ valeur, libelle, accent = false }: { valeur: number; libelle: string; accent?: boolean }) {
  return (
    <div className="border-t border-trait pt-3">
      <p className={`chiffres text-4xl font-semibold ${accent ? "text-orange-fonce" : ""}`}>{valeur}</p>
      <p className="text-sm text-gris">{libelle}</p>
    </div>
  );
}

export function TableauDeBord() {
  const requete = useQuery({ queryKey: ["tableau"], queryFn: api.tableau });

  return (
    <section>
      <Titre sous="Contenus et variantes de la banque, par statut de validation.">
        Tableau de bord
      </Titre>
      <Etat
        chargement={requete.isLoading}
        erreur={requete.error}
        donnees={requete.data}
        vide="La banque est vide."
        estVide={(d: Donnees) => d.total_items === 0}
      >
        {(d) => {
          const series = STATUTS.map((statut) => ({
            statut: LIBELLES_STATUT[statut],
            Contenus: d.contents[statut] ?? 0,
            Variantes: d.variants[statut] ?? 0,
          }));
          return (
            <div className="space-y-10">
              <div className="grid gap-6 sm:grid-cols-3">
                <Chiffre valeur={d.total_items} libelle="éléments dans la banque" />
                <Chiffre valeur={d.approved_items} libelle="approuvés par un enseignant" accent />
                <Chiffre
                  valeur={d.total_items - d.approved_items}
                  libelle="à valider ou à reprendre"
                />
              </div>
              <figure>
                <figcaption className="mb-3 text-sm font-medium">Répartition par statut</figcaption>
                <div className="h-72" role="img" aria-label="Histogramme des contenus et variantes par statut">
                  <ResponsiveContainer>
                    <BarChart data={series}>
                      <CartesianGrid vertical={false} stroke="#e7e5e4" />
                      <XAxis dataKey="statut" tickLine={false} />
                      <YAxis allowDecimals={false} tickLine={false} axisLine={false} />
                      <Tooltip />
                      <Bar dataKey="Contenus" fill="#0f172a" />
                      <Bar dataKey="Variantes" fill="#f97316" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
                <table className="sr-only">
                  <caption>Données de l'histogramme</caption>
                  <tbody>
                    {series.map((s) => (
                      <tr key={s.statut}>
                        <th>{s.statut}</th>
                        <td>{s.Contenus} contenus</td>
                        <td>{s.Variantes} variantes</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </figure>
            </div>
          );
        }}
      </Etat>
    </section>
  );
}
