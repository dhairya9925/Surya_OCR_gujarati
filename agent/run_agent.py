"""
run_agent.py — OCR Correction Agent CLI

Usage:
    # Fast path (no re-OCR, uses existing results.json):
    python -m agent.run_agent \\
        --input results/surya/Birva \\
        --output-dir results/surya/Birva_corrected \\
        --no-multicrop

    # Full multi-crop (3x OCR passes):
    python -m agent.run_agent \\
        --input path/to/document.pdf \\
        --output-dir results/corrected \\
        --threshold 0.70
"""
from __future__ import annotations

import sys
import json
import argparse
from collections import Counter
from statistics import mean
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Phase imports
# ---------------------------------------------------------------------------
from agent.phase1_ingest import (
    PageBundle, ingest_pdf, detect_script_from_existing
)
from agent.phase2_multicrop import (
    PageCandidates, get_predictors, run_multicrop,
    retry_with_wider_margins, load_existing_results,
)
from agent.phase3_scoring import (
    ScoringResult, score_all_pages, SCORE_THRESHOLD
)
from agent.phase4_patterns import apply_patterns, apply_document_consistency, PatternResult
from agent.phase5_repair import repair_page, RepairResult
from agent.phase6_output import write_outputs


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _print_banner():
    print("\n" + "=" * 60)
    print("  OCR Correction Agent — six-phase pipeline")
    print("=" * 60 + "\n")


def _build_page_bundles_from_dir(results_dir: Path) -> List[PageBundle]:
    """
    When running in --no-multicrop mode we still need PageBundle objects,
    but only image_96dpi is needed (for metadata).  We create dummy 1×1
    white images since the rasters won't be used for OCR.
    """
    from PIL import Image
    results_json = results_dir / "results.json"
    with open(results_json) as f:
        raw = json.load(f)
    name = next(iter(raw))
    n_pages = len(raw[name])
    dummy = Image.new("RGB", (1, 1), "white")
    return [
        PageBundle(
            page_idx=i,
            image_96dpi=dummy,
            image_300dpi=dummy,
            image_192dpi=dummy,
        )
        for i in range(n_pages)
    ]


def _lines_from_ocr_result(ocr_result) -> List[str]:
    return [tl.text for tl in ocr_result.text_lines]


def _compute_page_retry_pad(min_line_conf: float, attempt: int) -> int:
    """Compute retry padding based on confidence and retry attempt.

    Lower-confidence pages receive larger margins for the next OCR pass.
    """
    base = 30 * attempt
    if min_line_conf < 0.35:
        bonus = 30
    elif min_line_conf < 0.50:
        bonus = 20
    elif min_line_conf < 0.65:
        bonus = 10
    else:
        bonus = 0
    return min(120, base + bonus)


def _resolve_runtime_options(*, no_multicrop: bool, production: bool) -> dict:
    """Resolve runtime flags, applying production-safe defaults."""
    resolved_no_multicrop = no_multicrop
    notes: List[str] = []

    if production and no_multicrop:
        resolved_no_multicrop = False
        notes.append("Production mode ignored --no-multicrop to keep quality safeguards enabled.")

    return {
        "no_multicrop": resolved_no_multicrop,
        "notes": notes,
    }


def _write_run_summary(
    *,
    output_dir: Path,
    name: str,
    production: bool,
    primary_script: str,
    threshold: float,
    scoring_results: List[ScoringResult],
    pattern_results: List[PatternResult],
    repair_results: List[RepairResult],
    review_items: int,
    notes: List[str],
) -> str:
    """Write a compact run summary JSON for easy benchmarking and auditing."""
    page_scores = [r.winner_score for r in scoring_results]
    pages_below_threshold = sum(1 for score in page_scores if score < threshold)
    total_pattern_fixes = sum(len(p.fixes) for p in pattern_results)
    total_script_repairs = sum(len(r.repairs) for r in repair_results)

    pattern_rule_counts = Counter()
    for p in pattern_results:
        for fix in p.fixes:
            base_rule = fix.rule.split(" ", 1)[0]
            pattern_rule_counts[base_rule] += 1

    script_repair_counts = Counter()
    for r in repair_results:
        for rep in r.repairs:
            script_repair_counts[f"{rep.script_detected}:{rep.method}"] += 1

    summary = {
        "document": name,
        "production_mode": production,
        "primary_script": primary_script,
        "pages_processed": len(scoring_results),
        "avg_winner_score": round(mean(page_scores), 4) if page_scores else 0.0,
        "pages_below_threshold": pages_below_threshold,
        "threshold": threshold,
        "pattern_fixes": total_pattern_fixes,
        "pattern_fix_categories": dict(sorted(pattern_rule_counts.items())),
        "script_repairs": total_script_repairs,
        "script_repair_categories": dict(sorted(script_repair_counts.items())),
        "review_items": review_items,
        "notes": notes,
    }

    summary_path = output_dir / f"{name}_run_summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return str(summary_path)


