#!/usr/bin/env python3
"""Build the revised public PDF for « Dans le viseur ».

The repository and the matching Drive folder contain no editable manuscript or
HTML exporter. The only preserved layout source is the original published PDF,
first added as Git blob e708e73b354a0234136ea6cfeea83d7ef1daf952. Its metadata
records Chromium as creator and Skia/PDF m153 as producer (4 December 2026).
This script starts from that immutable blob and applies text-level PDF edits;
it does not claim to regenerate the original layout from an unavailable source.

Usage:
    .venv/bin/python _maintenance/construire-pdf-viseur.py --output .cache/viseur.pdf
    .venv/bin/python _maintenance/construire-pdf-viseur.py

The default output replaces assets/pdf/dans-le-viseur-guide.pdf.
"""

from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
import tempfile
from pathlib import Path

import pymupdf as fitz


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "assets/pdf/dans-le-viseur-guide.pdf"
SOURCE_BLOB = "e708e73b354a0234136ea6cfeea83d7ef1daf952"
SOURCE_SHA256 = "98cad48e4368c02975b6d5b3dd903f2e0e399bdfda4182d1c473fe41fa6cd574"
SOURCE_PAGE_COUNT = 80
REMOVE_PAGES = (70, 73)  # zero-based, inclusive: printed pages 71–74
FINAL_PAGE_COUNT = 76

BG = (7 / 255, 13 / 255, 25 / 255)
CODE_BG = (11 / 255, 21 / 255, 36 / 255)
RULE = (38 / 255, 56 / 255, 78 / 255)
BODY = (210 / 255, 222 / 255, 237 / 255)
HEADING = (241 / 255, 247 / 255, 253 / 255)
CYAN = (0, 210 / 255, 255 / 255)
CODE = (185 / 255, 242 / 255, 255 / 255)
CODE_TEXT = (225 / 255, 234 / 255, 245 / 255)

FONT_REGULAR = ROOT / "_kit-viseur/assets/polices/inter-regular.ttf"
FONT_BOLD = ROOT / "_kit-viseur/assets/polices/inter-bold.ttf"

# These terms are not part of the revised guide. Keep the check deliberately
# broader than the appendix filename so later edits cannot quietly reintroduce
# the public test-suite instructions.
FORBIDDEN = re.compile(
    r"\b(?:tests?|unittest|pytest|test_viseur(?:\.py)?|tester|testez|testée?s?)\b",
    re.IGNORECASE,
)


def rgb(value: tuple[int, int, int]) -> tuple[float, float, float]:
    return tuple(component / 255 for component in value)


