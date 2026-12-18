# Bilan de l'étape 14 : exports pédagogiques

Date : 18 décembre 2026. Statut : **code livré, validation incomplète**.

## Livré

| Lot | Contenu |
|---|---|
| 14.1 | `exports/model.py` : `ExportItem`, blocs texte, code et formule ; `from_content`, `from_variant` (variantes numériques à plat, accents ajoutés à l'export) ; `render_math` (une consigne par opération, formule non évaluée) ; `select_exportable` |
| 14.2 | `to_moodle_xml` : `multichoice`, `numerical`, `essay` avec `graderinfo`, `description` |
| 14.3 | `to_gift` : échappement de `~ = # { } :` et `\`, corrigé des questions ouvertes omis |
| 14.4 | `to_docx` : versions étudiant et enseignant, code en JetBrains Mono, formule OMML linéaire |
| 14.5 | `to_latex` : échappement des caractères spéciaux, `listings` avec accents |
| 14.6 | `POST /api/exports`, `GET /api/exports` (journal), page Exports |

Règles appliquées : sans brouillon, seuls les contenus approuvés sont exportés ; Moodle XML, GIFT et la version enseignant sont réservés aux comptes enseignant et administrateur (403 `corriges_reserves` pour un auteur) ; chaque export est journalisé (compte, date, format, identifiants).

## Tests

- `tests/test_exports.py` (23) et `tests/test_api_exports.py` (21) : 44 réussis dans le conteneur Docker, vus en échec avant le code.
- Un défaut trouvé par les tests : la consigne « Calculer » affichait le résultat (`14` au lieu de `2 + 3 \cdot 4`), l'expression étant évaluée. Corrigé par un rendu sans évaluation.
- Interface : 10 tests Vitest réussis.
- **Suite complète non validée** : l'exécution de la preuve 169 s'est interrompue à 7 % quand Docker Desktop a redémarré, le disque C: étant plein (251 Mo libres). Aucun test n'avait échoué. Le journal est conservé tel quel (`169_suite_exports_interrompue.txt`).

## Non fait

- Import réel dans un Moodle (instance de l'école ou conteneur local) : **non testé**.
- Compilation réelle des fichiers LaTeX : **non testée**.
