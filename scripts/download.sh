#!/bin/bash
# Télécharge les PDF listés dans manifeste.csv vers pdf/, en sautant ceux déjà présents
# ou déjà convertis dans documents/.
# Les espaces des URL sont encodés (deux liens HAS en contiennent) ; un fichier qui n'est pas
# un PDF (page de connexion d'un document dépublié) est supprimé et signalé dans download.log.
cd "$(dirname "$0")/.."
mkdir -p pdf
tail -n +2 manifeste.csv | python3 -c "import csv,sys; [print(r[3]+'\t'+r[4].replace(' ','%20')) for r in csv.reader(sys.stdin)]" |
while IFS=$'\t' read -r name url; do
  out="pdf/$name"
  [ -s "$out" ] && continue
  [ -s "documents/${name%.pdf}.md" ] && continue  # déjà converti et finalisé
  code=$(curl -sSL --retry 3 --max-time 180 -A "Mozilla/5.0 (Bayes Impact corpus HAS)" -o "$out" -w '%{http_code}' "$url")
  if ! head -c 4 "$out" | grep -q '%PDF'; then rm -f "$out"; code="$code PAS UN PDF"; fi
  echo -e "$name\t$code\t$url" >> download.log
  sleep 1
done
