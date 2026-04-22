# User Guide

This guide explains what the project does, how it works, and the main commands you can run from creating a virtual environment to extracting text from a PDF.

All commands below use `python`, assuming your virtual environment is already activated.

## What This Project Does

This project is an OCR pipeline for documents such as PDFs and scanned images.

It has two layers:

1. `surya/`
   The base OCR engine. It detects text on a page, reads that text, and can also detect layout, reading order, tables, and LaTeX.

2. `agent/`
   A correction pipeline on top of Surya. It is designed to improve OCR quality for production-style documents, especially Gujarati legal and government documents.

In simple terms:

- `surya` = reads the page
- `agent` = reviews and improves what was read

## How The Project Works

When you run OCR on a PDF, the project works like this:

1. The PDF is opened and each page is converted into an image.
2. A text detection model finds where the text lines are.
3. A recognition model reads the text inside those detected regions.
4. Raw OCR output is written to:
   - `results.json`
   - `*_extracted.md`
5. The correction agent can then do a second pass:
   - tries multiple crop styles
   - scores which version looks best
   - fixes common OCR mistakes
   - repairs script confusion such as Gujarati vs Devanagari
   - writes final corrected text and review files

## Main Output Files

### Raw Surya OCR output

- `results.json`
  Raw structured OCR output with text, boxes, confidence, and page info.
- `*_extracted.md`
  Plain extracted text by page.

### Agent pipeline output

- `*_corrected.md`
  Final corrected text.
- `*_diff.md`
  Shows what the correction pipeline changed.
- `*_review_queue.json`
  Flags pages or lines that may need manual review.
- `*_run_summary.json`
  Summary of scores and fixes.

## Project Folders You’ll Use Most

- `pdf_for_testing/`
  Sample PDFs to run OCR on.
- `results/`
  OCR and corrected outputs.
- `surya/`
  Main OCR engine code.
- `agent/`
  Correction pipeline code.
- `tests/`
  Automated tests.

## Setup

## 1. Create a virtual environment

On Windows PowerShell:

```powershell
python -m venv .venv
```

## 2. Activate the virtual environment

```powershell
.\.venv\Scripts\Activate.ps1
```

After activation, `python` and `pip` will use that virtual environment.

## 3. Install dependencies

If you are using the project repo directly:

```powershell
pip install -e .
```

If that does not install everything you need, install the main dependencies manually:

```powershell
pip install torch transformers pydantic pydantic-settings python-dotenv pillow pypdfium2 filetype click platformdirs opencv-python-headless einops
```

Optional development tools:

```powershell
pip install pytest streamlit pdftext
```

## Important Note About Models

The first time you run OCR, Surya may try to download model weights.

So for a fresh setup, internet access may be required the first time.

## Basic Commands

## 1. Raw OCR text extraction from a PDF

This is the main raw extraction command:

```powershell
python ocr_text.py "pdf_for_testing/Birva.pdf" --output_dir "results"
```

This writes output under a folder like:

```text
results/Birva/
```

Typical files created:

- `results/Birva/results.json`
- `results/Birva/Birva_extracted.md`

## 2. Raw OCR using module entrypoint

You can also run the script module directly:

```powershell
python -m surya.scripts.ocr_text "pdf_for_testing/Birva.pdf" --output_dir "results"
```

## 3. Detect text boxes only

```powershell
python detect_text.py "pdf_for_testing/Birva.pdf" --output_dir "results"
```

## 4. Detect layout

```powershell
python detect_layout.py "pdf_for_testing/Birva.pdf" --output_dir "results"
```

## 5. Table recognition

```powershell
python table_recognition.py "pdf_for_testing/Birva.pdf" --output_dir "results"
```

## 6. LaTeX OCR

```powershell
python ocr_latex.py "path_to_image_or_pdf" --output_dir "results"
```

## Recommended Production OCR Command

For complex PDFs, the recommended final command is the correction agent:

```powershell
python -m agent.run_agent --input "pdf_for_testing/Birva.pdf" --output-dir "results/compare_abcd/current_abcd" --production
```

This does:

- PDF ingest
- multi-crop OCR
- scoring
- retry on weak pages
- pattern fixes
- script repair
- final corrected output

Typical output files:

- `results/compare_abcd/current_abcd/Birva_corrected.md`
- `results/compare_abcd/current_abcd/Birva_diff.md`
- `results/compare_abcd/current_abcd/Birva_review_queue.json`
- `results/compare_abcd/current_abcd/Birva_run_summary.json`

