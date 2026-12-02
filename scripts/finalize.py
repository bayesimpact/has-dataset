"""Prépare les Markdown de md/ pour le RAG et la publication, dans documents/.

- ajoute le titre du document en `#` sous l'en-tête YAML ;
- retire les espaces d'alignement des tableaux docling ;
- découpe toute section de plus de MAX_CHARS en morceaux, coupés entre deux paragraphes
  (ou entre deux lignes d'un tableau, en répétant l'en-tête du tableau), chacun sous un
  sous-titre « <titre de la section> (suite n) ». Le découpeur de la plateforme ajoute la
  section parente à chaque morceau : des sections courtes évitent d'exploser le contexte.

md/ n'est pas modifié : on peut relancer ce script autant de fois que nécessaire.
"""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC, DST = ROOT / "md", ROOT / "documents"
MAX_CHARS = 6000


def compact_tables(text: str) -> str:
    """Retire les espaces d'alignement et recolle les cellules que docling coupe sur plusieurs lignes."""
    lines = []
    for line in text.split("\n"):
        if lines and lines[-1].startswith("|") and not lines[-1].rstrip().endswith("|"):
            lines[-1] = lines[-1].rstrip() + " " + line.strip()
        else:
            lines.append(line)
    lines = [re.sub(r"-{3,}", "---", re.sub(r" {2,}", " ", l)) if l.startswith("|") else l for l in lines]
    return "\n".join(lines)


def blocks_of(body: str) -> list[str]:
    """Paragraphes séparés par une ligne vide ; un tableau trop long est coupé ligne par ligne."""
    out = []
    for block in re.split(r"\n{2,}", body):
        rows = block.split("\n")
        if len(block) > MAX_CHARS and len(rows) > 3 and rows[0].startswith("|") and rows[1].startswith("|---"):
            header, chunk = rows[:2], []
            for row in rows[2:]:
                if chunk and len("\n".join(header + chunk + [row])) > MAX_CHARS:
                    out.append("\n".join(header + chunk))
                    chunk = []
                chunk.append(row)
            out.append("\n".join(header + chunk))
        else:
            out.append(block)
    return out


def split_section(heading: str, body: str) -> str:
    if len(body) <= MAX_CHARS:
        return heading + body
    level = re.match(r"#+", heading).group(0) if heading else "#"
    sub = "#" * min(len(level) + 1, 6)
    title = heading.strip().lstrip("#").strip() or "Suite"
    parts, current = [], []
    for block in blocks_of(body.strip("\n")):
        if current and len("\n\n".join(current + [block])) > MAX_CHARS:
            parts.append("\n\n".join(current))
            current = []
        current.append(block)
    parts.append("\n\n".join(current))
    out = heading + "\n" + parts[0] + "\n"
    for n, part in enumerate(parts[1:], 2):
        out += f"\n{sub} {title} (suite {n})\n\n{part}\n"
    return out


def load_dates() -> dict[str, str]:
    """Date de chaque recommandation (`guidelineDate` de sa page HAS), relevée par fetch_dates.py."""
    path = ROOT / "dates.csv"
    if not path.exists():
        return {}
    return {Path(r["fichier"]).stem: r["guidelineDate"] for r in csv.DictReader(open(path))}


def finalize(text: str, date: str = "") -> str:
    _, front, body = text.split("---", 2)
    front = re.sub(r"(?m)^timestamp:.*$", f"timestamp: {date}", front)
    title = re.search(r'^title: "(.*)"$', front, re.M).group(1).replace('\\"', '"')
    body = compact_tables(body)
    body = re.sub(r"(?:\. ?){4,}", " … ", body)  # points de conduite des sommaires
    pieces = re.split(r"(?m)^(#{1,6} .*)$", body)
    out = split_section("", pieces[0])
    for heading, section in zip(pieces[1::2], pieces[2::2]):
        out += split_section(heading, section)
    out = re.sub(r"\n{3,}", "\n\n", out).strip()
    return f"---{front}---\n\n# {title}\n\n{out}\n"


def main():
    DST.mkdir(exist_ok=True)
    dates = load_dates()
    for src in sorted(SRC.glob("*.md")):
        (DST / src.name).write_text(finalize(src.read_text(), dates.get(src.stem, "")))


if __name__ == "__main__":
    main()
