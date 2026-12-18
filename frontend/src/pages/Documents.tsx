import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Upload } from "lucide-react";
import { useRef, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { Bouton, date, Etat, MessageErreur, Titre } from "../components/ui";

export function Documents() {
  const client = useQueryClient();
  const champ = useRef<HTMLInputElement>(null);
  const [droits, setDroits] = useState(false);
  const requete = useQuery({ queryKey: ["documents"], queryFn: api.documents });
  const envoi = useMutation({
    mutationFn: (fichier: File) => api.importer(fichier),
    onSuccess: () => {
      if (champ.current) champ.current.value = "";
      client.invalidateQueries({ queryKey: ["documents"] });
    },
  });

  return (
    <section>
      <Titre sous="Supports PDF ou PowerPoint, 20 Mo au plus. Le texte est extrait par page ou par diapositive.">
        Cours
      </Titre>
      <form
        className="mb-8 space-y-3 border border-trait bg-white p-5"
        onSubmit={(e) => {
          e.preventDefault();
          const fichier = champ.current?.files?.[0];
          if (fichier) envoi.mutate(fichier);
        }}
      >
        <label className="block text-sm font-medium" htmlFor="fichier">Importer un support</label>
        <input id="fichier" ref={champ} type="file" accept=".pdf,.pptx" required className="block text-sm" />
        <label className="flex items-start gap-2 text-sm">
          <input type="checkbox" required checked={droits} onChange={(e) => setDroits(e.target.checked)} className="mt-1" />
          Je confirme disposer des droits d'utilisation de ce support à des fins pédagogiques.
        </label>
        {envoi.error && <MessageErreur erreur={envoi.error} />}
        {envoi.data && (
          <p role="status" className="text-sm text-valide">
            {envoi.data.deja_importe ? "Support déjà importé : " : "Importé : "}
            <Link className="underline" to={`/documents/${envoi.data.document_id}`}>{envoi.data.nom}</Link>
          </p>
        )}
        <Bouton type="submit" disabled={envoi.isPending || !droits}>
          <Upload aria-hidden className="size-4" />
          {envoi.isPending ? "Import…" : "Importer"}
        </Bouton>
      </form>
      <Etat chargement={requete.isLoading} erreur={requete.error} donnees={requete.data} vide="Aucun support importé.">
        {(documents) => (
          <ul className="divide-y divide-trait border-y border-trait">
            {documents.map((d) => (
              <li key={d.document_id} className="flex flex-wrap items-baseline justify-between gap-2 py-3">
                <Link to={`/documents/${d.document_id}`} className="font-medium hover:underline">{d.nom}</Link>
                <span className="chiffres text-xs text-gris">
                  {d.format.toUpperCase()} · {d.sections ?? "?"} sections · {d.mots ?? "?"} mots · {date(d.importe_le)}
                </span>
              </li>
            ))}
          </ul>
        )}
      </Etat>
    </section>
  );
}
