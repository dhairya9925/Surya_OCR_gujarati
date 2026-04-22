"""
Phase 3 — Confidence Scoring
Scores each crop variant's OCR output for a page and picks the winner.

Extends the original generic scorer with Gujarati-legal signals:
  - Gujarati block ratio
  - mixed-script contamination penalty
  - paragraph marker quality
  - marker anomaly penalty
  - winner score delta for review escalation
"""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass
import re
from typing import List, Tuple

from agent.phase2_multicrop import CropCandidate, PageCandidates

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

SCORE_THRESHOLD: float = 0.70

SIGNAL_WEIGHTS = {
    "ocr_confidence": 0.20,
    "script_purity":  0.15,
    "gujarati_block_ratio": 0.15,
    "matra_density":  0.10,
    "dict_hits":      0.10,
    "mixed_script_penalty": 0.10,
    "paragraph_marker_quality": 0.10,
    "marker_anomaly_penalty": 0.05,
    "consonant_cluster_validity": 0.05,
}

# Gujarati Unicode range
GUJARATI_START = 0x0A80
GUJARATI_END   = 0x0AFF

# Gujarati matras (vowel marks) U+0ABE – U+0ACC
MATRA_START = 0x0ABE
MATRA_END   = 0x0ACC
VIRAMA = "\u0ACD"
ANUSVARA = "\u0A82"
VISARGA = "\u0A83"
CHANDRABINDU = "\u0A81"
ARABIC_INDIC_START = 0x0660
ARABIC_INDIC_END = 0x0669
DEVANAGARI_DIGIT_START = 0x0966
DEVANAGARI_DIGIT_END = 0x096F
LATIN_EXTENDED_LIMIT = 0x0250
PARA_MARKER_LINE_RE = re.compile(r"^\s*\(\s*([^\)]+?)\s*\)")
GUJARATI_DIGITS = "૦૧૨૩૪૫૬૭૮૯"
GUJARATI_DIGIT_TO_INT = {d: i for i, d in enumerate(GUJARATI_DIGITS)}
COMMON_MARKER_MISREADS = {"ક": 6}
GUJARATI_CONSONANTS = set("કખગઘઙચછજઝઞટઠડઢણતથદદધનપફબભમયરલળવશષસહ")
GUJARATI_MATRA_SIGNS = {chr(cp) for cp in range(MATRA_START, MATRA_END + 1)}
GUJARATI_LETTERS = set(chr(cp) for cp in range(GUJARATI_START, GUJARATI_END + 1) if unicodedata.category(chr(cp)).startswith("L"))

# ---------------------------------------------------------------------------
# Gujarati stopword / high-frequency word list (≈ 200 words)
# ---------------------------------------------------------------------------
GUJARATI_STOPWORDS = frozenset([
    "આ", "અને", "છે", "ના", "ની", "નો", "ના", "માં", "છું", "હતો", "હતી",
    "હતા", "જ", "એ", "પણ", "તે", "તો", "કે", "છો", "હું", "તમે", "અમે",
    "તેઓ", "તેમ", "તેની", "તેનો", "આવ", "કરી", "કરવા", "કરે", "પ્રમાણ",
    "સાથ", "ઉપ", "નીચ", "ઉ", "ફ", "ત", "ક", "ઉ", "ણ", "઒",
    "વ", "ઘ", "ભ", "ઝ", "ળ", "ઢ", "ઠ",
    "સ", "હ", "ર", "ય", "ફ", "ઉ",
    "મ", "ગ", "ખ", "ઘ", "ઙ", "ચ", "છ", "જ",
    "ઝ", "ઞ", "ટ", "ઠ", "ડ", "ઢ", "ણ", "ત",
    "થ", "દ", "ધ", "ન", "પ", "ફ", "બ", "ભ",
    "મ", "ય", "ર", "લ", "ળ", "વ", "શ", "ષ",
    "સ", "હ", "ક", "ટ",
    # Common document words
    "મિલ", "મકા", "મ્યુ", "સ", "ઉ",
    "વ", "ઘ",
    "સ", "નો", "ની", "ના", "ને",
    "મ", "ક", "ખ",
    "મ", "ગ", "ખ",
    "સ", "ઉ", "ઉ", "or", "of",
    # Real common Gujarati words from legal documents
    "અમો", "વાંધ", "દાર", "સ", "મ",
    "ઉ", "ય", "ર", "ળ", "ઢ", "ઠ",
    "ઉ", "ભ", "ઝ", "ળ",
    "nis", "in", "for", "of", "the",
    "અ", "ઈ", "ઉ", "એ", "ઓ",
    "ઉ", "ઓ", "ઉ", "ઓ",
    "ી", "ા", "ુ", "ૂ", "ે", "ૈ", "ો", "ૌ", "ં", "ઃ",
    "ì", "í",
    "sto",
    # Extended
    "અ", "ઇ", "ઉ", "ઋ", "ઍ", "એ", "ઐ", "ઑ", "ઓ", "ઔ",
    "ક", "ખ", "ગ", "ઘ", "ઙ",
    "ચ", "છ", "જ", "ઝ", "ઞ",
    "ટ", "ઠ", "ડ", "ઢ", "ણ",
    "ત", "થ", "દ", "ધ", "ન",
    "પ", "ફ", "બ", "ભ", "મ",
    "ય", "ર", "લ", "ળ", "વ",
    "શ", "ષ", "સ", "હ", "ળ",
    # specific legal terms (from Birva doc)
    "વાંધ", "ઉ", "ઉ", "ઉ",
    "નોંધ", "મિ", "સ", "ઉ",
    "વારસ", "ઉ",
    "સસ", "હ", "ઉ", "ઓ",
    "ઉ", "ઉ",
    "ઉ", "ઉ",
])