# ---------------------------------------------------------------------------
# Main pipeline
# ---------------------------------------------------------------------------

def run(
    input_path: str,
    output_dir: str,
    *,
    no_multicrop: bool = False,
    threshold: float = SCORE_THRESHOLD,
    max_retries: int = 2,
    verbose: bool = True,
    production: bool = False,
    write_summary: bool = False,
) -> dict:
    input_path = Path(input_path)
    output_dir = Path(output_dir)

    _print_banner()

    # ------------------------------------------------------------------
    # Determine name (used in output file names)
    # ------------------------------------------------------------------
    if input_path.is_file():
        name = input_path.stem
    else:
        name = input_path.name

    resolved = _resolve_runtime_options(no_multicrop=no_multicrop, production=production)
    no_multicrop = resolved["no_multicrop"]
    for note in resolved["notes"]:
        print(f"  Note: {note}")

    # ------------------------------------------------------------------
    # Phase 1 — Ingest
    # ------------------------------------------------------------------
    print("Phase 1 — Ingest")
    pages: List[PageBundle] = []
    primary_script = "gujarati"

    if input_path.is_file() and input_path.suffix.lower() == ".pdf":
        pages = ingest_pdf(input_path, verbose=verbose)
        print(f"  Rasterised {len(pages)} page(s) from PDF.")
    elif input_path.is_dir():
        primary_script = detect_script_from_existing(input_path)
        pages = _build_page_bundles_from_dir(input_path)
        print(f"  Loaded {len(pages)} page(s) from results directory.")
    else:
        print(f"ERROR: input must be a PDF file or a results directory. Got: {input_path}")
        sys.exit(1)

    print(f"  Primary script detected: {primary_script}\n")

    # ------------------------------------------------------------------
    # Phase 2 — Multi-crop extraction (or fast path)
    # ------------------------------------------------------------------
    print("Phase 2 — Multi-crop Extraction")
    page_candidates: List[PageCandidates] = []

    if no_multicrop:
        results_json = (input_path if input_path.is_dir() else input_path.parent) / "results.json"
        if not results_json.exists():
            print(f"ERROR: results.json not found at {results_json}. Cannot use --no-multicrop.")
            sys.exit(1)
        page_candidates = load_existing_results(str(results_json), pages)
        print(f"  Loaded existing results from {results_json} (no OCR re-run).\n")
    else:
        predictors = get_predictors()
        page_candidates = run_multicrop(pages, predictors=predictors, verbose=verbose)
        print()

    # ------------------------------------------------------------------
    # Phase 3 — Confidence scoring + retry loop
    # ------------------------------------------------------------------
    print("Phase 3 — Confidence Scoring")
    scoring_results: List[ScoringResult] = score_all_pages(
        page_candidates, verbose=verbose
    )

    # Retry loop for pages below threshold
    if not no_multicrop:
        retry_pages_idx = [r.page_idx for r in scoring_results if r.needs_retry]
        if retry_pages_idx:
            print(f"\n  ⚠️  {len(retry_pages_idx)} page(s) below threshold — running retry loop …")
            predictors = get_predictors()
            for attempt in range(1, max_retries + 1):
                retry_page_bundles = [pages[i] for i in retry_pages_idx]
                per_page_extra_pad = {}
                for page_idx in retry_pages_idx:
                    winner = next(r for r in scoring_results if r.page_idx == page_idx).winner
                    line_confidences = [getattr(tl, "confidence", 1.0) for tl in winner.ocr_result.text_lines]
                    min_line_conf = min(line_confidences) if line_confidences else 1.0
                    per_page_extra_pad[page_idx] = _compute_page_retry_pad(min_line_conf, attempt)

                retry_candidates = retry_with_wider_margins(
                    retry_page_bundles,
                    extra_pad=30 * attempt,
                    per_page_extra_pad=per_page_extra_pad,
                    predictors=predictors, verbose=verbose
                )
                # Merge retry candidates into existing page_candidates
                retry_map = {rc.page_idx: rc for rc in retry_candidates}
                for i, pc in enumerate(page_candidates):
                    if pc.page_idx in retry_map:
                        page_candidates[i].candidates.extend(
                            retry_map[pc.page_idx].candidates
                        )
                # Re-score
                scoring_results = score_all_pages(page_candidates, verbose=False)
                retry_pages_idx = [r.page_idx for r in scoring_results if r.needs_retry]
                if not retry_pages_idx:
                    print(f"  ✓  All pages above threshold after attempt {attempt}.")
                    break
                if attempt == max_retries:
                    print(f"  Max retries reached. {len(retry_pages_idx)} page(s) "
                          f"still below threshold — added to review queue.")
    print()

    # ------------------------------------------------------------------
    # Phase 4 — Pattern validation
    # ------------------------------------------------------------------
    print("Phase 4 — Pattern Validation")
    pattern_results: List[PatternResult] = []
    for scoring in scoring_results:
        lines = _lines_from_ocr_result(scoring.winner.ocr_result)
        pr = apply_patterns(
            scoring.page_idx, lines, gujarati_context=(primary_script == "gujarati")
        )
        pattern_results.append(pr)
        if pr.fixes and verbose:
            print(f"  Page {scoring.page_idx + 1}: {len(pr.fixes)} pattern fix(es)")
    pattern_results = apply_document_consistency(pattern_results)
    if not any(pr.fixes for pr in pattern_results):
        print("  No pattern fixes needed.")
    print()

    # ------------------------------------------------------------------
    # Phase 5 — Script repair
    # ------------------------------------------------------------------
    print("Phase 5 — Script Repair")
    repair_results: List[RepairResult] = []

    # Build page-image map (available if we did a full ingest from PDF)
    page_image_map = {}
    winner_map = {}
    line_conf_map = {}
    if not no_multicrop and pages and pages[0].image_300dpi.size != (1, 1):
        for p in pages:
            page_image_map[p.page_idx] = p.image_300dpi
        for sr in scoring_results:
            winner_map[sr.page_idx] = sr.winner.ocr_result
            line_conf_map[sr.page_idx] = [
                float(getattr(tl, "confidence", 0.0))
                for tl in sr.winner.ocr_result.text_lines
            ]

    predictors_for_repair = None
    if page_image_map and not no_multicrop:
        predictors_for_repair = get_predictors()

    for pr in pattern_results:
        rr = repair_page(
            pr.page_idx,
            pr.corrected_lines,
            page_image_300=page_image_map.get(pr.page_idx),
            winner_ocr_result=winner_map.get(pr.page_idx),
            predictors=predictors_for_repair,
            line_confidences=line_conf_map.get(pr.page_idx),
            verbose=verbose,
        )
        repair_results.append(rr)
        if rr.repairs and verbose:
            print(f"  Page {pr.page_idx + 1}: {len(rr.repairs)} script repair(s)")

    if not any(rr.repairs for rr in repair_results):
        print("  No script repairs needed.")
    print()

    # ------------------------------------------------------------------
    # Phase 6 — Structured output
    # ------------------------------------------------------------------
    print("Phase 6 — Writing Output")
    output_info = write_outputs(
        name=name,
        output_dir=output_dir,
        scoring_results=scoring_results,
        pattern_results=pattern_results,
        repair_results=repair_results,
    )

    print(f"\n  ✓ Corrected markdown : {output_info['corrected_md']}")
    print(f"  ✓ Diff report        : {output_info['diff_md']}")
    print(f"  ✓ Review queue       : {output_info['review_queue']} "
          f"({output_info['review_items']} item(s))")

    if write_summary or production:
        summary_path = _write_run_summary(
            output_dir=output_dir,
            name=name,
            production=production,
            primary_script=primary_script,
            threshold=threshold,
            scoring_results=scoring_results,
            pattern_results=pattern_results,
            repair_results=repair_results,
            review_items=output_info["review_items"],
            notes=resolved["notes"],
        )
        output_info["summary_json"] = summary_path
        print(f"  ✓ Run summary        : {summary_path}")

    print("\nDone.\n")

    return output_info


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="OCR Correction Agent — six-phase Gujarati OCR post-processor",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument(
        "--input", "-i", required=True,
        help="Path to input PDF or to a directory containing results.json + _extracted.md",
    )
    parser.add_argument(
        "--output-dir", "-o", required=True,
        help="Directory where corrected output files will be written",
    )
    parser.add_argument(
        "--no-multicrop", action="store_true",
        help="Skip Phase-2 OCR re-runs; use existing results.json as-is (fast path)",
    )
    parser.add_argument(
        "--threshold", type=float, default=SCORE_THRESHOLD,
        help=f"Confidence gate for the retry loop (default: {SCORE_THRESHOLD})",
    )
    parser.add_argument(
        "--max-retries", type=int, default=2,
        help="Maximum crop-widening retries before escalating to review queue",
    )
    parser.add_argument(
        "--quiet", "-q", action="store_true",
        help="Suppress per-page verbose output",
    )
    parser.add_argument(
        "--production", action="store_true",
        help="Enable production-safe defaults and emit run summary JSON.",
    )
    parser.add_argument(
        "--write-summary", action="store_true",
        help="Write a run-summary JSON file with quality metrics.",
    )

    args = parser.parse_args()

    run(
        input_path=args.input,
        output_dir=args.output_dir,
        no_multicrop=args.no_multicrop,
        threshold=args.threshold,
        max_retries=args.max_retries,
        verbose=not args.quiet,
        production=args.production,
        write_summary=args.write_summary,
    )


if __name__ == "__main__":
    main()
