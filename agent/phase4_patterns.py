"""
Phase 4 — Pattern Validation
Applies regex-based corrections to the winning OCR text.

Fixes addressed:
  1. Spaced-out dates  (e.g. "1 6 - 1 0 - 2 0 2 5")
  2. Spaced-out registration / note numbers  (e.g. "3 9 1 8")
  3. Amount pattern normalisation  (₹ / amount-format)
  4. Paragraph marker correction  (8) / (E) → Gujarati equivalent
  5. Known character substitution table  (€→₹/૬, ASCII digits→Gujarati, etc.)
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Tuple


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class PatternFix:
    """Records a single text correction for the diff report."""
    line_no: int
    original: str
    corrected: str
    rule: str


@dataclass
class PatternResult:
    page_idx: int
    corrected_lines: List[str]
    fixes: List[PatternFix] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Gujarati ↔ ASCII digit maps
# ---------------------------------------------------------------------------

GUJARATI_DIGITS = "૦૧૨૩૪૫૬૭૮૯"
ASCII_DIGITS    = "0123456789"
ARABIC_INDIC_DIGITS = "٠١٢٣٤٥٦٧٨٩"

_GUJ_TO_ASCII = str.maketrans(GUJARATI_DIGITS, ASCII_DIGITS)
_ASCII_TO_GUJ = str.maketrans(ASCII_DIGITS, GUJARATI_DIGITS)


def _to_gujarati_digits(s: str) -> str:
    return s.translate(_ASCII_TO_GUJ)


def _to_ascii_digits(s: str) -> str:
    return s.translate(_GUJ_TO_ASCII)


# ---------------------------------------------------------------------------
# Known bad-to-good substitution table
# (derived from observed Birva document errors)
# ---------------------------------------------------------------------------

CHAR_SUBSTITUTIONS: List[Tuple[str, str]] = [
    # Euro sign misread as Rupee or Gujarati digit ૬
    ("€", "₹"),
    # Matras (dependent vowel signs) and combining marks
    ("\u0902", "\u0A82"),   # Devanagari anusvara → Gujarati anusvara
    ("\u0903", "\u0A83"),   # Devanagari visarga → Gujarati visarga
    ("\u0901", "\u0A81"),   # Devanagari chandrabindu → Gujarati chandrabindu
    ("\u093E", "\u0ABE"),   # Devanagari aa-matra → Gujarati aa-matra
    ("\u093F", "\u0ABF"),   # Devanagari i-matra → Gujarati i-matra
    ("\u0940", "\u0AC0"),   # Devanagari ii-matra → Gujarati ii-matra
    ("\u0941", "\u0AC1"),   # Devanagari u-matra → Gujarati u-matra
    ("\u0942", "\u0AC2"),   # Devanagari uu-matra → Gujarati uu-matra
    ("\u0943", "\u0AC3"),   # Devanagari ri-matra → Gujarati ri-matra
    ("\u0944", "\u0AC4"),   # Devanagari rii-matra → Gujarati rii-matra
    ("\u0947", "\u0AC7"),   # Devanagari e-matra → Gujarati e-matra
    ("\u0948", "\u0AC8"),   # Devanagari ai-matra → Gujarati ai-matra
    ("\u094B", "\u0ACB"),   # Devanagari o-matra → Gujarati o-matra
    ("\u094C", "\u0ACC"),   # Devanagari au-matra → Gujarati au-matra
    ("\u094D", "\u0ACD"),   # Devanagari virama → Gujarati virama
    # Devanagari independent vowels → Gujarati equivalents
    ("\u0905", "\u0A85"),   # अ → અ
    ("\u0906", "\u0A86"),   # आ → આ
    ("\u0907", "\u0A87"),   # इ → ઇ
    ("\u0908", "\u0A88"),   # ई → ઈ
    ("\u0909", "\u0A89"),   # उ → ઉ
    ("\u090A", "\u0A8A"),   # ऊ → ઊ
    ("\u090B", "\u0A8B"),   # ऋ → ઋ
    ("\u090F", "\u0A8F"),   # ए → એ
    ("\u0910", "\u0A90"),   # ऐ → ઐ
    ("\u0913", "\u0A93"),   # ओ → ઓ
    ("\u0914", "\u0A94"),   # औ → ઔ
    # Devanagari consonants → Gujarati equivalents (all 36)
    ("\u0915", "\u0A95"),   # क → ક
    ("\u0916", "\u0A96"),   # ख → ખ
    ("\u0917", "\u0A97"),   # ग → ગ
    ("\u0918", "\u0A98"),   # घ → ઘ
    ("\u0919", "\u0A99"),   # ङ → ઙ
    ("\u091A", "\u0A9A"),   # च → ચ
    ("\u091B", "\u0A9B"),   # छ → છ
    ("\u091C", "\u0A9C"),   # ज → જ
    ("\u091D", "\u0A9D"),   # झ → ઝ
    ("\u091E", "\u0A9E"),   # ञ → ઞ
    ("\u091F", "\u0A9F"),   # ट → ટ
    ("\u0920", "\u0AA0"),   # ठ → ઠ
    ("\u0921", "\u0AA1"),   # ड → ડ
    ("\u0922", "\u0AA2"),   # ढ → ઢ
    ("\u0923", "\u0AA3"),   # ण → ણ
    ("\u0924", "\u0AA4"),   # त → ત
    ("\u0925", "\u0AA5"),   # थ → થ
    ("\u0926", "\u0AA6"),   # द → દ
    ("\u0927", "\u0AA7"),   # ध → ધ
    ("\u0928", "\u0AA8"),   # न → ન
    ("\u092A", "\u0AAA"),   # प → પ
    ("\u092B", "\u0AAB"),   # फ → ફ
    ("\u092C", "\u0AAC"),   # ब → બ
    ("\u092D", "\u0AAD"),   # भ → ભ
    ("\u092E", "\u0AAE"),   # म → મ
    ("\u092F", "\u0AAF"),   # य → ય
    ("\u0930", "\u0AB0"),   # र → ર
    ("\u0932", "\u0AB2"),   # ल → લ
    ("\u0933", "\u0AB3"),   # ळ → ળ
    ("\u0935", "\u0AB5"),   # व → વ
    ("\u0936", "\u0AB6"),   # श → શ
    ("\u0937", "\u0AB7"),   # ष → ષ
    ("\u0938", "\u0AB8"),   # स → સ
    ("\u0939", "\u0AB9"),   # ह → હ
    # Devanagari digits → Gujarati digits
    ("\u0966", "\u0AE6"),   # ० → ૦
    ("\u0967", "\u0AE7"),   # १ → ૧
    ("\u0968", "\u0AE8"),   # २ → ૨
    ("\u0969", "\u0AE9"),   # ३ → ૩
    ("\u096A", "\u0AEA"),   # ४ → ૪
    ("\u096B", "\u0AEB"),   # ५ → ૫
    ("\u096C", "\u0AEC"),   # ६ → ૬
    ("\u096D", "\u0AED"),   # ७ → ૭
    ("\u096E", "\u0AEE"),   # ८ → ૮
    ("\u096F", "\u0AEF"),   # ९ → ૯
    # Arabic-Indic digits → Gujarati digits
    ("\u0660", "\u0AE6"),   # ٠ → ૦
    ("\u0661", "\u0AE7"),   # ١ → ૧
    ("\u0662", "\u0AE8"),   # ٢ → ૨
    ("\u0663", "\u0AE9"),   # ٣ → ૩
    ("\u0664", "\u0AEA"),   # ٤ → ૪
    ("\u0665", "\u0AEB"),   # ٥ → ૫
    ("\u0666", "\u0AEC"),   # ٦ → ૬
    ("\u0667", "\u0AED"),   # ٧ → ૭
    ("\u0668", "\u0AEE"),   # ٨ → ૮
    ("\u0669", "\u0AEF"),   # ٩ → ૯
]

# De-duplicate (preserve order)
_seen: set = set()
CHAR_SUBSTITUTIONS = [
    (a, b) for a, b in CHAR_SUBSTITUTIONS
    if not (a in _seen or _seen.add(a))  # type: ignore[func-returns-value]
]


def _apply_char_substitutions(text: str) -> Tuple[str, List[Tuple[str, str]]]:
    """Apply the substitution table; return (new_text, list_of_changes)."""
    changes: List[Tuple[str, str]] = []
    for bad, good in CHAR_SUBSTITUTIONS:
        if bad in text:
            changes.append((bad, good))
            text = text.replace(bad, good)
    return text, changes


# ---------------------------------------------------------------------------
# Regex patterns
# ---------------------------------------------------------------------------

# Spaced-out date: digits (Gujarati or ASCII) with optional spaces around hyphens
# Matches: "1 6 - 1 0 - 2 0 2 5" or "૧ ૬ - ૧ ૦ - ૨ ૦ ૨ ૫"
_SPACED_DATE_RE = re.compile(
    r"([\d૦-૯])\s+([\d૦-૯])\s*-\s*([\d૦-૯])\s+([\d૦-૯])\s*-\s*([\d૦-૯])\s+([\d૦-૯])\s+([\d૦-૯])\s+([\d૦-૯])",
)

# Spaced-out 4-digit number (note numbers, e.g. "3 9 1 8")
_SPACED_4DIGIT_RE = re.compile(
    r"\b([\d૦-૯])\s+([\d૦-૯])\s+([\d૦-૯])\s+([\d૦-૯])\b"
)

# Note/reg number like "nnn/yyyy" or "nnn/yyyy" with internal spaces
_SPACED_REGNUMBER_RE = re.compile(
    r"([\d૦-૯][\d ]*[\d૦-૯])\s*/\s*([\d૦-૯]{4})"
)

# Amount: detect patterns like "₹n,nn,nnn/-" or "Rs. n,nnn/-"
_AMOUNT_RE = re.compile(
    r"((?:₹|Rs\.?)\s*[\d,]+\s*/\s*-)"
)

# Paragraph markers like (1), (2), (3) at the *start* of a line in legal text.
# Anchoring to line-start (^\s*) prevents replacement of parenthetical
# references like "section (2)" inside body text.
# NOTE: bare page numbers (e.g. a solitary "8" or "3" on its own line) are
# an OCR artefact from Surya and are NOT addressed here — they require a
# separate page-header-stripping step.
_PARA_MARKER_RE = re.compile(r"^\s*\(([1-9])\)", re.MULTILINE)
_PARA_MARKER_ANY_RE = re.compile(r"^\s*\(\s*([^\)]+?)\s*\)")

# Gujarati numeral parenthetical equivalents
_PARA_GUJ = {
    "1": "(૧)", "2": "(૨)", "3": "(૩)", "4": "(૪)", "5": "(૫)",
    "6": "(૬)", "7": "(૭)", "8": "(૮)", "9": "(૯)",
}

_GUJ_TO_INT = {d: i for i, d in enumerate(GUJARATI_DIGITS)}
_ASCII_TO_INT = {str(i): i for i in range(10)}
_ARABIC_INDIC_TO_INT = {d: i for i, d in enumerate(ARABIC_INDIC_DIGITS)}
_COMMON_MARKER_MISREADS = {
    "ક": 6,
}


def _normalize_marker_token_to_int(token: str) -> int | None:
    token = token.strip()
    if len(token) != 1:
        return None
    if token in _GUJ_TO_INT:
        return _GUJ_TO_INT[token]
    if token in _ASCII_TO_INT:
        return _ASCII_TO_INT[token]
    if token in _ARABIC_INDIC_TO_INT:
        return _ARABIC_INDIC_TO_INT[token]
    if token in _COMMON_MARKER_MISREADS:
        return _COMMON_MARKER_MISREADS[token]
    return None


def _repair_paragraph_marker_sequence(lines: List[str]) -> Tuple[List[str], List[Tuple[int, str, str]]]:
    """Repair out-of-sequence or non-numeric line-start paragraph markers.

    Returns: (new_lines, changes) where changes are (line_no, original, corrected).
    """
    marker_rows: List[Tuple[int, str, int | None]] = []
    for i, line in enumerate(lines):
        m = _PARA_MARKER_ANY_RE.match(line)
        if not m:
            continue
        token = m.group(1).strip()
        marker_rows.append((i, token, _normalize_marker_token_to_int(token)))

    if not marker_rows:
        return lines, []

    first_known = next((value for _, _, value in marker_rows if value is not None), None)
    expected = first_known if first_known is not None else 1

    new_lines = list(lines)
    changes: List[Tuple[int, str, str]] = []
    for line_no, _token, value in marker_rows:
        if value is None:
            target = expected
        elif abs(value - expected) <= 1:
            target = value
        else:
            target = expected

        if target < 1:
            target = 1
        if target > 9:
            target = 9

        original = new_lines[line_no]
        corrected = _PARA_MARKER_ANY_RE.sub(f"({_PARA_GUJ[str(target)][1]})", original, count=1)
        if corrected != original:
            changes.append((line_no, original, corrected))
            new_lines[line_no] = corrected
        expected = target + 1

    return new_lines, changes


# ---------------------------------------------------------------------------
# Line-level fixers
# ---------------------------------------------------------------------------

def _fix_spaced_dates(text: str) -> Tuple[str, bool]:
    def _replace(m: re.Match) -> str:
        return "".join(m.groups()).replace(" ", "")

    new_text, n = _SPACED_DATE_RE.subn(
        lambda m: f"{m.group(1)}{m.group(2)}-{m.group(3)}{m.group(4)}-{m.group(5)}{m.group(6)}{m.group(7)}{m.group(8)}",
        text,
    )
    return new_text, n > 0


def _fix_spaced_numbers(text: str) -> Tuple[str, bool]:
    new_text, n = _SPACED_4DIGIT_RE.subn(
        lambda m: "".join(m.groups()),
        text,
    )
    return new_text, n > 0


def _fix_reg_numbers(text: str) -> Tuple[str, bool]:
    """Remove spaces inside registration/note numbers like '3918 / 2025' → '3918/2025'."""
    new_text, n = _SPACED_REGNUMBER_RE.subn(
        lambda m: f"{m.group(1).replace(' ', '')}/{m.group(2)}",
        text,
    )
    return new_text, n > 0


def _fix_paragraph_markers(text: str, *, gujarati_context: bool = True) -> Tuple[str, bool]:
    """Convert ASCII digit paragraph markers to Gujarati only when in a Gujarati doc.

    Only fires on markers at line-start (e.g. legal clauses "(1) …", "(2) …")
    to avoid touching mid-sentence parentheticals.
    """
    if not gujarati_context:
        return text, False
    new_text, n = _PARA_MARKER_RE.subn(
        lambda m: m.group(0).replace(f"({m.group(1)})", _PARA_GUJ.get(m.group(1), m.group(0))),
        text,
    )
    return new_text, n > 0


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def apply_patterns(
    page_idx: int,
    lines: List[str],
    *,
    gujarati_context: bool = True,
) -> PatternResult:
    """
    Apply all pattern fixes to *lines* (one string per text line).
    Returns a PatternResult with corrected lines and a list of PatternFix records.
    """
    corrected: List[str] = []
    fixes: List[PatternFix] = []

    for line_no, raw_line in enumerate(lines):
        line = raw_line

        # 1. Character substitutions
        line, char_changes = _apply_char_substitutions(line)
        for bad, good in char_changes:
            fixes.append(PatternFix(line_no=line_no, original=raw_line, corrected=line,
                                    rule=f"char_substitution ({bad!r}→{good!r})"))

        # 2. Spaced-out dates
        new_line, changed = _fix_spaced_dates(line)
        if changed:
            fixes.append(PatternFix(line_no=line_no, original=line, corrected=new_line, rule="date_spacing"))
            line = new_line

        # 3. Spaced-out 4-digit numbers
        new_line, changed = _fix_spaced_numbers(line)
        if changed:
            fixes.append(PatternFix(line_no=line_no, original=line, corrected=new_line, rule="number_spacing"))
            line = new_line

        # 4. Reg / note number spacing
        new_line, changed = _fix_reg_numbers(line)
        if changed:
            fixes.append(PatternFix(line_no=line_no, original=line, corrected=new_line,
                                    rule="reg_number_spacing"))
            line = new_line

        # 5. Paragraph markers (only in Gujarati context)
        new_line, changed = _fix_paragraph_markers(line, gujarati_context=gujarati_context)
        if changed:
            fixes.append(PatternFix(line_no=line_no, original=line, corrected=new_line,
                                    rule="paragraph_marker"))
            line = new_line

        corrected.append(line)

    if gujarati_context:
        repaired_lines, seq_changes = _repair_paragraph_marker_sequence(corrected)
        corrected = repaired_lines
        for line_no, original, new_line in seq_changes:
            fixes.append(
                PatternFix(
                    line_no=line_no,
                    original=original,
                    corrected=new_line,
                    rule="paragraph_marker_sequence",
                )
            )

    return PatternResult(page_idx=page_idx, corrected_lines=corrected, fixes=fixes)
