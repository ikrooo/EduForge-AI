# EduForge AI - Etape 12

## Banque de questions SQLite

### Objectif

Centraliser les contenus pedagogiques, leurs variantes,
leurs rapports et les decisions de validation.

### Fonctionnalites

- Base de donnees SQLite persistante.
- Six tables relationnelles.
- Operations CRUD.
- Contraintes d'integrite referentielle.
- Requetes SQL parametrees.
- Transactions et rollback.
- Detection des doublons exacts.
- Importation reproductible.
- Recherche et filtrage multicritere.
- Validation et rejet pedagogiques.
- Historique des decisions.
- Protection des relations original-variante.
- Tableau de bord.
- Sauvegarde et restauration SQLite.

### Resultats

| Table | Enregistrements |
|---|---:|
| Documents | 1 |
| Contenus originaux | 6 |
| Variantes | 27 |
| Rapports de difficulte | 5 |
| Rapports scientifiques | 0 |
| Historique | 0 |

Total pedagogique : 33.

Contenus approuves : 0.

### Tests

- CRUD SQLite : 25/25.
- Importation : 20/20.
- Gestion pedagogique : 31/31.
- Nouveaux tests : 76.
- Suite globale : 985/985.

### Limites

- Authentification et autorisations non implementees.
- Identite du validateur declarative.
- Rapports scientifiques non encore importes.
- Identification des documents par nom de fichier.
- Detection des doublons semantiques non implementee.
- Interface graphique non encore connectee.
- Rapports de validation humaine encore absents.
- Toutes les questions restent en attente de validation.

### Conclusion

La banque de questions constitue une couche
de persistance exploitable par la future API FastAPI
et l'interface React.

La sauvegarde SQLite et sa restauration ont ete
verifiees avec succes.
