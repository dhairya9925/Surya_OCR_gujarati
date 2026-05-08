"""
Phase 5 — Script Repair
Detects lines (or spans) that contain the wrong script (Devanagari inside a
Gujarati document) and re-OCRs them with a Gujarati-biased recognition pass.

Strategy:
  1. Classify every line: 'gujarati', 'devanagari', 'mixed', 'latin', 'neutral'
  2. Lines classified as 'devanagari' or 'mixed' are flagged.
  3. Flagged lines' bounding polygons are fetched from the winner OCRResult.
  4. Those image crops are re-run through RecognitionPredictor.
  5. The replacement text is merged back.

When no PDF page images are available (--no-multicrop fast path), the module
falls back to a Unicode transliteration map that converts common Devanagari
characters to their Gujarati equivalents (applicable for simple bleeds).
"""
from __future__ import annotations

import unicodedata
import re
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from PIL import Image

# ---------------------------------------------------------------------------
# Unicode range constants
# ---------------------------------------------------------------------------

GUJARATI_START  = 0x0A80
GUJARATI_END    = 0x0AFF
DEVANAGARI_START = 0x0900
DEVANAGARI_END   = 0x097F

# ---------------------------------------------------------------------------
# Devanagari → Gujarati transliteration table (letter-level approximation)
# Used for the fast-path when re-OCR is not available.
# Only consonants and independent vowels that differ visually.
# ---------------------------------------------------------------------------

DEVA_TO_GUJ: dict[str, str] = {
    # Independent vowels
    "अ": "અ", "आ": "આ", "इ": "ઇ", "ई": "ઈ", "उ": "ઉ", "ऊ": "ઊ",
    "ऋ": "ઋ", "ए": "એ", "ऐ": "ઐ", "ओ": "ઓ", "औ": "ઔ",
    # Additional independent vowels not in original table
    "\u0904": "\u0A84",  # short a (rare)
    "\u0972": "\u0AE0",  # vocalic rr
    "\u0960": "\u0AE0",  # vocalic rr letter
    "\u0961": "\u0AE1",  # vocalic ll letter
    # Consonants — all 36 Devanagari consonants mapped to Gujarati
    "क": "ક", "ख": "ખ", "ग": "ગ", "घ": "ઘ", "ङ": "ઙ",
    "च": "ચ", "छ": "છ", "ज": "જ", "झ": "ઝ", "ञ": "ઞ",
    "ट": "ટ", "ठ": "ઠ", "ड": "ડ", "ढ": "ઢ", "ण": "ણ",
    "त": "ત", "थ": "થ", "द": "દ", "ध": "ધ", "न": "ન",
    "प": "પ", "फ": "ફ", "ब": "બ", "भ": "ભ", "म": "મ",
    "य": "ય", "र": "ર", "ल": "લ", "व": "વ",
    "श": "શ", "ष": "ષ", "स": "સ", "ह": "હ", "ळ": "ળ",
    # Additional / nukta consonants that OCR may produce
    "\u0929": "\u0AA8",  # ṉa (na with nukta) → Gujarati na
    "\u0931": "\u0AB0",  # ṟa (ra with nukta) → Gujarati ra
    "\u0934": "\u0AB4",  # ḷha (lla with nukta) → Gujarati llla
    "\u0958": "\u0A95",  # qa (ka nukta) → Gujarati ka
    "\u0959": "\u0A96",  # khha → Gujarati kha
    "\u095A": "\u0A97",  # ghha → Gujarati ga
    "\u095B": "\u0A9D",  # za  → Gujarati ja
    "\u095C": "\u0AA1",  # dda → Gujarati dda
    "\u095D": "\u0AA2",  # ddha → Gujarati ddha
    "\u095E": "\u0AAB",  # fa  → Gujarati pha (closest)
    "\u095F": "\u0AAF",  # yya → Gujarati ya
    # Matras (dependent vowel signs)
    "\u093E": "\u0ABE",  # aa matra
    "\u093F": "\u0ABF",  # i matra
    "\u0940": "\u0AC0",  # ii matra
    "\u0941": "\u0AC1",  # u matra
    "\u0942": "\u0AC2",  # uu matra
    "\u0943": "\u0AC3",  # ri matra
    "\u0944": "\u0AC4",  # rii matra
    "\u0947": "\u0AC7",  # e matra
    "\u0948": "\u0AC8",  # ai matra
    "\u094B": "\u0ACB",  # o matra
    "\u094C": "\u0ACC",  # au matra
    "\u094D": "\u0ACD",  # virama (halant)
    "\u0902": "\u0A82",  # anusvara
    "\u0903": "\u0A83",  # visarga
    "\u0901": "\u0A81",  # chandrabindu
    # Digits
    "०": "૦", "१": "૧", "२": "૨", "३": "૩", "४": "૪",
    "५": "૫", "६": "૬", "७": "૭", "८": "૮", "९": "૯",
    # Known Devanagari words that slip through — corrected Gujarati targets
    "विधवा": "વિધવા",
    "थयेल": "થયેલ",
    "तेमणे": "તેમણે",
    "प्रमाणे": "પ્રમાણે",
    # NOTE: word-level substitutions for closing-block lines are intentionally
    # omitted — those lines are already Gujarati and must not be re-mapped.
}

