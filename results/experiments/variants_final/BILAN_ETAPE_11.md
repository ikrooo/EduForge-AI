# EduForge AI - Etape 11

## Generation de variantes anti-triche

### Objectif

Produire plusieurs versions des contenus pedagogiques
afin de limiter la copie directe entre etudiants.

### Fonctionnalites realisees

- Permutation reproductible des propositions QCM.
- Actualisation automatique de la lettre correcte.
- Conservation des metadonnees pedagogiques.
- Identifiants uniques et tracabilite.
- Modeles numeriques parametriques.
- Recalcul scientifique avec SymPy.
- Reformulation semantique avec DSPy et Qwen.
- Controle des donnees numeriques.
- Controle des blocs de code explicites.
- Calibration des variantes QCM et semantiques.
- Detection des reformulations identiques.
- Detection des placeholders.
- Validation humaine requise.

### Resultats experimentaux

| Type | Variantes retenues |
|---|---:|
| QCM | 9 |
| Numeriques | 15 |
| Semantiques | 3 |
| Total | 27 |

### Variantes numeriques

- Modeles parametriques : 5.
- Domaines representes : 4.
- Corrections calculees avec SymPy : 15.
- Aucun appel LLM.

### Variantes semantiques

- Tentatives : 5.
- Variantes initialement retenues : 4.
- Variantes retenues apres audit : 3.
- Variantes refusees : 2.
- Duree de generation : 46.61 s.
- Appels LLM supplementaires pour audit : 0.

### Tests automatises

- QCM : 27/27.
- Variantes numeriques : 26/26.
- Variantes semantiques : 23/23.
- Nouveaux tests : 76.
- Suite globale : 909/909.

### Limites scientifiques

- Equivalence semantique non demontree formellement.
- Equivalence psychometrique non mesuree.
- Possibilite de corrections numeriques identiques.
- Variantes numeriques limitees aux modeles predefinis.
- Difficulte numerique declaree et non encore calibree.
- Detection lexicale non exhaustive.
- Les erreurs des contenus originaux peuvent etre conservees.
- Mecanisme de reduction de la copie, sans garantie
  absolue contre la triche.
- Toutes les variantes necessitent une validation humaine.

### Conclusion

Le module produit trois familles de variantes
pedagogiques avec tracabilite et controles automatiques.

Les 27 variantes retenues constituent des contenus
candidats a la banque de questions, et non des contenus
definitivement approuves par un enseignant.
