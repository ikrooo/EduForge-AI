import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { Cadre } from "./components/Cadre";
import { Indisponible, MessageErreur } from "./components/ui";
import { Assistant } from "./pages/Assistant";
import { Banque } from "./pages/Banque";
import { Connexion } from "./pages/Connexion";
import { Contenu } from "./pages/Contenu";
import { Document } from "./pages/Document";
import { Documents } from "./pages/Documents";
import { SuiviTache, Taches } from "./pages/Taches";
import { TableauDeBord } from "./pages/TableauDeBord";
import { Variantes } from "./pages/Variantes";
import { FournisseurSession, useSession } from "./session";

function Protege() {
  const { utilisateur, chargement, erreur } = useSession();
  if (chargement) return <p role="status" className="p-8">Chargement…</p>;
  if (erreur) return <div className="p-8"><MessageErreur erreur={erreur} /></div>;
  if (!utilisateur) return <Navigate to="/connexion" replace />;
  return <Cadre />;
}

export function Routes_() {
  return (
    <Routes>
      <Route path="/connexion" element={<Connexion />} />
      <Route element={<Protege />}>
        <Route index element={<TableauDeBord />} />
        <Route path="documents" element={<Documents />} />
        <Route path="documents/:id" element={<Document />} />
        <Route path="banque" element={<Banque />} />
        <Route path="banque/:id" element={<Contenu />} />
        <Route path="taches" element={<Taches />} />
        <Route path="taches/:id" element={<SuiviTache />} />
        <Route path="variantes" element={<Variantes />} />
        <Route path="assistant" element={<Assistant />} />
        <Route
          path="exports"
          element={
            <Indisponible
              titre="Exports"
              raison="Les exports Moodle XML, GIFT, DOCX et LaTeX arrivent à l'étape 14 : aucune route d'export n'existe encore côté serveur."
            />
          }
        />
        <Route
          path="analytics"
          element={
            <Indisponible
              titre="Analytics"
              raison="L'analyse psychométrique (difficulté et discrimination observées) arrive à l'étape 15 : elle exige des réponses réelles d'étudiants, qui ne sont pas encore importées."
            />
          }
        />
        <Route path="*" element={<p>Page introuvable.</p>} />
      </Route>
    </Routes>
  );
}

export function App() {
  return (
    <BrowserRouter>
      <FournisseurSession>
        <Routes_ />
      </FournisseurSession>
    </BrowserRouter>
  );
}