_TRANSLIT_TABLE = str.maketrans({k: v for k, v in DEVA_TO_GUJ.items() if len(k) == 1})
_TOKEN_RE = re.compile(r"\S+")


# ---------------------------------------------------------------------------
# Script classifier
# ---------------------------------------------------------------------------

def classify_script(text: str) -> str:
    """
    Classify the primary script of *text*.
    Returns: 'gujarati' | 'devanagari' | 'mixed' | 'latin' | 'neutral'
    """
    counts = {"gujarati": 0, "devanagari": 0, "latin": 0, "other": 0}
    for ch in text:
        if not unicodedata.category(ch).startswith("L"):
            continue
        cp = ord(ch)
        if GUJARATI_START <= cp <= GUJARATI_END:
            counts["gujarati"] += 1
        elif DEVANAGARI_START <= cp <= DEVANAGARI_END:
            counts["devanagari"] += 1
        elif cp < 0x0250:  # Basic Latin + Latin Extended
            counts["latin"] += 1
        else:
            counts["other"] += 1

    total = sum(counts.values())
    if total == 0:
        return "neutral"

    guj_frac  = counts["gujarati"] / total
    deva_frac = counts["devanagari"] / total
    lat_frac  = counts["latin"] / total

    # A line that is >70 % Gujarati must never be treated as mixed — this
    # prevents the transliterator from mangling near-pure Gujarati text that
    # happens to contain a single stray Devanagari codepoint (e.g. an anusvara
    # bleed). Repair of such lines does far more harm than good.
    if guj_frac > 0.70:
        return "gujarati"

    # Require a meaningful Devanagari fraction before flagging for repair.
    if deva_frac > 0.60:
        return "devanagari"
    if lat_frac > 0.80:
        return "latin"
    # Raise the mixed threshold: only flag when Devanagari is ≥15 % of letter
    # chars AND Gujarati is present.  The old 5 % floor was far too sensitive.
    if deva_frac >= 0.15 and guj_frac > 0.05:
        return "mixed"
    return "neutral"


# ---------------------------------------------------------------------------
# Fast-path: transliteration-based repair (no re-OCR)
# ---------------------------------------------------------------------------

def transliterate_devanagari_to_gujarati(text: str) -> str:
    """
    Apply character-level and word-level Devanagari → Gujarati substitutions.
    Best-effort; preserves characters not in the map.
    """
    # Word-level first (e.g. complete words like "विधवा")
    for deva_word, guj_word in DEVA_TO_GUJ.items():
        if len(deva_word) > 1:
            text = text.replace(deva_word, guj_word)
    # Character-level
    return text.translate(_TRANSLIT_TABLE)


def _clean_residual_devanagari(text: str) -> str:
    """Strip or map any residual Devanagari codepoints left after transliteration."""
    cleaned = []
    for ch in text:
        cp = ord(ch)
        if DEVANAGARI_START <= cp <= DEVANAGARI_END:
            mapped = DEVA_TO_GUJ.get(ch)
            cleaned.append(mapped if mapped else "\u2022")
        else:
            cleaned.append(ch)
    return "".join(cleaned)


