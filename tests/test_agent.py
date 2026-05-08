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
# Phase 2 — Multi-crop Extraction
# ===========================================================================

class TestPhase2Multicrop:
    def test_segment_fallback_bboxes_split_multiple_lines(self):
        from PIL import Image, ImageDraw

        from agent.phase2_multicrop import _segment_fallback_bboxes

        image = Image.new("RGB", (240, 180), "white")
        draw = ImageDraw.Draw(image)
        draw.rectangle((20, 20, 210, 34), fill="black")
        draw.rectangle((30, 70, 220, 86), fill="black")
        draw.rectangle((25, 125, 180, 140), fill="black")

        bboxes = _segment_fallback_bboxes(image)

        assert len(bboxes) >= 3
        assert bboxes[0][1] < bboxes[1][1] < bboxes[2][1]

    def test_empty_detection_falls_back_to_segmented_ocr(self):
        from PIL import Image

        from agent.phase2_multicrop import _run_ocr_on_images
        from surya.recognition.schema import OCRResult, TextLine

        empty_result = OCRResult(text_lines=[], image_bbox=[0, 0, 100, 100])
        fallback_result = OCRResult(
            text_lines=[
                TextLine(
                    text="ગુજરાતી લખાણ",
                    polygon=[[0, 0], [100, 0], [100, 100], [0, 100]],
                    confidence=0.9,
                    chars=[],
                )
            ],
            image_bbox=[0, 0, 100, 100],
        )

        predictors = MagicMock()
        predictors.rec = MagicMock(side_effect=[[empty_result], [fallback_result]])

        image_96 = Image.new("RGB", (100, 100), "white")
        image_192 = Image.new("RGB", (200, 200), "white")
        results = _run_ocr_on_images([image_96], [image_192], predictors)

        assert len(results[0].text_lines) == 1
        assert results[0].text_lines[0].text == "ગુજરાતી લખાણ"

        first_call = predictors.rec.call_args_list[0]
        assert first_call.kwargs["task_names"][0] == "ocr_with_boxes"
        assert first_call.kwargs["det_predictor"] is predictors.det

        second_call = predictors.rec.call_args_list[1]
        assert second_call.args[0][0].size == (200, 200)
        assert second_call.kwargs["task_names"][0] == "ocr_with_boxes"
        assert len(second_call.kwargs["bboxes"][0]) >= 1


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
        assert {
            "ocr_confidence",
            "script_purity",
            "gujarati_block_ratio",
            "matra_density",
            "dict_hits",
            "mixed_script_penalty",
            "paragraph_marker_quality",
            "marker_anomaly_penalty",
            "consonant_cluster_validity",
        }.issubset(set(signals.keys()))

    def test_consonant_cluster_validity_prefers_clean_tokens(self):
        from agent.phase3_scoring import _consonant_cluster_validity_signal
        good = self._make_candidate(["ગુજરાત", "પ્રમાણે"])
        bad = self._make_candidate(["ગુ્જરાત", "અા"])
        assert _consonant_cluster_validity_signal(good) > _consonant_cluster_validity_signal(bad)

    def test_retry_reason_for_poor_consonant_clusters(self):
        from agent.phase2_multicrop import PageCandidates
        from agent.phase3_scoring import score_page
        noisy = self._make_candidate(["્્", "અા્", "ગુ્ા", "્ર"], [0.95, 0.95, 0.95, 0.95])
        noisy.variant = "default"
        pc = PageCandidates(page_idx=0, candidates=[noisy])
        result = score_page(pc)
        assert "poor_consonant_clusters" in result.retry_reasons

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

    def test_no_false_positives_on_clean_text(self):
        from agent.phase4_patterns import apply_patterns
        clean = "અને છે ના"
        result = apply_patterns(0, [clean], gujarati_context=True)
        # Paragraph marker rule would fire on Gujarati context — acceptable.
        # But char substitution and date/number fixes should NOT fire.
        non_marker_fixes = [f for f in result.fixes if f.rule != "paragraph_marker"]
        assert len(non_marker_fixes) == 0, \
            f"Unexpected fixes on clean Gujarati text: {non_marker_fixes}"

    def test_known_token_fix_applied(self):
        from agent.phase4_patterns import apply_patterns
        result = apply_patterns(0, ["નોંઘ રજસ્ટર્ડ સંયુકત"], gujarati_context=True)
        out = result.corrected_lines[0]
        assert "નોંધ" in out
        assert "રજિસ્ટર્ડ" in out
        assert "સંયુક્ત" in out

    def test_duplicate_paragraph_sequence_is_incremented(self):
        from agent.phase4_patterns import apply_patterns
        lines = ["(૧) પહેલા", "(૧) બીજું"]
        result = apply_patterns(0, lines, gujarati_context=True)
        assert result.corrected_lines[1].startswith("(૨)")
        assert any(f.rule == "paragraph_sequence_normalized" for f in result.fixes)

    def test_arabic_indic_marker_is_normalized(self):
        from agent.phase4_patterns import apply_patterns
        result = apply_patterns(0, ["(٤) મુદ્દો"], gujarati_context=True)
        assert result.corrected_lines[0].startswith("(૪)")

    def test_weird_marker_ka_is_normalized(self):
        from agent.phase4_patterns import apply_patterns
        result = apply_patterns(0, ["( ક ) મુદ્દો"], gujarati_context=True)
        assert result.corrected_lines[0].startswith("(૬)")

    def test_html_tag_cleanup(self):
        from agent.phase4_patterns import apply_patterns
        result = apply_patterns(0, ["અરજી <b>,</b> સુધારો"], gujarati_context=True)
        assert "<b>" not in result.corrected_lines[0]
        assert "</b>" not in result.corrected_lines[0]

    def test_bardoli_specific_token_fixes(self):
        from agent.phase4_patterns import apply_patterns
        result = apply_patterns(0, ["સૃપ્રિમ ટ્રકડા ભોગવડો"], gujarati_context=True)
        out = result.corrected_lines[0]
        assert "સુપ્રિમ" in out
        assert "ટુકડા" in out
        assert "ભોગવટો" in out

    def test_babat_label_reordered(self):
        from agent.phase4_patterns import apply_patterns
        lines = ["જમીન માપણી અંગે અરજી", "બાબત:-"]
        result = apply_patterns(0, lines, gujarati_context=True)
        assert result.corrected_lines[0].startswith("બાબત:- ")
        assert result.corrected_lines[1] == ""
        assert any(f.rule == "babat_label_reorder" for f in result.fixes)


