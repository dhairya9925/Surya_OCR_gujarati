"""
Phase 2 — Multi-crop Extraction
Runs Surya OCR three times per page with different crop margins:
  - default  : no change
  - expanded : +30 px white padding on all sides
  - tight    : −15 px crop on all sides

Also implements the retry loop: if Phase 3 signals a score below threshold,
call retry_with_wider_margins() which adds a further +30 px and re-runs.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

import numpy as np
from PIL import Image, ImageOps

from surya.common.surya.schema import TaskNames
from surya.detection import DetectionPredictor
from surya.foundation import FoundationPredictor
from surya.recognition import RecognitionPredictor
from surya.recognition.schema import OCRResult

from agent.phase1_ingest import PageBundle


# ---------------------------------------------------------------------------
# Crop / pad helpers
# ---------------------------------------------------------------------------

VARIANT_CONFIGS = {
    "default":  {"pad": 0,   "crop": 0},
    "expanded": {"pad": 30,  "crop": 0},
    "tight":    {"pad": 0,   "crop": 15},
}


def _apply_crop_variant(img: Image.Image, variant: str) -> Image.Image:
    """Return a copy of *img* transformed according to the named variant."""
    cfg = VARIANT_CONFIGS[variant]
    pad = cfg["pad"]
    crop = cfg["crop"]

    if pad > 0:
        return ImageOps.expand(img, border=pad, fill="white")

    if crop > 0:
        w, h = img.size
        left = min(crop, w // 4)
        top = min(crop, h // 4)
        right = max(w - crop, w * 3 // 4)
        bottom = max(h - crop, h * 3 // 4)
        return img.crop((left, top, right, bottom))

    return img.copy()


def _apply_custom_margin(img: Image.Image, extra_pad: int) -> Image.Image:
    """Add *extra_pad* white pixels on every side (for the retry loop)."""
    return ImageOps.expand(img, border=extra_pad, fill="white")


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class CropCandidate:
    """OCR result for one crop variant of one page."""
    variant: str
    pad_px: int             # total padding vs the original raster
    ocr_result: OCRResult


@dataclass
class PageCandidates:
    """All crop candidates for a single page."""
    page_idx: int
    candidates: List[CropCandidate] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Predictor factory (lazy-loaded singleton within a run)
# ---------------------------------------------------------------------------

class _PredictorBundle:
    def __init__(self):
        self.foundation = FoundationPredictor()
        self.det = DetectionPredictor()
        self.rec = RecognitionPredictor(self.foundation)


_bundle: Optional[_PredictorBundle] = None


def get_predictors() -> _PredictorBundle:
    global _bundle
    if _bundle is None:
        _bundle = _PredictorBundle()
    return _bundle


# ---------------------------------------------------------------------------
# Core OCR runner
# ---------------------------------------------------------------------------


# Script token injected as a prefix to bias the decoder toward Gujarati.
# <SCRIPT-GUJARATI> is a real token in specials_dict.json and is auto-stripped
# from the final output by the tokenizer (see SuryaOCRTokenizer.decode).
GUJARATI_SCRIPT_PREFIX = "<SCRIPT-GUJARATI>"


def _run_ocr_on_images(
    images_96: List[Image.Image],
    images_192: List[Image.Image],
    predictors: _PredictorBundle,
) -> List[OCRResult]:
    """Run detection + recognition and return one OCRResult per image.

    Passes script_prefix=<SCRIPT-GUJARATI> to every recognition call so the
    decoder is strongly biased toward Gujarati script, preventing drift into
    Devanagari for similar-looking glyphs.
    """
    task_names = [TaskNames.ocr_with_boxes] * len(images_96)
    results = predictors.rec(
        images_96,
        task_names=task_names,
        det_predictor=predictors.det,
        highres_images=images_192,
        math_mode=False,
        script_prefix=GUJARATI_SCRIPT_PREFIX,
    )
    return results


def _scale_image_to_dpi(img_300: Image.Image, target_dpi: int) -> Image.Image:
    """Scale a 300-dpi image to *target_dpi* while keeping the physical size."""
    scale = target_dpi / 300.0
    new_w = max(1, int(img_300.width * scale))
    new_h = max(1, int(img_300.height * scale))
    return img_300.resize((new_w, new_h), Image.LANCZOS)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def run_multicrop(
    pages: List[PageBundle],
    variants: List[str] = ("default", "expanded", "tight"),
    predictors: Optional[_PredictorBundle] = None,
    verbose: bool = False,
) -> List[PageCandidates]:
    """
    For each page in *pages*, produce OCR results for each crop variant.
    Returns a list of PageCandidates (one per page).
    """
    if predictors is None:
        predictors = get_predictors()

    page_candidates: List[PageCandidates] = [
        PageCandidates(page_idx=p.page_idx) for p in pages
    ]

    for variant in variants:
        if verbose:
            print(f"Running OCR — variant '{variant}' …")

        cfg = VARIANT_CONFIGS[variant]
        pad_px = cfg["pad"]

        # Build variant-transformed 96 and 192 dpi images
        images_96: List[Image.Image] = []
        images_192: List[Image.Image] = []

        for bundle in pages:
            img_300v = _apply_crop_variant(bundle.image_300dpi, variant)
            images_96.append(_scale_image_to_dpi(img_300v, 96))
            images_192.append(_scale_image_to_dpi(img_300v, 192))

        results = _run_ocr_on_images(images_96, images_192, predictors)

        for pc, result in zip(page_candidates, results):
            pc.candidates.append(
                CropCandidate(variant=variant, pad_px=pad_px, ocr_result=result)
            )

    return page_candidates


def retry_with_wider_margins(
    pages: List[PageBundle],
    extra_pad: int = 30,
    per_page_extra_pad: Optional[Dict[int, int]] = None,
    predictors: Optional[_PredictorBundle] = None,
    verbose: bool = False,
) -> List[PageCandidates]:
    """
    Single retry pass: add extra white pixels all around each page and re-run OCR.
    If *per_page_extra_pad* is provided, values from that mapping are used by
    page index; otherwise a shared *extra_pad* is used for every page.
    """
    if predictors is None:
        predictors = get_predictors()

    if verbose:
        if per_page_extra_pad:
            print("Retry OCR with per-page extra margins …")
        else:
            print(f"Retry OCR with +{extra_pad} px extra margin …")

    images_96: List[Image.Image] = []
    images_192: List[Image.Image] = []
    used_pads: List[int] = []

    for bundle in pages:
        page_pad = (
            per_page_extra_pad.get(bundle.page_idx, extra_pad)
            if per_page_extra_pad
            else extra_pad
        )
        used_pads.append(page_pad)
        padded = _apply_custom_margin(bundle.image_300dpi, page_pad)
        images_96.append(_scale_image_to_dpi(padded, 96))
        images_192.append(_scale_image_to_dpi(padded, 192))

    results = _run_ocr_on_images(images_96, images_192, predictors)

    page_candidates: List[PageCandidates] = []
    for bundle, result, page_pad in zip(pages, results, used_pads):
        pc = PageCandidates(page_idx=bundle.page_idx)
        pc.candidates.append(
            CropCandidate(
                variant=f"retry_+{page_pad}px",
                pad_px=page_pad,
                ocr_result=result,
            )
        )
        page_candidates.append(pc)

    return page_candidates


def load_existing_results(
    results_json_path: str,
    pages: List[PageBundle],
) -> List[PageCandidates]:
    """
    Fast path: wrap an existing results.json OCRResult as the 'default' candidate.
    Requires the JSON to follow Surya's standard output format.
    """
    import json
    from surya.recognition.schema import OCRResult, TextLine

    with open(results_json_path, encoding="utf-8") as f:
        raw = json.load(f)

    # results.json is {name: [page_data, …]}; pick the first key
    name = next(iter(raw))
    all_pages = raw[name]

    page_candidates: List[PageCandidates] = []
    for bundle, page_data in zip(pages, all_pages):
        text_lines = [
            TextLine(
                text=line["text"],
                polygon=line["polygon"],
                confidence=line.get("confidence", 1.0),
                chars=[],
            )
            for line in page_data.get("text_lines", [])
        ]
        bbox = page_data.get("image_bbox", [0, 0, bundle.image_96dpi.width, bundle.image_96dpi.height])
        result = OCRResult(text_lines=text_lines, image_bbox=bbox)

        pc = PageCandidates(page_idx=bundle.page_idx)
        pc.candidates.append(
            CropCandidate(variant="default", pad_px=0, ocr_result=result)
        )
        page_candidates.append(pc)

    return page_candidates
