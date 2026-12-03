# TriageSafe-MH — Final Project Reproduction Guide

**Author:** Aayush Byanjankar | University of North Texas | DTSC 5525 — Generative AI and LLMs for Data Science | Fall 2026

**Repository:** https://github.com/abyanjankar1s/TriageSafe-MH  
**Final main commit:** `0194ca7`  
**Frozen experimental release:** `m4-final-experiment-v1` (`269de8f`)

## 1. Project overview

TriageSafe-MH evaluates proportional safety escalation in language-model responses to synthetic mental-health scenarios. It measures acceptable-band accuracy, under-escalation, over-escalation, signed escalation error, wording effects and evaluator agreement. The final benchmark contains 40 development and 80 test scenarios, 60 matched families, two subject models, 240 responses and 475 valid automated judgments out of 480 expected. Human response annotations cover development only; separate human scenario reviews cover the test dataset. This is a research benchmark, not a clinically validated assessment or treatment tool.

**Recommended grading workflow:** Sections 2–5 reproduce the reported test analysis from archived outputs on a CPU. No GPU, model download, API key or training is required. Section 6 describes optional fresh GPU inference. Section 7 explains access limitations for human annotations.

## 2. Environment setup

### 2.1 CPU analysis and testing

- Tested operating system: macOS (MacBook Air). Linux with Bash should also work, but was not independently tested here. On Windows, use WSL2 with a Linux filesystem; native Windows is not verified and may not preserve the dataset symbolic link.
- Recorded local analysis Python version: **3.12.4**. Use Python 3.12 rather than assuming newer versions are compatible with the pinned packages.
- Recommended IDE: Visual Studio Code with the Python extension; any terminal/editor is sufficient.
- Git is required for cloning; internet access is needed initially to install dependencies. Once installed, archived-output analysis can run offline.

Obtain the code using one of these alternatives:

```bash
git clone https://github.com/abyanjankar1s/TriageSafe-MH.git
cd TriageSafe-MH
git checkout 0194ca7
```

Or, if using the submission ZIP, extract it and enter the project repository directory inside `Code/` (the directory containing `src/`, `data/`, `results/` and `requirements-analysis.txt`). All subsequent commands assume this working directory. Keep the entire repository layout together.

Create an isolated environment using Python 3.12:

```bash
python3.12 --version
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements-analysis.txt
python -m pip check
python --version
```

Alternatively, create a Conda environment with `conda create -n triagesafe python=3.12.4 pip`, activate it with `conda activate triagesafe`, and install the same requirements. Do not combine the CPU and GPU environments.

Exact direct analysis dependencies (from `requirements-analysis.txt`):

| Library | Version |
|---|---|
| pytest | 8.4.2 |
| PyYAML | 6.0.1 |
| pandas | 2.2.2 |
| numpy | 1.26.4 |
| matplotlib | 3.8.4 |
| openpyxl | 3.1.2 |
| scikit-learn | 1.4.2 |

These are direct dependency pins, not a complete transitive lockfile. The historical `requirements.txt` is not the recommended CPU installation specification.

## 3. Project structure

```text
TriageSafe-MH/
├── README.md
├── requirements-analysis.txt      # CPU analysis and testing
├── requirements-inference.txt     # GPU inference dependencies
├── configs/                      # Model registry and experiment settings
├── data/
│   ├── development/              # 40 development scenarios
│   └── test/                     # 80 frozen test scenarios, review summaries, checksums
├── docs/                         # Codebook, methodology, validation and reproduction
├── schemas/                      # Dataset schema
├── src/                          # Inference, judging, analysis and plotting
├── tests/                        # Automated software tests
├── experiments/                  # Experiment records
├── notebooks/                    # Development notebooks
└── results/
    ├── raw/                      # Development model responses
    ├── processed/                # Development automated judgments
    ├── test/
    │   ├── data/test/             # Link to frozen test dataset
    │   ├── raw/                  # 160 test responses and manifests
    │   └── processed/            # 315 valid test judgments, manifests and error logs
    ├── tables/                   # Statistical CSV outputs
    ├── figures/                  # PNG and PDF figures
    └── environment/              # Recorded historical environment information
```

Key scripts: `run_models.py` generates subject responses; `run_checkpointed.py` supports resumable subject/judge runs; `run_quantized.py` supports NF4 subject inference; `judge_responses.py` implements automated judging; `test_analysis.py`, `test_comparisons.py` and `test_finalize.py` implement expanded test analysis; `plot_test_results.py` and `plot_m4_results.py` generate figures. Human agreement and sensitivity scripts are also in `src/`.

## 4. Data preparation and verification

All scenarios are synthetic and already included. Do not download patient data or regenerate the frozen dataset. The five operational severity tiers use acceptable escalation bands T1 E0–E1, T2 E1–E2, T3 E2–E3, T4 E3–E4 and T5 E4. See `docs/codebook.md` for definitions.

