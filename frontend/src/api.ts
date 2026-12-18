// Client de l'API EduForge. Types ecrits d'apres backend/schemas.py.

export type Role = "auteur" | "enseignant" | "admin";
export type StatutSQL =
  | "pending_review"
  | "approved"
  | "rejected"
  | "needs_revision";
export type TypeContenu = "qcm" | "theorique" | "pratique" | "fiche_revision";
export type Difficulte = "Facile" | "Intermédiaire" | "Difficile";
export type StatutTache =
  | "queued"
  | "running"
  | "succeeded"
  | "failed"
  | "cancelled"
  | "interrupted";

export interface Utilisateur {
  user_id: string;
  username: string;
  display_name: string;
  role: Role;
}

export interface Sante {
  api: boolean;
  ollama: boolean;
  modeles_manquants: string[];
  sandbox: boolean;
}

export interface Document {
  document_id: string;
  nom: string;
  format: string;
  taille_octets: number | null;
  sections: number | null;
  mots: number | null;
  importe_par: string | null;
  importe_le: string;
}

export interface Import extends Document {
  deja_importe: boolean;
}

export interface DocumentDetaille extends Document {
  contenu: { type: string; numero: number; texte: string }[];
}

export interface Objectif {
  index: number;
  objectif: string;
  concept: string;
  bloom: string;
  source_id: string;
}

export interface Rapport {
  report_id: number;
  methode: string;
  statut: string;
  explication: string;
  verifie_le: string;
  a_jour: boolean;
  details: Record<string, unknown>;
}

export interface Revue {
  review_id: number;
  previous_status: string;
  new_status: string;
  reviewer: string;
  comment: string;
  created_at: string;
}

export interface ContenuResume {
  content_id: string;
  type: string;
  concept: string;
  bloom: string;
  difficulte: string | null;
  statut: StatutSQL;
  document_id: string | null;
  cree_le: string;
  verification: string | null;
}

export interface ContenuDetail extends ContenuResume {
  contenu: Record<string, unknown>;
  rapport: Rapport | null;
  rapport_difficulte: {
    score: number;
    difficulte_estimee: string;
    alignee: boolean;
    recommandation: string | null;
  } | null;
  anomalies_bloquantes: {
    critere: string;
    gravite: string;
    description: string;
    suggestion: string;
  }[];
  historique: Revue[];
}

export interface VarianteResume {
  variant_id: string;
  variant_type: "option_shuffle" | "numeric" | "semantic";
  original_id: string | null;
  template_id: string | null;
  statut: StatutSQL;
  cree_le: string;
  equivalence_demontree: boolean | null;
}

export interface Tache {
  job_id: string;
  type: "analyse" | "generation" | "reformulation";
  statut: StatutTache;
  parametres: Record<string, unknown>;
  cree_le: number;
  commence_le: number | null;
  termine_le: number | null;
  resultat: Record<string, unknown> | null;
  erreur: { code: string; message: string } | null;
  annulation_demandee: boolean;
  evenements?: { seq: number; etape: string; message: string; horodatage: number }[];
}

export interface TableauDeBord {
  contents: Record<string, number>;
  variants: Record<string, number>;
  total_items: number;
  approved_items: number;
}

export interface ResultatVariantes {
  creees: number;
  existantes: number;
  variantes: VarianteResume[];
}

export interface ModeleNumerique {
  template_id: string;
  domaine: string;
  concept: string;
  enonce: string;
}

/** Erreur uniforme de l'API : {code, message}. */
export class ErreurAPI extends Error {
  constructor(
    public statut: number,
    public code: string,
    message: string,
  ) {
    super(message);
  }
}

