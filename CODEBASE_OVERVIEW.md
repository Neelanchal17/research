# Storage System Design Benchmark - Codebase Overview

## Project Purpose
This is a research benchmark for evaluating Large Language Models (LLMs) on storage system design and implementation tasks. The benchmark covers topics from the OSTEP (Operating Systems: Three Easy Pieces) persistence chapters, including file systems, RAID, SSDs, and distributed storage systems.

---

## Directory Structure Overview

### Root Level Files

#### `README.md`
- Brief project description: "A benchmark for LLM to design & implement storage systems"

#### `ffs_py3.py`
- **Purpose**: Python 3 implementation of the Fast File System (FFS) simulator
- **Functionality**: 
  - Simulates file system operations (create, delete, mkdir)
  - Manages block groups, inodes, and data blocks
  - Supports various allocation policies (spread inodes, spread data blocks, contiguous allocation)
  - Can dump file system state and compute file/directory spans
- **Usage**: Educational tool for understanding FFS allocation strategies
- **Key Features**: Command-line interface with options for different file system configurations

#### `run_ffs.sh`
- **Purpose**: Shell script to run the FFS simulator
- **Note**: Contains hardcoded paths (`/home/daixuan2/...`) - **NEEDS UPDATING** for your environment

#### `test_eval_unified.py`
- **Purpose**: Main unified evaluation script for running LLM evaluations
- **Functionality**:
  - Supports multiple LLM providers (OpenAI, Anthropic, Google, DeepSeek, Grok, SGLang)
  - Can evaluate single tasks or batch process directories
  - Handles structured output using Pydantic models
  - Supports vision models with image inputs
  - Runs multiple trials per question
- **Key Features**:
  - Loads prompts from `input.txt`
  - Uses `output_structure.py` for response validation
  - Calls `evaluate.py` for scoring
  - Saves results to JSONL logs
- **Environment Requirements**: `.env` file with API keys (OPENAI_API_KEY, ANTHROPIC_API_KEY, etc.)

#### `fix_evaluate_files.py`, `modify_evaluate_files.py`, `transform_evaluate.py`
- **Purpose**: Utility scripts to modify evaluation files
- **Functionality**: Add performance testing capabilities to evaluation scripts
- **Note**: These appear to be one-time transformation scripts for RAID questions
- **Contains**: Hardcoded paths that need updating

---

### `OSTEP_Persistence/` Directory
Contains reference implementations and educational materials from OSTEP book chapters.

#### Structure:
```
OSTEP_Persistence/
├── code/          # Reference implementations
│   ├── afs/       # Andrew File System
│   ├── checksum/  # Checksum verification
│   ├── disk/      # Disk simulation
│   ├── ffs/       # Fast File System
│   ├── journaling/# Journaling file systems
│   ├── lfs/       # Log-Structured File System
│   ├── nfs/       # Network File System
│   ├── raid/      # RAID implementations
│   ├── ssd/       # SSD simulation
│   └── vsfs/      # Simple Virtual File System
└── pdfs/          # PDF chapters from OSTEP book
```

**Purpose**: Reference implementations used as educational materials and potentially as ground truth for some questions.

---

### `scripts/` Directory
Utility scripts for batch processing and evaluation.

#### `batch_process.py`
- **Purpose**: Create batch API requests for Claude and OpenAI
- **Functionality**:
  - Loads selected questions from `selected_questions.json`
  - Creates JSONL batch files for Claude and OpenAI APIs
  - Submits batches and tracks batch IDs
- **Note**: Contains hardcoded paths - **NEEDS UPDATING**

#### `evaluate_batch_results.py`
- **Purpose**: Evaluate batch API results and compare with existing models
- **Functionality**:
  - Loads batch results from Claude/OpenAI
  - Evaluates each response using question-specific evaluators
  - Compares results across multiple models
  - Generates statistics by question type and topic
- **Note**: Contains hardcoded paths - **NEEDS UPDATING**

#### `check_batch_status.py`
- **Purpose**: Check status of submitted batch jobs

#### `convert_batch_to_trial_logs.py`
- **Purpose**: Convert batch results to trial log format

#### `test_apis.py`
- **Purpose**: Test API connectivity and functionality

---

### `synthetic_task_generation/` Directory
**Main directory** containing generated questions and evaluation infrastructure.

#### Key Subdirectories:

##### `generated_questions/claude-code-parsed/`
- **Purpose**: Contains all generated questions organized by topic and question type
- **Structure**:
  ```
  topic_name/
  ├── basic_understanding/
  │   └── question_XX/
  ├── basic_implementation/
  │   └── question_XX/
  ├── debugging/
  │   └── question_XX/
  ├── performance_modeling/
  │   └── question_XX/
  ├── performance_optimizations/
  │   └── question_XX/
  └── new_feature_development/
      └── question_XX/
  ```

- **Question Types**:
  - `basic_understanding`: Multiple choice questions
  - `basic_implementation`: Code implementation tasks
  - `debugging`: Find and fix bugs
  - `performance_modeling`: Calculate performance metrics
  - `performance_optimizations`: Optimize code for performance
  - `new_feature_development`: Implement new features

- **Topics Covered**:
  - `crash_consistency`, `data_integrity`, `distributed_fs`, `fast_file_system`
  - `file_system_api`, `file_system_implementation`, `flash_ssd`
  - `hard_disk_drives`, `io_devices`, `log_structured_fs`, `raid`

##### Each Question Folder Contains:
```
question_XX/
├── input.txt              # Question prompt
├── output_structure.py    # Pydantic model for structured output
├── evaluate.py            # Evaluation script
├── metadata.json          # Question metadata
├── ref_answer/            # Reference answer (optional)
│   └── ref_answer.py
├── images/                # Images for vision models (optional)
└── logs/                  # Evaluation logs (auto-generated)
    └── *_log_*.jsonl
```

##### `src/` - Question Generation Scripts
- Contains Python scripts for generating and fixing questions
- Examples: `create_fs_api_new_feature.py`, `fix_data_integrity.py`, etc.
- These are one-time generation scripts, not needed for running evaluations

##### `templates/` - Question Templates
- Markdown templates for different question types
- Topic descriptions for generating questions

##### `textbook_questions/` and `textbook_questions_converted/`
- Questions derived from textbook materials
- Converted to evaluation format

##### `human_generated_questions/`
- Manually created questions

##### `analysis/` - Analysis Results
- Contains evaluation results, plots, and analysis
- Large directory with many JSON files

##### `model_logs/` - Model Evaluation Logs
- Organized by topic and question type
- Contains JSON logs from model evaluations

---

### `template_task/` Directory
Template structure for creating new questions.

#### Structure:
```
template_task/
├── template_task/
│   ├── input.txt              # Question prompt template
│   ├── output_structure.py    # Response structure template
│   ├── evaluate.py            # Evaluation script template
│   ├── domain_topic.txt       # Domain description
│   ├── LLM_prompt.txt         # Prompt template
│   ├── rubrics.txt            # Grading rubrics
│   ├── reference.txt          # Reference solution
│   └── images/                # Example images
└── test_eval_unified.py       # Test script
```

**Purpose**: Use this as a template when creating new questions.

---

## Key File Descriptions

### Question Evaluation Files

#### `input.txt`
- Contains the question prompt sent to the LLM
- May include code snippets, diagrams (as text), or instructions

#### `output_structure.py`
- Defines the expected response format using Pydantic models
- Example structure:
  ```python
  from pydantic import BaseModel
  
  class Response_structure(BaseModel):
      code: str  # For code questions
      # OR
      answer: str  # For MCQ questions
      # OR
      answer: float  # For numerical questions
  ```

#### `evaluate.py`
- Contains the `evaluate_llm_response()` function
- Takes a `Response_structure` object and returns:
  - `passed`: Boolean
  - `detailed_result`: Dict with evaluation details
  - `score`: Float (0.0 to 1.0)
  - `tokens`: Optional token count
- For code questions: Compiles and runs code, checks output
- For MCQ questions: Compares answer to correct option
- For numerical questions: Compares with tolerance

#### `metadata.json`
- Question metadata (topic, type, difficulty, etc.)

---

## How to Run Evaluations

### 1. Setup Environment

```bash
# Install dependencies
pip install openai instructor pydantic python-dotenv anthropic google-generativeai

# Create .env file with API keys
cat > .env << EOF
OPENAI_API_KEY=your_key_here
ANTHROPIC_API_KEY=your_key_here
GEMINI_API_KEY=your_key_here
DEEPSEEK_API_KEY=your_key_here
GROK_API_KEY=your_key_here
SGLANG_BASE_URL=http://localhost:30000/v1
EOF
```

### 2. Evaluate a Single Question

```bash
python test_eval_unified.py \
    --task_path synthetic_task_generation/generated_questions/claude-code-parsed/raid/basic_implementation/question_01 \
    --model gpt-4o \
    --k 3
```

