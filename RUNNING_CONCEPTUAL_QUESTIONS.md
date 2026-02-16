# Guide: Running Conceptual Questions (Basic Understanding)

## Overview

This codebase has **two main parts**:
1. **Code Questions**: Implementation, debugging, performance optimization tasks
2. **Conceptual Questions**: Multiple-choice questions testing understanding (basic_understanding)

This guide focuses on **running conceptual questions** only.

---

## What Are Conceptual Questions?

Conceptual questions are **multiple-choice questions** located in:
```
synthetic_task_generation/generated_questions/claude-code-parsed/
  [topic]/basic_understanding/question_XX/
```

**Topics available:**
- `crash_consistency`
- `data_integrity`
- `distributed_fs`
- `fast_file_system`
- `file_system_api`
- `file_system_implementation`
- `flash_ssd`
- `hard_disk_drives`
- `io_devices`
- `log_structured_fs`
- `raid`

Each question folder contains:
- `input.txt` - The question prompt with multiple choice options
- `output_structure.py` - Defines expected response format (single letter: A, B, C, or D)
- `evaluate.py` - Evaluation script that checks if answer is correct
- `metadata.json` - Question metadata

---

## Step 1: Setup Environment

### 1.1 Install Dependencies

```bash
cd /Users/neel.agarkar/Documents/University/Research/Storage-System-Design-Benchmark-master

pip install openai instructor pydantic python-dotenv
# Optional (for other providers):
pip install anthropic google-generativeai
```

### 1.2 Create `.env` File

Create a `.env` file in the **root directory** with your API keys:

```bash
# Required for OpenAI models
OPENAI_API_KEY=your_openai_key_here

# Optional - for other providers
ANTHROPIC_API_KEY=your_anthropic_key_here
GEMINI_API_KEY=your_gemini_key_here
DEEPSEEK_API_KEY=your_deepseek_key_here
GROK_API_KEY=your_grok_key_here
SGLANG_BASE_URL=http://localhost:30000/v1
```

**Important**: The `.env` file should be in the root directory (same level as `test_eval_unified.py`).

---

## Step 2: Test with a Single Question

### 2.1 Find a Conceptual Question

Example path:
```
synthetic_task_generation/generated_questions/claude-code-parsed/fast_file_system/basic_understanding/question_01
```

### 2.2 Run Evaluation

```bash
python test_eval_unified.py \
    --task_path synthetic_task_generation/generated_questions/claude-code-parsed/fast_file_system/basic_understanding/question_01 \
    --model gpt-4o \
    --k 1
```

**Parameters:**
- `--task_path`: Path to the question folder
- `--model`: LLM model to use (see supported models below)
- `--k`: Number of trials (how many times to run the same question)

### 2.3 Check Results

Results are saved in:
```
synthetic_task_generation/generated_questions/claude-code-parsed/fast_file_system/basic_understanding/question_01/logs/question_01_log_gpt_4o_0.jsonl
```

The JSONL file contains:
```json
{
  "completion_tokens": 123,
  "response": "B",
  "passed": true,
  "evaluation_result": {
    "score": 1.0,
    "expected": "B",
    "parsed": "B"
  },
  "score": 1.0
}
```

---

## Step 3: Run All Conceptual Questions in a Topic

### 3.1 Run All Basic Understanding Questions for One Topic

```bash
python test_eval_unified.py \
    --task_dir synthetic_task_generation/generated_questions/claude-code-parsed/fast_file_system/basic_understanding \
    --model gpt-4o \
    --k 3
```

This will:
1. Find all `question_XX` folders in the directory
2. Run each question `k` times (3 trials)
3. Save logs in each question's `logs/` folder

### 3.2 Run All Conceptual Questions Across All Topics

You'll need to run this for each topic separately, or create a script:

```bash
# Example: Run for multiple topics
for topic in fast_file_system raid flash_ssd hard_disk_drives; do
    python test_eval_unified.py \
        --task_dir synthetic_task_generation/generated_questions/claude-code-parsed/$topic/basic_understanding \
        --model gpt-4o \
        --k 3 \
        --delay 5
done
```

**Note**: The `--delay` parameter adds a delay between API calls (useful to avoid rate limits).

---

## Step 4: Supported Models

### OpenAI Models
```bash
--model gpt-4o          # Recommended for conceptual questions
--model o1              # Reasoning model
--model o3              # Latest reasoning model
--model o4-mini         # Smaller reasoning model
```

### Anthropic (Claude)
```bash
--model claude-3-7-sonnet-20250219
```

### Google (Gemini)
```bash
--model gemini-2.5-pro-preview-03-25
--model gemini-2.0-flash
```

### DeepSeek
```bash
--model deepseek-chat
--model deepseek-reasoner
```

### xAI (Grok)
```bash
--model grok-4-0709
```