## Fast Path: Run Agent On Existing OCR Output

If raw OCR has already been generated and you want to run only the correction layer:

```powershell
$env:PYTHONUTF8="1"
python -m agent.run_agent --input "results/Birva" --output-dir "results/compare_abcd/current_abcd" --no-multicrop --write-summary
```

Use this when:

- you already have `results.json`
- you want to avoid running OCR again
- you want corrected output from saved OCR

Expected input inside the folder:

- `results.json`
- usually `*_extracted.md`

## Example End-to-End Workflow

## Option A: One-step production workflow

Run directly on the PDF:

```powershell
python -m agent.run_agent --input "pdf_for_testing/Birva.pdf" --output-dir "results/compare_abcd/current_abcd" --production
```

Then open:

- `results/compare_abcd/current_abcd/Birva_corrected.md`

## Option B: Two-step workflow

Step 1: raw OCR

```powershell
python ocr_text.py "pdf_for_testing/Birva.pdf" --output_dir "results"
```

Step 2: correction pipeline on saved OCR

```powershell
$env:PYTHONUTF8="1"
python -m agent.run_agent --input "results/Birva" --output-dir "results/compare_abcd/current_abcd" --no-multicrop --write-summary
```

## Useful Flags

### Raw OCR

Disable math recognition:

```powershell
python ocr_text.py "pdf_for_testing/Birva.pdf" --output_dir "results" --disable_math
```

Save debug images:

```powershell
python ocr_text.py "pdf_for_testing/Birva.pdf" --output_dir "results" --images
```

Run only selected pages:

```powershell
python ocr_text.py "pdf_for_testing/Birva.pdf" --output_dir "results" --page_range "0,2-3"
```

### Agent pipeline

Run without the extra re-OCR crop stage:

```powershell
python -m agent.run_agent --input "results/Birva" --output-dir "results/corrected" --no-multicrop
```

Change retry threshold:

```powershell
python -m agent.run_agent --input "pdf_for_testing/Birva.pdf" --output-dir "results/corrected" --threshold 0.70
```

Write summary JSON:

```powershell
python -m agent.run_agent --input "results/Birva" --output-dir "results/corrected" --no-multicrop --write-summary
```

## How To Verify Accuracy

For large PDFs, do not manually verify every line first.

Use the review outputs:

1. Open `*_run_summary.json`
   Check:
   - `avg_winner_score`
   - `pages_below_threshold`
   - `review_items`

2. Open `*_review_queue.json`
   Review the flagged pages or lines first.

3. Open `*_diff.md`
   See exactly what the correction pipeline changed.

4. Spot-check the original PDF against `*_corrected.md`
   Focus on:
   - names
   - dates
   - case or note numbers
   - amounts
   - paragraph numbering
   - mixed-script lines

## Common Errors and What They Mean

### `ModuleNotFoundError`

A dependency is missing from the active virtual environment.

Fix:

```powershell
pip install -e .
```

### Model download errors

The OCR model weights may not be downloaded yet, or the machine may not have network access.

If the machine cannot access the model host, raw OCR on a new machine may fail until the weights are available locally.

### Unicode decode issues on Windows

If you run the correction pipeline on existing OCR output and hit encoding issues, set UTF-8:

```powershell
$env:PYTHONUTF8="1"
```

Then rerun the command.

## Quick Command Reference

Create venv:

```powershell
python -m venv .venv
```

Activate venv:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install project:

```powershell
pip install -e .
```

Raw OCR:

```powershell
python ocr_text.py "pdf_for_testing/Birva.pdf" --output_dir "results"
```

Production OCR:

```powershell
python -m agent.run_agent --input "pdf_for_testing/Birva.pdf" --output-dir "results/compare_abcd/current_abcd" --production
```

Correction from existing OCR:

```powershell
$env:PYTHONUTF8="1"
python -m agent.run_agent --input "results/Birva" --output-dir "results/compare_abcd/current_abcd" --no-multicrop --write-summary
```

## Recommended Starting Point

If you just want the final extracted text from a PDF, use this:

```powershell
python -m agent.run_agent --input "pdf_for_testing/Birva.pdf" --output-dir "results/compare_abcd/current_abcd" --production
```

If you want to inspect the raw OCR before correction, use this first:

```powershell
python ocr_text.py "pdf_for_testing/Birva.pdf" --output_dir "results"
```
