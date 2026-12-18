import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  BookOpen,
  Bot,
  ChartColumn,
  Database,
  FileDown,
  FileText,
  LayoutDashboard,
  ListChecks,
  LogOut,
  Menu,
  Shuffle,
} from "lucide-react";
import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { api } from "../api";
import { useSession } from "../session";

const LIENS = [
  { vers: "/", libelle: "Tableau de bord", icone: LayoutDashboard },
  { vers: "/documents", libelle: "Cours", icone: FileText },
  { vers: "/banque", libelle: "Banque", icone: Database },
  { vers: "/taches", libelle: "Tâches", icone: ListChecks },
  { vers: "/variantes", libelle: "Variantes", icone: Shuffle },
  { vers: "/assistant", libelle: "Assistant", icone: Bot },
  { vers: "/exports", libelle: "Exports", icone: FileDown },
  { vers: "/analytics", libelle: "Analytics", icone: ChartColumn },
];

function EtatServeur() {
  const { data, isError } = useQuery({
    queryKey: ["sante"],
    queryFn: api.sante,
    refetchInterval: 60_000,
  });
  const lignes = isError
    ? [["API", false]]
    : data
      ? [
          ["API", data.api],
          ["Ollama", data.ollama && data.modeles_manquants.length === 0],
          ["Sandbox", data.sandbox],
        ]
      : [];
  return (
    <ul aria-label="État du serveur" className="space-y-1 text-xs">
      {lignes.map(([nom, ok]) => (
        <li key={String(nom)} className="flex items-center gap-2">
          <span
            aria-hidden
            className={`size-2 rounded-full ${ok ? "bg-valide" : "bg-erreur"}`}
          />
          {nom} : {ok ? "disponible" : "indisponible"}
        </li>
      ))}
    </ul>
  );
}

export function Cadre() {
  const { utilisateur } = useSession();
  const client = useQueryClient();
  const naviguer = useNavigate();
  const [ouvert, setOuvert] = useState(false);

  async function sortir() {
    await api.deconnexion().catch(() => undefined);
    client.clear();
    naviguer("/connexion");
  }

  return (
    <div className="min-h-dvh md:grid md:grid-cols-[15rem_1fr]">
      <a
        href="#principal"
        className="sr-only focus:not-sr-only focus:absolute focus:z-10 focus:bg-white focus:p-2"
      >
        Aller au contenu
      </a>
      <aside className="border-b border-trait bg-white md:sticky md:top-0 md:h-dvh md:border-r md:border-b-0">
        <div className="flex items-center justify-between px-5 py-4">
          <span className="flex items-center gap-2 text-lg font-semibold">
            <BookOpen aria-hidden className="size-5 text-orange-fonce" />
            EduForge AI
          </span>
          <button
            type="button"
            className="rounded-md p-2 md:hidden"
            aria-expanded={ouvert}
            aria-controls="navigation"
            onClick={() => setOuvert(!ouvert)}
          >
            <Menu aria-hidden className="size-5" />
            <span className="sr-only">Menu</span>
          </button>
        </div>
        <nav
          id="navigation"
          aria-label="Navigation principale"
          className={`${ouvert ? "block" : "hidden"} px-3 pb-4 md:block`}
        >
          <ul className="space-y-0.5">
            {LIENS.map(({ vers, libelle, icone: Icone }) => (
              <li key={vers}>
                <NavLink
                  to={vers}
                  end={vers === "/"}
                  onClick={() => setOuvert(false)}
                  className={({ isActive }) =>
                    `flex items-center gap-3 rounded-md px-3 py-2 text-sm ${
                      isActive
                        ? "bg-creme font-medium text-nuit shadow-[inset_2px_0_0_var(--color-orange)]"
                        : "text-gris hover:text-nuit"
                    }`
                  }
                >
                  <Icone aria-hidden className="size-4" />
                  {libelle}
                </NavLink>
              </li>
            ))}
          </ul>
          <div className="mt-6 space-y-3 border-t border-trait px-3 pt-4">
            <EtatServeur />
            <p className="text-sm">
              {utilisateur?.display_name}
              <span className="block text-xs text-gris">{utilisateur?.role}</span>
            </p>
            <button
              type="button"
              onClick={sortir}
              className="flex items-center gap-2 text-sm text-gris hover:text-nuit"
            >
              <LogOut aria-hidden className="size-4" /> Se déconnecter
            </button>
          </div>
        </nav>
      </aside>
      <main id="principal" className="mx-auto w-full min-w-0 max-w-6xl px-5 py-8 md:px-10">
        <Outlet />
      </main>
    </div>
  );
}
