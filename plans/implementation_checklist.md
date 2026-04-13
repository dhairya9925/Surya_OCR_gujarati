# Implementation Checklist: File-Level Changes and Tests

## Scope
This checklist maps the improvement plan to concrete code changes and test cases.

## A. Pipeline Standardization
### A1. Add one production entrypoint
- File: `agent/run_agent.py`
- Changes:
  - Add a `--production` flag that enforces consistent defaults:
    - formatting stripped in final markdown
    - pattern + script repair always enabled
    - retry loop enabled
  - Add structured run summary JSON output (metrics + review counts).

- File: `README.md`
- Changes:
  - Add "recommended production command" section using agent pipeline.
  - Clarify `surya_ocr` is extraction stage and not final quality stage.

### A2. Optional wrapper script
- File: `ocr_app.py` (or new `scripts/run_production_ocr.py`)
- Changes:
  - Add helper command to run full pipeline end-to-end for a PDF/folder.

- Tests:
  - `tests/test_agent.py::test_production_mode_defaults`
  - `tests/test_agent.py::test_production_summary_emitted`

## B. Formatting Leak Removal
### B1. Default-safe markdown writing
- File: `surya/scripts/ocr_text.py`
- Changes:
  - Flip default behavior for markdown output to strip formatting tags unless explicitly requested.
  - Add explicit opt-in flag, for example `--enable_formatting`, instead of implicit formatting-on.

- File: `agent/phase6_output.py`
- Changes:
  - Ensure final corrected markdown is plain text (strip or sanitize any residual tags).

- Tests:
  - `tests/test_recognition.py::test_markdown_strips_formatting_tags_by_default`
  - `tests/test_agent.py::test_phase6_output_has_no_html_tags`

## C. Script and Numeral Normalization
### C1. Expand cross-script numeral map
- File: `agent/phase4_patterns.py`
- Changes:
  - Add/verify mappings for:
    - Arabic-Indic digits -> Gujarati digits
    - Devanagari digits -> Gujarati digits
  - Normalize mixed marker forms inside parentheses.

### C2. Marker sequence repair
- File: `agent/phase4_patterns.py`
- Changes:
  - Add a page-local marker validator:
    - expected sequence inference (૧,૨,૩,૪,...)
    - repair outliers like `(٤)`, `( ક )`, bare `ર` in marker position.

- Tests:
  - `tests/test_agent.py::test_paragraph_marker_sequence_repair_gujarati`
  - `tests/test_agent.py::test_arabic_indic_marker_normalization`
  - `tests/test_agent.py::test_devanagari_digits_to_gujarati_digits`

## D. Crop Geometry and Re-OCR Robustness
### D1. Adaptive bbox expansion
- File: `surya/detection/heatmap.py`
- Changes:
  - Introduce small configurable x-margin expansion for non-vertical text lines.
  - Keep existing y-expansion, but allow dynamic increase for short-height lines.

- File: `surya/settings.py`
- Changes:
  - Add settings:
    - `DETECTOR_BOX_X_EXPAND_MARGIN`
    - `DETECTOR_BOX_Y_EXPAND_MARGIN_SMALL_LINES`
    - optional thresholds for short-line detection.

### D2. Confidence-triggered recrop retries
- File: `agent/phase2_multicrop.py`
- Changes:
  - Add line-level retry strategy for low-confidence spans using wider margins.
  - Persist best candidate metadata (margin profile + confidence delta).

- Tests:
  - `tests/test_detection.py::test_bbox_expand_applies_x_and_y_margins`
  - `tests/test_agent.py::test_multicrop_retry_improves_low_confidence_line`
  - `tests/test_agent.py::test_retry_keeps_best_candidate`

## E. Confidence-Gated Lexical Correction
### E1. Add lexical post-correction module
- File: `agent/phase4_patterns.py` (or new `agent/lexical_correction.py`)
- Changes:
  - Add Gujarati legal lexicon and confusion pairs.
  - Apply correction only when:
    - token confidence < threshold
    - edit distance within configured bound
    - corrected token present in lexicon.

- File: `agent/phase3_scoring.py`
- Changes:
  - Expose token/line confidence signals needed for lexical gate.

- Tests:
  - `tests/test_agent.py::test_lexical_correction_applies_on_low_confidence`
  - `tests/test_agent.py::test_lexical_correction_does_not_touch_high_confidence`
  - `tests/test_agent.py::test_lexical_correction_legal_vocabulary_cases`

## F. Script Repair Trigger Expansion
### F1. Expand repair triggers
- File: `agent/phase5_repair.py`
- Changes:
  - Trigger repair on marker-level script anomalies, not just mixed-script lines.
  - Keep reject-if-worse guardrails after re-OCR.

- Tests:
  - `tests/test_agent.py::test_script_repair_triggers_on_marker_script_anomaly`
  - `tests/test_agent.py::test_script_repair_rejects_worse_candidate`

## G. Benchmark and Regression Gates
### G1. Benchmark harness
- File: `benchmark/recognition.py` and/or new `benchmark/ocr_quality.py`
- Changes:
  - Add aggregate metrics output:
    - CER/WER
    - marker accuracy
    - script purity
    - formatting leak count
    - review queue rate.

### G2. CI-level threshold enforcement
- File: `pytest.ini` and CI workflow (if present)
- Changes:
  - Add pass/fail quality thresholds.
  - Add benchmark snapshot comparison for regression detection.

- Tests:
  - `tests/test_recognition.py::test_quality_metrics_schema`
  - `tests/test_recognition.py::test_regression_gate_thresholds`

## H. Rollout Plan
1. Implement A + B + C first (high impact, low risk).
2. Implement D next (geometry tuning + retry).
3. Implement E + F with conservative thresholds.
4. Enable G gates after benchmark baseline stabilizes.

## Definition of Done
- Final markdown has zero HTML formatting leakage in benchmark set.
- Marker/script normalization accuracy improved across all benchmark documents.
- Matra-loss and severe token corruption reduced measurably.
- No major regressions in unchanged document classes.
