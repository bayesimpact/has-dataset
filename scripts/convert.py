"""Convertit les PDF de pdf/ en Markdown dans md/, avec un en-tête YAML au format de corpus-colette.

Utilise docling, comme la plateforme, sans OCR et avec le backend pypdfium2 (le backend par
défaut échoue sur les vieux PDF de l'ANAES). Les images sont remplacées par un repère.
Les fichiers déjà convertis sont sautés : on peut relancer le script après une interruption.
"""
import csv
import logging
import re
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PDF_DIR, MD_DIR = ROOT / "pdf", ROOT / "md"
WORKERS = 4

_converter = None


def converter():
    global _converter
    if _converter is None:
        from docling.backend.pypdfium2_backend import PyPdfiumDocumentBackend
        from docling.datamodel.base_models import InputFormat
        from docling.datamodel.pipeline_options import PdfPipelineOptions
        from docling.document_converter import DocumentConverter, PdfFormatOption

        options = PdfPipelineOptions(do_ocr=False, generate_picture_images=False)
        _converter = DocumentConverter(
            format_options={
                InputFormat.PDF: PdfFormatOption(pipeline_options=options, backend=PyPdfiumDocumentBackend)
            }
        )
    return _converter


def yaml_str(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def frontmatter(row: dict) -> str:
    date = re.search(r"/pdf/(\d{4})-(\d{2})/", row["url"])
    timestamp = f"{date.group(1)}-{date.group(2)}-01" if date else ""
    lines = [
        "---",
        "type: resource",
        f"title: {yaml_str(row['titre'].removesuffix('.pdf').strip())}",
        f"description: {yaml_str(row['item'])}",
        "tags: [has, recommandation-bonne-pratique]",
        f"timestamp: {timestamp}",
        f"source: {row['url']}",
        "---",
        "",
    ]
    return "\n".join(lines)


def clean(md: str) -> str:
    md = md.replace("<!-- image -->", "")
    md = re.sub(r"^- [‒−–-] ?", "- ", md, flags=re.M)  # puces doublées : "- ‒ texte"
    md = re.sub(r"^-  ", "- ", md, flags=re.M)
    md = re.sub(r"\n{3,}", "\n\n", md)
    return md.strip() + "\n"


def convert(row: dict) -> tuple[str, str]:
    logging.disable(logging.WARNING)
    src = PDF_DIR / row["fichier"]
    out = MD_DIR / (src.stem + ".md")
    if out.exists():
        return row["fichier"], "déjà fait"
    try:
        doc = converter().convert(src).document
        out.write_text(frontmatter(row) + clean(doc.export_to_markdown()))
        return row["fichier"], "ok"
    except Exception as e:  # on note l'échec et on continue avec les autres
        return row["fichier"], f"ÉCHEC {type(e).__name__}: {e}"[:300]


def main():
    MD_DIR.mkdir(exist_ok=True)
    rows = [r for r in csv.DictReader(open(ROOT / "manifeste.csv")) if (PDF_DIR / r["fichier"]).exists()]
    with open(ROOT / "convert.log", "a") as log, ProcessPoolExecutor(WORKERS) as pool:
        futures = [pool.submit(convert, r) for r in rows]
        for i, f in enumerate(as_completed(futures), 1):
            name, status = f.result()
            log.write(f"{i}/{len(rows)}\t{status}\t{name}\n")
            log.flush()
    print("DONE")


if __name__ == "__main__":
    sys.exit(main())