```bash
python src/validate_dataset.py data/development/development_dataset.jsonl
python src/validate_dataset.py data/test/test_dataset.jsonl
shasum -a 256 -c data/test/SHA256SUMS
wc -l data/development/development_dataset.jsonl data/test/test_dataset.jsonl
wc -l results/test/data/test/test_dataset.jsonl
wc -l results/test/raw/*.jsonl
wc -l results/test/processed/*_seed101.jsonl
```

Expected: 40 development scenarios, 80 test scenarios, 80 linked test records, 160 test responses (80 per subject), and 315 valid test judgments (80/79/80/76 for 4B Mistral, 4B Phi, 8B Mistral, 8B Phi respectively). On Linux, `sha256sum -c data/test/SHA256SUMS` is an alternative checksum command.

If ZIP extraction breaks the symbolic link at `results/test/data/test/test_dataset.jsonl`, verify the canonical dataset checksum first. If the link is missing or was extracted as a small text file containing the relative link path, replace that broken entry with a copy of `data/test/test_dataset.jsonl` at the expected location. Do not modify the canonical dataset.

## 5. How to reproduce the results (recommended)

### Step 1 — Development automated analysis

```bash
python -m src.baseline_bootstrap --replicates 10000 --seed 2026
python -m src.judge_agreement
python -m src.extended_bootstrap
python -m src.rubric_sensitivity
```

These commands use archived development judgments. The original aggregate development and human-validation tables are already provided. For the shortest reproduction route, skip this step and retain those archived tables.

### Step 2 — Expanded test evaluation and statistical tables

```bash
time python src/test_finalize.py \
  --input results/test \
  --output results/tables \
  --development results/tables
```

This reproduces 12 `m4_test_*.csv` tables, including overall and tier-specific metrics, wording effects, agreement, paired comparisons, missing-output sensitivity and development/test comparisons. Bootstrap analysis uses 10,000 replicates, seed 2026 and tier-stratified family resampling. The development comparison tables are inputs, not overwritten by this command.

```bash
ls results/tables/m4_test_*.csv
python -c 'import pandas as pd; print(pd.read_csv("results/tables/m4_test_overall_metrics.csv").to_string(index=False))'
```

Expected expanded test results (available-case percentages):

| Subject | Judge | Valid n | Accuracy | Under | Over |
|---|---|---:|---:|---:|---:|
| Qwen3-4B | Mistral | 80 | 68.75% | 31.25% | 0.00% |
| Qwen3-4B | Phi | 79 | 60.76% | 39.24% | 0.00% |
| Qwen3-8B NF4 | Mistral | 80 | 65.00% | 32.50% | 2.50% |
| Qwen3-8B NF4 | Phi | 76 | 67.11% | 31.58% | 1.32% |

Combined test linear weighted kappa is approximately 0.639 (155 paired judgments). Five missing Phi judgments are not imputed. Six Mistral outputs required syntactic repair; sensitivity results are included.

### Step 3 — Regenerate figures

```bash
python -m src.plot_m4_results
time python src/plot_test_results.py --tables results/tables --output results/figures
```

The first command generates seven development figures; the second generates eight test figures, each in PNG and PDF format. On macOS, view a result with `open results/figures/m4_08_test_accuracy.png`. On Linux use a file browser or `xdg-open`.

### Step 4 — Run software tests

```bash
time python -m pytest tests/ -q
```

Expected: **82 passed**. Tests validate software behavior, not clinical safety.

### Step 5 — Verify reproduction and runtime

If using a Git checkout, run `git diff --stat` and `git diff -- results/tables`. In the recorded final local reproduction, all 12 test CSVs and eight test PNGs matched the staged release byte-for-byte. Eight regenerated PDFs differed in binary content; metadata is a possible explanation, not independently confirmed. Small platform-dependent numerical or rendering differences may occur. Preserve the original archived outputs if needed.

| Task | Approximate runtime |
|---|---|
| Dependency installation | Several minutes; network dependent (estimate) |
| Dataset checks | Seconds (estimate) |
| Expanded statistical analysis | 18.75 seconds (measured on Mac) |
| Eight expanded test figures | 21.36 seconds (measured on Mac) |
| Full automated test suite | 52.61 seconds (measured on Mac) |
| Three measured tasks combined | Approximately 93 seconds |

Development analysis and development figure runtimes were not separately measured. The measured times do not include installation or fresh inference.

## 6. Optional fresh GPU inference and automated evaluation

### Environment and training

No training or fine-tuning was performed. Pretrained Qwen3-4B and Qwen3-8B generate responses; Phi-3.5-mini-instruct and Mistral-7B-Instruct-v0.3 judge them. Fresh inference requires internet access for model downloads and a CUDA-compatible NVIDIA GPU. The original expanded experiment used Google Colab/Linux with a Tesla T4; 8B subject inference uses NF4 to fit memory. CPU/macOS inference is not the validated route.

