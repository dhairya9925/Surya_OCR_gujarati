"""
Tests for the OCR Correction Agent (Phases 3, 4, 5, 6).
Run with:
    cd /home/dhairya/projects\ and\ learings/OCR/Surya\ OCR/surya
    python -m pytest tests/test_agent.py -v
"""
from __future__ import annotations

import json
import tempfile
from pathlib import Path
from unittest.mock import MagicMock


# ===========================================================================
# Phase 3 — Scoring
# ===========================================================================

class TestPhase3Scoring:
    """Unit tests for the four confidence signals."""

    def _make_candidate(self, texts: list[str], confidences: list[float] | None = None):
        from agent.phase2_multicrop import CropCandidate
        from agent.phase3_scoring import _ocr_confidence_signal  # noqa: F401
        from surya.recognition.schema import OCRResult, TextLine

        if confidences is None:
            confidences = [1.0] * len(texts)

        tls = [TextLine(text=t, polygon=[[0,0],[1,0],[1,1],[0,1]],
                        confidence=c, chars=[])
               for t, c in zip(texts, confidences)]
        ocr_result = OCRResult(text_lines=tls, image_bbox=[0, 0, 100, 100])
        return CropCandidate(variant="test", pad_px=0, ocr_result=ocr_result)

    def test_ocr_confidence_pure(self):
        from agent.phase3_scoring import _ocr_confidence_signal
        cand = self._make_candidate(["hello"], [0.9])
        assert abs(_ocr_confidence_signal(cand) - 0.9) < 1e-6

    def test_ocr_confidence_average(self):
        from agent.phase3_scoring import _ocr_confidence_signal
        cand = self._make_candidate(["a", "b"], [0.8, 0.6])
        assert abs(_ocr_confidence_signal(cand) - 0.7) < 1e-6

    def test_script_purity_pure_gujarati(self):
        from agent.phase3_scoring import _script_purity_signal
        # Gujarati text
        cand = self._make_candidate(["અને", "છે", "ના"])
        score = _script_purity_signal(cand)
        assert score > 0.95, f"Expected >0.95 for pure Gujarati, got {score}"

    def test_script_purity_pure_devanagari(self):
        from agent.phase3_scoring import _script_purity_signal
        cand = self._make_candidate(["विधवा", "और", "नहीं"])
        score = _script_purity_signal(cand)
        assert score < 0.10, f"Expected <0.10 for pure Devanagari, got {score}"

    def test_script_purity_mixed(self):
        from agent.phase3_scoring import _script_purity_signal
        cand = self._make_candidate(["અને विधवा"])
        score = _script_purity_signal(cand)
        assert 0.1 < score < 0.9, f"Expected mixed score, got {score}"

    def test_matra_density_normal(self):
        from agent.phase3_scoring import _matra_density_signal
        # Text with several matras
        cand = self._make_candidate(["અમો", "વાંધ", "ઉ"])
        score = _matra_density_signal(cand)
        assert score >= 0.0  # should not crash

    def test_matra_density_empty(self):
        from agent.phase3_scoring import _matra_density_signal
        cand = self._make_candidate([""])
        score = _matra_density_signal(cand)
        assert score == 0.5  # neutral

    def test_score_candidate_returns_0_to_1(self):
        from agent.phase3_scoring import score_candidate
        cand = self._make_candidate(["અને", "છે"], [0.8, 0.9])
        score, signals = score_candidate(cand)
        assert 0.0 <= score <= 1.0
        assert set(signals.keys()) == {"ocr_confidence", "script_purity", "matra_density", "dict_hits"}

    def test_winner_selection(self):
        from agent.phase2_multicrop import PageCandidates
        from agent.phase3_scoring import score_page

        good = self._make_candidate(["અને", "છે", "ના"], [0.95, 0.92, 0.90])
        bad  = self._make_candidate(["विधवा", "और", "नहीं"], [0.5, 0.4, 0.3])
        good.variant = "expanded"
        bad.variant  = "tight"

        pc = PageCandidates(page_idx=0, candidates=[bad, good])
        result = score_page(pc)
        assert result.winner.variant == "expanded", \
            f"Expected 'expanded' to win, got {result.winner.variant!r}"