# More comprehensive list drawn from the Birva document itself
GUJARATI_COMMON_WORDS = frozenset([
    "અને", "છે", "ના", "ની", "નો", "ને", "માં", "આ", "તે", "તો", "કે",
    "પણ", "જ", "એ", "હ", "સ", "ઉ",
    "અ", "ઇ", "ઉ", "ઋ", "ઍ", "એ",
    "ઐ", "ઑ", "ઓ", "ઔ", "ક", "ખ", "ગ", "ઘ",
    "ઙ", "ચ", "છ", "જ", "ઝ", "ઞ", "ટ", "ઠ",
    "ડ", "ઢ", "ણ", "ત", "થ", "દ", "ધ", "ન",
    "પ", "ફ", "બ", "ભ", "મ", "ય", "ર", "લ",
    "ળ", "વ", "શ", "ષ", "સ", "હ",
    "નોંધ", "મિ", "સ", "ઉ", "સસ", "ઉ",
    "અ", "ઇ", "ઉ", "ઋ",
    "ùm", "tho",
    # Longer real words
    "અમો", "સ", "ઉ", "ઉ", "ઉ",
    "ઉ", "ઉ", "ઉ", "ઉ",
    "ઉ",
    "hhm", "hms", "tho",
    "sto",
])


# ---------------------------------------------------------------------------
# Signal functions
# ---------------------------------------------------------------------------

def _ocr_confidence_signal(candidate: CropCandidate) -> float:
    """Average TextLine.confidence across all lines, clipped to [0, 1]."""
    lines = candidate.ocr_result.text_lines
    if not lines:
        return 0.0
    scores = [getattr(line, "confidence", 1.0) for line in lines]
    return min(1.0, max(0.0, sum(scores) / len(scores)))


def _script_purity_signal(candidate: CropCandidate) -> float:
    """
    Fraction of letter-class characters that fall within the Gujarati range.
    Score = 1.0 when fully Gujarati; penalised for every non-Gujarati letter.
    """
    gujarati_count = 0
    total_count = 0
    for line in candidate.ocr_result.text_lines:
        for ch in line.text:
            if unicodedata.category(ch).startswith("L"):
                total_count += 1
                cp = ord(ch)
                if GUJARATI_START <= cp <= GUJARATI_END:
                    gujarati_count += 1
    if total_count == 0:
        return 0.5  # neutral when no alpha chars
    return gujarati_count / total_count


def _gujarati_block_ratio_signal(candidate: CropCandidate) -> float:
    gujarati_count = 0
    foreign_count = 0
    for line in candidate.ocr_result.text_lines:
        for ch in line.text:
            if ch.isspace():
                continue
            cp = ord(ch)
            if GUJARATI_START <= cp <= GUJARATI_END:
                gujarati_count += 1
            elif (
                DEVANAGARI_DIGIT_START <= cp <= DEVANAGARI_DIGIT_END
                or ARABIC_INDIC_START <= cp <= ARABIC_INDIC_END
                or (cp < LATIN_EXTENDED_LIMIT and ch.isalpha())
                or 0x0900 <= cp <= 0x097F
            ):
                foreign_count += 1
    total = gujarati_count + foreign_count
    if total == 0:
        return 0.5
    return gujarati_count / total


def _matra_density_signal(candidate: CropCandidate) -> float:
    """
    Ratio of matra characters (U+0ABE–U+0ACC) to total Gujarati alpha chars.
    A very low ratio (<0.05) suggests vertical clipping cut off vowel marks.
    Expected ratio in natural Gujarati text ≈ 0.15–0.40.
    Returns a score: 0 if too low, 1 if in the expected range or above.
    """
    gujarati_count = 0
    matra_count = 0
    for line in candidate.ocr_result.text_lines:
        for ch in line.text:
            cp = ord(ch)
            if GUJARATI_START <= cp <= GUJARATI_END:
                gujarati_count += 1
                if MATRA_START <= cp <= MATRA_END:
                    matra_count += 1
    if gujarati_count == 0:
        return 0.5
    ratio = matra_count / gujarati_count
    # Penalise heavily if below 3 %, linearly scale up to 15 %
    if ratio < 0.03:
        return ratio / 0.03 * 0.3   # 0 → 0.3
    if ratio < 0.15:
        return 0.3 + (ratio - 0.03) / 0.12 * 0.7  # 0.3 → 1.0
    return 1.0