export async function appel<T>(
  chemin: string,
  options: RequestInit = {},
): Promise<T> {
  const entetes = new Headers(options.headers);
  if (options.body && typeof options.body === "string") {
    entetes.set("Content-Type", "application/json");
  }

  let reponse: Response;
  try {
    reponse = await fetch(chemin, {
      ...options,
      headers: entetes,
      credentials: "same-origin",
    });
  } catch {
    throw new ErreurAPI(
      0,
      "api_injoignable",
      "Le serveur EduForge ne répond pas. Lancez-le avec docker compose up.",
    );
  }

  if (reponse.status === 204) return undefined as T;

  const corps = await reponse.json().catch(() => null);

  if (!reponse.ok) {
    throw new ErreurAPI(
      reponse.status,
      corps?.code ?? "erreur",
      corps?.message ?? `Erreur ${reponse.status}.`,
    );
  }

  return corps as T;
}

const json = (corps: unknown) => JSON.stringify(corps);

export type FormatExport = "moodle_xml" | "gift" | "docx" | "latex";

export interface DemandeExport {
  format: FormatExport;
  version: "etudiant" | "enseignant";
  contenus: string[];
  categorie: string;
  brouillon: boolean;
}

export interface EntreeExport {
  cree_le: number;
  utilisateur: string | null;
  format: FormatExport;
  version: string;
  brouillon: boolean;
  contenus: string[];
}

/** Fichier d'export : le corps est binaire, l'erreur reste du JSON. */
export async function telechargerExport(
  demande: DemandeExport,
): Promise<{ fichier: Blob; nom: string }> {
  let reponse: Response;
  try {
    reponse = await fetch("/api/exports", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: json(demande),
      credentials: "same-origin",
    });
  } catch {
    throw new ErreurAPI(0, "api_injoignable", "Le serveur EduForge ne répond pas.");
  }
  if (!reponse.ok) {
    const corps = await reponse.json().catch(() => null);
    throw new ErreurAPI(
      reponse.status,
      corps?.code ?? "erreur",
      corps?.message ?? `Erreur ${reponse.status}.`,
    );
  }
  const disposition = reponse.headers.get("Content-Disposition") ?? "";
  const nom = /filename="([^"]+)"/.exec(disposition)?.[1] ?? "export";
  return { fichier: await reponse.blob(), nom };
}

export interface SessionResume {
  session_id: string;
  titre: string;
  cree_le: number;
  synthetique: boolean;
  participants: number;
  items: number;
}

export interface IndicateursItem {
  item: string;
  notion: string | null;
  reponses: number;
  p: number | null;
  d: number | null;
  point_biserial: number | null;
  niveau_observe: string | null;
  diagnostic: string | null;
  score_estime: number | null;
}

export interface SessionDetail extends Omit<SessionResume, "items"> {
  items: IndicateursItem[];
  distribution: { score: number; effectif: number }[];
  comparaison: { effectif: number; spearman: number | null };
  rejets: { ligne: number; raison: string }[];
  nombre_rejets: number;
  avertissements: string[];
}

