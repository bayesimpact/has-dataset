#!/bin/bash
# Reconstruit le corpus HAS de bout en bout à partir de manifeste.csv :
#   1. télécharge les PDF depuis has-sante.fr (pdf/)
#   2. relève la date de chaque recommandation sur sa page HAS (dates.csv)
#   3. convertit les PDF en Markdown avec docling (md/)
#   4. prépare les Markdown pour le RAG et la publication (documents/)
# Chaque étape saute ce qui est déjà fait : on peut relancer le script après une interruption.
set -euo pipefail
cd "$(dirname "$0")/.."

echo "1/4 Téléchargement des PDF"
scripts/download.sh

echo "2/4 Dates des recommandations"
python3 scripts/fetch_dates.py

echo "3/4 Conversion en Markdown (plusieurs heures la première fois)"
python3 scripts/convert.py

echo "4/4 Finitions"
python3 scripts/finalize.py

echo "Terminé : $(ls documents | wc -l | tr -d ' ') documents dans documents/"
