#!/usr/bin/env python3
"""
Test script for Google Gemini 3 model using the standard API.
Unlike the batch API version, this processes requests synchronously in real-time.

Features:
- Standard API for immediate responses
- Concurrent request processing with configurable parallelism
- Automatic retry for empty responses (0 input/output tokens)
- Rate limiting to avoid quota issues
- Random sampling of questions with seed for repeatability

Usage:
  python run_gemini_5trials.py                    # Run all questions
  python run_gemini_5trials.py --skip 573         # Skip first 573, start at 574
  python run_gemini_5trials.py --concurrency 5    # Process 5 requests in parallel
  python run_gemini_5trials.py --sample 50        # Randomly sample 50 questions
  python run_gemini_5trials.py --sample 50 --seed 123  # Sample with specific seed
  python run_gemini_5trials.py --resume 20260114_005633  # Resume with existing timestamp

Requirements:
  pip install google-genai python-dotenv pydantic
"""

import os
import sys
import json
import glob
import time
import statistics
import re
import argparse
import random
from datetime import datetime
import importlib.util
import traceback
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from google import genai
from google.genai import types
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

# Configuration
BASE_DIR = "/home/yuqixue2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed"
DEFAULT_MODEL = "gemini-3-pro-preview"
NUM_TRIALS = 1
CONCURRENCY = 3  # Number of concurrent requests (be careful with rate limits)

# Will be set in main() based on args
MODEL = None
MODEL_NAME = None  # Safe filename version

# Retry configuration for empty responses
MAX_RETRY_ATTEMPTS = 1  # Global variable - set this to control max retries for empty responses

# Rate limiting
REQUEST_DELAY = 0.5  # Seconds between requests (to avoid rate limiting)

# Random sampling
DEFAULT_SEED = 42  # Default random seed for reproducibility
SCRIPTS_DIR = os.path.dirname(__file__)

# Load API key from environment or file
API_KEY_FILE = os.path.join(os.path.dirname(__file__), ".gemini_api_key")
if os.path.exists(API_KEY_FILE):
    with open(API_KEY_FILE) as f:
        GEMINI_API_KEY = f.read().strip()
else:
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

if not GEMINI_API_KEY:
    raise ValueError("Gemini API key not found. Set GEMINI_API_KEY env var or create .gemini_api_key file")

# Will be set in main() based on args
RUN_TIMESTAMP = None

# Thread-safe print and rate limiting
print_lock = threading.Lock()
rate_limit_lock = threading.Lock()
last_request_time = 0


def safe_print(msg):
    with print_lock:
        print(msg, flush=True)


def model_to_filename(model: str) -> str:
    """Convert model name to safe filename format (e.g., 'gemini-3-pro-preview' -> 'gemini_3_pro')."""
    # Remove 'preview' suffix and replace hyphens with underscores
    name = model.replace("-preview", "").replace("-", "_")
    return name


def save_sampled_questions(questions: list, seed: int, timestamp: str, sample_size: int):
    """Save the list of sampled questions to a file for reproducibility."""
    sample_file = os.path.join(SCRIPTS_DIR, f"sampled_questions_{timestamp}.json")
    sample_info = {
        "timestamp": timestamp,
        "seed": seed,
        "sample_size": sample_size,
        "total_available": len(questions) + sample_size,  # Original count before sampling
        "questions": questions
    }
    with open(sample_file, 'w') as f:
        json.dump(sample_info, f, indent=2)
    safe_print(f"Sampled questions saved to: {sample_file}")
    return sample_file


def load_sampled_questions(sample_file: str) -> list:
    """Load previously sampled questions from a file."""
    with open(sample_file, 'r') as f:
        sample_info = json.load(f)
    return sample_info.get("questions", [])


def rate_limited_wait():
    """Wait if necessary to respect rate limits."""
    global last_request_time
    with rate_limit_lock:
        now = time.time()
        elapsed = now - last_request_time
        if elapsed < REQUEST_DELAY:
            time.sleep(REQUEST_DELAY - elapsed)
        last_request_time = time.time()