export const api = {
  sessions: () => appel<SessionResume[]>("/api/analytics/sessions"),
  session: (id: string) =>
    appel<SessionDetail>(`/api/analytics/sessions/${encodeURIComponent(id)}`),
  importerSession: (titre: string, fichier: File, synthetique: boolean) =>
    appel<SessionDetail>(
      `/api/analytics/sessions?${new URLSearchParams({ titre, synthetique: String(synthetique) })}`,
      { method: "POST", body: fichier, headers: { "Content-Type": "text/csv" } },
    ),
  demonstration: () =>
    appel<SessionDetail>("/api/analytics/demonstration", { method: "POST" }),
  sante: () => appel<Sante>("/api/health"),
  moi: () => appel<Utilisateur>("/api/auth/me"),
  connexion: (username: string, password: string) =>
    appel<Utilisateur>("/api/auth/login", {
      method: "POST",
      body: json({ username, password }),
    }),
  deconnexion: () => appel<void>("/api/auth/logout", { method: "POST" }),

  tableau: () => appel<TableauDeBord>("/api/dashboard"),
  contenus: (filtres: Record<string, string>) => {
    const params = new URLSearchParams(
      Object.entries(filtres).filter(([, v]) => v),
    );
    return appel<ContenuResume[]>(`/api/contents?${params}`);
  },
  contenu: (id: string) =>
    appel<ContenuDetail>(`/api/contents/${encodeURIComponent(id)}`),
  critiques: (id: string) =>
    appel<{ review_id: number; decision: string; critique: Record<string, unknown> }[]>(
      `/api/contents/${encodeURIComponent(id)}/critiques`,
    ),
  verifier: (id: string) =>
    appel<Rapport>(`/api/contents/${encodeURIComponent(id)}/verification`, {
      method: "POST",
    }),
  valider: (id: string, statut: StatutSQL, commentaire: string, forcer: boolean) =>
    appel<unknown>(`/api/contents/${encodeURIComponent(id)}/review`, {
      method: "POST",
      body: json({ statut, commentaire, forcer }),
    }),

  documents: () => appel<Document[]>("/api/documents"),
  document: (id: string) =>
    appel<DocumentDetaille>(`/api/documents/${encodeURIComponent(id)}`),
  importer: (fichier: File) =>
    appel<Import>(
      `/api/documents?${new URLSearchParams({
        nom: fichier.name,
        droits_confirmes: "true",
      })}`,
      {
        method: "POST",
        body: fichier,
        headers: { "Content-Type": "application/octet-stream" },
      },
    ),
  analyser: (id: string, relancer = false) =>
    appel<Tache>(
      `/api/documents/${encodeURIComponent(id)}/analyse?relancer=${relancer}`,
      { method: "POST" },
    ),
  objectifs: (id: string) =>
    appel<{ document_id: string; objectifs: Objectif[] }>(
      `/api/documents/${encodeURIComponent(id)}/objectifs`,
    ),
  generer: (demande: {
    document_id: string;
    objectif: number;
    type: TypeContenu;
    difficulte: Difficulte;
    corrections_max: number;
  }) => appel<Tache>("/api/generation", { method: "POST", body: json(demande) }),

  taches: () => appel<Tache[]>("/api/jobs"),
  tache: (id: string, apres = 0) =>
    appel<Tache>(`/api/jobs/${encodeURIComponent(id)}?apres=${apres}`),
  annuler: (id: string) =>
    appel<Tache>(`/api/jobs/${encodeURIComponent(id)}/annuler`, {
      method: "POST",
    }),

  journalExports: () => appel<EntreeExport[]>("/api/exports"),
  variantes: (originalId?: string) =>
    appel<VarianteResume[]>(
      `/api/variants${originalId ? `?original_id=${encodeURIComponent(originalId)}` : ""}`,
    ),
  creerVariantes: (
    id: string,
    type: "option_shuffle" | "semantic",
    nombre: number,
    graine: number,
  ) =>
    appel<ResultatVariantes | Tache>(
      `/api/contents/${encodeURIComponent(id)}/variantes`,
      { method: "POST", body: json({ type, nombre, graine }) },
    ),
  modeles: () => appel<ModeleNumerique[]>("/api/variantes/modeles"),
  numeriques: (template_id: string, nombre: number, graine: number) =>
    appel<ResultatVariantes>("/api/variantes/numeriques", {
      method: "POST",
      body: json({ template_id, nombre, graine }),
    }),
  assistant: (domaine: string, passage: string, question: string) =>
    appel<{ domaine: string; reponse: string; validation_humaine_requise: boolean }>(
      "/api/assistant/reponse",
      { method: "POST", body: json({ domaine, passage, question }) },
    ),
};

export const LIBELLES_STATUT: Record<string, string> = {
  pending_review: "En attente",
  approved: "Approuvé",
  rejected: "Rejeté",
  needs_revision: "À réviser",
  queued: "En file",
  running: "En cours",
  succeeded: "Terminée",
  failed: "Échouée",
  cancelled: "Annulée",
  interrupted: "Interrompue",
};

export const LIBELLES_TYPE: Record<string, string> = {
  qcm: "QCM",
  theorique: "Question théorique",
  pratique: "Exercice pratique",
  fiche_revision: "Fiche de révision",
  option_shuffle: "Permutation",
  numeric: "Numérique",
  semantic: "Reformulation",
};

export const TERMINAUX: StatutTache[] = [
  "succeeded",
  "failed",
  "cancelled",
  "interrupted",
];
