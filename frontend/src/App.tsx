import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { Cadre } from "./components/Cadre";
import { MessageErreur } from "./components/ui";
import { Analytics } from "./pages/Analytics";
import { Assistant } from "./pages/Assistant";
import { Banque } from "./pages/Banque";
import { Connexion } from "./pages/Connexion";
import { Contenu } from "./pages/Contenu";
import { Document } from "./pages/Document";
import { Exports } from "./pages/Exports";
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
        <Route path="exports" element={<Exports />} />
        <Route path="analytics" element={<Analytics />} />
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
