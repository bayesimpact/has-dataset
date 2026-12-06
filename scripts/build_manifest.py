"""Reconstruit manifeste.csv à partir des métadonnées open data de la HAS.

Source : « Métadonnées des publications de la HAS » sur data.gouv.fr (Licence Ouverte 2.0),
fichier AllPublications.json du zip has-publications-single.zip. Usage :

    python3 scripts/build_manifest.py chemin/vers/AllPublications.json

Règle :
- une recommandation est une page de classe `RecommandationsProfessionnelles` ;
- on écarte les notes de cadrage, les pages abrogées, retirées ou suspendues (mention dans le
  titre), les pages sans PDF (surtout des labels dont le texte est publié par la société savante),
  et les documents déjà listés dans exclus.csv ;
- dans chaque page, on garde les PDF du texte : recommandation, argumentaire, fiche mémo,
  synthèse, rapport d'élaboration, RBPP de l'ANESM ; on écarte notes et lettres de cadrage,
  annexes, bibliographies, outils, affiches, décisions, communiqués, versions anglaises, avis
  des groupes de lecture et des parties prenantes ;
- les lignes du manifeste existant sont gardées telles quelles (même nom de fichier), pour ne pas
  reconvertir ce qui l'est déjà : le script part toujours du manifeste.csv versionné.

S'y ajoutent, depuis le 04/12/2026, les fiches Bon usage du médicament (classe
`EvaluationDesTechnologiesDeSante`) et les fiches pertinence (classe `EvaluationDesPratiques`), avec
leur argumentaire ou rapport d'élaboration.

Écrit manifeste.csv, ajoute à dates.csv la date de publication des nouvelles pages (les pages HAS
sont derrière une vérification anti-robot depuis le 02/12, fetch_dates.py ne passe plus), et
écrit a_verifier.csv : les pages sans aucun PDF retenu, à regarder à la main.
"""
import csv
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

KEEP = re.compile(
    r"recommandation|reccommandation|\breco\b|argumentaire|fiche m[ée]mo|synth[eè]se|"
    r"rapport d.?[ée]laboration|\brbpp\b|points cl[ée]s",
    re.I,
)
DROP = re.compile(
    r"cadrage|annexe|bibliograph|analyse de la litt|logo|english|anglais|guidance|leaflet|"
    r"lettre de mission|outil|communiqu|affiche|d[ée]cision|r[ée]sultats? (de l.)?appel|"
    r"liste des institutions|m[ée]thodologie|lettre de saisine|avis (des membres|du groupe)|avis gl|"
    r"groupe de lecture|parties prenantes|^d ?\d{4}[-.]|\bcp\b|adoption",
    re.I,
)
PAGE_OUT = re.compile(r"note de cadrage|abrog[ée]e|retir[ée]e|suspendue", re.I)
BUM = re.compile(r"fiche bum|\bbum\b|fiche (de )?bon usage|bon usage du m[ée]dicament", re.I)
PERTINENCE = re.compile(r"fiche.{0,25}pertinence|pertinence.{0,80}fiche", re.I)
ELABORATION = re.compile(r"argumentaire|rapport d.?[ée]laboration", re.I)
FICHE_OUT = re.compile(r"cadrage|annexe|protocole d.?[ée]tude|[ée]tude de l.impact|infographie|affiche|"
                       r"parents|patient|note m[ée]thodologique|probl[ée]matique|groupe de lecture|revue|outil",
                       re.I)

# Pages dont aucun titre de PDF ne passe la règle : le texte retenu, choisi à la main le 04/12/2026
# (début du titre du PDF). L'acné (c_2040322) reste dehors : label, texte publié par la SFD.
MANUAL = {
    "c_2850408": ["Adapter la mise en œuvre du projet"],
    "p_3461236": ["Réponses Rapides", "Nirsévimab (Beyfortus®)"],
    "c_1795221": ["Outil d’aide au repérage précoce"],
    "c_2836216": ["ANESM-Souffrance psychique de la personne agee"],
    "c_2834985": ["PERTE AUTONOMIE VOLET RESI AUT"],
    "c_2838959": ["Élaborer une aide à la prise de decision"],
}


def slug(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"_+", "_", re.sub(r"[^a-z0-9]+", "_", text)).strip("_")[:80].strip("_")


