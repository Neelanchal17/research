#!/usr/bin/env python3
"""
Batched test runner with detailed logging per question.
Saves LLM output, errors, scores, and token usage to each question's logs/ folder.
"""

import os
import sys
import json
import re
import glob
import time
import argparse
import statistics
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed, TimeoutError
import importlib.util
import traceback

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from openai import OpenAI
import instructor
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = "/home/daixuan2/Storage-System-Design-Benchmark-yq/synthetic_task_generation/generated_questions/claude-code-parsed"
MODEL = "sglang-gpt-oss-120b"
SGLANG_BASE_URL = os.getenv("SGLANG_BASE_URL", "http://192.17.101.39:30000/v1")
NUM_TRIALS = 3
MAX_WORKERS = 16  # Increased parallelism
MAX_TOKENS = 16384  # Reasonable output limit for reasoning models

# Generate timestamp for this run (used for log folder)
RUN_TIMESTAMP = datetime.now().strftime("%Y%m%d_%H%M%S")

def load_output_structure(output_structure_path: str):
    """Load the output structure from the given path."""
    spec = importlib.util.spec_from_file_location("output_structure", output_structure_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Response_structure

def load_evaluator(evaluator_path: str):
    """Load the evaluator module from the given path."""
    evaluator_dir = os.path.dirname(evaluator_path)
    sys.path.insert(0, evaluator_dir)
    spec = importlib.util.spec_from_file_location("evaluator", evaluator_path)
    evaluator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(evaluator)
    evaluate_fn = evaluator.evaluate_llm_response
    sys.path.pop(0)
    return evaluate_fn

def query_sglang(prompt: str, response_structure):
    """Query SGLang model and return response with token counts."""
    client = instructor.from_openai(
        OpenAI(api_key="EMPTY", base_url=SGLANG_BASE_URL),
        mode=instructor.Mode.JSON,
    )

    actual_model = MODEL.replace("sglang-", "openai/")

    # Add thinking instruction for reasoning models
    enhanced_prompt = "Think hard and think step by step.\n\n" + prompt
    messages = [{"role": "user", "content": enhanced_prompt}]

    # Enable reasoning/thinking for reasoning models
    response = client.chat.completions.create(
        model=actual_model,
        response_model=response_structure,
        messages=messages,
        max_tokens=MAX_TOKENS,
        extra_body={
            "chat_template_kwargs": {"enable_thinking": True}
        },
    )

    # Extract token counts
    input_tokens = 0
    output_tokens = 0
    try:
        if hasattr(response, '_raw_response') and hasattr(response._raw_response, 'usage'):
            usage = response._raw_response.usage
            input_tokens = getattr(usage, 'prompt_tokens', 0)
            output_tokens = getattr(usage, 'completion_tokens', 0)
    except:
        pass

    return response, input_tokens, output_tokens

def run_single_trial(question_path: str, trial_num: int):
    """Run a single trial for a question and save detailed log."""
    full_path = os.path.join(BASE_DIR, question_path)
    logs_dir = os.path.join(full_path, "logs", RUN_TIMESTAMP)
    os.makedirs(logs_dir, exist_ok=True)

    log_entry = {
        "trial": trial_num,
        "timestamp": datetime.now().isoformat(),
        "model": MODEL,
        "question_path": question_path,
        "input_tokens": 0,
        "output_tokens": 0,
        "llm_response": None,
        "score": 0.0,
        "passed": False,
        "evaluation_result": None,
        "error": None
    }

    try:
        # Load required files
        prompt_path = os.path.join(full_path, "input.txt")
        output_structure_path = os.path.join(full_path, "output_structure.py")
        evaluator_path = os.path.join(full_path, "evaluate.py")

        with open(prompt_path, 'r') as f:
            prompt = f.read().strip()

        log_entry["prompt_length"] = len(prompt)

        # Load output structure and evaluator
        Response_structure = load_output_structure(output_structure_path)
        evaluate_fn = load_evaluator(evaluator_path)

        # Query LLM
        response, input_tokens, output_tokens = query_sglang(prompt, Response_structure)

        log_entry["input_tokens"] = input_tokens
        log_entry["output_tokens"] = output_tokens
        log_entry["total_tokens"] = input_tokens + output_tokens

        # Store response
        if hasattr(response, 'model_dump'):
            log_entry["llm_response"] = response.model_dump()
        elif hasattr(response, '__dict__'):
            log_entry["llm_response"] = {k: str(v) for k, v in response.__dict__.items()}
        else:
            log_entry["llm_response"] = str(response)

        # Evaluate
        passed, detailed_result, score, _ = evaluate_fn(response)

        log_entry["score"] = float(score) if score else 0.0
        log_entry["passed"] = bool(passed)
        log_entry["evaluation_result"] = _convert_to_serializable(detailed_result)

    except Exception as e:
        log_entry["error"] = str(e)
        log_entry["error_traceback"] = traceback.format_exc()

    # Save log file
    log_file = os.path.join(logs_dir, f"trial_{trial_num}_{MODEL.replace('-', '_')}.json")
    with open(log_file, 'w') as f:
        json.dump(log_entry, f, indent=2, default=str)

    return log_entry

def _convert_to_serializable(obj):
    """Convert object to JSON serializable format."""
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

def run_trials_for_question(question_path: str):
    """Run NUM_TRIALS trials for a single question."""
    results = []

    # Run trials sequentially to avoid race conditions with evaluator loading
    for trial_num in range(NUM_TRIALS):
        result = run_single_trial(question_path, trial_num)
        results.append(result)
        time.sleep(1)  # Small delay between trials

    scores = [r.get('score', 0.0) for r in results]

    return {
        'scores': scores,
        'mean': statistics.mean(scores) if scores else 0,
        'max': max(scores) if scores else 0,
        'min': min(scores) if scores else 0,
        'std': statistics.stdev(scores) if len(scores) > 1 else 0,
        'passed': max(scores) >= 0.5 if scores else False,
        'pass_count': sum(1 for s in scores if s >= 0.5),
        'total_input_tokens': sum(r.get('input_tokens', 0) for r in results),
        'total_output_tokens': sum(r.get('output_tokens', 0) for r in results),
        'errors': [r.get('error') for r in results if r.get('error')]
    }

def get_all_questions():
    """Get all question paths in a consistent sorted order."""
    questions = []
    for topic_dir in sorted(glob.glob(os.path.join(BASE_DIR, "*"))):
        if not os.path.isdir(topic_dir):
            continue
        topic = os.path.basename(topic_dir)
        for qtype_dir in sorted(glob.glob(os.path.join(topic_dir, "*"))):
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


def load_questions_from_file(file_path: str):
    """Load question paths from a text file (one path per line).

    Supports both full paths and relative paths from BASE_DIR.
    Example lines:
      /home/daixuan2/.../claude-code-parsed/crash_consistency/basic_implementation/question_11
      crash_consistency/basic_implementation/question_11
    """
    questions = []
    with open(file_path, 'r') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue

            # Convert full path to relative path if needed
            if line.startswith('/'):
                # Full path - extract relative path from BASE_DIR
                if BASE_DIR in line:
                    rel_path = line.replace(BASE_DIR, '').lstrip('/')
                else:
                    # Try to extract topic/qtype/question pattern
                    parts = line.rstrip('/').split('/')
                    # Find the pattern: topic/qtype/question_XX
                    for i in range(len(parts) - 2):
                        if parts[i+2].startswith('question_'):
                            rel_path = '/'.join(parts[i:i+3])
                            break
                    else:
                        print(f"Warning: Could not parse path: {line}", file=sys.stderr)
                        continue
            else:
                rel_path = line

            # Validate the path exists
            full_path = os.path.join(BASE_DIR, rel_path)
            if os.path.isdir(full_path) and \
               os.path.exists(os.path.join(full_path, 'input.txt')) and \
               os.path.exists(os.path.join(full_path, 'evaluate.py')) and \
               os.path.exists(os.path.join(full_path, 'output_structure.py')):
                questions.append(rel_path)
            else:
                print(f"Warning: Invalid or incomplete question path: {line}", file=sys.stderr)

    return questions

def main():
    parser = argparse.ArgumentParser(description='Batch test runner with logging')
    parser.add_argument('-n', '--num-questions', type=int, default=None,
                        help='Number of questions to run (default: all)')
    parser.add_argument('--skip', type=int, default=0,
                        help='Number of questions to skip from the beginning')
    parser.add_argument('-f', '--questions-file', type=str, default=None,
                        help='Path to a text file containing question paths (one per line). '
                             'Each line should be a full path or relative path to a question folder.')
    args = parser.parse_args()

    print(f"Starting batched test run at {datetime.now().isoformat()}", flush=True)
    print(f"Model: {MODEL}, Trials per question: {NUM_TRIALS}, Max workers: {MAX_WORKERS}", flush=True)
    print(f"SGLang endpoint: {SGLANG_BASE_URL}", flush=True)
    print(f"Max tokens: {MAX_TOKENS}, Reasoning/thinking: enabled", flush=True)
    print(f"Logs will be saved to each question's logs/{RUN_TIMESTAMP}/ folder\n", flush=True)

    # Load questions from file or get all questions
    if args.questions_file:
        print(f"Loading questions from file: {args.questions_file}", flush=True)
        questions = load_questions_from_file(args.questions_file)
        if not questions:
            print("Error: No valid questions found in the file.", file=sys.stderr)
            sys.exit(1)
        total_available = len(questions)
        print(f"Loaded {total_available} questions from file", flush=True)
    else:
        questions = get_all_questions()
        total_available = len(questions)

    # Apply skip and limit
    if args.skip > 0:
        questions = questions[args.skip:]
        print(f"Skipping first {args.skip} questions", flush=True)
    if args.num_questions is not None:
        questions = questions[:args.num_questions]

    print(f"Running {len(questions)} of {total_available} total questions\n", flush=True)

    results = {
        'timestamp': datetime.now().isoformat(),
        'model': MODEL,
        'num_trials': NUM_TRIALS,
        'questions': {},
        'by_topic': {},
        'by_type': {}
    }

    total_passed = 0
    total_questions = 0

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        future_to_question = {
            executor.submit(run_trials_for_question, q): q
            for q in questions
        }

        for future in as_completed(future_to_question):
            q = future_to_question[future]
            try:
                result = future.result(timeout=600)  # 10 minute timeout
                results['questions'][q] = result

                parts = q.split('/')
                topic = parts[0]
                qtype = parts[1]

                if topic not in results['by_topic']:
                    results['by_topic'][topic] = {'passed': 0, 'total': 0, 'scores': []}
                results['by_topic'][topic]['total'] += 1
                results['by_topic'][topic]['scores'].append(result['max'])
                if result['passed']:
                    results['by_topic'][topic]['passed'] += 1

                if qtype not in results['by_type']:
                    results['by_type'][qtype] = {'passed': 0, 'total': 0, 'scores': []}
                results['by_type'][qtype]['total'] += 1
                results['by_type'][qtype]['scores'].append(result['max'])
                if result['passed']:
                    results['by_type'][qtype]['passed'] += 1

                total_questions += 1
                if result['passed']:
                    total_passed += 1

                status = "PASS" if result['passed'] else "FAIL"
                tokens = f"in={result['total_input_tokens']}, out={result['total_output_tokens']}"
                scores_str = ",".join([f"{s:.2f}" for s in result['scores']])
                print(f"[{total_questions}/{len(questions)}] {q}: {status} (scores=[{scores_str}], avg={result['mean']:.2f}, max={result['max']:.2f}, {tokens})", flush=True)

            except TimeoutError:
                print(f"[{total_questions}/{len(questions)}] {q}: TIMEOUT (exceeded 10 minutes)", flush=True)
                results['questions'][q] = {
                    'scores': [0.0] * NUM_TRIALS,
                    'mean': 0.0,
                    'max': 0.0,
                    'min': 0.0,
                    'std': 0.0,
                    'passed': False,
                    'pass_count': 0,
                    'error': 'Timeout after 10 minutes'
                }
                total_questions += 1
            except Exception as e:
                print(f"[{total_questions}/{len(questions)}] {q}: ERROR - {e}", flush=True)
                results['questions'][q] = {'error': str(e), 'passed': False}
                total_questions += 1

    results['summary'] = {
        'total': total_questions,
        'passed': total_passed,
        'pass_rate': total_passed / total_questions if total_questions > 0 else 0
    }

    print(f"\n{'='*70}")
    print(f"OVERALL: {total_passed}/{total_questions} passed ({100*total_passed/total_questions:.1f}%)")

    print(f"\nBy Question Type:")
    for qtype in sorted(results['by_type'].keys()):
        data = results['by_type'][qtype]
        avg_score = statistics.mean(data['scores']) if data['scores'] else 0
        print(f"  {qtype}: {data['passed']}/{data['total']} ({100*data['passed']/data['total']:.1f}%), avg_max={avg_score:.2f}")

    print(f"\nBy Topic:")
    for topic in sorted(results['by_topic'].keys()):
        data = results['by_topic'][topic]
        avg_score = statistics.mean(data['scores']) if data['scores'] else 0
        print(f"  {topic}: {data['passed']}/{data['total']} ({100*data['passed']/data['total']:.1f}%), avg_max={avg_score:.2f}")

    print(f"{'='*70}\n")

    output_file = os.path.join(os.path.dirname(BASE_DIR), '..', 'analysis', 'batch_test_results.json')
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2)
    print(f"Results saved to: {output_file}")

if __name__ == '__main__':
    main()