### SGLang (Local Deployment)
```bash
--model sglang-gpt-oss-120b
--sglang_url http://your-server:30000/v1
```

---

## Step 5: Understanding the Evaluation Process

### 5.1 How Conceptual Questions Work

1. **Load Question**: Reads `input.txt` (the multiple-choice question)
2. **Query LLM**: Sends prompt to LLM asking for answer (A, B, C, or D)
3. **Parse Response**: Extracts the letter from LLM response
4. **Evaluate**: Compares extracted answer to correct answer in `evaluate.py`
5. **Score**: Returns 1.0 if correct, 0.0 if incorrect
6. **Log**: Saves result to JSONL file

### 5.2 Example Question Structure

**input.txt:**
```
What is the PRIMARY purpose of organizing the disk into cylinder groups?

A) To increase the total storage capacity of the disk
B) To keep related data close together on disk to reduce seek times
C) To simplify the implementation of the file system driver
D) To enable encryption of file system data
```

**output_structure.py:**
```python
class Response_structure(BaseModel):
    answer: str  # Single letter: A, B, C, or D
```

**evaluate.py:**
- Contains `EXPECTED_ANSWER = 'B'`
- Extracts letter from LLM response
- Compares to expected answer

---

## Step 6: Batch Processing (Advanced)

For large-scale evaluations, you can use batch processing scripts.

### 6.1 Create Selected Questions List

Create `scripts/selected_questions.json`:

```json
{
  "questions": [
    "fast_file_system/basic_understanding/question_01",
    "fast_file_system/basic_understanding/question_02",
    "raid/basic_understanding/question_01",
    ...
  ]
}
```

### 6.2 Run Batch Processing

```bash
cd scripts
python batch_process.py
```

This creates batch files for Claude and OpenAI APIs.

**Note**: Batch processing is more complex and requires API setup. For most use cases, `test_eval_unified.py` is sufficient.

---

## Step 7: Analyzing Results

### 7.1 Collect Results from Logs

All results are in JSONL format in each question's `logs/` folder.

### 7.2 Simple Analysis Script

Create a simple script to analyze results:

```python
import json
import glob
from pathlib import Path

def analyze_topic(topic_path):
    """Analyze all questions in a topic."""
    question_dirs = glob.glob(f"{topic_path}/question_*/logs/*.jsonl")
    
    total = 0
    correct = 0
    scores = []
    
    for log_file in question_dirs:
        with open(log_file) as f:
            for line in f:
                data = json.loads(line)
                total += 1
                if data.get('passed', False):
                    correct += 1
                scores.append(data.get('score', 0.0))
    
    print(f"Total trials: {total}")
    print(f"Correct: {correct} ({correct/total*100:.1f}%)")
    print(f"Average score: {sum(scores)/len(scores):.3f}")

# Example usage
analyze_topic("synthetic_task_generation/generated_questions/claude-code-parsed/fast_file_system/basic_understanding")
```

---

## Step 8: Common Issues and Solutions

### Issue 1: "OPENAI_API_KEY is not set"
**Solution**: Create `.env` file in root directory with your API key.

### Issue 2: "Could not find prompt file"
**Solution**: Check that `--task_path` points to a folder containing `input.txt`.

### Issue 3: "ModuleNotFoundError"
**Solution**: Install missing dependencies: `pip install openai instructor pydantic`

### Issue 4: Rate Limits
**Solution**: Add `--delay 5` to add delay between API calls.

### Issue 5: Wrong Path
**Solution**: Use relative paths from the root directory, or check that paths are correct.

---

## Step 9: Quick Start Checklist

- [ ] Install dependencies: `pip install openai instructor pydantic python-dotenv`
- [ ] Create `.env` file with `OPENAI_API_KEY=your_key`
- [ ] Test with single question:
  ```bash
  python test_eval_unified.py \
      --task_path synthetic_task_generation/generated_questions/claude-code-parsed/fast_file_system/basic_understanding/question_01 \
      --model gpt-4o \
      --k 1
  ```
- [ ] Check results in `logs/` folder
- [ ] Run all questions in a topic:
  ```bash
  python test_eval_unified.py \
      --task_dir synthetic_task_generation/generated_questions/claude-code-parsed/fast_file_system/basic_understanding \
      --model gpt-4o \
      --k 3
  ```

---

## Summary

**For Conceptual Questions:**
1. Use `test_eval_unified.py` (main script)
2. Questions are in `*/basic_understanding/question_XX/` folders
3. Results saved in each question's `logs/` folder
4. Each question is a multiple-choice question (A, B, C, or D)
5. Evaluation checks if LLM answer matches correct answer

**Key Command:**
```bash
python test_eval_unified.py --task_path [question_path] --model gpt-4o --k 3
```

**That's it!** The script handles everything else automatically.