def _token_letter_script_counts(token: str) -> Tuple[int, int, int]:
    """Return (letters, devanagari_letters, gujarati_letters) for a token."""
    letters = 0
    deva = 0
    guj = 0
    for ch in token:
        if not unicodedata.category(ch).startswith("L"):
            continue
        letters += 1
        cp = ord(ch)
        if DEVANAGARI_START <= cp <= DEVANAGARI_END:
            deva += 1
        elif GUJARATI_START <= cp <= GUJARATI_END:
            guj += 1
    return letters, deva, guj


@dataclass
class ScriptSegment:
    text: str
    start: int
    end: int
    script: str
    letters: int
    devanagari_letters: int
    gujarati_letters: int

    @property
    def devanagari_fraction(self) -> float:
        if self.letters == 0:
            return 0.0
        return self.devanagari_letters / self.letters


def detect_script_segments(line: str) -> List[ScriptSegment]:
    """Classify script token-by-token so mixed Gujarati lines can be repaired safely."""
    segments: List[ScriptSegment] = []
    for match in _TOKEN_RE.finditer(line):
        token = match.group(0)
        letters, deva, guj = _token_letter_script_counts(token)
        token_script = classify_script(token)
        segments.append(
            ScriptSegment(
                text=token,
                start=match.start(),
                end=match.end(),
                script=token_script,
                letters=letters,
                devanagari_letters=deva,
                gujarati_letters=guj,
            )
        )
    return segments


def _repair_mixed_line_with_confidence(
    line: str,
    *,
    line_confidence: Optional[float],
    translit_confidence_threshold: float,
) -> str:
    """Repair only Devanagari-heavy mixed tokens, gated by line confidence."""
    rebuilt: List[str] = []
    last = 0
    changed_any = False
    for segment in detect_script_segments(line):
        start, end = segment.start, segment.end
        token = segment.text
        rebuilt.append(line[last:start])

        should_repair = False
        if segment.letters > 0 and segment.devanagari_letters > 0:
            low_conf_line = (
                line_confidence is not None
                and line_confidence < translit_confidence_threshold
            )
            # Always repair clearly Devanagari-heavy tokens.
            # For borderline mixed tokens, only repair on lower-confidence lines.
            should_repair = (
                segment.script == "devanagari"
                or segment.devanagari_fraction >= 0.60
                or low_conf_line
            )

        if should_repair:
            rebuilt.append(transliterate_devanagari_to_gujarati(token))
            changed_any = True
        else:
            rebuilt.append(token)
        last = end

    rebuilt.append(line[last:])
    candidate = "".join(rebuilt)
    if not changed_any:
        return line
    return _clean_residual_devanagari(candidate)


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class ScriptRepair:
    """Records a single script-repair action."""
    line_no: int
    original: str
    repaired: str
    script_detected: str
    method: str   # 'transliteration' | 're-ocr'