# ===========================================================================
# Phase 4 — Pattern Validation
# ===========================================================================

class TestPhase4Patterns:
    def test_char_substitution_euro(self):
        from agent.phase4_patterns import apply_patterns
        result = apply_patterns(0, ["€ some text"], gujarati_context=True)
        assert "€" not in result.corrected_lines[0]
        assert "₹" in result.corrected_lines[0]
        assert any("char_substitution" in f.rule for f in result.fixes)

    def test_spaced_date_repair(self):
        from agent.phase4_patterns import apply_patterns
        # "1 6 - 1 0 - 2 0 2 5" → "16-10-2025"
        result = apply_patterns(0, ["1 6 - 1 0 - 2 0 2 5"], gujarati_context=True)
        corrected = result.corrected_lines[0]
        # Should collapse at least some spaces
        assert " " not in corrected.replace("- ", "-") or len(corrected) < len("1 6 - 1 0 - 2 0 2 5")

    def test_spaced_number_repair(self):
        from agent.phase4_patterns import _fix_spaced_numbers
        text, changed = _fix_spaced_numbers("3 9 1 8")
        assert changed
        assert text == "3918"

    def test_para_marker_gujarati(self):
        from agent.phase4_patterns import _fix_paragraph_markers
        text, changed = _fix_paragraph_markers("(1) item one", gujarati_context=True)
        assert changed
        assert "(૧)" in text

    def test_para_marker_skipped_non_gujarati(self):
        from agent.phase4_patterns import _fix_paragraph_markers
        text, changed = _fix_paragraph_markers("(1) item one", gujarati_context=False)
        assert not changed
        assert text == "(1) item one"

    def test_arabic_indic_marker_normalization(self):
        from agent.phase4_patterns import apply_patterns
        result = apply_patterns(0, ["(٤) paragraph"], gujarati_context=True)
        assert result.corrected_lines[0].startswith("(૪)")

    def test_devanagari_digits_to_gujarati_digits(self):
        from agent.phase4_patterns import apply_patterns
        result = apply_patterns(0, ["/२०२४"], gujarati_context=True)
        assert "/૨૦૨૪" in result.corrected_lines[0]

    def test_paragraph_marker_sequence_repair_gujarati(self):
        from agent.phase4_patterns import apply_patterns
        lines = [
            "(૧) પ્રથમ",
            "(٤) બીજો",
            "(૩) ત્રીજો",
            "( ક ) ચોથો",
        ]
        result = apply_patterns(0, lines, gujarati_context=True)
        assert result.corrected_lines[0].startswith("(૧)")
        assert result.corrected_lines[1].startswith("(૨)")
        assert result.corrected_lines[2].startswith("(૩)")
        assert result.corrected_lines[3].startswith("(૪)")
        assert any(f.rule == "paragraph_marker_sequence" for f in result.fixes)

    def test_no_false_positives_on_clean_text(self):
        from agent.phase4_patterns import apply_patterns
        clean = "અને છે ના"
        result = apply_patterns(0, [clean], gujarati_context=True)
        # Paragraph marker rule would fire on Gujarati context — acceptable.
        # But char substitution and date/number fixes should NOT fire.
        non_marker_fixes = [f for f in result.fixes if f.rule != "paragraph_marker"]
        assert len(non_marker_fixes) == 0, \
            f"Unexpected fixes on clean Gujarati text: {non_marker_fixes}"


# ===========================================================================
# Phase 5 — Script Repair
# ===========================================================================

