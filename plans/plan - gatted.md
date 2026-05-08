Status: User approved planning and requested implementation on 2026-04-22.
Requested execution target: save plan under plans/ and begin implementation.


## Plan: Gujarati OCR Error Reduction

Recurring Bardoli errors are systematic, not random rerun noise. The recommended approach is a two-track program: immediate deterministic hardening in existing correction stages plus a medium-term fine-tuning track for legacy-font glyph confusion. This plan targets <=0.5 errors/page on Bardoli-like legal docs with accuracy-first latency tradeoffs.

**Steps**
1. Phase 0: Baseline and taxonomy lock (depends on none)
   1.1 Freeze the current baseline outputs for Bardoli and two additional representative legal documents.
   1.2 Build a canonical error taxonomy sheet (glyph confusion, matra loss, script bleed, numbering/marker errors, token corruption, spacing artifacts).
   1.3 Add per-category counters in evaluation output so each run reports both total errors and category-wise error movement.

2. Phase 1: Deterministic hardening in existing pipeline (depends on 1, parallelizable inside phase)
   2.1 Expand token correction map with high-frequency legal-domain substitutions from benchmark diffs; start with the stubborn set from Bardoli (છળ૮કપથી, કબન્ને, સૃપ્રિમ, ટ્રકડા-family, marker anomalies).
   2.2 Add explicit Arabic-Indic to Gujarati numeral normalization to fix markers like (٤) to (૪).
   2.3 Add marker canonicalization rules for Gujarati legal sections to normalize malformed forms like ( ક ) and fix duplicate mid-paragraph marker progression.
   2.4 Add targeted regex repairs for known corruption templates (mixed-script token segments, misplaced virama/matra patterns, and intra-token spacing artifacts).
   2.5 Run deterministic rules in two passes with conflict guards so first-pass repairs can unlock second-pass fixes without over-correction.

3. Phase 2: Script-aware repair upgrades (depends on 2)
   3.1 Move script detection from line-only to word-level segments to avoid over-repairing mostly-correct Gujarati lines.
   3.2 Add confidence-weighted transliteration/replacement gates so low-confidence Devanagari-like fragments are repaired while high-confidence Gujarati is preserved.
   3.3 Add a Gujarati consonant-cluster validity signal in scoring to better rank multicrop candidates when outputs differ on subtle glyphs.

4. Phase 3: Domain consistency and structure checks (parallel with 3 where possible)
   4.1 Build a legal lexicon (seed 1,500+ terms; proper nouns, legal boilerplate, abbreviations) and use conservative fuzzy correction only above strict confidence thresholds.
   4.2 Add document-wide consistency locking for repeated named entities and recurring legal terms.
   4.3 Add section-order validators to catch impossible marker sequences and auto-correct only safe transitions.

5. Phase 4: Regression harness and quality gate (depends on 1, can start early and evolve in parallel)
   5.1 Create focused regression tests for each stubborn Bardoli error family and section-numbering anomalies.
   5.2 Add a Bardoli gold-set evaluation command that emits category deltas and fails on regression.
   5.3 Add a release gate: no merge if total errors increase or if any critical category regresses beyond threshold.

6. Phase 5: Model fine-tuning track (starts after Phase 1 signal improvements are measurable)
   6.1 Curate legacy-font Gujarati training set (token-level GT from legal docs with known confusion glyphs).
   6.2 Fine-tune recognition on retroflex/dental contrast and matra retention, then A/B compare against deterministic-only baseline.
   6.3 Promote model update only if it beats deterministic-only pipeline on both total errors and critical-category errors across at least three documents.

7. Phase 6: Rollout and operating model (depends on 2-5)
   7.1 Deploy tiered review queue prioritized by error-likelihood (marker anomalies, mixed-script residues, low-confidence legal terms).
   7.2 Define weekly drift review using new document samples; feed newly discovered systematic errors into correction map and regression set.
   7.3 Lock a maintenance cadence for correction map, lexicon, and benchmark corpus expansion.

**Parallelization map**
1. Can run in parallel after baseline lock: Phase 1 deterministic hardening and Phase 4 regression harness.
2. Phase 2 depends on early Phase 1 outputs but can overlap with late Phase 1 cleanup.
3. Phase 3 can run in parallel with Phase 2 once word-level script and confidence gates are stable.
4. Phase 5 fine-tuning can start data curation earlier, but model promotion depends on completed Phase 4 gates.

**Relevant files**
- c:/Users/BAPS/Desktop/OCR/Surya OCR Latest/agent/phase3_scoring.py — add Gujarati cluster validity and scoring features used to pick best multicrop output.
- c:/Users/BAPS/Desktop/OCR/Surya OCR Latest/agent/phase4_patterns.py — primary deterministic correction surface: token maps, marker normalization, numeral conversion, multi-pass repair flow.
- c:/Users/BAPS/Desktop/OCR/Surya OCR Latest/agent/phase5_repair.py — word-level script classification and confidence-gated transliteration/repair.
- c:/Users/BAPS/Desktop/OCR/Surya OCR Latest/agent/phase6_output.py — category-aware review queue prioritization and reporting outputs.
- c:/Users/BAPS/Desktop/OCR/Surya OCR Latest/tests/test_agent.py — extend pattern/repair tests with Bardoli regression cases.
- c:/Users/BAPS/Desktop/OCR/Surya OCR Latest/benchmark/recognition.py — evaluation runner for Gujarati benchmark docs.
- c:/Users/BAPS/Desktop/OCR/Surya OCR Latest/benchmark/utils/scoring.py — integrate category reporting alongside weighted overlap score.
- c:/Users/BAPS/Desktop/OCR/Surya OCR Latest/benchmark/utils/verify_benchmark_scores.py — enforce non-regression and threshold gate logic.
- c:/Users/BAPS/Desktop/OCR/Surya OCR Latest/plans/Gujarati Legal OCR Hardening Plan.md — prior strategy inputs to align and prune duplicates.
- c:/Users/BAPS/Desktop/OCR/Surya OCR Latest/results/Bardoli/Bardoli_diff.md — source of repeated error families used to seed regression set.

**Verification**
1. Run Gujarati recognition benchmark on fixed corpus (Bardoli + 2 docs) and record total and per-category errors before/after each phase.
2. Run targeted regression tests for all stubborn token families and marker sequence failures; require zero regressions.
3. Manually audit top-priority review-queue lines to verify that automated fixes reduced reviewer burden and did not over-correct correct text.
4. For fine-tuning, run A/B evaluation versus deterministic-only baseline and require statistically meaningful reduction in critical categories.
5. Exit criterion: <=0.5 errors/page average, no critical-category regression, and stable results across two consecutive weekly samples.

**Decisions**
- Include fine-tuning track, but only after deterministic and evaluation foundations are stable.
- Primary acceptance target is <=0.5 errors/page on Bardoli-like legal documents.
- Accuracy-first mode is accepted even with slower multipass/runtime costs.
- In scope: systematic Gujarati OCR correction and evaluation hardening.
- Out of scope for this plan: UI changes, unrelated language pipelines, and broad model architecture replacement.

**Further Considerations**
1. Ground truth quality is the main risk; prioritize double-review for benchmark transcription to prevent learning incorrect corrections.
2. Over-correction risk must be controlled with confidence gates and conservative fuzzy thresholds.
3. Keep correction rules explainable and diff-visible so legal-document auditability is preserved.