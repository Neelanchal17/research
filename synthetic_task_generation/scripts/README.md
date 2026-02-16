# Test Evaluation Scripts

This directory contains scripts for running and evaluating LLM responses on Storage System Design Benchmark questions.

## Main Script: `test_eval_unified.py`

A unified evaluation script that supports multiple LLM providers and can evaluate single questions or batch process entire directories.

### Prerequisites

```bash
pip install openai instructor pydantic python-dotenv
# Optional: pip install anthropic google-generativeai (for Claude/Gemini support)
```

### Environment Variables

Create a `.env` file in the project root with your API keys:

```bash
OPENAI_API_KEY=your_openai_key
ANTHROPIC_API_KEY=your_anthropic_key      # Optional
GEMINI_API_KEY=your_gemini_key            # Optional
DEEPSEEK_API_KEY=your_deepseek_key        # Optional
GROK_API_KEY=your_grok_key                # Optional
SGLANG_BASE_URL=http://localhost:30000/v1 # Optional, for SGLang
```

### Supported Models

| Provider | Model Names |
|----------|-------------|
| OpenAI | `gpt-4o`, `o1`, `o3`, `o4-mini` |
| Anthropic | `claude-3-7-sonnet-20250219` |
| Google | `gemini-2.5-pro-preview-03-25`, `gemini-2.0-flash` |
| DeepSeek | `deepseek-chat`, `deepseek-reasoner` |
| xAI | `grok-4-0709` |
| SGLang | `sglang-gpt-oss-120b` (or any `sglang-*` prefix) |

### Usage

#### Evaluate a Single Question

```bash
python test_eval_unified.py \
    --task_path generated_questions/claude-code-parsed/raid/basic_implementation/question_01 \
    --model gpt-4o \
    --k 3
```

#### Evaluate All Questions in a Directory

```bash
python test_eval_unified.py \
    --task_dir generated_questions/claude-code-parsed/raid/basic_implementation \
    --model gpt-4o \
    --k 5
```

#### Using SGLang (Local Deployment)

```bash
python test_eval_unified.py \
    --task_path generated_questions/claude-code-parsed/raid/basic_implementation/question_01 \
    --model sglang-gpt-oss-120b \
    --sglang_url http://192.17.101.40:30000/v1 \
    --k 3
```

### Command Line Arguments

| Argument | Description | Default |
|----------|-------------|---------|
| `--model` | LLM model to use | `gpt-4o` |
| `--task_path` | Path to a single question folder | - |
| `--task_dir` | Path to directory containing multiple question folders | - |
| `--k` | Number of trials per question | `1` |
| `--delay` | Delay between API calls (seconds) | `3` |
| `--log_dir` | Directory for logs | `logs` |
| `--sglang_url` | SGLang endpoint URL | `http://192.17.101.40:30000/v1` |

### Question Folder Structure

Each question folder must contain:

```
question_XX/
├── input.txt           # The question prompt
├── output_structure.py # Pydantic model for structured output
├── evaluate.py         # Evaluation script with evaluate_llm_response()
├── metadata.json       # Question metadata (optional)
├── images/             # Images for vision models (optional)
└── logs/               # Generated logs (created automatically)
```

### Output

Results are saved as JSONL files in the question's `logs/` directory:

```json
{
  "completion_tokens": 1234,
  "response": "...",
  "passed": true,
  "evaluation_result": {"score": 0.8, "passed": 8, "total": 10},
  "score": 0.8
}
```

## Other Scripts

| Script | Description |
|--------|-------------|
| `run_batch_test.py` | Run batch tests across all questions with parallel execution |
| `run_all_tests.py` | Simple sequential test runner |
| `run_all_tests_3trials.py` | Run 3 trials per question |
| `generate_evaluation.py` | Generate evaluation scripts for questions |

## Batch Testing Example

```bash
# Run batch test on all questions
python scripts/run_batch_test.py \
    --model sglang-gpt-oss-120b \
    --num_trials 5 \
    --workers 10
```

Results are saved to `analysis/batch_test_results.json`.