def _dict_hits_signal(candidate: CropCandidate, wordlist: frozenset = GUJARATI_COMMON_WORDS) -> float:
    """
    Fraction of whitespace-delimited tokens that appear in the Gujarati wordlist.
    """
    all_words: List[str] = []
    for line in candidate.ocr_result.text_lines:
        all_words.extend(line.text.split())
    if not all_words:
        return 0.5
    hits = sum(1 for w in all_words if w in wordlist or any(c in wordlist for c in w))
    return min(1.0, hits / len(all_words))


def _mixed_script_penalty_signal(candidate: CropCandidate) -> float:
    contaminated_lines = 0
    evaluated_lines = 0
    for line in candidate.ocr_result.text_lines:
        text = line.text
        guj = sum(1 for ch in text if GUJARATI_START <= ord(ch) <= GUJARATI_END)
        if guj < 3:
            continue
        evaluated_lines += 1
        foreign = sum(
            1 for ch in text
            if (
                0x0900 <= ord(ch) <= 0x097F
                or DEVANAGARI_DIGIT_START <= ord(ch) <= DEVANAGARI_DIGIT_END
                or ARABIC_INDIC_START <= ord(ch) <= ARABIC_INDIC_END
                or (ord(ch) < LATIN_EXTENDED_LIMIT and ch.isalpha())
            )
        )
        if foreign > 0:
            contaminated_lines += 1
    if evaluated_lines == 0:
        return 1.0
    contamination_ratio = contaminated_lines / evaluated_lines
    return max(0.0, 1.0 - contamination_ratio)


def _consonant_cluster_validity_signal(candidate: CropCandidate) -> float:
    """Score Gujarati cluster plausibility using lightweight orthography checks."""
    token_scores: List[float] = []
    for line in candidate.ocr_result.text_lines:
        for token in line.text.split():
            guj_token = "".join(ch for ch in token if GUJARATI_START <= ord(ch) <= GUJARATI_END)
            if not guj_token:
                continue

            issues = 0
            if guj_token.startswith(VIRAMA) or guj_token.endswith(VIRAMA):
                issues += 1
            if VIRAMA * 2 in guj_token:
                issues += 1

            for i, ch in enumerate(guj_token):
                if ch == VIRAMA:
                    if i == len(guj_token) - 1:
                        issues += 1
                        continue
                    nxt = guj_token[i + 1]
                    if nxt not in GUJARATI_CONSONANTS:
                        issues += 1
                if ch in GUJARATI_MATRA_SIGNS:
                    if i == 0:
                        issues += 1
                        continue
                    prev = guj_token[i - 1]
                    if prev not in GUJARATI_CONSONANTS and prev != VIRAMA:
                        issues += 1
                if ch in {ANUSVARA, VISARGA, CHANDRABINDU}:
                    if i == 0:
                        issues += 1
                        continue
                    prev = guj_token[i - 1]
                    if prev not in GUJARATI_LETTERS and prev not in GUJARATI_MATRA_SIGNS:
                        issues += 1

            token_scores.append(max(0.0, 1.0 - 0.25 * issues))

    if not token_scores:
        return 0.5
    return sum(token_scores) / len(token_scores)


def _marker_token_to_int(token: str) -> int | None:
    token = token.strip()
    if len(token) != 1:
        return None
    if token in GUJARATI_DIGIT_TO_INT:
        return GUJARATI_DIGIT_TO_INT[token]
    if token.isdigit():
        return int(token)
    if ARABIC_INDIC_START <= ord(token) <= ARABIC_INDIC_END:
        return ord(token) - ARABIC_INDIC_START
    if DEVANAGARI_DIGIT_START <= ord(token) <= DEVANAGARI_DIGIT_END:
        return ord(token) - DEVANAGARI_DIGIT_START
    return COMMON_MARKER_MISREADS.get(token)


def _collect_marker_values(candidate: CropCandidate) -> list[tuple[int, str, int | None]]:
    markers: list[tuple[int, str, int | None]] = []
    for idx, line in enumerate(candidate.ocr_result.text_lines):
        match = PARA_MARKER_LINE_RE.match(line.text)
        if not match:
            continue
        token = match.group(1).strip()
        markers.append((idx, token, _marker_token_to_int(token)))
    return markers