def main(source: Path) -> None:
    pubs = json.load(open(source))
    pages = {p["id"]: p for p in pubs if p["class"] == "RecommandationsProfessionnelles"}

    old = list(csv.DictReader(open(ROOT / "manifeste.csv")))
    excluded = {r["fichier"].split("__")[1] for r in csv.DictReader(open(ROOT / "exclus.csv"))}
    excluded_pages = {r["fichier"].split("__")[0] for r in csv.DictReader(open(ROOT / "exclus.csv"))
                      if "suspendue" in r["raison"] or "contredite" in r["raison"]}

    rows, seen = [], set()
    for r in old:
        page, doc = r["fichier"].split("__")[:2]
        if doc in excluded or page in excluded_pages:
            continue
        rows.append({k: r[k] for k in ("titre", "item", "fichier", "url")})
        seen.add(doc)

    review, new_dates = [], []
    for page in sorted(pages.values(), key=lambda p: p["title"].lower()):
        if PAGE_OUT.search(page["title"]) or page["id"] in excluded_pages or page["id"] == "c_2040322":
            continue
        pdfs = [l for l in page["documentLinkSet"] if l.get("resolvedUrl", "").lower().endswith(".pdf")]
        if not pdfs:
            continue
        if page["id"] in MANUAL:
            kept = [l for l in pdfs if any(l["title"].startswith(t) for t in MANUAL[page["id"]])
                    and not re.search(r"cadrage", l["title"], re.I)]
        else:
            kept = [l for l in pdfs if KEEP.search(l["title"]) and not DROP.search(l["title"])]
        if not kept and not any(r["fichier"].startswith(page["id"] + "__") for r in rows):
            review.append({"page": page["id"], "titre": page["title"],
                           "pdf": " | ".join(l["title"] for l in pdfs)})
            continue
        for link in kept:
            if link["id"] in seen or link["id"] in excluded:
                continue
            seen.add(link["id"])
            fichier = f"{page['id']}__{link['id']}__{slug(link['title'])}.pdf"
            rows.append({"titre": link["title"], "item": page["title"], "fichier": fichier,
                         "url": link["resolvedUrl"]})
            new_dates.append([fichier, page["id"], page["publicationDate"][:10],
                              "publicationDate (open data HAS)"])

    # Fiches hors recommandations, ajoutées le 04/12/2026 sur décision de Vincent : les fiches Bon
    # usage du médicament (classe EvaluationDesTechnologiesDeSante) et les fiches pertinence
    # (classe EvaluationDesPratiques), avec leur argumentaire ou rapport d'élaboration.
    for page in sorted(pubs, key=lambda p: p["title"].lower()):
        pdfs = [l for l in page["documentLinkSet"] if l.get("resolvedUrl", "").lower().endswith(".pdf")]
        if page["class"] == "EvaluationDesTechnologiesDeSante":
            kept = [l for l in pdfs if BUM.search(l["title"]) and not FICHE_OUT.search(l["title"])]
        elif page["class"] == "EvaluationDesPratiques" and any(PERTINENCE.search(l["title"]) for l in pdfs):
            kept = [l for l in pdfs if (PERTINENCE.search(l["title"]) or ELABORATION.search(l["title"]))
                    and not FICHE_OUT.search(l["title"])]
        else:
            continue
        for link in kept:
            if link["id"] in seen or link["id"] in excluded:
                continue
            seen.add(link["id"])
            fichier = f"{page['id']}__{link['id']}__{slug(link['title'])}.pdf"
            rows.append({"titre": link["title"], "item": page["title"], "fichier": fichier,
                         "url": link["resolvedUrl"]})
            new_dates.append([fichier, page["id"], page["publicationDate"][:10],
                              "publicationDate (open data HAS)"])

    rows.sort(key=lambda r: (r["item"].lower(), r["titre"].lower()))
    with open(ROOT / "manifeste.csv", "w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["n", "titre", "item", "fichier", "url"])
        for n, r in enumerate(rows, 1):
            writer.writerow([n, r["titre"], r["item"], r["fichier"], r["url"]])

    dates_path = ROOT / "dates.csv"
    known = {r["fichier"] for r in csv.DictReader(open(dates_path))}
    live = {r["fichier"] for r in rows}
    kept_dates = [r for r in csv.DictReader(open(dates_path)) if r["fichier"] in live]
    with open(dates_path, "w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["fichier", "page", "guidelineDate", "statut"])
        for r in kept_dates:
            writer.writerow([r["fichier"], r["page"], r["guidelineDate"], r["statut"]])
        writer.writerows(d for d in new_dates if d[0] not in known)

    with open(ROOT / "a_verifier.csv", "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["page", "titre", "pdf"])
        writer.writeheader()
        writer.writerows(review)

    items = {r["item"] for r in rows}
    print(f"{len(rows)} documents, {len(items)} recommandations, {len(review)} pages à vérifier")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
