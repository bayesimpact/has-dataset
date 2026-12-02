"""Récupère la date de chaque recommandation (champ schema.org `guidelineDate` de sa page HAS)
et l'enregistre dans dates.csv. La page est identifiée par le début du nom de fichier
(`c_2833702__…` → has-sante.fr/jcms/c_2833702)."""
import csv
import json
import re
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "dates.csv"

done = {r["fichier"] for r in csv.DictReader(open(OUT))} if OUT.exists() else set()
rows = [r for r in csv.DictReader(open(ROOT / "manifeste.csv")) if r["fichier"] not in done]
with open(OUT, "a", newline="") as fh:
    writer = csv.writer(fh)
    if not done:
        writer.writerow(["fichier", "page", "guidelineDate", "statut"])
    for row in rows:
        page = row["fichier"].split("__")[0]
        try:
            request = urllib.request.Request(f"https://www.has-sante.fr/jcms/{page}", headers={"User-Agent": "Mozilla/5.0 (Bayes Impact corpus HAS)"})
            html = urllib.request.urlopen(request, timeout=60).read().decode("utf-8", "replace")
            match = re.search(r'"guidelineDate"\s*:\s*"(\d{4}-\d{2}-\d{2})', html)
            writer.writerow([row["fichier"], page, match.group(1) if match else "", "ok" if match else "pas de guidelineDate"])
        except Exception as e:
            writer.writerow([row["fichier"], page, "", f"erreur {type(e).__name__}"])
        fh.flush()
        time.sleep(1)
print("DONE")
