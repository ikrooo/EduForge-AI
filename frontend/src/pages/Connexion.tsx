import { useMutation } from "@tanstack/react-query";
import { BookOpen } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { api } from "../api";
import { Bouton, Champ, classeSaisie, MessageErreur } from "../components/ui";
import { useSession } from "../session";

export function Connexion() {
  const { utilisateur, rafraichir } = useSession();
  const naviguer = useNavigate();
  const [identifiant, setIdentifiant] = useState("");
  const [motDePasse, setMotDePasse] = useState("");

  const connexion = useMutation({
    mutationFn: () => api.connexion(identifiant, motDePasse),
    onSuccess: async () => {
      await rafraichir();
      naviguer("/");
    },
  });

  if (utilisateur) return <Navigate to="/" replace />;

  function envoyer(evenement: FormEvent) {
    evenement.preventDefault();
    connexion.mutate();
  }

  return (
    <main className="grid min-h-dvh place-items-center bg-creme px-5">
      <form
        onSubmit={envoyer}
        className="w-full max-w-sm space-y-5 border border-trait bg-white p-8"
      >
        <h1 className="flex items-center gap-2 text-2xl font-semibold">
          <BookOpen aria-hidden className="size-6 text-orange-fonce" />
          EduForge AI
        </h1>
        <p className="text-sm text-gris">
          Connexion réservée aux comptes créés par l'administrateur
          (<code className="chiffres">python -m backend.create_user</code>).
        </p>
        <Champ libelle="Identifiant">
          <input
            className={classeSaisie}
            autoComplete="username"
            required
            value={identifiant}
            onChange={(e) => setIdentifiant(e.target.value)}
          />
        </Champ>
        <Champ libelle="Mot de passe">
          <input
            className={classeSaisie}
            type="password"
            autoComplete="current-password"
            required
            value={motDePasse}
            onChange={(e) => setMotDePasse(e.target.value)}
          />
        </Champ>
        {connexion.error && <MessageErreur erreur={connexion.error} />}
        <Bouton type="submit" disabled={connexion.isPending} className="w-full justify-center">
          {connexion.isPending ? "Connexion…" : "Se connecter"}
        </Bouton>
      </form>
    </main>
  );
}