def load_output_structure(output_structure_path: str):
    for mod_name in list(sys.modules.keys()):
        if 'output_structure' in mod_name:
            del sys.modules[mod_name]
    spec = importlib.util.spec_from_file_location("output_structure", output_structure_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Response_structure


def load_evaluator(evaluator_path: str):
    for mod_name in list(sys.modules.keys()):
        if 'evaluator' in mod_name or 'evaluate' in mod_name:
            del sys.modules[mod_name]
    evaluator_dir = os.path.dirname(evaluator_path)
    sys.path.insert(0, evaluator_dir)
    spec = importlib.util.spec_from_file_location("evaluator", evaluator_path)
    evaluator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(evaluator)
    evaluate_fn = evaluator.evaluate_llm_response
    sys.path.pop(0)
    return evaluate_fn


def get_json_schema_prompt(response_structure):
    """Generate a prompt suffix describing the expected JSON schema."""
    schema = response_structure.model_json_schema()
    properties = schema.get('properties', {})
    required = schema.get('required', [])

    fields = []
    for name, prop in properties.items():
        field_type = prop.get('type', 'string')
        desc = prop.get('description', '')
        req = "(required)" if name in required else "(optional)"
        fields.append(f'  "{name}": <{field_type}> {req} {desc}')

    return "\n\nRespond with a JSON object in this exact format:\n{\n" + ",\n".join(fields) + "\n}"


def _convert_to_serializable(obj):
    if obj is None:
        return None
    if hasattr(obj, "item"):
        return obj.item()
    elif hasattr(obj, "model_dump"):
        return obj.model_dump()
    elif hasattr(obj, "__dict__"):
        return {k: _convert_to_serializable(v) for k, v in obj.__dict__.items()}
    elif isinstance(obj, dict):
        return {k: _convert_to_serializable(v) for k, v in obj.items()}
    elif isinstance(obj, (list, tuple)):
        return [_convert_to_serializable(item) for item in obj]
    elif isinstance(obj, (int, float, str, bool, type(None))):
        return obj
    else:
        return str(obj)


def get_all_questions():
    questions = []
    for topic_dir in glob.glob(os.path.join(BASE_DIR, "*")):
        if not os.path.isdir(topic_dir):
            continue
        topic = os.path.basename(topic_dir)
        for qtype_dir in glob.glob(os.path.join(topic_dir, "*")):
            if not os.path.isdir(qtype_dir):
                continue
            qtype = os.path.basename(qtype_dir)
            for q_dir in sorted(glob.glob(os.path.join(qtype_dir, "question_*"))):
                if not os.path.isdir(q_dir):
                    continue
                if os.path.exists(os.path.join(q_dir, 'input.txt')) and \
                   os.path.exists(os.path.join(q_dir, 'evaluate.py')) and \
                   os.path.exists(os.path.join(q_dir, 'output_structure.py')):
                    q_name = os.path.basename(q_dir)
                    questions.append(f"{topic}/{qtype}/{q_name}")
    return questions


def call_gemini_api(client, prompt: str, retry_count: int = 0) -> dict:
    """
    Call the Gemini API with the given prompt.

    Returns a dict with response_text, thinking_output, token counts, and error info.
    """
    result = {
        "response_text": None,
        "thinking_output": None,
        "input_tokens": 0,
        "output_tokens": 0,
        "thoughts_tokens": 0,
        "error": None,
        "is_empty": True,
        "retry_count": retry_count
    }

    try:
        # Apply rate limiting
        rate_limited_wait()

        # Call the API
        response = client.models.generate_content(
            model=f"models/{MODEL}",
            contents=prompt,
            config=types.GenerateContentConfig(
                max_output_tokens=32768,  # High limit to accommodate thinking tokens + response
                temperature=0.7,
                thinking_config=types.ThinkingConfig(
                    include_thoughts=True
                )
            )
        )

        # Extract response text and thinking output
        if hasattr(response, 'text'):
            result["response_text"] = response.text
        elif hasattr(response, 'candidates') and response.candidates:
            candidate = response.candidates[0]
            if hasattr(candidate, 'content') and candidate.content:
                parts = candidate.content.parts
                if parts:
                    for part in parts:
                        # Extract thinking content if available
                        if hasattr(part, 'thought') and part.thought:
                            result["thinking_output"] = part.thought
                        # Extract text content
                        if hasattr(part, 'text') and part.text and result["response_text"] is None:
                            result["response_text"] = part.text

        # Extract token counts
        if hasattr(response, 'usage_metadata'):
            usage = response.usage_metadata
            result["input_tokens"] = getattr(usage, 'prompt_token_count', 0) or 0
            result["output_tokens"] = getattr(usage, 'candidates_token_count', 0) or 0
            result["thoughts_tokens"] = getattr(usage, 'thoughts_token_count', 0) or 0

        # Check if response is empty
        result["is_empty"] = (result["input_tokens"] == 0 and result["output_tokens"] == 0)

    except Exception as e:
        result["error"] = str(e)
        result["error_traceback"] = traceback.format_exc()

    return result


def process_single_question(client, question_path: str, trial_num: int) -> dict:
    """Process a single question with retries for empty responses."""
    full_path = os.path.join(BASE_DIR, question_path)

    # Load prompt and schema
    prompt_path = os.path.join(full_path, "input.txt")
    output_structure_path = os.path.join(full_path, "output_structure.py")

    with open(prompt_path, 'r') as f:
        prompt = f.read().strip()

    Response_structure = load_output_structure(output_structure_path)
    schema_prompt = get_json_schema_prompt(Response_structure)
    full_prompt = prompt + schema_prompt

    # Try with retries
    result = None
    for retry in range(MAX_RETRY_ATTEMPTS + 1):
        result = call_gemini_api(client, full_prompt, retry_count=retry)

        if not result["is_empty"] or result["error"]:
            break

        if retry < MAX_RETRY_ATTEMPTS:
            safe_print(f"  Empty response for {question_path} trial {trial_num} - retrying ({retry + 1}/{MAX_RETRY_ATTEMPTS})")
            time.sleep(1)  # Brief pause before retry

    # Add metadata
    result["question_path"] = question_path
    result["trial_num"] = trial_num
    result["prompt_length"] = len(full_prompt)

    return result


def evaluate_and_save(result: dict) -> dict:
    """Evaluate LLM response and save results."""
    question_path = result["question_path"]
    trial_num = result["trial_num"]
    full_path = os.path.join(BASE_DIR, question_path)

    logs_dir = os.path.join(full_path, "logs", RUN_TIMESTAMP)
    os.makedirs(logs_dir, exist_ok=True)

    log_entry = {
        "trial": trial_num,
        "timestamp": datetime.now().isoformat(),
        "model": MODEL,
        "run_timestamp": RUN_TIMESTAMP,
        "question_path": question_path,
        "input_tokens": result.get("input_tokens", 0),
        "output_tokens": result.get("output_tokens", 0),
        "thoughts_tokens": result.get("thoughts_tokens", 0),
        "total_tokens": result.get("input_tokens", 0) + result.get("output_tokens", 0) + result.get("thoughts_tokens", 0),
        "prompt_length": result.get("prompt_length", 0),
        "llm_response_raw": result.get("response_text"),  # Raw text response from LLM
        "llm_response": None,  # Parsed JSON response
        "thinking_output": result.get("thinking_output"),  # Thinking/reasoning content (if available)
        "score": 0.0,
        "passed": False,
        "evaluation_result": None,
        "error": result.get("error"),
        "retry_count": result.get("retry_count", 0)
    }

    if result.get("error"):
        pass  # Keep default score of 0
    elif result.get("response_text"):
        try:
            response_text = result["response_text"]
            output_structure_path = os.path.join(full_path, "output_structure.py")
            evaluator_path = os.path.join(full_path, "evaluate.py")

            Response_structure = load_output_structure(output_structure_path)

            # Parse JSON response
            try:
                json_data = json.loads(response_text)
            except json.JSONDecodeError:
                # Try to extract JSON from content
                match = re.search(r'\{.*\}', response_text, re.DOTALL)
                if match:
                    json_data = json.loads(match.group())
                else:
                    raise ValueError(f"Could not parse JSON from response: {response_text[:500]}")

            # Create pydantic model instance
            parsed_response = Response_structure(**json_data)

            if hasattr(parsed_response, 'model_dump'):
                log_entry["llm_response"] = parsed_response.model_dump()
            elif hasattr(parsed_response, '__dict__'):
                log_entry["llm_response"] = {k: str(v) for k, v in parsed_response.__dict__.items()}
            else:
                log_entry["llm_response"] = str(parsed_response)

            evaluate_fn = load_evaluator(evaluator_path)
            passed, detailed_result, score, _ = evaluate_fn(parsed_response)

            log_entry["score"] = float(score) if score else 0.0
            log_entry["passed"] = bool(passed)
            log_entry["evaluation_result"] = _convert_to_serializable(detailed_result)

        except Exception as e:
            log_entry["error"] = str(e)
            log_entry["error_traceback"] = traceback.format_exc()

    log_file = os.path.join(logs_dir, f"trial_{trial_num}_{MODEL_NAME}.json")
    with open(log_file, 'w') as f:
        json.dump(log_entry, f, indent=2, default=str)

    return log_entry


def process_task(client, task: tuple) -> dict:
    """Process a single task (question, trial_num) and return the log entry."""
    question_path, trial_num = task

    try:
        result = process_single_question(client, question_path, trial_num)
        log_entry = evaluate_and_save(result)

        score = log_entry.get('score', 0)
        tokens = log_entry.get('total_tokens', 0)
        thoughts = log_entry.get('thoughts_tokens', 0)
        status = "PASS" if log_entry.get('passed') else "FAIL"

        safe_print(f"  [{status}] {question_path} trial {trial_num}: score={score:.2f}, tokens={tokens} (thoughts={thoughts})")

        return log_entry
    except Exception as e:
        safe_print(f"  [ERROR] {question_path} trial {trial_num}: {e}")
        return {
            "question_path": question_path,
            "trial_num": trial_num,
            "score": 0.0,
            "passed": False,
            "error": str(e)
        }


def run_all_tasks(client, all_tasks: list, concurrency: int = 1) -> dict:
    """
    Run all tasks with optional concurrency.

    Args:
        client: Gemini API client
        all_tasks: List of (question_path, trial_num) tuples
        concurrency: Number of concurrent requests (1 = sequential)

    Returns:
        Dictionary mapping (question_path, trial_num) to log_entry
    """
    all_results = {}
    total = len(all_tasks)
    completed = 0

    if concurrency <= 1:
        # Sequential processing
        for task in all_tasks:
            log_entry = process_task(client, task)
            all_results[task] = log_entry
            completed += 1
            if completed % 10 == 0:
                safe_print(f"\nProgress: {completed}/{total} ({100*completed/total:.1f}%)\n")
    else:
        # Concurrent processing
        with ThreadPoolExecutor(max_workers=concurrency) as executor:
            future_to_task = {executor.submit(process_task, client, task): task for task in all_tasks}

            for future in as_completed(future_to_task):
                task = future_to_task[future]
                try:
                    log_entry = future.result()
                    all_results[task] = log_entry
                except Exception as e:
                    safe_print(f"  [ERROR] Task {task} raised exception: {e}")
                    all_results[task] = {
                        "question_path": task[0],
                        "trial_num": task[1],
                        "score": 0.0,
                        "passed": False,
                        "error": str(e)
                    }

                completed += 1
                if completed % 10 == 0:
                    safe_print(f"\nProgress: {completed}/{total} ({100*completed/total:.1f}%)\n")

    return all_results


def main():
    global RUN_TIMESTAMP, MAX_RETRY_ATTEMPTS, CONCURRENCY, REQUEST_DELAY, MODEL, MODEL_NAME

    parser = argparse.ArgumentParser(description='Gemini Standard API Test')
    parser.add_argument('--model', type=str, default=DEFAULT_MODEL, help=f'Model name (default: {DEFAULT_MODEL})')
    parser.add_argument('--skip', type=int, default=0, help='Number of questions to skip from the beginning')
    parser.add_argument('--resume', type=str, default=None, help='Resume with existing timestamp (e.g., 20260114_005633)')
    parser.add_argument('--max-retries', type=int, default=MAX_RETRY_ATTEMPTS, help='Max retry attempts for empty responses')
    parser.add_argument('--concurrency', type=int, default=CONCURRENCY, help='Number of concurrent requests')
    parser.add_argument('--delay', type=float, default=REQUEST_DELAY, help='Delay between requests in seconds')
    parser.add_argument('--limit', type=int, default=0, help='Limit number of questions to process (0 = no limit)')
    parser.add_argument('--sample', type=int, default=0, help='Randomly sample N questions (0 = no sampling)')
    parser.add_argument('--seed', type=int, default=DEFAULT_SEED, help=f'Random seed for sampling (default: {DEFAULT_SEED})')
    parser.add_argument('--sample-file', type=str, default=None, help='Load questions from a previous sample file')
    args = parser.parse_args()

    MAX_RETRY_ATTEMPTS = args.max_retries
    CONCURRENCY = args.concurrency
    REQUEST_DELAY = args.delay
    MODEL = args.model
    MODEL_NAME = model_to_filename(MODEL)

    # Set timestamp
    if args.resume:
        RUN_TIMESTAMP = args.resume
    else:
        RUN_TIMESTAMP = datetime.now().strftime("%Y%m%d_%H%M%S")

    print(f"=" * 80)
    print(f"Gemini Standard API Test")
    print(f"=" * 80)
    print(f"Model: {MODEL}")
    print(f"Start time: {datetime.now().isoformat()}")
    print(f"Run timestamp: {RUN_TIMESTAMP}")
    print(f"Trials per question: {NUM_TRIALS}")
    print(f"Concurrency: {CONCURRENCY}")
    print(f"Request delay: {REQUEST_DELAY}s")
    print(f"Max retry attempts for empty responses: {MAX_RETRY_ATTEMPTS}")
    if args.skip > 0:
        print(f"Skipping first: {args.skip} questions")
    if args.limit > 0:
        print(f"Limiting to: {args.limit} questions")
    if args.sample > 0:
        print(f"Random sampling: {args.sample} questions (seed: {args.seed})")
    if args.sample_file:
        print(f"Loading from sample file: {args.sample_file}")
    if args.resume:
        print(f"Resuming with timestamp: {args.resume}")
    print(f"=" * 80)
    print()

    # Initialize Gemini client
    client = genai.Client(api_key=GEMINI_API_KEY)

    # Load or get questions
    if args.sample_file:
        # Load questions from a previous sample file
        all_questions = load_sampled_questions(args.sample_file)
        total_questions = len(all_questions)
        print(f"Loaded {total_questions} questions from sample file")
    else:
        all_questions = get_all_questions()
        total_questions = len(all_questions)
        print(f"Total questions: {total_questions}")

        # Apply skip
        if args.skip > 0:
            all_questions = all_questions[args.skip:]
            print(f"Running questions {args.skip + 1} to {total_questions} ({len(all_questions)} remaining)")

        # Apply random sampling
        if args.sample > 0:
            if args.sample > len(all_questions):
                print(f"Warning: Sample size ({args.sample}) > available questions ({len(all_questions)}). Using all questions.")
            else:
                random.seed(args.seed)
                all_questions = random.sample(all_questions, args.sample)
                print(f"Randomly sampled {len(all_questions)} questions (seed: {args.seed})")
                # Save sampled questions to file
                save_sampled_questions(all_questions, args.seed, RUN_TIMESTAMP, len(all_questions))

        # Apply limit (after sampling)
        if args.limit > 0 and args.limit < len(all_questions):
            all_questions = all_questions[:args.limit]
            print(f"Limited to {args.limit} questions")

    print()

    # Build list of all (question, trial) pairs
    all_tasks = []
    for q in all_questions:
        for trial_num in range(NUM_TRIALS):
            all_tasks.append((q, trial_num))

    print(f"Total tasks (questions x trials): {len(all_tasks)}")
    print()

    # Run all tasks
    start_time = time.time()
    all_results = run_all_tasks(client, all_tasks, concurrency=CONCURRENCY)
    elapsed_time = time.time() - start_time

    # Aggregate results by question
    question_results = {}
    for (q, trial_num), log_entry in all_results.items():
        if q not in question_results:
            question_results[q] = []
        question_results[q].append(log_entry)

    # Calculate statistics
    results = {'questions': {}}
    total_passed = 0
    total_input_tokens = 0
    total_output_tokens = 0
    total_thoughts_tokens = 0

    for q, trial_logs in question_results.items():
        scores = [r.get('score', 0.0) for r in trial_logs]
        q_input_tokens = sum(r.get('input_tokens', 0) for r in trial_logs)
        q_output_tokens = sum(r.get('output_tokens', 0) for r in trial_logs)
        q_thoughts_tokens = sum(r.get('thoughts_tokens', 0) for r in trial_logs)

        total_input_tokens += q_input_tokens
        total_output_tokens += q_output_tokens
        total_thoughts_tokens += q_thoughts_tokens

        result = {
            'question_path': q,
            'scores': scores,
            'mean': statistics.mean(scores) if scores else 0,
            'max': max(scores) if scores else 0,
            'min': min(scores) if scores else 0,
            'std': statistics.stdev(scores) if len(scores) > 1 else 0,
            'passed': max(scores) >= 0.5 if scores else False,
            'pass_count': sum(1 for s in scores if s >= 0.5),
            'total_input_tokens': q_input_tokens,
            'total_output_tokens': q_output_tokens,
            'total_thoughts_tokens': q_thoughts_tokens,
            'errors': [r.get('error') for r in trial_logs if r.get('error')]
        }
        results['questions'][q] = result
        if result['passed']:
            total_passed += 1

    running_total = len(question_results)
    print(f"\n{'='*80}")
    print(f"COMPLETED - {running_total} questions (skipped {args.skip})")
    print(f"{'='*80}")
    print(f"Elapsed time: {elapsed_time:.1f}s ({elapsed_time/60:.1f} min)")
    print(f"Pass Rate: {total_passed}/{running_total} ({100*total_passed/running_total:.1f}%)" if running_total > 0 else "No questions run")
    print(f"Total tokens: {total_input_tokens + total_output_tokens + total_thoughts_tokens:,}")
    print(f"  Input: {total_input_tokens:,}")
    print(f"  Output: {total_output_tokens:,}")
    print(f"  Thoughts: {total_thoughts_tokens:,}")
    print(f"{'='*80}")

    output_file = f"/home/yuqixue2/Storage-System-Design-Benchmark/synthetic_task_generation/analysis/test_results_gemini_{RUN_TIMESTAMP}.json"
    os.makedirs(os.path.dirname(output_file), exist_ok=True)

    final_results = {
        "timestamp": datetime.now().isoformat(),
        "run_timestamp": RUN_TIMESTAMP,
        "model": MODEL,
        "model_name": MODEL_NAME,
        "num_trials": NUM_TRIALS,
        "max_retry_attempts": MAX_RETRY_ATTEMPTS,
        "concurrency": CONCURRENCY,
        "skip": args.skip,
        "elapsed_time_seconds": elapsed_time,
        "questions": results['questions'],
        "summary": {
            "total_questions": running_total,
            "total_passed": total_passed,
            "pass_rate": total_passed / running_total if running_total > 0 else 0,
            "total_input_tokens": total_input_tokens,
            "total_output_tokens": total_output_tokens,
            "total_thoughts_tokens": total_thoughts_tokens,
            "total_tokens": total_input_tokens + total_output_tokens + total_thoughts_tokens
        }
    }

    with open(output_file, 'w') as f:
        json.dump(final_results, f, indent=2, default=str)

    print(f"\nResults saved to: {output_file}")


if __name__ == '__main__':
    main()