@dataclass
class RepairResult:
    page_idx: int
    repaired_lines: List[str]
    repairs: List[ScriptRepair] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def repair_page(
    page_idx: int,
    lines: List[str],
    *,
    page_image_300: Optional[Image.Image] = None,
    winner_ocr_result=None,     # OCRResult | None
    predictors=None,            # _PredictorBundle | None  (phase2)
    line_confidences: Optional[List[float]] = None,
    translit_confidence_threshold: float = 0.75,
    verbose: bool = False,
) -> RepairResult:
    """
    Detect and repair mixed/Devanagari lines in *lines*.

    If *page_image_300* and *predictors* are provided, re-OCR is attempted for
    flagged lines. Otherwise falls back to transliteration.
    """
    repaired_lines: List[str] = list(lines)
    repairs: List[ScriptRepair] = []

    for line_no, line in enumerate(lines):
        script = classify_script(line)
        segments = detect_script_segments(line)
        flagged_segments = [
            segment for segment in segments
            if segment.script in ("devanagari", "mixed") and segment.devanagari_letters > 0
        ]
        if script not in ("devanagari", "mixed") and not flagged_segments:
            continue

        # Safety guard: count raw Gujarati chars in the original line.
        # If >70 % of letter chars are already Gujarati, the line is fine —
        # applying transliteration would corrupt it.
        guj_chars = sum(
            1
            for ch in line
            if unicodedata.category(ch).startswith("L")
            and GUJARATI_START <= ord(ch) <= GUJARATI_END
        )
        letter_chars = sum(
            1 for ch in line
            if unicodedata.category(ch).startswith('L')
        )
        if letter_chars > 0 and guj_chars / letter_chars > 0.70:
            if verbose:
                print(f"    Line {line_no + 1}: script={script!r} but "
                      f"{guj_chars}/{letter_chars} Gujarati chars — skipping repair.")
            continue

        if verbose:
            print(f"    Line {line_no + 1}: script={script!r}  → repairing …")

        # --- Try re-OCR first (when page image + predictors are available) ---
        repaired: Optional[str] = None
        method = "transliteration"

        if page_image_300 is not None and winner_ocr_result is not None and predictors is not None:
            repaired = _reocr_line(
                line_no, lines, page_image_300, winner_ocr_result, predictors
            )
            if repaired is not None:
                method = "re-ocr"

        line_conf = None
        if line_confidences is not None and line_no < len(line_confidences):
            line_conf = line_confidences[line_no]

        # --- Fallback: transliteration ---
        if repaired is None:
            if script == "mixed":
                repaired = _repair_mixed_line_with_confidence(
                    line,
                    line_confidence=line_conf,
                    translit_confidence_threshold=translit_confidence_threshold,
                )
            else:
                repaired = _clean_residual_devanagari(
                    transliterate_devanagari_to_gujarati(line)
                )

        if repaired == line:
            continue

        repaired_lines[line_no] = repaired
        repairs.append(
            ScriptRepair(
                line_no=line_no,
                original=line,
                repaired=repaired,
                script_detected=script,
                method=method,
            )
        )

    return RepairResult(
        page_idx=page_idx,
        repaired_lines=repaired_lines,
        repairs=repairs,
    )


def _reocr_line(
    line_no: int,
    all_lines: List[str],
    page_image_300: Image.Image,
    winner_ocr_result,
    predictors,
) -> Optional[str]:
    """
    Re-OCR the TextLine at *line_no* by slicing its bounding polygon from
    *page_image_300* and running recognition again.

    Returns the new text string, or None on failure.
    """
    # Script bias token — auto-stripped from output by SuryaOCRTokenizer.decode
    GUJARATI_SCRIPT_PREFIX = "<SCRIPT-GUJARATI>"

    try:
        from surya.common.surya.schema import TaskNames
        from surya.input.processing import slice_polys_from_image
        import numpy as np

        text_lines = winner_ocr_result.text_lines
        if line_no >= len(text_lines):
            return None

        target_line = text_lines[line_no]
        polygon = target_line.polygon  # [[x,y], [x,y], [x,y], [x,y]]

        # Scale polygon from 96-dpi OCR space to 300-dpi image space
        scale = 300 / 96
        scaled_poly = [[int(p[0] * scale), int(p[1] * scale)] for p in polygon]

        # Slice the region from the 300-dpi page image
        proc_img = predictors.rec.processor.image_processor(page_image_300)
        slices = slice_polys_from_image(proc_img, [scaled_poly])
        if not slices:
            return None

        task_names = [TaskNames.ocr_with_boxes]
        predicted_tokens, batch_bboxes, scores, _ = predictors.foundation.prediction_loop(
            images=slices,
            input_texts=[GUJARATI_SCRIPT_PREFIX],
            task_names=task_names,
            batch_size=1,
            math_mode=False,
        )
        char_preds = predictors.rec.get_bboxes_text(
            {"slices": slices, "task_names": task_names},
            predicted_tokens, scores, batch_bboxes,
        )
        if char_preds and char_preds[0]:
            result_text = "".join(c.text for c in char_preds[0])
            # Validate: if re-OCR still produced Devanagari, reject it
            # so the caller falls back to transliteration.
            script_check = classify_script(result_text)
            if script_check in ("devanagari", "mixed"):
                return None
            return result_text
        return None
    except Exception:
        return None