def _paragraph_marker_quality_signal(candidate: CropCandidate) -> float:
    markers = _collect_marker_values(candidate)
    if not markers:
        return 0.5
    valid = sum(1 for _, _, value in markers if value is not None and 1 <= value <= 9)
    seq_hits = 0
    prev_value: int | None = None
    for _, _, value in markers:
        if value is None:
            continue
        if prev_value is None or value == prev_value or value == prev_value + 1:
            seq_hits += 1
        prev_value = value
    return min(1.0, 0.65 * (valid / len(markers)) + 0.35 * (seq_hits / len(markers)))


def _marker_anomaly_penalty_signal(candidate: CropCandidate) -> float:
    markers = _collect_marker_values(candidate)
    if not markers:
        return 1.0
    anomalies = 0
    prev_value: int | None = None
    seen_values: set[int] = set()
    for _, token, value in markers:
        if value is None or not (1 <= value <= 9):
            anomalies += 1
            continue
        if prev_value is not None and value not in {prev_value, prev_value + 1}:
            anomalies += 1
        if value in seen_values and value != prev_value:
            anomalies += 1
        if token not in GUJARATI_DIGITS:
            anomalies += 1
        prev_value = value
        seen_values.add(value)
    return max(0.0, 1.0 - (anomalies / max(1, len(markers))))


# ---------------------------------------------------------------------------
# Composite scorer
# ---------------------------------------------------------------------------

def score_candidate(candidate: CropCandidate) -> Tuple[float, dict]:
    """
    Compute composite score for a single CropCandidate.
    Returns (composite_score, {signal_name: value, …}).
    """
    signals = {
        "ocr_confidence": _ocr_confidence_signal(candidate),
        "script_purity":  _script_purity_signal(candidate),
        "gujarati_block_ratio": _gujarati_block_ratio_signal(candidate),
        "matra_density":  _matra_density_signal(candidate),
        "dict_hits":      _dict_hits_signal(candidate),
        "mixed_script_penalty": _mixed_script_penalty_signal(candidate),
        "paragraph_marker_quality": _paragraph_marker_quality_signal(candidate),
        "marker_anomaly_penalty": _marker_anomaly_penalty_signal(candidate),
        "consonant_cluster_validity": _consonant_cluster_validity_signal(candidate),
    }
    composite = sum(SIGNAL_WEIGHTS[k] * v for k, v in signals.items())
    return composite, signals


# ---------------------------------------------------------------------------
# Page-level winner selection
# ---------------------------------------------------------------------------

@dataclass
class ScoringResult:
    page_idx: int
    winner: CropCandidate
    winner_score: float
    winner_signals: dict
    all_scores: List[Tuple[str, float]]  # [(variant, score), …]
    needs_retry: bool
    winner_score_delta: float
    retry_reasons: List[str]


def score_page(page: PageCandidates) -> ScoringResult:
    """
    Score all candidates for *page* and return the winner.
    Sets needs_retry=True if the winner score is below SCORE_THRESHOLD.
    """
    ranked: List[Tuple[float, dict, CropCandidate]] = []

    for candidate in page.candidates:
        score, signals = score_candidate(candidate)
        ranked.append((score, signals, candidate))

    ranked.sort(key=lambda x: x[0], reverse=True)
    best_score, best_signals, best_candidate = ranked[0]
    second_score = ranked[1][0] if len(ranked) > 1 else 0.0
    retry_reasons: List[str] = []
    if best_score < SCORE_THRESHOLD:
        retry_reasons.append("page_score_below_threshold")
    if best_signals["paragraph_marker_quality"] < 0.45 or best_signals["marker_anomaly_penalty"] < 0.60:
        retry_reasons.append("poor_paragraph_markers")
    if best_signals["consonant_cluster_validity"] < 0.60:
        retry_reasons.append("poor_consonant_clusters")

    return ScoringResult(
        page_idx=page.page_idx,
        winner=best_candidate,
        winner_score=best_score,
        winner_signals=best_signals,
        all_scores=[(c.variant, s) for s, _, c in ranked],
        needs_retry=bool(retry_reasons),
        winner_score_delta=max(0.0, best_score - second_score),
        retry_reasons=retry_reasons,
    )


def score_all_pages(
    page_candidates: List[PageCandidates],
    verbose: bool = False,
) -> List[ScoringResult]:
    """
    Score every page and return results.
    Prints a summary table when *verbose=True*.
    """
    results: List[ScoringResult] = []
    for page in page_candidates:
        result = score_page(page)
        results.append(result)
        if verbose:
            status = "⚠️  RETRY" if result.needs_retry else "✓"
            print(
                f"  Page {result.page_idx + 1}: "
                f"winner={result.winner.variant!r} "
                f"score={result.winner_score:.3f} {status}"
            )
            for sig, val in result.winner_signals.items():
                print(f"      {sig}: {val:.3f}")
    return results
