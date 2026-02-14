# ETS Answer Evaluation Pipeline

> Evaluate math reasoning outputs from ETS tree search by extracting answers, aggregating scores, grading against ground truth, and reporting accuracy.

## Overview

### What is this?

This pipeline takes the raw JSON output from [ETS (Efficient Tree Search)](https://arxiv.org/abs/2502.13575) and computes accuracy metrics on math benchmarks. It extracts final answers from model-generated solution trajectories, compares them against ground truth using multi-stage normalization, and reports the fraction of correctly solved problems.

### Why use this?

Evaluating math reasoning models is harder than string comparison — answers can appear as LaTeX (`\frac{1}{2}`), decimal (`0.5`), or plain text (`one half`), and models produce answers in different formats depending on their training. This pipeline handles all of that with a robust extraction and normalization system, so you get accurate accuracy numbers without manual inspection.

### When to use this?

Use this pipeline after running ETS tree search (or any system that produces candidate solution trajectories with per-step PRM scores) to measure accuracy on math benchmarks.

**Example use cases:**
- Evaluate ETS tree search results across different search widths (16, 64, 256)
- Compare best-of-N selection vs. weighted majority voting strategies
- Benchmark different score aggregation functions (last, mean, product, min)

---

## Quick Start

### Prerequisites

- Python 3.10+
- No GPU required (evaluation is CPU-only)

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-squeezeailab-ets-answer-evaluation-pipeline.git
cd workflow-squeezeailab-ets-answer-evaluation-pipeline
pip install -r requirements.txt
```

### Basic Usage

```bash
# Best-of-N evaluation with last-step score aggregation
python scripts/evaluate.py --path examples/sample_answers.json --agg_func last --model_type llemma

# Weighted majority voting
python scripts/evaluate.py --path examples/sample_answers.json --agg_func majority_vote \
    --model_type llemma --weighted --weight_agg last
```

---

## Project Structure

```
workflow-squeezeailab-ets-answer-evaluation-pipeline/
├── README.md
├── requirements.txt
├── .gitignore
├── config/
│   └── default.yaml              # Default evaluation configuration
├── examples/
│   └── sample_answers.json       # Sample input for testing
├── scripts/
│   ├── evaluate.py               # Main evaluation entry point
│   └── batch_evaluate.sh         # Batch evaluation across widths
├── src/
│   ├── __init__.py
│   ├── evaluation.py             # Core evaluation logic (best-of-N, majority vote)
│   ├── aggregation/
│   │   ├── __init__.py
│   │   └── strategies.py         # Score aggregation functions (last, mean, prod, min)
│   ├── extraction/
│   │   ├── __init__.py
│   │   ├── answer_extraction.py  # Multi-format answer extraction (boxed, patterns, fallback)
│   │   └── model_extractors.py   # Model-specific extractors (Shepherd, GSM, MetaMath)
│   ├── grading/
│   │   ├── __init__.py
│   │   └── grader.py             # Two-stage normalization and grading
│   └── normalization/
│       ├── __init__.py
│       └── math_normalize.py     # Hendrycks MATH-compatible normalization
└── tests/
    ├── __init__.py
    ├── test_aggregation.py
    ├── test_extraction.py
    └── test_grading.py
```

**Why this structure?** The pipeline has four distinct responsibilities — aggregation, extraction, normalization, and grading — each with different concerns. Separating them into modules makes it straightforward to swap out or extend any stage (e.g., adding a new model extractor or aggregation function) without touching the rest.

---

## Configuration

### Key Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `--path` | Path to `answers.json` from ETS tree search | (required) |
| `--agg_func` | Aggregation strategy: `last`, `mean`, `prod`, `min`, or `majority_vote` | (required) |
| `--model_type` | Model answer format: `llemma`, `mistral`, `gsm`, `metamath` | (required) |
| `--weighted` | Weight majority votes by aggregated step scores | `False` |
| `--weight_agg` | Weight aggregation function: `last`, `mean`, `prod`, `min` | `None` |
| `--output_path` | File to append accuracy results to | `None` |

### Score Aggregation Functions

| Function | Behavior | Best for |
|----------|----------|----------|
| `last` | Final step's PRM score | Default; fast and effective |
| `mean` | Average of all step scores | Balanced assessment |
| `prod` | Product of all step scores | Penalizes any weak step |
| `min` | Minimum step score | Most conservative |

---

## Detailed Usage

### Step-by-Step Guide

**1. Prepare input data**

The pipeline expects a JSON file (typically `answers.json`) produced by ETS tree search with this structure:

```json
[
    {
        "id": 0,
        "question": "What is 2 + 3?",
        "model_answer": [
            {
                "text": "We compute 2 + 3 = 5. The answer is: 5 ки",
                "step_scores": [0.95, 0.99]
            }
        ],
        "ground_truth_answer": "5"
    }
]
```

**2. Choose an evaluation strategy**

- **Best-of-N**: Picks the trajectory with the highest aggregated score per question. Good when you trust the PRM scores.
- **Majority voting**: Groups equivalent answers and picks the most-voted. More robust when there are many candidates.

**3. Run evaluation**

```bash
# Best-of-N with different aggregation functions
python scripts/evaluate.py --path results/answers.json --agg_func last --model_type llemma
python scripts/evaluate.py --path results/answers.json --agg_func min --model_type llemma

# Majority voting (unweighted)
python scripts/evaluate.py --path results/answers.json --agg_func majority_vote --model_type llemma

# Weighted majority voting
python scripts/evaluate.py --path results/answers.json --agg_func majority_vote \
    --model_type llemma --weighted --weight_agg last
```

**4. Batch evaluation across widths**

```bash
bash scripts/batch_evaluate.sh
```

### Input Format

Each entry in `answers.json` must contain:
- `id` (int): Question index
- `question` (str): The math problem text
- `model_answer` (list): Candidate trajectories, each with `text` (str) and `step_scores` (list of float)
- `ground_truth_answer` (str): Reference answer

---

## Development

### Running Tests

```bash
pytest tests/ -v
```

### Adding a New Model Extractor

1. Add your extraction function to `src/extraction/model_extractors.py`
2. Register it in `get_extraction_func()`
3. Add `--model_type` choice in `scripts/evaluate.py`

### Adding a New Aggregation Function

1. Add your function to `src/aggregation/strategies.py`
2. Register it in `get_aggregation_func()`
3. Add `--agg_func` choice in `scripts/evaluate.py`

---

## References

- [ETS: Efficient Tree Search for Inference-Time Scaling](https://arxiv.org/abs/2502.13575) — the paper introducing ETS
- [SqueezeAILab/ETS](https://github.com/SqueezeAILab/ETS) — original implementation
- [Hendrycks MATH benchmark](https://github.com/hendrycks/math) — source of the normalization logic

---

## License

MIT
