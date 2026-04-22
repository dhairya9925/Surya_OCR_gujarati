# Gujarati OCR Execution Plan (Bardoli-focused)

Date: 2026-04-22
Target: Reduce recurring Gujarati OCR errors to <= 0.5 errors/page on Bardoli-like legal docs.
Mode: Accuracy-first, including a medium-term fine-tuning track.

## Why these errors persist

The repeated failures are systematic:

1. Legacy-font glyph ambiguity (Gujarati/Devanagari lookalikes).
2. Matra/virama corruption in noisy scans.
3. Numeral script mixing (Gujarati, Devanagari, Arabic-Indic).
4. Section-marker normalization and sequence drift.
5. Repeated legal-domain token corruption not covered by a small correction map.

## Phase 1 (in progress) — Deterministic hardening

Implemented now:

1. Expanded token correction map for Bardoli recurring errors.
2. Added Arabic-Indic digit conversion to Gujarati digits.
3. Added malformed marker normalization for line-start marker noise.
4. Added lightweight leaked HTML tag cleanup.
5. Added second pass of token correction after spacing/marker normalization.
6. Strengthened paragraph sequence normalization for duplicate markers.

Remaining in Phase 1:

1. Add guarded fixes for additional observed token families from review queue.
2. Add conservative normalization for mid-paragraph marker anomalies only when clear sequence context exists.
3. Re-run Bardoli end-to-end and collect before/after error deltas.

## Phase 2 — Script-aware repairs

1. Upgrade line-level script classification to word-level segmentation.
2. Add confidence-gated transliteration so near-correct Gujarati text is preserved.
3. Introduce a Gujarati consonant-cluster validity signal in scoring.

## Phase 3 — Domain consistency

1. Add legal lexicon and strict-threshold fuzzy correction.
2. Add document-level consistency locking for repeated names/terms.
3. Add section-order validators with safe-only auto-corrections.

## Phase 4 — Regression and quality gates

1. Add targeted regression tests for every stubborn Bardoli error family.
2. Add category-wise error reporting in benchmark output.
3. Fail quality gate if total errors rise or critical categories regress.

## Phase 5 — Fine-tuning track

1. Curate legacy-font Gujarati legal training data.
2. Fine-tune recognition model for retroflex/dental and matra retention.
3. Promote model only if it beats deterministic-only baseline on >=3 docs.

## Verification protocol

1. Compare Bardoli baseline vs current output (total and category-wise errors).
2. Run targeted unit tests for deterministic fixes and marker handling.
3. Inspect top review-queue lines for over-correction risk.
4. Track two consecutive weekly runs before claiming stability.

## Files to implement against

1. `agent/phase4_patterns.py`
2. `agent/phase5_repair.py`
3. `agent/phase3_scoring.py`
4. `agent/phase6_output.py`
5. `tests/test_agent.py`
6. `benchmark/recognition.py`
7. `benchmark/utils/scoring.py`
8. `benchmark/utils/verify_benchmark_scores.py`