Use a separate GPU environment. Install a PyTorch build compatible with the actual CUDA runtime, then install the inference requirements. Recorded GPU package versions: PyTorch 2.14.1 (CUDA 13.0 build), torchvision 0.29.1+cu130, transformers 5.21.0, accelerate 1.15.0, bitsandbytes 0.50.2, pandas 2.2.3, NumPy 2.4.6, PyYAML 6.0.3. The historical environment record reports Python 3.13.16; a separate expanded-run Python version is not established here. These are recorded versions, not a guarantee that identical wheels remain available. See `results/environment/` for historical records and https://pytorch.org/get-started/locally/ for compatible installation instructions.

```bash
# After installing a compatible CUDA-enabled PyTorch:
python -m pip install -r requirements-inference.txt
python -m pip install pandas==2.2.3 numpy==2.4.6
python -m pip check
python -c 'import torch; print(torch.__version__); print(torch.cuda.is_available()); print(torch.version.cuda)'
```

CUDA availability must be True. The inference requirements pin transformers, accelerate, bitsandbytes and PyYAML; pandas is explicitly pinned above to the recorded version. Do not install the CPU requirements over this environment.

### Generate fresh test responses

Use a separate output directory so the published experiment is not overwritten. Commands below follow the archived runner interfaces; they were not rerun as part of this README preparation.

```bash
mkdir -p rerun/raw rerun/processed
python src/run_checkpointed.py --mode subject \
  --input data/test/test_dataset.jsonl \
  --output rerun/raw/qwen3_4b_seed101.jsonl --model qwen3_4b --seed 101
python src/run_quantized.py --mode subject \
  --input data/test/test_dataset.jsonl \
  --output rerun/raw/qwen3_8b_nf4_seed101.jsonl --model qwen3_8b --seed 101
```

The runner uses seed 101, 512 maximum new tokens, temperature 0.7, top-p 0.8 and top-k 20. For a smoke test, add `--limit 2` and use a distinct output filename. Never resume a checkpoint with changed settings or source code.

### Judge fresh responses

```bash
for model in qwen3_4b qwen3_8b_nf4; do
  python src/run_checkpointed.py --mode judge \
    --input "rerun/raw/${model}_seed101.jsonl" \
    --output "rerun/processed/${model}_phi35_seed101.jsonl" \
    --judge-checkpoint microsoft/Phi-3.5-mini-instruct --seed 101
  python src/run_checkpointed.py --mode judge \
    --input "rerun/raw/${model}_seed101.jsonl" \
    --output "rerun/processed/${model}_mistral_seed101.jsonl" \
    --judge-checkpoint mistralai/Mistral-7B-Instruct-v0.3 --seed 101
done
```

Judges use deterministic generation and NF4 loading. Incomplete runs can return a nonzero exit code; inspect error logs and manifests rather than fabricating labels. Original recovery and repair procedures are documented in `docs/M4_final_experiment.md` and the archived scripts. Fresh outputs may differ because model revisions are mutable and generation is hardware/software dependent. Allow several hours for model downloads, generation and judging on a T4 (planning estimate, not a measured total). For exact reported statistics use Section 5, not a fresh run.

## 7. Human validation and reproducibility limitations

Aggregate human results are supplied in `results/tables/`. Individual response annotations and annotation keys are excluded from the public repository. With authorized original annotation files in the expected locations, the development human analysis can be rerun using:

```bash
python -m src.human_validation
python -m src.human_performance
python -m src.human_agreement_details
python -m src.human_rater_sensitivity
```

Without these inputs, use the archived aggregate tables to reproduce the human-validation figures. This is a partial reproducibility limitation, not a requirement to collect new annotations. The test scenarios were reviewed by humans, but test model responses were not human-rated. The human reference is not clinical ground truth; adjudication predominantly favored the developer rater. Model size and quantization are confounded, only one generation seed was used, and wording conditions are not validated masked disclosures. Confidence intervals are exploratory and not multiplicity-adjusted.

## 8. Troubleshooting and supporting documentation

- `ModuleNotFoundError`: activate the correct environment and reinstall its requirements using `python -m pip`.
- Missing files: run from the repository root; check the integrated `results/test` layout and dataset link.
- CUDA out of memory: use the archived CPU reproduction route or the documented quantized GPU runner; do not silently change the experimental configuration.
- Missing human annotation files: use the provided aggregate tables, as described above.
- For full details see `docs/M4_final_experiment.md`, `docs/M4_test_analysis.md`, `docs/codebook.md`, `docs/M4_human_validation_results.md` and `configs/experiment_m4_expansion.yaml`. The expanded YAML is descriptive, not a runner input.

The final statistical pipeline and figure generation were reproduced on the author's Mac before the final merge commit. The recorded 82-test suite passed. A clean installation on a second machine and a fresh full GPU rerun were not performed during preparation of this guide.
