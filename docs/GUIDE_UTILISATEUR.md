# Guide utilisateur

Installation et création du premier compte : [INSTALLATION.md](INSTALLATION.md).

## Les rôles

| Action | Auteur | Enseignant | Administrateur |
|---|---|---|---|
| Importer un cours, générer, vérifier | oui | oui | oui |
| Exporter les corrigés (Moodle, GIFT, version enseignant) | non | oui | oui |
| Approuver ou rejeter un contenu | non | oui | oui |
| Importer une passation, lire Analytics | non | oui | oui |

## Du cours à l'examen

1. **Cours** : importez un PDF avec texte ou un PPTX (20 Mo au plus) et confirmez que vous avez le droit de l'utiliser. Les PDF numérisés sont refusés.
2. **Analyse** : depuis le cours, lancez l'analyse. Elle extrait les notions et les objectifs, avec le passage qui les justifie.
3. **Génération** : choisissez un objectif, un type (QCM, exercice, fiche) et une difficulté. L'avancement se suit dans **Tâches**. Le premier appel est plus long : le modèle se charge en mémoire.
4. **Banque** : ouvrez le contenu. La page montre l'énoncé, le passage source, l'avis du critique, le rapport scientifique et la difficulté estimée.
5. **Validation** (enseignant) : relisez tout, puis approuvez, demandez une révision ou rejetez, avec un commentaire. Si la vérification automatique n'est pas concluante, l'approbation doit être forcée et elle est tracée.
6. **Variantes** : permutation des propositions, valeurs numériques différentes ou reformulation. Chaque variante est validée séparément.
7. **Exports** : sélectionnez des contenus approuvés et un format. Le mode brouillon accepte les autres et le signale dans le fichier.

| Format | Usage | Corrigé |
|---|---|---|
| Moodle XML | Banque de questions > Importer > Format XML Moodle | inclus |
| GIFT | Banque de questions > Importer > Format GIFT | inclus, sauf questions ouvertes |
| DOCX, LaTeX | sujet à imprimer | version étudiant sans corrigé, version enseignant avec |

## Après l'examen

1. Préparez un fichier CSV, une ligne par réponse :

   ```
   participant;item;reponse
   E01;QCM-7f72b0f7e736;B
   E01;EX-c4072814c0c3;30
   ```

   `item` est l'identifiant du contenu ou de la variante affiché dans la banque. Utilisez des pseudonymes : un fichier contenant un nom, un prénom, un e-mail ou un CNE est refusé.
2. Dans **Analytics**, donnez un titre et importez le fichier. Les lignes rejetées sont listées avec leur raison.
3. Lisez les indicateurs :

| Indicateur | Lecture |
|---|---|
| p, part de bonnes réponses | moins de 0,30 : difficile ; plus de 0,70 : facile |
| D, discrimination | moins de 0,20 : à revoir ; négatif : à examiner en priorité (réponse peut-être fausse) |
| Point-bisérial corrigé | lien entre la question et le reste de l'examen ; proche de 0 : la question ne mesure pas la même chose |

Moins de 30 participants : indicateurs instables. « Créer une démonstration simulée » produit des réponses fictives, signalées comme telles.

## En cas de problème

| Symptôme | Cause probable |
|---|---|
| « Ollama : indisponible » | Ollama n'est pas démarré, ou le modèle n'est pas installé |
| « Sandbox : indisponible » | l'API n'est pas lancée par Docker |
| Connexion refusée pendant cinq minutes | cinq mots de passe faux d'affilée |
| Vérification « revue humaine » | programme en erreur, ou instruction non autorisée par le contrôle statique |
