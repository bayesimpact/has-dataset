# Corpus HAS : recommandations de bonne pratique

989 documents de la Haute Autorité de santé, convertis en Markdown pour le RAG :

- 934 documents (textes de recommandations, argumentaires, fiches mémo, synthèses, rapports
  d'élaboration, RBPP de l'ANESM) couvrant 396 recommandations de bonne pratique ;
- 55 documents couvrant 38 fiches qui ne sont pas des recommandations de bonne pratique mais
  servent la même pratique : fiches Bon usage du médicament (BUM) et fiches pertinence, avec leur
  argumentaire ou rapport d'élaboration (ajoutées le 4 décembre 2026).

**Dernière mise à jour du corpus : 30 novembre 2026**, date des métadonnées open data de la HAS
sur lesquelles la liste est construite. La date de chaque recommandation est dans `dates.csv` et
dans l'en-tête (`timestamp`) de chaque document : `guidelineDate` de sa page HAS pour les 326
documents de la version du 5 novembre, date de publication de la page dans l'open data pour les
autres.

C'est donc une photographie : les recommandations publiées ou retirées par la HAS après cette
date n'y sont pas. La liste vient des [métadonnées des publications de la HAS](https://www.data.gouv.fr/fr/datasets/metadonnees-des-publications-de-la-has-1/)
(Licence Ouverte 2.0), par `scripts/build_manifest.py` : une recommandation est une page de classe
`RecommandationsProfessionnelles`, et dans chaque page on garde les PDF du texte. S'y ajoutent les
fiches BUM des pages de classe `EvaluationDesTechnologiesDeSante` et les fiches pertinence des pages
de classe `EvaluationDesPratiques`. Le corpus exclut :

- les recommandations suspendues, abrogées ou retirées par la HAS, et celles qui ne sont plus publiées sur son site ;
- les documents qui ne sont pas le texte d'une recommandation (notes et lettres de cadrage, annexes, bibliographies, outils, décisions du collège, communiqués, avis des groupes de lecture) ;
- les recommandations labellisées par la HAS dont le texte n'est publié que par la société savante, et non sur has-sante.fr (cas de l'acné, texte de la SFD). Une recommandation labellisée ou coproduite dont le texte est publié sur has-sante.fr reste dans le corpus ;
- une recommandation contredite par une plus récente que la HAS ne marque pas comme remplacée : la rééducation de l'entorse externe de la cheville (2000), contredite par la recommandation d'avril 2025 sur le protocole RICE.

Le détail des documents écartés ou remplacés est dans `exclus.csv`.

La version du 5 novembre partait de la liste de l'été 2026 (`bayesimpact/health-dataset#3`), qui
ne gardait que les PDF intitulés « Recommandations » ou « Argumentaire » : il y manquait environ
110 recommandations publiées en fiche mémo, synthèse ou RBPP, et pour 192 recommandations le
texte même, seul l'argumentaire étant retenu.

## Reconstruire le corpus

```bash
scripts/build_corpus.sh
```

Le script reconstruit ce corpus à partir de `manifeste.csv`. Il ne recherche pas de nouvelles
recommandations : pour cela, télécharger les métadonnées open data de la HAS (zip
`has-publications-single.zip`) et lancer d'abord
`python3 scripts/build_manifest.py chemin/vers/AllPublications.json`, qui complète
`manifeste.csv` et `dates.csv` en gardant les documents déjà convertis. `build_corpus.sh` enchaîne
ensuite quatre étapes, et chacune saute ce qui est déjà fait :

| Étape | Script | Sortie |
|---|---|---|
| Télécharger les PDF depuis has-sante.fr | `scripts/download.sh` | `pdf/` |
| Relever la date des recommandations absentes de `dates.csv` (`guidelineDate` de sa page HAS ; bloqué depuis le 02/12/2026 par la vérification anti-robot du site) | `scripts/fetch_dates.py` | `dates.csv` |
| Convertir en Markdown avec docling, sans OCR | `scripts/convert.py` | `md/` |
| Ajouter titre et en-tête, nettoyer les tableaux, découper les sections longues | `scripts/finalize.py` | `documents/` |

La conversion prend plusieurs heures la première fois (plusieurs dizaines de milliers de pages, sur processeur).
Dépendance : `docling` (testé avec la version 2.69).

## Fichiers

- `manifeste.csv` : les 989 documents retenus (titre, page HAS, nom de fichier, lien du PDF).
- `dates.csv` : la date de chaque document, et sa source (`guidelineDate` ou date de publication open data).
- `exclus.csv` : les documents écartés ou remplacés, avec la raison.
- `documents/` : le corpus à charger dans l'agent ou à publier.

Chaque fichier de `documents/` commence par un en-tête au format de [`corpus-colette`](https://github.com/bayesimpact/health-dataset/tree/main/corpus-colette) :

```yaml
type: resource
title: "…"
description: "…"        # intitulé de la page HAS
tags: [has, recommandation-bonne-pratique]
timestamp: AAAA-MM-JJ   # date de la recommandation
source: https://www.has-sante.fr/…pdf
```

La conversion change la forme, pas le texte : images retirées, tableaux remis en Markdown,
sections longues découpées sous des sous-titres « (suite n) ».

## Réutilisation

D'après les [mentions légales de la HAS](https://www.has-sante.fr/jcms/c_518191/fr/mentions-legales),
ses contenus sont des informations publiques librement réutilisables (code des relations entre
le public et l'administration, art. L 321-1), à condition de ne pas les altérer ni en dénaturer
le sens, et d'en mentionner la source et la date de dernière mise à jour. Les contenus soumis
aux droits de tiers en sont exclus.
