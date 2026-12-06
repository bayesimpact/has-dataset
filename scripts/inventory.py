"""Écrit l'inventaire du corpus pour les instructions de l'agent, depuis manifeste.csv.

    python3 scripts/inventory.py chemin/vers/AllPublications.json > inventaire.md

Trois listes : les recommandations présentes (intitulé de la page HAS et année de la
recommandation, d'après dates.csv), les fiches Bon usage du médicament et fiches pertinence
présentes, puis les recommandations écartées et leur raison
(exclus.csv, dont la page n'a aucun document dans le corpus). Les métadonnées open data donnent
l'intitulé des pages écartées. À régénérer à chaque changement du corpus.
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def reason(text: str) -> str:
    if "suspendue" in text:
        return "suspendue par la HAS"
    if "contredite" in text:
        return "remplacée par la recommandation de 2025 sur l'entorse de cheville"
    if "dépublié" in text:
        return "retirée du site de la HAS"
    return "non retenue dans le corpus"


def main(source: Path) -> None:
    pubs = json.load(open(source))
    titles = {p["id"]: p["title"] for p in pubs}
    classes = {p["id"]: p["class"] for p in pubs}
    rows = list(csv.DictReader(open(ROOT / "manifeste.csv")))
    dates = {r["fichier"]: r["guidelineDate"] for r in csv.DictReader(open(ROOT / "dates.csv"))}

    years: dict[str, set[str]] = {}
    fiches: dict[str, set[str]] = {}
    for r in rows:
        page = r["fichier"].split("__")[0]
        target = years if classes.get(page, "RecommandationsProfessionnelles") == "RecommandationsProfessionnelles" else fiches
        target.setdefault(r["item"].strip(), set())
        if dates.get(r["fichier"]):
            target[r["item"].strip()].add(dates[r["fichier"]][:4])

    present_pages = {r["fichier"].split("__")[0] for r in rows}
    excluded: dict[str, str] = {}
    for r in csv.DictReader(open(ROOT / "exclus.csv")):
        page = r["fichier"].split("__")[0]
        if page in present_pages:
            continue
        title = titles.get(page, r["titre"]).split(". Cette recommandation est suspendue")[0].strip()
        excluded.setdefault(title, reason(r["raison"]))

    print(f"### Recommandations présentes dans le corpus ({len(years)})")
    for item in sorted(years, key=str.lower):
        year = max(years[item]) if years[item] else ""
        print(f"- {item} ({year})" if year else f"- {item}")
    print()
    print(f"### Fiches Bon usage du médicament et fiches pertinence présentes dans le corpus ({len(fiches)})")
    for item in sorted(fiches, key=str.lower):
        year = max(fiches[item]) if fiches[item] else ""
        print(f"- {item} ({year})" if year else f"- {item}")
    print()
    print(f"### Recommandations exclues du corpus ({len(excluded)})")
    for title, why in sorted(excluded.items(), key=lambda kv: kv[0].lower()):
        print(f"- {title} : {why}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