def original_pdf() -> bytes:
    result = subprocess.run(
        ["git", "cat-file", "blob", SOURCE_BLOB],
        cwd=ROOT,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    data = result.stdout
    digest = hashlib.sha256(data).hexdigest()
    if digest != SOURCE_SHA256 or not data.startswith(b"%PDF-"):
        raise RuntimeError(f"Unexpected original PDF blob: SHA-256 {digest}")
    return data


def line_with(page: fitz.Page, needle: str) -> dict:
    """Return the unique text line containing needle, failing closed otherwise."""
    matches = []
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            text = "".join(span["text"] for span in line["spans"])
            if needle in text:
                matches.append(line)
    if len(matches) != 1:
        raise RuntimeError(f"Expected one line containing {needle!r}; found {len(matches)}")
    return matches[0]


def add_redaction(page: fitz.Page, rect, fill=BG) -> None:
    page.add_redact_annot(fitz.Rect(rect), fill=fill, cross_out=False)


def insert_text(
    page: fitz.Page,
    point: tuple[float, float],
    text: str,
    *,
    fontname: str,
    fontfile: Path,
    fontsize: float,
    color,
) -> None:
    page.insert_text(
        point,
        text,
        fontname=fontname,
        fontfile=str(fontfile),
        fontsize=fontsize,
        color=color,
        overlay=True,
    )


def insert_box(
    page: fitz.Page,
    rect,
    text: str,
    *,
    fontname: str,
    fontfile: Path,
    fontsize: float,
    color,
    lineheight: float,
) -> None:
    spare = page.insert_textbox(
        fitz.Rect(rect),
        text,
        fontname=fontname,
        fontfile=str(fontfile),
        fontsize=fontsize,
        color=color,
        lineheight=lineheight,
        overlay=True,
    )
    if spare < -0.1:
        raise RuntimeError(f"Replacement text overflows its PDF box by {-spare:.2f} pt")


def extract_mono_font(doc: fitz.Document, destination: Path) -> Path:
    for page in doc:
        for font in page.get_fonts(full=True):
            xref, _ext, _kind, basefont = font[:4]
            if "DejaVuSansMono" in basefont:
                payload = doc.extract_font(xref)[3]
                if payload:
                    destination.write_bytes(payload)
                    return destination
    raise RuntimeError("The original PDF has no embedded DejaVu Sans Mono font")


def rebuild_visible_toc(page: fitz.Page, original_page: fitz.Page) -> None:
    """Replace the removed visible entry and close its row without rasterizing."""
    h = line_with(original_page, "Annexe H — Dépannage")["spans"][0]
    glossary = line_with(original_page, "Glossaire")["spans"][0]
    legal = line_with(original_page, "Mentions légales et droits d’usage")["spans"][0]
    summary_1 = line_with(original_page, "Sommaire cliquable")["spans"][0]
    summary_2 = line_with(original_page, "moment-là.")["spans"][0]

    insert_text(
        page,
        (h["origin"][0], h["origin"][1] - 27),
        "Annexe G — Dépannage",
        fontname="DLVInterRegular",
        fontfile=FONT_REGULAR,
        fontsize=10,
        color=BODY,
    )
    for span in (glossary, legal, summary_1, summary_2):
        insert_text(
            page,
            (span["origin"][0], span["origin"][1] - 27),
            span["text"],
            fontname="DLVInterRegular",
            fontfile=FONT_REGULAR,
            fontsize=10,
            color=BODY,
        )

    for y in (591.75, 618.75, 645.75, 673.5):
        page.draw_rect(
            fitz.Rect(39.75, y, 555.75, y + 0.75),
            color=None,
            fill=RULE,
            width=0,
            overlay=True,
        )


def rebuild_toc(doc: fitz.Document, original_toc: list) -> None:
    rebuilt = []
    dropping_appendix = False
    for level, title, page_number, destination in original_toc:
        if level == 2 and title == "Annexe G — Tests et démarrage":
            dropping_appendix = True
            continue
        if dropping_appendix:
            if level >= 3:
                continue
            dropping_appendix = False

        if title == "Annexe H — Dépannage":
            title = "Annexe G — Dépannage"
        elif title.lower().startswith("modifier et test"):
            title = "Personnalise ton jeu"

        if page_number >= 75:
            page_number -= 4
        elif 71 <= page_number <= 74:
            raise RuntimeError(f"Unexpected bookmark into a removed page: {title!r}")

        target = destination.get("to") if isinstance(destination, dict) else None
        top = target.y if target is not None else 0
        rebuilt.append([level, title, page_number, top])

    doc.set_toc(rebuilt, collapse=1)


def insert_visible_toc_links(doc: fitz.Document, links: list[dict]) -> None:
    page = doc[1]
    for original in links:
        # The old G entry pointed to the appendix being removed.
        if original.get("nameddest") == "annexe-tests":
            continue
        target = original.get("page", -1)
        if 70 <= target <= 73:
            raise RuntimeError(f"Unexpected visible link into removed page {target + 1}")
        if target >= 74:
            target -= 4

        rect = fitz.Rect(original["from"])
        # Dépannage, glossaire and mentions move up one row after the removed entry.
        if rect.y0 > 599.3:
            rect.y0 -= 27
            rect.y1 -= 27
        destination = original.get("to", fitz.Point(0, page.rect.height))
        page.insert_link(
            {
                "kind": fitz.LINK_GOTO,
                "from": rect,
                "page": target,
                "to": fitz.Point(destination),
                "zoom": original.get("zoom", 0),
            }
        )


def build(output: Path) -> None:
    source = original_pdf()
    doc = fitz.open(stream=source, filetype="pdf")
    if len(doc) != SOURCE_PAGE_COUNT:
        raise RuntimeError(f"Expected {SOURCE_PAGE_COUNT} source pages, found {len(doc)}")
    if not FONT_REGULAR.is_file() or not FONT_BOLD.is_file():
        raise RuntimeError("The bundled Inter font files needed for precise replacements are missing")

    reference = fitz.open(stream=source, filetype="pdf")
    original_toc = reference.get_toc(simple=False)
    original_toc_page = reference[1]
    visible_toc_links = doc[1].get_links()
    for link in visible_toc_links:
        doc[1].delete_link(link)

    after_line = line_with(reference[75], "Relance les tests après chaque modification")
    close_page = reference[79]
    first_title = line_with(close_page, "Modifier et tester")["spans"][0]
    second_title = line_with(close_page, "ton jeu.")["spans"][0]
    closing_copy = line_with(close_page, "puis relance les tests")

    with tempfile.TemporaryDirectory(prefix="viseur-pdf-") as temp_dir:
        mono_font = extract_mono_font(doc, Path(temp_dir) / "DejaVuSansMono.ttf")

        # The visible contents page: remove the obsolete row and the old rows below it.
        add_redaction(doc[1], (39.5, 591.0, 556.0, 748.0), BG)

        # Introductory summary: preserve the bullet and replace its line of copy.
        intro_line = line_with(doc[2], "16 tests")
        add_redaction(doc[2], intro_line["bbox"], BG)

        # Setup table and kit listing.
        add_redaction(doc[3], (306.1, 381.5, 548.0, 407.0), BG)
        kit_line = line_with(doc[3], "test_viseur.py")
        add_redaction(doc[3], kit_line["bbox"], BG)

        # Installation commands: replace both code blocks with installation and launch only.
        add_redaction(doc[4], (49.5, 78.5, 260.0, 117.5), CODE_BG)
        add_redaction(doc[4], (49.5, 173.5, 260.0, 212.5), CODE_BG)
        add_redaction(doc[4], (39.5, 237.3, 552.0, 267.2), BG)

        # Troubleshooting appendix: update the screen guidance and replace the row about
        # automated-suite failures with advice for comparing the project files.
        heading = line_with(doc[74], "Annexe H — Dépannage")
        add_redaction(doc[74], heading["bbox"], BG)
        add_redaction(doc[74], (306.1, 253.1, 546.0, 306.0), BG)
        add_redaction(doc[74], (48.3, 635.5, 250.0, 648.0), BG)
        add_redaction(doc[74], (306.1, 635.5, 546.0, 675.4), BG)

        # Follow-up bullet and closing page.
        after_line = line_with(doc[75], "Relance les tests après chaque modification")
        add_redaction(doc[75], after_line["bbox"], BG)
        add_redaction(doc[79], (39.5, 310.0, 556.0, 392.0), BG)
        closing_copy = line_with(doc[79], "puis relance les tests")
        add_redaction(doc[79], closing_copy["bbox"], BG)

        for index in (1, 2, 3, 4, 21, 74, 75, 79):
            doc[index].apply_redactions(images=0, graphics=0, text=0)

        # Visible contents page: rebuild its last rows, preserving the dark theme and links.
        rebuild_visible_toc(doc[1], original_toc_page)

        insert_text(
            doc[2], (56.7539, 669.0),
            "Des sons sont synthétisés par un script et la police est fournie avec le kit.",
            fontname="DLVInterRegular", fontfile=FONT_REGULAR,
            fontsize=10, color=BODY,
        )

        # Rewritten two-line setup table cell.
        insert_text(
            doc[3], (306.6211, 390.75),
            "Kit ZIP avec les 11 fichiers du jeu,",
            fontname="DLVInterRegular", fontfile=FONT_REGULAR,
            fontsize=9, color=BODY,
        )
        insert_text(
            doc[3], (306.6211, 404.25),
            "les ressources et la licence.",
            fontname="DLVInterRegular", fontfile=FONT_REGULAR,
            fontsize=9, color=BODY,
        )
        # Keep the code-token styling on the two remaining filenames in this line.
        insert_text(
            doc[3], (39.75, 462.0), "main.py",
            fontname="DLVDejaVuMono", fontfile=mono_font,
            fontsize=8.5, color=CODE,
        )
        insert_text(
            doc[3], (75.5625, 462.0), ", les autres modules, un dossier ",
            fontname="DLVInterRegular", fontfile=FONT_REGULAR,
            fontsize=10, color=BODY,
        )
        insert_text(
            doc[3], (228.0234, 462.0), "assets/",
            fontname="DLVDejaVuMono", fontfile=mono_font,
            fontsize=8.5, color=CODE,
        )
        insert_text(
            doc[3], (263.8359, 462.0),
            " (images, sons, polices). Il ne suffit pas",
            fontname="DLVInterRegular", fontfile=FONT_REGULAR,
            fontsize=10, color=BODY,
        )

        # Clean commands in compact code boxes.
        for baseline, command in ((89.25, "py -3 -m pip install -r requirements.txt"),
                                  (101.25, "py -3 main.py")):
            insert_text(
                doc[4], (52.582, baseline), command,
                fontname="DLVDejaVuMono", fontfile=mono_font,
                fontsize=8, color=CODE_TEXT,
            )
        for baseline, command in ((184.5, "python3 -m pip install -r requirements.txt"),
                                  (196.5, "python3 main.py")):
            insert_text(
                doc[4], (52.582, baseline), command,
                fontname="DLVDejaVuMono", fontfile=mono_font,
                fontsize=8, color=CODE_TEXT,
            )
        insert_box(
            doc[4], (39.75, 237.8, 555.75, 274.5),
            "Le jeu ouvre une fenêtre. Pour le quitter, appuie sur Échap ou choisis « Quitter » dans le menu. Tu peux aussi fermer la fenêtre.",
            fontname="DLVInterRegular", fontfile=FONT_REGULAR,
            fontsize=10, color=BODY, lineheight=1.575,
        )

        # Renumber and rewrite the troubleshooting material.
        insert_text(
            doc[74], (39.75, 67.5), "Annexe G — Dépannage",
            fontname="DLVInterBold", fontfile=FONT_BOLD,
            fontsize=22.995, color=HEADING,
        )
        insert_box(
            doc[74], (306.6, 253.8, 545.0, 306.5),
            "Le jeu a besoin d’un serveur graphique (X11, Wayland ou session de bureau). Sans lui, la fenêtre ne s’ouvre pas.",
            fontname="DLVInterRegular", fontfile=FONT_REGULAR,
            fontsize=9, color=BODY, lineheight=1.5,
        )
        insert_text(
            doc[74], (48.9961, 645.0), "Le jeu ne se comporte plus comme prévu",
            fontname="DLVInterBold", fontfile=FONT_BOLD,
            fontsize=9, color=HEADING,
        )
        insert_box(
            doc[74], (306.6, 636.3, 545.0, 675.4),
            "Compare ton fichier à l’étape concernée du guide et au kit. Lis le message du terminal, puis relance main.py.",
            fontname="DLVInterRegular", fontfile=FONT_REGULAR,
            fontsize=9, color=BODY, lineheight=1.5,
        )

        after_span = after_line["spans"][0]
        insert_text(
            doc[75], (after_span["origin"][0], after_span["origin"][1]),
            "Après une modification, lance le jeu pour observer le résultat.",
            fontname="DLVInterRegular", fontfile=FONT_REGULAR,
            fontsize=10, color=BODY,
        )

        # Retitled closing page: retain its two-line hierarchy and the site link below.
        original_close = doc[79]
        insert_text(
            original_close, tuple(first_title["origin"]), "Personnalise",
            fontname="DLVInterBold", fontfile=FONT_BOLD,
            fontsize=31.995, color=HEADING,
        )
        insert_text(
            original_close, tuple(second_title["origin"]), "ton jeu.",
            fontname="DLVInterBold", fontfile=FONT_BOLD,
            fontsize=31.995, color=HEADING,
        )
        closing_span = closing_copy["spans"][0]
        insert_text(
            original_close,
            (closing_span["origin"][0], closing_span["origin"][1]),
            "puis lance une partie pour observer le résultat.",
            fontname="DLVInterRegular", fontfile=FONT_REGULAR,
            fontsize=10, color=BODY,
        )

        # Delete the four-page appendix after its references have been removed.
        doc.delete_pages(*REMOVE_PAGES)
        if len(doc) != FINAL_PAGE_COUNT:
            raise RuntimeError(f"Expected {FINAL_PAGE_COUNT} output pages, found {len(doc)}")
        rebuild_toc(doc, original_toc)
        insert_visible_toc_links(doc, visible_toc_links)
        reference.close()

        metadata = {
            key: value
            for key, value in doc.metadata.items()
            if key in {"title", "author", "subject", "keywords", "creator", "producer",
                       "creationDate", "modDate", "trapped"}
        }
        metadata["producer"] = f"PyMuPDF {fitz.VersionBind} (post-processing)"
        metadata["modDate"] = "D:20261205000000Z"
        doc.set_metadata(metadata)

        output.parent.mkdir(parents=True, exist_ok=True)
        temporary_output = output.with_name(output.name + ".tmp")
        if temporary_output.exists():
            temporary_output.unlink()
        doc.save(
            temporary_output,
            garbage=4,
            clean=True,
            deflate=True,
            deflate_fonts=True,
            no_new_id=True,
            reproducible=True,
        )
        doc.close()

    # Validate the serialized artifact before replacing the destination.
    final = fitz.open(temporary_output)
    if len(final) != FINAL_PAGE_COUNT:
        raise RuntimeError("Serialized PDF has the wrong page count")
    searchable_text = "\n".join(page.get_text("text") for page in final)
    if FORBIDDEN.search(searchable_text):
        match = FORBIDDEN.search(searchable_text)
        preceding = searchable_text[max(0, match.start() - 100):match.end() + 100]
        raise RuntimeError(f"Forbidden wording remains in the PDF: {preceding!r}")
    toc_text = "\n".join(row[1] for row in final.get_toc())
    if FORBIDDEN.search(toc_text):
        raise RuntimeError("A PDF bookmark still contains the removed material")
    if any("Annexe H" in row[1] for row in final.get_toc()):
        raise RuntimeError("A stale appendix letter remains in the PDF outline")
    if not any(row[1] == "Annexe G — Dépannage" and row[2] == 71 for row in final.get_toc()):
        raise RuntimeError("The troubleshooting appendix bookmark is not at page 71")
    if final.embfile_names() != ["LICENCE-MIT.txt"]:
        raise RuntimeError(f"Unexpected PDF attachments: {final.embfile_names()}")
    if len(final[1].get_links()) != 20:
        raise RuntimeError("The visible contents page lost or retained a stale link")
    if not any(link.get("uri", "").endswith("/dans-le-viseur-kit.zip") for link in final[3].get_links()):
        raise RuntimeError("The kit download link in the PDF was lost")
    if not any(link.get("uri", "").endswith("/dans-le-viseur.html") for link in final[75].get_links()):
        raise RuntimeError("The closing-page website link was lost")
    final.close()

    temporary_output.replace(output)
    print(f"PDF rebuilt from Git blob {SOURCE_BLOB}: {output.stat().st_size} bytes")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    build(args.output.resolve())


if __name__ == "__main__":
    main()