class TestPhase5Repair:
    def test_classify_gujarati(self):
        from agent.phase5_repair import classify_script
        assert classify_script("અને છે ના ની નો") == "gujarati"

    def test_classify_devanagari(self):
        from agent.phase5_repair import classify_script
        assert classify_script("विधवा और नहीं") == "devanagari"

    def test_classify_latin(self):
        from agent.phase5_repair import classify_script
        assert classify_script("hello world") == "latin"

    def test_classify_mixed(self):
        from agent.phase5_repair import classify_script
        result = classify_script("અને विधवा")
        assert result == "mixed"

    def test_classify_neutral_numbers(self):
        from agent.phase5_repair import classify_script
        assert classify_script("1234 5678") == "neutral"

    def test_transliterate_known_word(self):
        from agent.phase5_repair import transliterate_devanagari_to_gujarati
        result = transliterate_devanagari_to_gujarati("विधवा")
        # Should contain Gujarati characters
        assert any(0x0A80 <= ord(c) <= 0x0AFF for c in result), \
            f"Expected Gujarati output, got: {result!r}"

    def test_repair_devanagari_line(self):
        from agent.phase5_repair import repair_page
        lines = ["normal gujarati", "विधवा", "more gujarati"]
        result = repair_page(0, lines)
        assert len(result.repairs) == 1
        assert result.repairs[0].line_no == 1
        assert result.repairs[0].method == "transliteration"
        # The repaired line should have fewer Devanagari chars
        from agent.phase5_repair import classify_script
        assert classify_script(result.repaired_lines[1]) != "devanagari"

    def test_repair_birva_signature_lines(self):
        """Specifically test the known Birva error lines."""
        from agent.phase5_repair import repair_page
        lines = [
            "(બિરવા (ચાર્મી) તે માલવ રસેશભાઇ શાહની",
            "विधवा)",                       # line 2 — Devanagari bleed
            "वांधेहारूनी भढी",             # line 3 — Devanagari signature
        ]
        result = repair_page(0, lines)
        assert len(result.repairs) == 2, f"Expected 2 repairs, got {len(result.repairs)}"


# ===========================================================================
# Phase 6 — Structured Output
# ===========================================================================

class TestPhase6Output:
    def _make_mock_scoring(self, page_idx: int, score: float):
        from agent.phase2_multicrop import CropCandidate
        from agent.phase3_scoring import ScoringResult
        from surya.recognition.schema import OCRResult, TextLine

        tl = TextLine(text="test line", polygon=[[0,0],[1,0],[1,1],[0,1]],
                      confidence=score, chars=[])
        ocr_result = OCRResult(text_lines=[tl], image_bbox=[0,0,100,100])
        candidate = CropCandidate(variant="default", pad_px=0, ocr_result=ocr_result)

        return ScoringResult(
            page_idx=page_idx,
            winner=candidate,
            winner_score=score,
            winner_signals={"ocr_confidence": score, "script_purity": score,
                            "matra_density": score, "dict_hits": score},
            all_scores=[("default", score)],
            needs_retry=score < 0.70,
        )

    def _make_mock_pattern(self, page_idx: int):
        from agent.phase4_patterns import PatternResult
        return PatternResult(page_idx=page_idx, corrected_lines=["test line"], fixes=[])

    def _make_mock_repair(self, page_idx: int):
        from agent.phase5_repair import RepairResult
        return RepairResult(page_idx=page_idx, repaired_lines=["test line"], repairs=[])

    def test_all_files_created(self):
        from agent.phase6_output import write_outputs
        with tempfile.TemporaryDirectory() as tmpdir:
            result = write_outputs(
                name="TestDoc",
                output_dir=tmpdir,
                scoring_results=[self._make_mock_scoring(0, 0.85)],
                pattern_results=[self._make_mock_pattern(0)],
                repair_results=[self._make_mock_repair(0)],
            )
            assert Path(result["corrected_md"]).exists()
            assert Path(result["diff_md"]).exists()
            assert Path(result["review_queue"]).exists()

    def test_review_queue_populated_for_low_score(self):
        from agent.phase6_output import write_outputs
        with tempfile.TemporaryDirectory() as tmpdir:
            result = write_outputs(
                name="TestDoc",
                output_dir=tmpdir,
                scoring_results=[self._make_mock_scoring(0, 0.40)],  # below threshold
                pattern_results=[self._make_mock_pattern(0)],
                repair_results=[self._make_mock_repair(0)],
            )
            queue = json.loads(Path(result["review_queue"]).read_text())
            assert len(queue) >= 1
            assert queue[0]["reason"] == "page_score_below_threshold"

    def test_corrected_md_contains_page_header(self):
        from agent.phase6_output import write_outputs
        with tempfile.TemporaryDirectory() as tmpdir:
            result = write_outputs(
                name="TestDoc",
                output_dir=tmpdir,
                scoring_results=[self._make_mock_scoring(0, 0.85)],
                pattern_results=[self._make_mock_pattern(0)],
                repair_results=[self._make_mock_repair(0)],
            )
            md = Path(result["corrected_md"]).read_text()
            assert "--- Page 1 ---" in md

    def test_phase6_output_has_no_html_tags(self):
        from agent.phase6_output import write_outputs
        from agent.phase4_patterns import PatternResult
        from agent.phase5_repair import RepairResult

        with tempfile.TemporaryDirectory() as tmpdir:
            result = write_outputs(
                name="TestDoc",
                output_dir=tmpdir,
                scoring_results=[self._make_mock_scoring(0, 0.85)],
                pattern_results=[PatternResult(page_idx=0, corrected_lines=["<b>મામલતદાર</b>"], fixes=[])],
                repair_results=[RepairResult(page_idx=0, repaired_lines=["<b>મામલતદાર</b>"], repairs=[])],
            )

            md = Path(result["corrected_md"]).read_text(encoding="utf-8")
            assert "<b>" not in md
            assert "</b>" not in md


