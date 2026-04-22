# Gujarati Legal OCR Hardening Plan

## Summary
Implement a targeted upgrade to the `agent/` pipeline focused on the Bardoli failure modes: crop scoring that punishes script contamination, paragraph-marker validation, proper-noun consistency, legacy-font detection at ingest, smarter review-queue escalation, and a conservative Gujarati legal vocabulary correction pass.

The work stays inside the current six-phase pipeline. No repo-wide OCR engine rewrite is needed. The safest shape is to add new analysis/validation layers around existing phases rather than replacing the current Surya recognition flow.

## Implementation Changes
### 1. Ingest and document profiling
- Extend `agent/phase1_ingest.py` with a `DocumentProfile` produced before OCR/post-processing.
- Add `font_type` detection for PDF inputs with three outcomes: `unicode`, `legacy`, `unknown`.
- Detection rule:
  - Attempt embedded-text sampling from the PDF.
  - If sampled text is mostly Latin/basic ASCII while the rendered page is visually Gujarati-heavy, classify as `legacy`.
  - If sampled text is mostly Gujarati block characters, classify as `unicode`.
  - Otherwise classify as `unknown`.
- Route behavior:
  - `legacy`: skip any text-extraction-derived hints and rely only on image OCR + Gujarati-biased scoring.
  - `unicode`/`unknown`: keep current flow.
- Persist profile fields into `*_run_summary.json`: `font_type`, `primary_script`, `structure_detected`, and document-level warning notes.

### 2. Multi-crop scoring and structure-aware validation
- Expand `agent/phase3_scoring.py` from generic page scoring to Gujarati-legal-aware scoring.
- Keep existing signals, but add:
  - `mixed_script_penalty`: downscore candidates containing Arabic-Indic, Devanagari, or stray Latin letters in Gujarati-dominant lines.
  - `gujarati_block_ratio`: count all non-space characters in Gujarati block vs foreign-script block, not just letters.
  - `paragraph_marker_quality`: reward candidates with valid Gujarati markers at line start and sequential `(૧) -> (૨) -> ...`.
  - `marker_anomaly_penalty`: penalize marker tokens like `(ક)`, `(٤)`, repeated markers, or large jumps.
- Add winner-margin tracking per page: `winner_score_delta = best_score - second_best_score`.
- Use that delta in downstream review-queue logic so near-tie winners are flagged as uncertain even if the absolute score is acceptable.
- Keep current retry loop, but prioritize retry pages when either:
  - page score is below threshold, or
  - marker quality is poor on an otherwise high-confidence page.

### 3. Pattern fixes, proper-noun locking, and vocabulary correction
- Split `agent/phase4_patterns.py` into clearer stages, even if it remains one file:
  - character/ligature substitutions
  - paragraph-marker normalization and sequence repair
  - proper-noun consistency pass
  - vocabulary fuzzy correction pass
- Extend the substitution table with the concrete Gujarati OCR confusions observed in Bardoli, including the ligature/cluster failures you listed.
- Add proper-noun locking:
  - Extract repeated Gujarati name candidates from page 1 header/opening blocks.
  - Build a canonical name dictionary from high-confidence occurrences only.
  - Reuse those canonical forms for near-matching later occurrences across the document.
  - Restrict this to likely names/proper nouns to avoid overcorrecting normal prose.
- Add a small Gujarati legal lexicon asset for high-frequency terms and common names seen across this corpus.
- Use `rapidfuzz` for conservative correction:
  - only operate on Gujarati-script tokens
  - only accept near-matches within a tight edit threshold
  - prioritize fixes that differ by matras/vowel marks or known OCR confusion pairs
  - do not change tokens already backed by high OCR confidence or canonical proper-noun matches
- Keep paragraph-marker repair, but upgrade it to work per detected numbered section block instead of blindly across every parenthetical line.

### 4. Review queue, diff risking, and legal-structure awareness
- Extend `agent/phase6_output.py` review queue generation from score-only to rule-based escalation.
- Add review reasons for:
  - mixed scripts in one Gujarati line
  - non-Gujarati marker tokens inside `(...)`
  - non-sequential/repeated paragraph markers
  - digits embedded inside Gujarati words
  - variant proper-noun spellings across pages
  - low winner-margin / near-tie crop selection
  - number changes affecting dates, survey numbers, note numbers, or money
- Upgrade `*_diff.md` to separate high-risk changes from ordinary fixes.
- High-risk buckets:
  - paragraph markers / section numbering
  - names / parties
  - dates / registration numbers / survey numbers
  - currency / numeric amounts
- Add lightweight legal-structure detection in the agent:
  - header block
  - numbered paragraph block(s)
  - English citation block(s)
  - annexure block
- Use structure only as validation and protection logic:
  - preserve English citation blocks from Gujarati correction
  - validate numbered paragraph sequences within each block
  - allow annexure-style marker resets at the end of the document

## Public Interfaces and Data Changes
- `agent/phase1_ingest.py`
  - Add `DocumentProfile` return/metadata object.
- `agent/phase3_scoring.py`
  - Extend `ScoringResult` with new signal fields and `winner_score_delta`.
- `agent/phase4_patterns.py`
  - Accept document-level context inputs such as `document_profile`, canonical proper nouns, and optional lexicon config.
- `agent/phase6_output.py`
  - Expand review queue item schema with `reason`, `severity`, `evidence`, and optional `candidate_alternatives`.
- `agent/run_agent.py`
  - Orchestrate document profiling before scoring/pattern repair.
  - Include new summary JSON fields: `font_type`, `winner_margin_stats`, `high_risk_change_count`, `marker_anomalies`, `name_variants_flagged`.

## Test Plan
- Add unit tests for scorer penalties/rewards:
  - Gujarati candidate beats candidate with Arabic-Indic or Devanagari contamination.
  - valid `(૧)(૨)(૩)` sequence scores higher than `(૧)(ક)(٣)`.
  - near-tie crop selection produces uncertainty metadata.
- Add pattern tests:
  - Bardoli substitutions like `ળ્લોક -> બ્લોક`, `ડ્રાન્સ -> ટ્રાન્સ`, and vowel-mark restoration cases.
  - proper-noun lock keeps one spelling across later pages.
  - vocabulary correction fixes matra-only errors but does not alter high-confidence correct words.
- Add review queue tests:
  - mixed-script line is flagged
  - digit inside Gujarati word is flagged
  - repeated/non-sequential markers are flagged
  - spelling variants of the same name are flagged
  - low winner-margin page is flagged
- Add ingest/profile tests:
  - Unicode Gujarati sample classified as `unicode`
  - Latin-coded Gujarati sample classified as `legacy`
- Add integration fixtures using Bardoli-like pages to verify:
  - marker sequence is repaired safely
  - high-risk diffs are surfaced separately
  - run summary includes `font_type` and new quality counters

## Assumptions and Defaults
- Proper-noun locking will use page 1 as the primary seed, then reinforce only with later high-confidence matches.
- Legacy-font detection will be heuristic and advisory, not a hard parser for every Gujarati font family.
- English legal citations are preserved, not normalized into Gujarati.
- Vocabulary correction is conservative by default and may leave some bad tokens untouched rather than risk hallucinating legal text.
- The implementation will prefer adding small local lexicon/config assets over introducing a database or external service.
