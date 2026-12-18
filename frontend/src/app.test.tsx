import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Routes_ } from "./App";
import { FournisseurSession } from "./session";

type Routes = Record<string, unknown>;

/** Faux serveur : chaque chemin renvoie la valeur donnee, ou 404. */
function serveur(reponses: Routes) {
  vi.stubGlobal(
    "fetch",
    vi.fn(async (entree: RequestInfo | URL) => {
      const url = new URL(String(entree), "http://localhost");
      const cle = Object.keys(reponses).find((c) => url.pathname === c);
      const valeur = cle === undefined ? undefined : reponses[cle];
      if (valeur instanceof Response) return valeur;
      if (valeur === undefined) {
        return new Response(JSON.stringify({ code: "introuvable", message: "Introuvable." }), { status: 404 });
      }
      return new Response(JSON.stringify(valeur), { status: 200 });
    }),
  );
}

function afficher(chemin: string) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[chemin]}>
        <FournisseurSession>
          <Routes_ />
        </FournisseurSession>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

const SANTE = { api: true, ollama: true, modeles_manquants: [], sandbox: true };
const auteur = { user_id: "U1", username: "a", display_name: "Auteur", role: "auteur" };
const enseignant = { ...auteur, display_name: "Enseignante", role: "enseignant" };

const CONTENU = {
  content_id: "QCM-1",
  type: "qcm",
  concept: "Boucles",
  bloom: "Comprendre",
  difficulte: "Facile",
  statut: "pending_review",
  document_id: null,
  cree_le: "2026-12-18T10:00:00",
  verification: "verified",
  contenu: { content: { question: "Que fait for ?", option_a: "Itère", option_b: "Rien", correct_answer: "A" } },
  rapport: null,
  rapport_difficulte: null,
  anomalies_bloquantes: [],
  historique: [],
};

afterEach(() => vi.unstubAllGlobals());

describe("session", () => {
  it("renvoie vers la connexion sans session", async () => {
    serveur({ "/api/auth/me": new Response("{}", { status: 401 }) });
    afficher("/");
    expect(await screen.findByRole("button", { name: "Se connecter" })).toBeInTheDocument();
  });
});

describe("états d'une page", () => {
  it("affiche l'état vide de la banque", async () => {
    serveur({ "/api/auth/me": auteur, "/api/health": SANTE, "/api/contents": [] });
    afficher("/banque");
    expect(await screen.findByText("Aucun contenu ne correspond à ces filtres.")).toBeInTheDocument();
  });

  it("affiche le message d'erreur de l'API", async () => {
    serveur({
      "/api/auth/me": auteur,
      "/api/health": SANTE,
      "/api/contents": new Response(JSON.stringify({ code: "filtre_invalide", message: "Filtre de recherche invalide." }), { status: 422 }),
    });
    afficher("/banque");
    expect(await screen.findByRole("alert")).toHaveTextContent("Filtre de recherche invalide.");
  });

  it("affiche les contenus reçus", async () => {
    serveur({ "/api/auth/me": auteur, "/api/health": SANTE, "/api/contents": [CONTENU] });
    afficher("/banque");
    expect(await screen.findByRole("link", { name: "Boucles" })).toHaveAttribute("href", "/banque/QCM-1");
  });
});

describe("fiche d'un contenu", () => {
  it("réserve la validation aux enseignants", async () => {
    serveur({ "/api/auth/me": auteur, "/api/health": SANTE, "/api/contents/QCM-1": CONTENU, "/api/contents/QCM-1/critiques": [] });
    afficher("/banque/QCM-1");
    expect(await screen.findByText("Réservée aux comptes enseignant et administrateur.")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Enregistrer la décision" })).not.toBeInTheDocument();
  });

  it("propose la validation à un enseignant", async () => {
    serveur({ "/api/auth/me": enseignant, "/api/health": SANTE, "/api/contents/QCM-1": CONTENU, "/api/contents/QCM-1/critiques": [] });
    afficher("/banque/QCM-1");
    expect(await screen.findByRole("button", { name: "Enregistrer la décision" })).toBeInTheDocument();
  });
});

describe("analyse psychométrique", () => {
  const SESSION = {
    session_id: "PAS-1", titre: "Démonstration", cree_le: 1797600000, synthetique: true, participants: 60,
  };
  const DETAIL = {
    ...SESSION,
    items: [{ item: "QCM-1", notion: "Boucles", reponses: 60, p: 0.25, d: -0.1, point_biserial: null,
      niveau_observe: "Difficile", diagnostic: "à examiner en priorité", score_estime: 33.5 }],
    distribution: [{ score: 0, effectif: 45 }, { score: 1, effectif: 15 }],
    comparaison: { effectif: 1, spearman: null },
    rejets: [], nombre_rejets: 0, avertissements: [],
  };

  it("affiche le bandeau des données synthétiques", async () => {
    serveur({ "/api/auth/me": enseignant, "/api/health": SANTE,
      "/api/analytics/sessions": [{ ...SESSION, items: 1 }], "/api/analytics/sessions/PAS-1": DETAIL });
    afficher("/analytics");
    expect(await screen.findByRole("note")).toHaveTextContent("Données synthétiques");
    expect(screen.getByText("à examiner en priorité")).toBeInTheDocument();
    expect(screen.getAllByText("non calculable").length).toBeGreaterThan(0);
  });

  it("est réservée aux enseignants", async () => {
    serveur({ "/api/auth/me": auteur, "/api/health": SANTE });
    afficher("/analytics");
    expect(await screen.findByText(/Réservée aux comptes enseignant/)).toBeInTheDocument();
  });
});

describe("exports", () => {
  const banque = {
    "/api/health": SANTE,
    "/api/contents": [CONTENU, { ...CONTENU, content_id: "QCM-2", statut: "approved", concept: "Listes" }],
    "/api/variants": [],
    "/api/exports": [],
  };

  it("ne propose que les contenus approuvés", async () => {
    serveur({ ...banque, "/api/auth/me": enseignant });
    afficher("/exports");
    expect(await screen.findByText("Listes")).toBeInTheDocument();
    expect(screen.queryByText("Boucles")).not.toBeInTheDocument();
  });

  it("réserve les formats avec corrigés aux enseignants", async () => {
    serveur({ ...banque, "/api/auth/me": auteur });
    afficher("/exports");
    const moodle = await screen.findByRole("option", { name: "Moodle XML (enseignants)" });
    expect(moodle).toBeDisabled();
    expect(screen.getByRole("option", { name: "Enseignant : avec corrigés" })).toBeDisabled();
  });
});

describe("variantes", () => {
  it("signale une équivalence non démontrée", async () => {
    serveur({
      "/api/auth/me": auteur,
      "/api/health": SANTE,
      "/api/variantes/modeles": [],
      "/api/variants": [
        { variant_id: "SEM-V-1", variant_type: "semantic", original_id: "QCM-1", template_id: null, statut: "pending_review", cree_le: "2026-12-18", equivalence_demontree: false },
      ],
    });
    afficher("/variantes");
    expect(await screen.findByText("équivalence non démontrée")).toBeInTheDocument();
  });
});
