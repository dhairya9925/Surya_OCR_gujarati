# Gujarati OCR Implementation Checklist (Task IDs + Owners + Acceptance Criteria)

Date: 2026-04-22
Owner legend:
- OCR-ENG: OCR/ML engineer
- NLP-ENG: text normalization/rule engineer
- QA: benchmark and validation owner
- PM: execution tracking owner

Status legend: Not Started | In Progress | Blocked | Done

| Task ID | Task | Owner | Deliverable | Measurable Acceptance Criteria | Status |
|---|---|---|---|---|---|
| GO-001 | Create benchmark dataset (>=40 pages) | QA | Curated benchmark folder with gold text | At least 40 pages total, including Bardoli + 2 additional docs, each page linked to validated ground truth | Not Started |
| GO-002 | Build evaluation script for CER/WER/errors-per-page | QA | Automated metric report (per run) | Script outputs CER, WER, errors/page and category-wise counts in JSON + Markdown summary | Not Started |
| GO-003 | Add run-to-run diff report | QA | Diff artifact per benchmark run | For every run, changed lines and metric deltas are generated with pass/fail summary | Not Started |
| GO-004 | Implement PDF font/span inspector | OCR-ENG | Font metadata extraction module | For each page, output includes font names, span positions, text object order, and page type classification | Not Started |
| GO-005 | Build legacy font profile registry | OCR-ENG | Registry config for known legacy fonts | At least 3 profiles (Surya/LMG/Sulekh-like) with deterministic matching logic and unit tests | Not Started |
| GO-006 | Implement decode adapter (font map -> Unicode) | OCR-ENG | Decoder module with normalization | On benchmark text-PDF pages, decoder path reduces consonant-confusion category by >=50% from baseline | Not Started |
| GO-007 | Add decode coverage/confidence score | OCR-ENG | Confidence scoring in output schema | Output includes coverage score per page/line; lines below threshold are flagged for fallback/review | Not Started |
| GO-008 | Implement route engine (decode vs OCR vs hybrid) | OCR-ENG | Routing component integrated in pipeline | >=95% of pages are automatically routed with correct mode on validation set | Not Started |
| GO-009 | OCR preprocessing hardening profile | OCR-ENG | 300-400 DPI + deskew + binarization pipeline | On scan-only subset, OCR path improves errors/page by >=25% vs current OCR baseline | Not Started |
| GO-010 | Preserve layout blocks before text merge | OCR-ENG | Layout-aware merge logic | Structural reorder errors (category #8) reduced by >=60% on validation set | Not Started |
| GO-011 | Build deterministic correction map (top 9 errors) | NLP-ENG | Rule file + correction engine | On Bardoli benchmark, rule pass removes >=70% of recurring mapped errors with <=2% false corrections | Not Started |
| GO-012 | Matra restoration constrained rules | NLP-ENG | Matra correction module | Missing matra category (#3) reduced by >=60% with audit logs for each change | Not Started |
| GO-013 | Halant/half-consonant restoration rules | NLP-ENG | Halant correction module | Missing half-consonant category (#4) reduced by >=60% with no increase in WER >0.2 points | Not Started |
| GO-014 | Name/entity normalization rules | NLP-ENG | Name normalization pass | Name variant errors (#5/#6) reduced by >=70% on benchmark entity list | Not Started |
| GO-015 | Section and attachment numbering validator | NLP-ENG | Numeric consistency validator | Number mismatch category (#7) detected at >=98% recall and auto-fix applied where deterministic | Not Started |
| GO-016 | Structural label-order validator | NLP-ENG | Header/label ordering checks | Complaint header and બાબત ordering errors reduced by >=80% | Not Started |
| GO-017 | Build legal Gujarati lexicon pack | NLP-ENG | Domain lexicon file(s) | Lexicon contains >=1,500 domain words and is referenced in correction confidence logic | Not Started |
| GO-018 | Document-level entity consistency pass | NLP-ENG | Cross-page consistency checker | Repeated entities remain consistent across pages with >=95% consistency score | Not Started |
| GO-019 | Confidence-based review queue generation | OCR-ENG | Review queue JSON/MD output | Review queue contains <=20% of lines while capturing >=90% of residual errors | Not Started |
| GO-020 | Feedback loop from review to rules/lexicon | PM | Update workflow and SOP | Accepted reviewer edits are incorporated into rule/lexicon updates each cycle with changelog | Not Started |
| GO-021 | Unit tests for decoder, routing, repair rules | QA | Test suite | >=90% pass rate of defined OCR pipeline tests and zero critical regressions | Not Started |
| GO-022 | Integration benchmark gate in CI | QA | CI quality gate | CI fails when errors/page degrades by >0.15 against previous accepted baseline | Not Started |
| GO-023 | Pilot release on Bardoli + 2 docs | PM | Pilot report | Achieve <=0.8 errors/page in pilot before moving to phase-2 | Not Started |
| GO-024 | Production readiness gate | PM | Final go-live checklist | Achieve <=0.5 errors/page across full validation set for 2 consecutive runs | Not Started |

## Execution Notes

1. Suggested default owners can be replaced with actual names.
2. Track weekly status updates directly in the Status column.
3. Keep acceptance criteria unchanged unless formally approved, to preserve comparability.

## Task-to-File Mapping (Direct Assignment Matrix)

| Task ID | Primary Implementation Files | Benchmark and Validation Files |
|---|---|---|
| GO-001 | benchmark/utils/metrics.py, benchmark/utils/scoring.py, results/Bardoli/results.json | tests/assets/, tests/conftest.py |
| GO-002 | benchmark/utils/metrics.py, benchmark/utils/scoring.py, benchmark/utils/verify_benchmark_scores.py | tests/test_recognition.py, tests/test_agent.py |
| GO-003 | benchmark/utils/verify_benchmark_scores.py, benchmark/recognition.py | tests/test_agent.py, results/Bardoli/Bardoli_diff.md |
| GO-004 | agent/phase1_ingest.py, surya/input/load.py, surya/common/load.py | tests/test_agent.py, tests/test_recognition.py |
| GO-005 | surya/settings.py, surya/models.py, surya/common/load.py | tests/test_foundation.py, tests/test_recognition.py |
| GO-006 | agent/phase1_ingest.py, agent/phase5_repair.py, surya/recognition/postprocessing.py | tests/test_recognition.py, benchmark/recognition.py |
| GO-007 | agent/phase3_scoring.py, agent/phase6_output.py, benchmark/utils/scoring.py | tests/test_agent.py, benchmark/recognition.py |
| GO-008 | agent/run_agent.py, agent/phase1_ingest.py, agent/phase2_multicrop.py, agent/phase3_scoring.py | tests/test_agent.py, benchmark/ordering.py |
| GO-009 | detect_text.py, ocr_text.py, surya/input/processing.py, surya/detection/processor.py | tests/test_detection.py, benchmark/detection.py |
| GO-010 | detect_layout.py, surya/layout/schema.py, agent/phase4_patterns.py, agent/phase6_output.py | tests/test_layout.py, benchmark/layout.py, benchmark/ordering.py |
| GO-011 | agent/phase5_repair.py, surya/recognition/postprocessing.py, surya/ocr_error/tokenizer.py | tests/test_ocr_errors.py, tests/test_recognition.py |
| GO-012 | agent/phase5_repair.py, surya/recognition/postprocessing.py | tests/test_recognition.py |
| GO-013 | agent/phase5_repair.py, surya/recognition/postprocessing.py | tests/test_recognition.py, tests/test_ocr_errors.py |
| GO-014 | agent/phase5_repair.py, agent/phase4_patterns.py, surya/recognition/postprocessing.py | tests/test_agent.py, tests/test_recognition.py |
| GO-015 | agent/phase4_patterns.py, agent/phase5_repair.py, agent/phase6_output.py | tests/test_agent.py, results/Bardoli/Bardoli_review_queue.json |
| GO-016 | agent/phase4_patterns.py, agent/phase6_output.py | tests/test_agent.py, benchmark/ordering.py |
| GO-017 | agent/phase5_repair.py, surya/recognition/languages.py, surya/recognition/postprocessing.py | tests/test_recognition.py, tests/assets/ |
| GO-018 | agent/phase4_patterns.py, agent/phase5_repair.py, agent/phase6_output.py | tests/test_agent.py, benchmark/recognition.py |
| GO-019 | agent/phase3_scoring.py, agent/phase6_output.py, results/Bardoli/Bardoli_review_queue.json | tests/test_agent.py, benchmark/utils/scoring.py |
| GO-020 | agent/phase6_output.py, agent/phase5_repair.py, plans/gujarati_ocr_implementation_checklist.md | tests/test_agent.py, results/Bardoli/Bardoli_review_queue.json |
| GO-021 | tests/test_agent.py, tests/test_recognition.py, tests/test_ocr_errors.py, tests/test_detection.py | agent/run_agent.py, benchmark/recognition.py |
| GO-022 | benchmark/utils/verify_benchmark_scores.py, pytest.ini, plans/gujarati_ocr_implementation_checklist.md | tests/test_agent.py, tests/test_recognition.py |
| GO-023 | agent/run_agent.py, results/Bardoli/Bardoli.md, results/Birva/Birva_extracted.md | benchmark/recognition.py, benchmark/ordering.py, benchmark/detection.py |
| GO-024 | agent/run_agent.py, plans/gujarati_ocr_accuracy_improvement_plan.md, plans/gujarati_ocr_implementation_checklist.md | benchmark/utils/verify_benchmark_scores.py, tests/test_agent.py |

### Assignment Guidance

1. Treat files listed first in each row as code ownership targets for that task.
2. Treat benchmark and validation files as required evidence for task closure.
3. For GO-004 to GO-020, implementation is complete only after associated tests are updated and passing.

## Owner Grouped Sprint Matrix (Execution Ready)

Sprint legend:
- S1: Foundation and baselining
- S2: Core pipeline and rule implementation
- S3: Validation hardening and pilot
- S4: Production gate

Dependency notation:
- FS = Finish-to-Start (task starts after dependency is done)
- SS = Start-to-Start (task can start in parallel once dependency starts)

| Owner | Sprint | Task IDs | Dependency Chain | Start Gate | Done Gate |
|---|---|---|---|---|---|
| QA | S1 | GO-001, GO-002, GO-003 | GO-001 -> GO-002 (FS), GO-002 -> GO-003 (FS) | Benchmark pages and gold text available | Baseline report generated with CER/WER/errors-per-page and diff artifact |
| OCR-ENG | S1 | GO-004, GO-005 | GO-004 -> GO-005 (FS) | QA baseline schema from GO-002 available | Font inspector and profile registry integrated with tests |
| OCR-ENG | S2 | GO-006, GO-007, GO-008 | GO-005 -> GO-006 (FS), GO-006 -> GO-007 (FS), GO-007 -> GO-008 (FS) | Font registry merged | Decode path, confidence scoring, and routing active in pipeline |
| OCR-ENG | S2 | GO-009, GO-010 | GO-008 -> GO-009 (FS), GO-009 -> GO-010 (FS) | Route engine stable on validation pages | OCR hardening and layout-preserving merge pass thresholds |
| NLP-ENG | S2 | GO-011, GO-012, GO-013 | GO-008 -> GO-011 (SS), GO-011 -> GO-012 (FS), GO-011 -> GO-013 (FS) | Routing output available with confidence fields | Deterministic repair map + matra/halant passes meet error reduction targets |
| NLP-ENG | S2 | GO-014, GO-015, GO-016 | GO-011 -> GO-014 (FS), GO-014 -> GO-015 (FS), GO-015 -> GO-016 (FS) | Core repair rules merged | Entity normalization + numbering + structural validators meet thresholds |
| NLP-ENG | S3 | GO-017, GO-018 | GO-014 -> GO-017 (FS), GO-017 -> GO-018 (FS) | Entity normalization stable | Lexicon and document-level consistency checks validated |
| OCR-ENG | S3 | GO-019 | GO-007 -> GO-019 (FS), GO-016 -> GO-019 (SS) | Confidence scoring and structure validators available | Review queue captures high-risk residual errors within target volume |
| PM | S3 | GO-020, GO-023 | GO-019 -> GO-020 (FS), GO-022 -> GO-023 (FS) | Review queue output format frozen | Pilot report complete with go/no-go recommendation |
| QA | S3 | GO-021, GO-022 | GO-010 -> GO-021 (SS), GO-016 -> GO-021 (SS), GO-021 -> GO-022 (FS) | Core OCR and NLP changes merged | CI benchmark gate active and enforcing regression threshold |
| PM | S4 | GO-024 | GO-023 -> GO-024 (FS), GO-022 -> GO-024 (FS) | Pilot target met and CI gate stable | Production readiness sign-off with two consecutive compliant runs |

### Parallel Start Plan (Immediate)

| Day 1 Owner | Immediate Tasks | Parallel Notes |
|---|---|---|
| QA | GO-001, GO-002 | Start dataset and metric harness first; GO-003 after first baseline run |
| OCR-ENG | GO-004 | Can begin immediately; GO-005 starts once initial font metadata sample is available |
| NLP-ENG | Prep for GO-011 | Draft rule scaffolding and test cases while waiting for GO-008 outputs |
| PM | GO-020 prep | Define review/update SOP template and weekly review cadence |

### Critical Path

1. GO-001 -> GO-002 -> GO-004 -> GO-005 -> GO-006 -> GO-007 -> GO-008
2. GO-008 -> GO-011 -> GO-014 -> GO-015 -> GO-016 -> GO-019
3. GO-021 -> GO-022 -> GO-023 -> GO-024

If any task on the critical path slips, re-prioritize non-critical tasks to protect GO-024 timeline.