### 3. Evaluate All Questions in a Directory

```bash
python test_eval_unified.py \
    --task_dir synthetic_task_generation/generated_questions/claude-code-parsed/raid/basic_implementation \
    --model gpt-4o \
    --k 5
```

### 4. Run FFS Simulator

```bash
# Update paths in run_ffs.sh first!
python ffs_py3.py -f input_file.txt -c
```

---

## Files That Need Path Updates

The following files contain hardcoded paths that need to be updated for your environment:

1. **`run_ffs.sh`**: Line 2 - Update path to `ffs.py`
2. **`scripts/batch_process.py`**: 
   - Line 30: `QUESTIONS_BASE` path
   - Line 31: `OUTPUT_DIR` path
3. **`scripts/evaluate_batch_results.py`**:
   - Line 14: `QUESTIONS_BASE` path
   - Line 15: `MODEL_LOGS_BASE` path
4. **`fix_evaluate_files.py`**: Line 11 - `BASE_PATH`
5. **`modify_evaluate_files.py`**: Line 10 - `BASE_PATH`
6. **`transform_evaluate.py`**: Line 11 - `BASE_PATH`

---

## Supported Models

| Provider | Models |
|----------|--------|
| OpenAI | `gpt-4o`, `o1`, `o3`, `o4-mini` |
| Anthropic | `claude-3-7-sonnet-20250219` |
| Google | `gemini-2.5-pro-preview-03-25`, `gemini-2.0-flash` |
| DeepSeek | `deepseek-chat`, `deepseek-reasoner` |
| xAI | `grok-4-0709` |
| SGLang | `sglang-gpt-oss-120b` (or any `sglang-*` prefix) |

---

## Question Structure Example

A typical question folder looks like:

```
raid/basic_implementation/question_01/
├── input.txt              # "Implement RAID-5 parity calculation..."
├── output_structure.py    # Response_structure(code: str)
├── evaluate.py            # Compiles code, runs tests, scores
├── metadata.json          # {"topic": "raid", "type": "basic_implementation", ...}
└── logs/                  # Auto-generated
    └── question_01_log_gpt_4o_0.jsonl
```

---

## Evaluation Flow

1. **Load Question**: Read `input.txt` and `output_structure.py`
2. **Query LLM**: Send prompt to LLM with structured output requirements
3. **Parse Response**: Validate against `Response_structure`
4. **Evaluate**: Call `evaluate_llm_response()` from `evaluate.py`
5. **Score**: Get pass/fail and score (0.0-1.0)
6. **Log**: Save results to JSONL file in `logs/` directory

---

## Research Use Cases

This benchmark is designed for:
- Evaluating LLM capabilities on storage systems design
- Comparing different models (GPT-4, Claude, Gemini, etc.)
- Analyzing performance by question type and topic
- Generating research papers on LLM performance

---

## Notes for Your Research Group

1. **Start Small**: Test with a single question first
2. **Update Paths**: Fix all hardcoded paths before running
3. **API Keys**: Set up `.env` file with your API keys
4. **Logs**: Results are saved in `logs/` directories within each question folder
5. **Batch Processing**: Use `scripts/batch_process.py` for large-scale evaluations
6. **Analysis**: Check `synthetic_task_generation/analysis/` for example analysis scripts

---

## Common Tasks

### Add a New Question
1. Copy `template_task/template_task/` structure
2. Create `input.txt` with your question
3. Define `output_structure.py` for response format
4. Write `evaluate.py` with evaluation logic
5. Test with `test_eval_unified.py`

### Analyze Results
- Results are in JSONL format in `logs/` directories
- Each line contains: `completion_tokens`, `response`, `passed`, `score`, `evaluation_result`
- Use `scripts/evaluate_batch_results.py` for batch analysis

### Run Batch Evaluations
1. Create `selected_questions.json` with question paths
2. Run `scripts/batch_process.py` to create batch files
3. Submit batches via API
4. Use `scripts/check_batch_status.py` to monitor
5. Download and evaluate with `scripts/evaluate_batch_results.py`

---

## Summary

This is a comprehensive benchmark for evaluating LLMs on storage system design tasks. The main workflow is:
1. Questions are organized by topic and type in `synthetic_task_generation/generated_questions/`
2. Use `test_eval_unified.py` to evaluate questions
3. Results are logged in JSONL format
4. Analysis scripts help compare models and generate statistics

**Key Action Items**:
- Update all hardcoded paths
- Set up `.env` with API keys
- Test with a single question first
- Explore the question structure to understand the format

