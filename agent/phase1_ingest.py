"""
Phase 1 — Ingest
Accepts a PDF (or a directory containing results.json + _extracted.md),
rasterises each page at 300 DPI (and 192 DPI highres for Surya),
and profiles the document for downstream Gujarati OCR hardening.
"""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, List

from PIL import Image


# ---------------------------------------------------------------------------
# Unicode ranges
# ---------------------------------------------------------------------------
GUJARATI_RANGE = (0x0A80, 0x0AFF)
DEVANAGARI_RANGE = (0x0900, 0x097F)


def _char_script(ch: str) -> str:
    """Return 'gujarati', 'devanagari', or 'other' for a single character."""
    cp = ord(ch)
    if GUJARATI_RANGE[0] <= cp <= GUJARATI_RANGE[1]:
        return "gujarati"
    if DEVANAGARI_RANGE[0] <= cp <= DEVANAGARI_RANGE[1]:
        return "devanagari"
    return "other"


def detect_primary_script(text: str) -> str:
    """
    Return 'gujarati' | 'devanagari' | 'other' based on majority script
    in the supplied sample text.
    """
    counts = {"gujarati": 0, "devanagari": 0, "other": 0}
    for ch in text:
        if unicodedata.category(ch).startswith("L"):  # only letters
            counts[_char_script(ch)] += 1
    total = sum(counts.values())
    if total == 0:
        return "other"
    return max(counts, key=counts.__getitem__)


def _count_script_buckets(text: str) -> dict[str, int]:
    counts = {
        "gujarati": 0,
        "devanagari": 0,
        "latin": 0,
        "ascii": 0,
        "other": 0,
        "letters": 0,
    }
    for ch in text:
        if ch.isspace():
            continue
        cp = ord(ch)
        if cp < 128:
            counts["ascii"] += 1
        if unicodedata.category(ch).startswith("L"):
            counts["letters"] += 1
            if GUJARATI_RANGE[0] <= cp <= GUJARATI_RANGE[1]:
                counts["gujarati"] += 1
            elif DEVANAGARI_RANGE[0] <= cp <= DEVANAGARI_RANGE[1]:
                counts["devanagari"] += 1
            elif cp < 0x0250:
                counts["latin"] += 1
            else:
                counts["other"] += 1
        elif not ch.isdigit():
            counts["other"] += 1
    return counts


def _detect_structure_markers(text: str) -> list[str]:
    lowered = text.lower()
    markers: list[str] = []
    if "બાબત" in text or "વિષય" in text or "પ્રતિશ્રી" in text:
        markers.append("header_block")
    if any(f"({digit})" in text for digit in "૧૨૩૪૫૬૭૮૯"):
        markers.append("numbered_paragraphs")
    if "scc" in lowered or "supreme court" in lowered:
        markers.append("english_citations")
    if "બિડાણ" in text or "annexure" in lowered or "પરિશિષ્ટ" in text:
        markers.append("annexure")
    return markers


def _read_pdf_text_sample(pdf_path: str | Path, *, max_pages: int = 2, max_chars: int = 4000) -> str:
    import pypdfium2 as pdfium

    pdf_path = Path(pdf_path)
    doc = pdfium.PdfDocument(str(pdf_path))
    chunks: list[str] = []
    try:
        for idx in range(min(len(doc), max_pages)):
            page = doc[idx]
            textpage = page.get_textpage()
            chunk = textpage.get_text_range(0, min(max_chars, textpage.count_chars()))
            if chunk:
                chunks.append(chunk)
            if sum(len(part) for part in chunks) >= max_chars:
                break
    finally:
        doc.close()
    return "\n".join(chunks)[:max_chars]


def detect_font_type(sample_text: str) -> str:
    """Heuristic font-type detection for Gujarati PDFs."""
    if not sample_text.strip():
        return "unknown"
    counts = _count_script_buckets(sample_text)
    letters = max(1, counts["letters"])
    gujarati_ratio = counts["gujarati"] / letters
    latin_ratio = counts["latin"] / letters
    ascii_ratio = counts["ascii"] / max(1, len([c for c in sample_text if not c.isspace()]))
    high_ascii_noise = sum(1 for c in sample_text if ord(c) > 127 and _char_script(c) == "other")
    noise_ratio = high_ascii_noise / max(1, len([c for c in sample_text if not c.isspace()]))

    if gujarati_ratio >= 0.60:
        return "unicode"
    if gujarati_ratio <= 0.10 and latin_ratio >= 0.45 and (ascii_ratio >= 0.55 or noise_ratio >= 0.10):
        return "legacy"
    return "unknown"


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class PageBundle:
    """All rasters + metadata for a single PDF page."""
    page_idx: int           # 0-based
    image_96dpi: Image.Image    # for Surya detection
    image_300dpi: Image.Image   # for cropping / agent analysis
    image_192dpi: Image.Image   # Surya highres recognition


