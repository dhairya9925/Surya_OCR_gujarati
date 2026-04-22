"""
Phase 6 — Structured Output
Writes three output files to the result directory:

  1. {name}_corrected.md    — Full corrected Gujarati markdown
  2. {name}_diff.md         — Per-block diff report showing every change
  3. {name}_review_queue.json — Low-confidence lines for human review
"""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import List, Optional

from agent.phase3_scoring import ScoringResult
from agent.phase4_patterns import PatternResult
from agent.phase5_repair import RepairResult

# ---------------------------------------------------------------------------
# Thresholds
# ---------------------------------------------------------------------------

REVIEW_CONFIDENCE_THRESHOLD: float = 0.70
HIGH_RISK_PATTERN_RULE_PREFIXES = (
    "known_token_fix",
    "paragraph_sequence_duplicate",
    "babat_label_reorder",
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _page_header(page_idx: int) -> str:
    return f"\n\n--- Page {page_idx + 1} ---\n\n"


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def write_outputs(
    name: str,
    output_dir: str | Path,
    scoring_results: List[ScoringResult],
    pattern_results: List[PatternResult],
    repair_results: List[RepairResult],
    *,
    review_threshold: float = REVIEW_CONFIDENCE_THRESHOLD,
) -> dict:
    """
    Write all three output files.

    Returns a dict with the paths of the files written.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    corrected_md_path  = output_dir / f"{name}_corrected.md"
    diff_md_path       = output_dir / f"{name}_diff.md"
    review_json_path   = output_dir / f"{name}_review_queue.json"

    # Index results by page
    score_by_page  = {r.page_idx: r for r in scoring_results}
    pattern_by_page = {r.page_idx: r for r in pattern_results}
    repair_by_page  = {r.page_idx: r for r in repair_results}

    corrected_md_parts: List[str] = []
    diff_md_parts: List[str] = ["# OCR Correction Diff Report\n\n"]
    review_queue: List[dict] = []

    page_indices = sorted(score_by_page.keys())

    for page_idx in page_indices:
        scoring  = score_by_page.get(page_idx)
        patterns = pattern_by_page.get(page_idx)
        repairs  = repair_by_page.get(page_idx)

        final_lines: List[str] = []
        if repairs is not None:
            final_lines = repairs.repaired_lines
        elif patterns is not None:
            final_lines = patterns.corrected_lines
        elif scoring is not None:
            final_lines = [line.text for line in scoring.winner.ocr_result.text_lines]

        # ------------------------------------------------------------------
        # Corrected markdown
        # ------------------------------------------------------------------
        corrected_md_parts.append(_page_header(page_idx))
        corrected_md_parts.extend(line + "\n" for line in final_lines)

        # ------------------------------------------------------------------
        # Diff report
        # ------------------------------------------------------------------
        diff_md_parts.append(f"## Page {page_idx + 1}\n\n")

        if scoring is not None:
            diff_md_parts.append(
                f"**Winner crop:** `{scoring.winner.variant}` | "
                f"**Score:** {scoring.winner_score:.3f}\n\n"
            )
            diff_md_parts.append("| Signal | Value |\n|--------|-------|\n")
            for sig, val in scoring.winner_signals.items():
                diff_md_parts.append(f"| {sig} | {val:.3f} |\n")
            diff_md_parts.append("\n")

        if patterns is not None and patterns.fixes:
            diff_md_parts.append("### Pattern Fixes\n\n")
            diff_md_parts.append("| Line | Rule | Original | Corrected |\n")
            diff_md_parts.append("|------|------|----------|-----------|\n")
            for fix in patterns.fixes:
                orig = fix.original[:60].replace("|", "\\|")
                corr = fix.corrected[:60].replace("|", "\\|")
                diff_md_parts.append(
                    f"| {fix.line_no + 1} | `{fix.rule}` | {orig} | {corr} |\n"
                )
            diff_md_parts.append("\n")

        if repairs is not None and repairs.repairs:
            diff_md_parts.append("### Script Repairs\n\n")
            diff_md_parts.append("| Line | Script | Method | Original | Repaired |\n")
            diff_md_parts.append("|------|--------|--------|----------|---------|\n")
            for rep in repairs.repairs:
                orig = rep.original[:50].replace("|", "\\|")
                repl = rep.repaired[:50].replace("|", "\\|")
                diff_md_parts.append(
                    f"| {rep.line_no + 1} | `{rep.script_detected}` | "
                    f"`{rep.method}` | {orig} | {repl} |\n"
                )
            diff_md_parts.append("\n")

        # ------------------------------------------------------------------
        # Review queue
        # ------------------------------------------------------------------
        if scoring is not None and scoring.winner_score < review_threshold:
            review_queue.append({
                "page": page_idx + 1,
                "score": round(scoring.winner_score, 4),
                "signals": {k: round(v, 4) for k, v in scoring.winner_signals.items()},
                "variant": scoring.winner.variant,
                "reason": "page_score_below_threshold",
            })

        # Also queue individual lines with very low OCR confidence
        if scoring is not None:
            for line_no, tl in enumerate(scoring.winner.ocr_result.text_lines):
                conf = getattr(tl, "confidence", 1.0)
                if conf < 0.5:
                    review_queue.append({
                        "page": page_idx + 1,
                        "line": line_no + 1,
                        "text": tl.text[:80],
                        "confidence": round(conf, 4),
                        "reason": "low_line_confidence",
                    })

        # Queue high-risk deterministic fixes for quick human verification.
        if patterns is not None and patterns.fixes:
            for fix in patterns.fixes:
                if fix.rule.startswith(HIGH_RISK_PATTERN_RULE_PREFIXES):
                    review_queue.append({
                        "page": page_idx + 1,
                        "line": fix.line_no + 1,
                        "original": fix.original[:120],
                        "corrected": fix.corrected[:120],
                        "rule": fix.rule,
                        "reason": "high_risk_pattern_fix",
                    })

        # Queue repaired script-mixed lines for verification.
        if repairs is not None and repairs.repairs:
            for rep in repairs.repairs:
                if rep.script_detected in ("devanagari", "mixed"):
                    review_queue.append({
                        "page": page_idx + 1,
                        "line": rep.line_no + 1,
                        "original": rep.original[:120],
                        "repaired": rep.repaired[:120],
                        "method": rep.method,
                        "reason": "script_repair_verification",
                    })

    # ------------------------------------------------------------------
    # Write files
    # ------------------------------------------------------------------
    corrected_md_path.write_text(
        "".join(corrected_md_parts).strip() + "\n", encoding="utf-8"
    )

    diff_md_path.write_text(
        "".join(diff_md_parts), encoding="utf-8"
    )

    review_json_path.write_text(
        json.dumps(review_queue, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    return {
        "corrected_md": str(corrected_md_path),
        "diff_md":      str(diff_md_path),
        "review_queue": str(review_json_path),
        "review_items": len(review_queue),
    }
