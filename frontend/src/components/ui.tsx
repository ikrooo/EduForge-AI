import { AlertTriangle, Loader2 } from "lucide-react";
import type { ReactNode } from "react";
import { ErreurAPI, LIBELLES_STATUT } from "../api";

/** Les quatre etats d'une page : chargement, erreur, vide, donnees. */
export function Etat<T>({
  chargement,
  erreur,
  donnees,
  vide,
  estVide = (d) => Array.isArray(d) && d.length === 0,
  children,
}: {
  chargement: boolean;
  erreur: unknown;
  donnees: T | undefined;
  vide: string;
  estVide?: (d: T) => boolean;
  children: (d: T) => ReactNode;
}) {
  if (chargement) {
    return (
      <p role="status" className="flex items-center gap-2 py-8 text-gris">
        <Loader2 aria-hidden className="size-4 animate-spin" /> Chargement…
      </p>
    );
  }
  if (erreur) return <MessageErreur erreur={erreur} />;
  if (donnees === undefined || estVide(donnees)) {
    return <p className="py-8 text-gris">{vide}</p>;
  }
  return <>{children(donnees)}</>;
}

export function MessageErreur({ erreur }: { erreur: unknown }) {
  const message =
    erreur instanceof ErreurAPI
      ? erreur.message
      : "Erreur inattendue. Rechargez la page.";
  return (
    <p
      role="alert"
      className="flex items-start gap-2 border-l-2 border-erreur bg-white px-3 py-2 text-erreur"
    >
      <AlertTriangle aria-hidden className="mt-1 size-4 shrink-0" />
      <span>{message}</span>
    </p>
  );
}

const TEINTES: Record<string, string> = {
  approved: "border-valide text-valide",
  succeeded: "border-valide text-valide",
  rejected: "border-erreur text-erreur",
  failed: "border-erreur text-erreur",
  interrupted: "border-erreur text-erreur",
};

export function Pastille({ statut }: { statut: string }) {
  return (
    <span
      className={`inline-block rounded-full border px-2 py-0.5 text-xs font-medium whitespace-nowrap ${
        TEINTES[statut] ?? "border-trait text-gris"
      }`}
    >
      {LIBELLES_STATUT[statut] ?? statut}
    </span>
  );
}

export function Titre({ children, sous }: { children: ReactNode; sous?: ReactNode }) {
  return (
    <header className="mb-6 border-b border-trait pb-4">
      <h1 className="text-3xl font-semibold tracking-tight text-nuit">{children}</h1>
      {sous && <p className="mt-1 text-gris">{sous}</p>}
    </header>
  );
}

export function Bouton({
  variante = "principal",
  className = "",
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement> & {
  variante?: "principal" | "secondaire" | "danger";
}) {
  const styles = {
    principal: "bg-orange text-nuit hover:bg-orange-fonce",
    secondaire: "border border-trait bg-white text-nuit hover:border-nuit",
    danger: "border border-erreur bg-white text-erreur hover:bg-erreur/5",
  }[variante];
  return (
    <button
      {...props}
      className={`inline-flex items-center gap-2 rounded-full px-4 py-2 text-sm font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-50 ${styles} ${className}`}
    />
  );
}

export function Champ({
  libelle,
  children,
}: {
  libelle: string;
  children: ReactNode;
}) {
  return (
    <label className="flex flex-col gap-1 text-sm">
      <span className="font-medium">{libelle}</span>
      {children}
    </label>
  );
}

export const classeSaisie =
  "rounded-md border border-trait bg-white px-3 py-2 text-base text-nuit";

/** Fonction sans backend : signalee, jamais simulee. */
export function Indisponible({ titre, raison }: { titre: string; raison: string }) {
  return (
    <section>
      <Titre>{titre}</Titre>
      <p className="max-w-prose border-l-2 border-orange bg-creme px-4 py-3">
        <strong>Indisponible.</strong> {raison}
      </p>
    </section>
  );
}

export function date(texte: string | number | null) {
  if (texte === null) return "—";
  const valeur = typeof texte === "number" ? new Date(texte * 1000) : new Date(texte);
  return Number.isNaN(valeur.getTime())
    ? String(texte)
    : valeur.toLocaleString("fr-FR", { dateStyle: "short", timeStyle: "short" });
}