@dataclass
class DocumentProfile:
    """Document-level metadata used by later OCR-hardening phases."""
    source_kind: str
    primary_script: str
    font_type: str
    sample_text: str = ""
    structure_detected: list[str] = field(default_factory=list)
    warning_notes: list[str] = field(default_factory=list)


@dataclass
class IngestResult:
    pages: List[PageBundle]
    profile: DocumentProfile


# ---------------------------------------------------------------------------
# Main ingest function
# ---------------------------------------------------------------------------

def ingest_pdf(pdf_path: str | Path, *, verbose: bool = False) -> List[PageBundle]:
    """
    Rasterise every page of *pdf_path* and return a list of PageBundle objects.

    DPI choices:
      96  dpi → Surya's IMAGE_DPI       (detection pass)
      192 dpi → Surya's IMAGE_DPI_HIGHRES (recognition highres pass)
      300 dpi → agent's high-quality crop source
    """
    import pypdfium2 as pdfium

    pdf_path = Path(pdf_path)
    if not pdf_path.is_file():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    doc = pdfium.PdfDocument(str(pdf_path))
    bundles: List[PageBundle] = []

    for idx in range(len(doc)):
        page = doc[idx]

        def _render(dpi: int) -> Image.Image:
            scale = dpi / 72.0  # pdfium uses 72 DPI as base
            bitmap = page.render(scale=scale, rotation=0)
            return bitmap.to_pil()

        img_96 = _render(96)
        img_192 = _render(192)
        img_300 = _render(300)

        if verbose:
            print(f"  Page {idx + 1}: {img_300.size[0]}×{img_300.size[1]} px @ 300 dpi")

        bundles.append(
            PageBundle(
                page_idx=idx,
                image_96dpi=img_96,
                image_300dpi=img_300,
                image_192dpi=img_192,
            )
        )

    doc.close()
    return bundles


def profile_pdf(pdf_path: str | Path) -> DocumentProfile:
    sample_text = _read_pdf_text_sample(pdf_path)
    primary_script = detect_primary_script(sample_text)
    font_type = detect_font_type(sample_text)
    warning_notes: list[str] = []
    if font_type == "legacy":
        warning_notes.append(
            "Embedded PDF text appears Latin/legacy-encoded; prefer image OCR signals over text-extraction hints."
        )
    elif font_type == "unknown":
        warning_notes.append("Unable to confidently classify embedded font encoding.")
    return DocumentProfile(
        source_kind="pdf",
        primary_script="gujarati" if font_type == "legacy" and primary_script == "other" else primary_script,
        font_type=font_type,
        sample_text=sample_text,
        structure_detected=_detect_structure_markers(sample_text),
        warning_notes=warning_notes,
    )


def detect_script_from_existing(results_dir: str | Path) -> str:
    """
    Read the first *_extracted.md found in *results_dir* and detect its script.
    Falls back to 'gujarati' if no file is found.
    """
    results_dir = Path(results_dir)
    for md_file in results_dir.glob("*_extracted.md"):
        text = md_file.read_text(encoding="utf-8")
        return detect_primary_script(text)
    return "gujarati"


def profile_existing_results(results_dir: str | Path) -> DocumentProfile:
    results_dir = Path(results_dir)
    sample_text = ""
    for md_file in results_dir.glob("*_extracted.md"):
        sample_text = md_file.read_text(encoding="utf-8")[:4000]
        break
    primary_script = detect_primary_script(sample_text) if sample_text else "gujarati"
    return DocumentProfile(
        source_kind="results_dir",
        primary_script=primary_script,
        font_type="unknown",
        sample_text=sample_text,
        structure_detected=_detect_structure_markers(sample_text),
        warning_notes=[],
    )


def profile_document(input_path: str | Path) -> DocumentProfile:
    input_path = Path(input_path)
    if input_path.is_file() and input_path.suffix.lower() == ".pdf":
        return profile_pdf(input_path)
    if input_path.is_dir():
        return profile_existing_results(input_path)
    raise FileNotFoundError(f"Unsupported input for profiling: {input_path}")
