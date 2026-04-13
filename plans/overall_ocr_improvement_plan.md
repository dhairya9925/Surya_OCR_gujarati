# OCR Overall Improvement Plan (Gujarati Legal PDFs)

## Goal
Build a generalized, production-grade OCR pipeline that improves quality across all PDFs (not per-document patching), with measurable reduction in script, matra, numbering, and formatting artifacts.

## Current Problem Pattern
- Raw extraction path still leaks formatting tags (for example `<b>...</b>`).
- Mixed-script drift appears in dates/markers (Gujarati, Devanagari, Arabic-Indic spillover).
- Matra-sensitive words degrade (`ુ`, `ૂ`) due to line crop geometry and small glyph capture issues.
- Paragraph marker normalization is partially fixed but not sequence-aware.
- Lexical corruption remains for low-confidence tokens in legal vocabulary.

## Strategy
1. Standardize the production path
- Treat `surya_ocr` output as extraction-only.
- Use the six-phase agent pipeline as the default finalization path for all documents.
- Keep raw output (`results.json`) immutable and produce corrected markdown + diff + review queue.

2. Remove renderer artifacts globally
- Make markdown output formatting-neutral by default (strip inline formatting tags in final output).
- Keep optional rich-text mode for debug only.

3. Normalize script and numerals robustly
- Enforce Gujarati normalization for known cross-script numeral drift (Devanagari and Arabic-Indic forms).
- Add paragraph-marker sequencing checks so outlier markers are repaired using local context.

4. Reduce crop-induced glyph loss
- Apply adaptive bbox expansion (x and y) for low-height and dense lines.
- Add confidence-triggered re-OCR with wider margins for weak lines.

5. Add confidence-gated lexical correction
- Use a Gujarati legal lexicon + confusion map.
- Correct only low-confidence, near-match tokens to avoid over-correction.

6. Expand script-repair fallback
- Trigger repair not only for mixed-script lines but also for marker-level script anomalies.
- Preserve conservative acceptance checks to prevent regression.

7. Add benchmark and regression gates
- Build a multi-document benchmark set (Bardoli, Birva, Veera, plus additional PDFs).
- Track CER/WER, script purity, marker accuracy, formatting leakage, and review queue volume.
- Block release on metric regression.

8. Continuous feedback loop
- Promote only those rules that improve aggregate benchmark performance.
- Keep document-specific overrides out of the default path unless validated generally.

## Delivery Phases
### Phase 1 (Foundation)
- Production path standardization
- Formatting leak removal
- Cross-script numeral normalization
- Baseline tests and benchmark harness

### Phase 2 (Recognition Quality)
- Adaptive crop expansion + low-confidence recrop retries
- Marker sequence repair
- Threshold tuning on benchmark corpus

### Phase 3 (Language Robustness)
- Confidence-gated lexical correction
- Script-repair trigger expansion
- Regression gate hardening in CI

## Success Criteria
- Eliminate formatting-tag leakage in final markdown.
- Reduce marker/script errors materially across all benchmark PDFs.
- Reduce matra-loss incidents and catastrophic token corruption.
- Achieve stable quality gains without per-document custom code.