# Additional Phase 4 coverage
    def test_legal_lexicon_fix_applied_conservatively(self):
        from agent.phase4_patterns import apply_patterns
        result = apply_patterns(0, ["પ્રમાણે ટ્રાન્સફરર મંજૂર"], gujarati_context=True)
        assert "ટ્રાન્સફર" in result.corrected_lines[0]
        assert any("legal_lexicon_fix" in f.rule for f in result.fixes)

    def test_document_consistency_lock_normalizes_repeated_variant(self):
        from agent.phase4_patterns import PatternResult, apply_document_consistency
        results = [
            PatternResult(page_idx=0, corrected_lines=["ટ્રાન્સફર કરવો"], fixes=[]),
            PatternResult(page_idx=1, corrected_lines=["ટ્રાન્સફરર નોંધ"], fixes=[]),
            PatternResult(page_idx=2, corrected_lines=["ટ્રાન્સફર મંજૂર"], fixes=[]),
        ]
        updated = apply_document_consistency(results)
        assert "ટ્રાન્સફર" in updated[1].corrected_lines[0]
        assert any(f.rule == "document_consistency_lock" for f in updated[1].fixes)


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

    def test_mixed_token_low_confidence_is_repaired(self):
        from agent.phase5_repair import repair_page, classify_script
        lines = ["પ्रमાણે"]
        result = repair_page(0, lines, line_confidences=[0.40])
        assert result.repaired_lines[0] != lines[0]
        assert classify_script(result.repaired_lines[0]) != "mixed"
        assert len(result.repairs) == 1

    def test_mixed_token_high_confidence_is_preserved(self):
        from agent.phase5_repair import repair_page
        lines = ["પ्रमાણે"]
        result = repair_page(0, lines, line_confidences=[0.95])
        assert result.repaired_lines[0] == "પ्रमાણે"
        assert len(result.repairs) == 0

    def test_devanagari_line_repaired_even_when_high_confidence(self):
        from agent.phase5_repair import repair_page
        lines = ["प्रमाणे"]
        result = repair_page(0, lines, line_confidences=[0.95])
        assert result.repaired_lines[0] == "પ્રમાણે"
        assert len(result.repairs) == 1


    def test_detect_script_segments_marks_mixed_tokens(self):
        from agent.phase5_repair import detect_script_segments
        segments = detect_script_segments("અરજી प्रमाणे નોંધ")
        assert len(segments) == 3
        assert segments[1].script in {"devanagari", "mixed"}
        assert segments[1].devanagari_letters > 0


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
            winner_score_delta=0.0,
            retry_reasons=["low_score"] if score < 0.70 else [],
        )

    def _make_mock_pattern(self, page_idx: int):
        from agent.phase4_patterns import PatternResult
        return PatternResult(page_idx=page_idx, corrected_lines=["test line"], fixes=[])

    def _make_mock_pattern_with_high_risk_fix(self, page_idx: int):
        from agent.phase4_patterns import PatternResult, PatternFix
        return PatternResult(
            page_idx=page_idx,
            corrected_lines=["બાબત:- test line"],
            fixes=[
                PatternFix(
                    line_no=0,
                    original="test line||બાબત:-",
                    corrected="બાબત:- test line",
                    rule="babat_label_reorder",
                )
            ],
        )

    def _make_mock_repair(self, page_idx: int):
        from agent.phase5_repair import RepairResult
        return RepairResult(page_idx=page_idx, repaired_lines=["test line"], repairs=[])

    def _make_mock_repair_with_item(self, page_idx: int):
        from agent.phase5_repair import RepairResult, ScriptRepair
        return RepairResult(
            page_idx=page_idx,
            repaired_lines=["ટેસ્ટ"],
            repairs=[
                ScriptRepair(
                    line_no=0,
                    original="विधवा",
                    repaired="વિધવા",
                    script_detected="devanagari",
                    method="transliteration",
                )
            ],
        )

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

    def test_review_queue_contains_high_risk_fix_and_script_repair(self):
        from agent.phase6_output import write_outputs
        with tempfile.TemporaryDirectory() as tmpdir:
            result = write_outputs(
                name="TestDoc",
                output_dir=tmpdir,
                scoring_results=[self._make_mock_scoring(0, 0.90)],
                pattern_results=[self._make_mock_pattern_with_high_risk_fix(0)],
                repair_results=[self._make_mock_repair_with_item(0)],
            )
            queue = json.loads(Path(result["review_queue"]).read_text())
            reasons = {item["reason"] for item in queue}
            assert "high_risk_pattern_fix" in reasons
            assert "script_repair_verification" in reasons

    def test_compute_page_retry_pad_increases_for_low_confidence(self):
        from agent.run_agent import _compute_page_retry_pad

        low_conf_pad = _compute_page_retry_pad(0.30, attempt=1)
        mid_conf_pad = _compute_page_retry_pad(0.60, attempt=1)
        high_conf_pad = _compute_page_retry_pad(0.90, attempt=1)

        assert low_conf_pad > mid_conf_pad >= high_conf_pad

    def test_compute_page_retry_pad_capped(self):
        from agent.run_agent import _compute_page_retry_pad
        assert _compute_page_retry_pad(0.10, attempt=10) == 120
