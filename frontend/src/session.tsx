import { useQuery, useQueryClient } from "@tanstack/react-query";
import { createContext, useContext, type ReactNode } from "react";
import { api, ErreurAPI, type Utilisateur } from "./api";

interface Session {
  utilisateur: Utilisateur | null;
  chargement: boolean;
  erreur: unknown;
  rafraichir: () => Promise<unknown>;
}

const Contexte = createContext<Session | null>(null);

export function FournisseurSession({ children }: { children: ReactNode }) {
  const client = useQueryClient();
  const requete = useQuery({
    queryKey: ["moi"],
    queryFn: async () => {
      try {
        return await api.moi();
      } catch (erreur) {
        if (erreur instanceof ErreurAPI && erreur.statut === 401) return null;
        throw erreur;
      }
    },
    retry: false,
  });

  return (
    <Contexte.Provider
      value={{
        utilisateur: requete.data ?? null,
        chargement: requete.isLoading,
        erreur: requete.error,
        rafraichir: () => client.invalidateQueries(),
      }}
    >
      {children}
    </Contexte.Provider>
  );
}

export function useSession() {
  const session = useContext(Contexte);
  if (!session) throw new Error("FournisseurSession manquant.");
  return session;
}

export const peutValider = (u: Utilisateur | null) =>
  u?.role === "enseignant" || u?.role === "admin";
