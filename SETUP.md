# Setup Guide — Gujarati Legal OCR Pipeline

This guide will help you clone, set up, and run the Gujarati Legal OCR correction pipeline built on top of [Surya OCR](https://github.com/VikParuchuri/surya).

---

## Prerequisites

| Requirement | Version |
|---|---|
| Python | 3.10+ |
| Git | Any recent version |
| GPU (recommended) | NVIDIA with CUDA support (CPU works but is slow) |
| OS | Windows / Linux / macOS |

---

## 1. Clone the Repository

```bash
git clone https://github.com/<your-username>/surya-ocr-gujarati.git
cd surya-ocr-gujarati
```

---

## 2. Create a Virtual Environment

```bash
# Using Python venv
python -m venv .venv

# Activate it
# Windows (PowerShell):
.venv\Scripts\Activate.ps1

# Windows (CMD):
.venv\Scripts\activate.bat

# Linux / macOS:
source .venv/bin/activate
```

---

## 3. Install Dependencies

This project uses [Poetry](https://python-poetry.org/) for dependency management.

### Option A: Using Poetry (recommended)

```bash
# Install Poetry if you don't have it
pip install poetry

# Install all dependencies (main + dev)
poetry install --with dev

# Activate the Poetry shell
poetry shell
```

### Option B: Using pip directly

```bash
# Install PyTorch first (pick the right variant for your system)
# GPU (CUDA 12.6):
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu126

# CPU only:
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu

# Then install Surya OCR and dependencies
pip install -e .
pip install rapidfuzz pytest tabulate streamlit pymupdf datasets pdftext
```

---

## 4. Environment Configuration (Optional)

Create a `.env` file in the project root to customize settings:

```bash
cp .env.example .env
```

Key environment variables (all optional):

```env
# Device selection (auto-detected if not set)
TORCH_DEVICE=cuda

# Batch sizes (adjust based on your GPU VRAM)
RECOGNITION_BATCH_SIZE=512   # ~40MB VRAM per item
DETECTOR_BATCH_SIZE=36       # ~440MB VRAM per item

# Model compilation for speed (optional)
COMPILE_ALL=false
```

---

## 5. Model Weights

Model weights download **automatically** on first run. No manual setup needed.

If you're behind a firewall, models are hosted on Hugging Face. Ensure access to `huggingface.co`.

---

## 6. Test PDFs

Test PDF files are **not included** in the repository (they are large binary files). To set up test data:

1. Create a `pdf_for_testing/` directory in the project root
2. Place your Gujarati legal PDF documents there
3. The pipeline expects scanned legal documents in Gujarati script

```bash
mkdir pdf_for_testing
# Copy your PDFs into pdf_for_testing/
```

---

## 7. Running the Pipeline

### Quick test (fast path — no re-OCR)

If you already have a `results.json` from a previous Surya OCR run:

```bash
python -m agent.run_agent \
    --input path/to/results_dir \
    --output-dir output/corrected \
    --no-multicrop
```

### Full pipeline (multi-crop OCR + corrections)

```bash
python -m agent.run_agent \
    --input pdf_for_testing/Bardoli.pdf \
    --output-dir results/Bardoli \
    --threshold 0.70
```

### Production mode with regression gate

```bash
python -m agent.run_gate \
    --input pdf_for_testing/Bardoli.pdf \
    --output-dir results/gated_output \
    --threshold 0.70
```

---

## 8. Running Tests

```bash
# Run all tests
pytest

# Run only the agent correction tests
pytest tests/test_agent.py -v

# Run a specific test
pytest tests/test_agent.py -k "test_known_token_fixes" -v
```

---

## 9. Project Structure

```
├── agent/                    # OCR correction pipeline (6 phases)
│   ├── phase1_ingest.py      # PDF ingestion & rasterization
│   ├── phase2_multicrop.py   # Multi-crop OCR extraction
│   ├── phase3_scoring.py     # Confidence scoring & candidate ranking
│   ├── phase4_patterns.py    # Deterministic pattern corrections
│   ├── phase5_repair.py      # Script detection & Devanagari→Gujarati repair
│   ├── phase6_output.py      # Markdown output & review queue generation
│   ├── run_agent.py          # Main CLI entry point
│   └── run_gate.py           # Production gate with regression checks
├── benchmark/                # Benchmark scripts for evaluation
│   ├── recognition.py        # OCR recognition benchmark
│   └── utils/                # Scoring, metrics, and verification utilities
├── surya/                    # Core Surya OCR library (modified for Gujarati)
├── tests/                    # Test suite
│   └── test_agent.py         # Agent pipeline regression tests
├── plans/                    # Implementation plans & checklists
├── static/                   # Documentation images & fonts
├── pyproject.toml            # Project config & dependencies
├── pytest.ini                # Test configuration
└── SETUP.md                  # This file
```

---

## 10. Pipeline Phases

The correction agent runs a **six-phase pipeline**:

| Phase | Name | Description |
|---|---|---|
| 1 | **Ingest** | Rasterize PDF at multiple DPIs (96, 192, 300) |
| 2 | **Multi-crop** | Run OCR at 3 different crop margins to get candidates |
| 3 | **Scoring** | Score candidates using Gujarati cluster validity signals |
| 4 | **Patterns** | Apply deterministic corrections (token maps, markers, numerals) |
| 5 | **Script Repair** | Detect & fix Devanagari script bleed into Gujarati text |
| 6 | **Output** | Generate corrected markdown, diff report, and review queue |

---

## 11. Contributing

1. Create a feature branch: `git checkout -b feature/your-feature`
2. Make your changes
3. Run tests: `pytest`
4. Commit with descriptive messages
5. Push and create a Pull Request

### Code style
- Follow existing patterns in the codebase
- Add tests for new correction rules in `tests/test_agent.py`
- Document new token fixes with comments explaining the OCR confusion

---

## Troubleshooting

### "CUDA out of memory"
Reduce batch sizes via environment variables:
```bash
RECOGNITION_BATCH_SIZE=128 python -m agent.run_agent ...
```

### Empty OCR output on Windows
Don't manually set `OMP_NUM_THREADS` or `MKL_NUM_THREADS` — let the library manage parallelism.

### Model download fails
Set `HF_HOME` to a writable directory:
```bash
HF_HOME=./model_cache python -m agent.run_agent ...
```
