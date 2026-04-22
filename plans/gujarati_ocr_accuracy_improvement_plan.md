# Gujarati OCR Accuracy Improvement Plan (Legacy Font PDFs)

Date: 2026-04-22
Scope: Gujarati legal PDFs typed in legacy fonts (Surya/LMG/Sulekh-like)
Primary KPI: Reduce extraction errors from ~1.9-2.0 errors/page to <=0.5 errors/page in production-like benchmark set.

## 1. Objectives and Targets

1. Phase-1 target (2 weeks): <=0.8 errors/page on Bardoli-class documents.
2. Phase-2 target (4-6 weeks): <=0.5 errors/page across at least 3 document families.
3. Stretch target: <=0.2 errors/page on stable template documents with known font profiles.

## 2. Observed Error Modes

1. Wrong consonant substitution (visual glyph confusion).
2. Wrong character confusion (e.g., ધ vs ઘ).
3. Missing vowel signs (matra drops).
4. Missing half-consonant/halant.
5. Character insertion/swap inside names.
6. Unwanted intra-token spacing.
7. Numbering/section mismatch.
8. Structural reorder of labels and headers.
9. Truncated first character of line.

## 3. Strategy: Decode-First, OCR-Second

1. Route each page into one of three paths:
   - Decode-first (text PDF with legacy embedded font)
   - OCR-first (image-only scan)
   - Hybrid (mixed text/image regions)
2. Apply deterministic post-repair rules and structural validators after extraction.
3. Use confidence-based review queue for only risky lines.

## 4. Workstreams

### WS-A: Baseline and Metrics

1. Build benchmark set (>=40 pages): Bardoli + at least 2 additional docs.
2. Track per run:
   - Character Error Rate (CER)
   - Word Error Rate (WER)
   - Errors per page
   - Per-category error counts for all 9 known types
3. Store run outputs and diffs for regression tracking.

### WS-B: Legacy Font Decoder

1. Detect and log embedded font metadata (font family, span map, text object order).
2. Build font-profile registry and conversion adapters.
3. Apply font-specific mapping tables and Unicode normalization.
4. Add fallback converter adapter if internal mapping coverage is low.

### WS-C: Routing and Confidence

1. Implement page-level routing (decode vs OCR vs hybrid).
2. Emit confidence signals:
   - Mapping coverage score (decode path)
   - OCR token confidence + line confidence (OCR path)
3. Route low-confidence segments to repair/review.

### WS-D: OCR Hardening (When OCR is unavoidable)

1. Render at 300-400 DPI.
2. Deskew + adaptive binarization + contrast normalization.
3. Preserve Gujarati stroke details (avoid over-denoising).
4. Keep layout blocks before text merge to prevent reorder issues.

### WS-E: Deterministic Repair Layer

1. Implement error-map substitutions for recurrent confusions.
2. Add constrained rules for:
   - Matra restoration
   - Halant restoration
   - Name token normalization
3. Add section numbering and attachment consistency validator.
4. Add structural validators for complaint heading/body label order.

### WS-F: Lexicon and Entity Consistency

1. Maintain Gujarati legal vocabulary list.
2. Maintain names/entities consistency per document.
3. Enforce repeated entity normalization across pages.

### WS-G: Human-in-the-loop Review

1. Generate minimal review queue only for high-risk lines.
2. Include reason codes (low confidence/rule conflict/numbering anomaly).
3. Feed approved corrections back into mapping/rules/lexicon.

## 5. Rollout Timeline

### Week 1

1. Build benchmark harness and metrics reporting.
2. Implement font inspection + basic decode adapter.
3. Validate on Bardoli baseline and report current delta.

### Week 2

1. Implement routing engine and confidence logging.
2. Add deterministic repair pack for top 9 errors.
3. Add numbering + structural validators.

### Week 3

1. OCR hardening tuning for scan-only pages.
2. Add lexicon/entity consistency layer.
3. Add review queue UI/data output and close-loop learning.

### Week 4

1. Regression suite stabilization.
2. Cross-document validation on >=3 document families.
3. Promote to default pipeline after target gate is met.

## 6. Risks and Mitigations

1. Risk: Wrong font profile selected.
   - Mitigation: font signature checks + fallback route + low-confidence flag.
2. Risk: Over-correction by rules.
   - Mitigation: context-aware constraints + whitelist/blacklist tests.
3. Risk: Template drift across legal formats.
   - Mitigation: per-template structural validators with optional activation.

## 7. Definition of Done

1. Bardoli benchmark <=0.5 errors/page for two consecutive runs.
2. No critical numbering/section structural mismatches on validation set.
3. Regression suite green across decode, OCR, and hybrid paths.
4. Review queue volume reduced by >=60% from baseline.