# ===========================================================================
# Run Agent CLI / Runtime Helpers
# ===========================================================================

class TestRunAgent:
    def test_production_mode_defaults(self):
        from agent.run_agent import _resolve_runtime_options

        resolved = _resolve_runtime_options(no_multicrop=True, production=True)

        assert resolved["no_multicrop"] is False
        assert resolved["notes"], "Expected a production-mode override note"

    def test_production_summary_emitted(self):
        from agent.run_agent import _write_run_summary

        with tempfile.TemporaryDirectory() as tmpdir:
            from agent.phase2_multicrop import CropCandidate
            from agent.phase3_scoring import ScoringResult
            from agent.phase4_patterns import PatternResult
            from agent.phase5_repair import RepairResult
            from surya.recognition.schema import OCRResult, TextLine

            tl = TextLine(
                text="sample",
                polygon=[[0, 0], [1, 0], [1, 1], [0, 1]],
                confidence=0.9,
                chars=[],
            )
            ocr_result = OCRResult(text_lines=[tl], image_bbox=[0, 0, 10, 10])
            candidate = CropCandidate(variant="default", pad_px=0, ocr_result=ocr_result)
            scoring = ScoringResult(
                page_idx=0,
                winner=candidate,
                winner_score=0.9,
                winner_signals={
                    "ocr_confidence": 0.9,
                    "script_purity": 0.9,
                    "matra_density": 0.9,
                    "dict_hits": 0.9,
                },
                all_scores=[("default", 0.9)],
                needs_retry=False,
            )

            summary_path = _write_run_summary(
                output_dir=Path(tmpdir),
                name="Doc",
                production=True,
                primary_script="gujarati",
                threshold=0.7,
                scoring_results=[scoring],
                pattern_results=[PatternResult(page_idx=0, corrected_lines=["sample"], fixes=[])],
                repair_results=[RepairResult(page_idx=0, repaired_lines=["sample"], repairs=[])],
                review_items=0,
                notes=[],
            )

            summary = json.loads(Path(summary_path).read_text(encoding="utf-8"))
            assert summary["production_mode"] is True
            assert summary["pages_processed"] == 1
            assert "avg_winner_score" in summary

    def test_compute_page_retry_pad_increases_for_low_confidence(self):
        from agent.run_agent import _compute_page_retry_pad

        low_conf_pad = _compute_page_retry_pad(0.30, attempt=1)
        mid_conf_pad = _compute_page_retry_pad(0.60, attempt=1)
        high_conf_pad = _compute_page_retry_pad(0.90, attempt=1)

        assert low_conf_pad > mid_conf_pad >= high_conf_pad

    def test_compute_page_retry_pad_capped(self):
        from agent.run_agent import _compute_page_retry_pad
        assert _compute_page_retry_pad(0.10, attempt=10) == 120
