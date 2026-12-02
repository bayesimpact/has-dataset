# Corpus HAS : recommandations de bonne pratique

327 documents de la Haute Autorité de santé (textes de recommandations, versions courtes et
longues, argumentaires) couvrant 279 recommandations de bonne pratique, convertis en Markdown
pour le RAG.

**Dernière mise à jour du corpus : 5 novembre 2026** (liste des recommandations et dates relevées
ce jour-là sur has-sante.fr). La recommandation la plus récente date du 23 juillet 2026 ; la date
de chaque recommandation est dans `dates.csv` et dans l'en-tête (`timestamp`) de chaque document.

C'est donc une photographie : les recommandations publiées ou retirées par la HAS après cette
date n'y sont pas. Le point de départ est la liste établie à
l'été 2026 (`bayesimpact/health-dataset#3`), corrigée et complétée des recommandations HAS
publiées depuis. Le corpus exclut :

- les recommandations suspendues par la HAS et celles qui ne sont plus publiées sur son site ;
- les documents qui ne sont pas des recommandations (communiqués de presse, décisions du collège, notes de cadrage) ;
- les recommandations labellisées par la HAS dont le texte n'est publié que par la société savante, et non sur has-sante.fr (cas de l'acné, texte de la SFD). Une recommandation labellisée ou coproduite dont le texte est publié sur has-sante.fr reste dans le corpus.

Le détail des documents écartés ou remplacés par rapport à la liste de départ est dans
`exclus.csv`.

## Reconstruire le corpus

```bash
scripts/build_corpus.sh
```

Le script reconstruit ce corpus à partir de `manifeste.csv`. Il ne recherche pas de nouvelles
recommandations. Il enchaîne quatre étapes, et chacune saute ce qui est déjà fait :

| Étape | Script | Sortie |
|---|---|---|
| Télécharger les PDF depuis has-sante.fr | `scripts/download.sh` | `pdf/` |
| Relever la date de chaque recommandation (`guidelineDate` de sa page HAS) | `scripts/fetch_dates.py` | `dates.csv` |
| Convertir en Markdown avec docling, sans OCR | `scripts/convert.py` | `md/` |
| Ajouter titre et en-tête, nettoyer les tableaux, découper les sections longues | `scripts/finalize.py` | `documents/` |

La conversion prend plusieurs heures la première fois (environ 40 000 pages, sur processeur).
Dépendance : `docling` (testé avec la version 2.69).

## Fichiers

- `manifeste.csv` : les 327 documents retenus (titre, page HAS, nom de fichier, lien du PDF).
- `dates.csv` : la date de chaque recommandation (6 pages HAS n'en donnent pas).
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
