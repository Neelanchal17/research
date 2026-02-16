#!/usr/bin/env python3
"""
Batch test script for Qwen3-235B-A22B-Thinking model.
Uses direct OpenAI client with JSON mode (no instructor).

Usage:
  python run_batch_qwen3_thinker.py                    # Run all questions
  python run_batch_qwen3_thinker.py --skip 100        # Skip first 100
  python run_batch_qwen3_thinker.py --resume TIMESTAMP  # Resume with existing timestamp
"""

import os
import sys
import json
import glob
import time
import statistics
import re
import argparse
from datetime import datetime
import importlib.util
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from openai import OpenAI
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

# Configuration
BASE_DIR = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed"
MODEL = "sglang-qwen3-thinker"
MODEL_NAME = "Qwen/Qwen3-235B-A22B-Thinking-2507-FP8"
SGLANG_BASE_URL = "http://192.17.100.187:30000/v1"
NUM_TRIALS = 5
MAX_WORKERS = 8  # Parallel LLM workers

# Will be set in main() based on args
RUN_TIMESTAMP = None

# Comparison baselines
QWEN_RESULTS = {}
GPT_RESULTS = {}

# Thread-safe print
print_lock = threading.Lock()

def safe_print(msg):
    with print_lock:
        print(msg, flush=True)

def load_existing_results():
    """Load existing Qwen and GPT-OSS results for comparison."""
    global QWEN_RESULTS, GPT_RESULTS

    for log_path in glob.glob(f"{BASE_DIR}/*/*/question_*/logs/trial_*_qwen3_235b.json"):
        parts = log_path.replace(BASE_DIR + "/", "").split("/")
        q_path = "/".join(parts[:3])
        try:
            with open(log_path) as f:
                log = json.load(f)
            score = log.get('score', 0)
            if q_path not in QWEN_RESULTS:
                QWEN_RESULTS[q_path] = {'max': 0, 'passed': False}
            QWEN_RESULTS[q_path]['max'] = max(QWEN_RESULTS[q_path]['max'], score)
            QWEN_RESULTS[q_path]['passed'] = QWEN_RESULTS[q_path]['max'] >= 0.5
        except:
            pass

    for log_path in glob.glob(f"{BASE_DIR}/*/*/question_*/logs/trial_*_gpt_oss_120b.json"):
        parts = log_path.replace(BASE_DIR + "/", "").split("/")
        q_path = "/".join(parts[:3])
        try:
            with open(log_path) as f:
                log = json.load(f)
            trial = log.get('trial', 0)
            if trial > 1:
                continue
            score = log.get('score', 0)
            if q_path not in GPT_RESULTS:
                GPT_RESULTS[q_path] = {'max': 0, 'passed': False}
            GPT_RESULTS[q_path]['max'] = max(GPT_RESULTS[q_path]['max'], score)
            GPT_RESULTS[q_path]['passed'] = GPT_RESULTS[q_path]['max'] >= 0.5
        except:
            pass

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

def query_qwen(prompt: str, response_structure):
    """Query Qwen using direct OpenAI client with JSON mode."""
    client = OpenAI(api_key="EMPTY", base_url=SGLANG_BASE_URL, timeout=600.0)  # 10 min timeout for thinking mode

    # Add JSON schema instructions to prompt
    schema_prompt = get_json_schema_prompt(response_structure)
    full_prompt = prompt + schema_prompt

    messages = [{"role": "user", "content": full_prompt}]

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=messages,
        max_tokens=10000,  # Increased for code generation
        extra_body={"thinking": {"type": "enabled"}}
    )

    input_tokens = response.usage.prompt_tokens if response.usage else 0
    output_tokens = response.usage.completion_tokens if response.usage else 0

    # Parse JSON response - handle thinking mode format
    content = response.choices[0].message.content

    # When thinking mode is enabled, extract content after </think> tag
    if '</think>' in content:
        content = content.split('</think>')[-1].strip()

    # Try to parse JSON
    try:
        json_data = json.loads(content)
    except json.JSONDecodeError:
        # Try to extract JSON block from content
        # Look for JSON that starts with { and ends with }
        match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', content, re.DOTALL)
        if not match:
            # Fallback: try greedy match
            match = re.search(r'\{.*\}', content, re.DOTALL)

        if match:
            json_str = match.group()
            try:
                json_data = json.loads(json_str)
            except json.JSONDecodeError:
                # Try fixing common issues: single quotes to double quotes
                fixed_str = json_str.replace("'", '"')
                try:
                    json_data = json.loads(fixed_str)
                except json.JSONDecodeError:
                    raise ValueError(f"Could not parse JSON from response: {content[:500]}")
        else:
            raise ValueError(f"Could not find JSON in response: {content[:500]}")

    # Create pydantic model instance
    parsed_response = response_structure(**json_data)

    return parsed_response, input_tokens, output_tokens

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

def generate_llm_response(question_path: str, trial_num: int):
    """Generate LLM response only (no evaluation). Returns data needed for eval."""
    full_path = os.path.join(BASE_DIR, question_path)

    result = {
        "question_path": question_path,
        "trial_num": trial_num,
        "full_path": full_path,
        "response": None,
        "input_tokens": 0,
        "output_tokens": 0,
        "error": None,
        "error_traceback": None
    }

    try:
        prompt_path = os.path.join(full_path, "input.txt")
        output_structure_path = os.path.join(full_path, "output_structure.py")

        with open(prompt_path, 'r') as f:
            prompt = f.read().strip()

        result["prompt_length"] = len(prompt)
        Response_structure = load_output_structure(output_structure_path)

        # This is the slow LLM call
        response, input_tokens, output_tokens = query_qwen(prompt, Response_structure)

        result["response"] = response
        result["input_tokens"] = input_tokens
        result["output_tokens"] = output_tokens

    except Exception as e:
        result["error"] = str(e)
        result["error_traceback"] = traceback.format_exc()

    return result

def evaluate_and_save(gen_result: dict):
    """Evaluate LLM response and save results (can run in parallel with next LLM call)."""
    question_path = gen_result["question_path"]
    trial_num = gen_result["trial_num"]
    full_path = gen_result["full_path"]

    logs_dir = os.path.join(full_path, "logs", RUN_TIMESTAMP)
    os.makedirs(logs_dir, exist_ok=True)

    log_entry = {
        "trial": trial_num,
        "timestamp": datetime.now().isoformat(),
        "model": MODEL,
        "run_timestamp": RUN_TIMESTAMP,
        "question_path": question_path,
        "input_tokens": gen_result.get("input_tokens", 0),
        "output_tokens": gen_result.get("output_tokens", 0),
        "total_tokens": gen_result.get("input_tokens", 0) + gen_result.get("output_tokens", 0),
        "prompt_length": gen_result.get("prompt_length", 0),
        "llm_response": None,
        "score": 0.0,
        "passed": False,
        "evaluation_result": None,
        "error": gen_result.get("error"),
        "error_traceback": gen_result.get("error_traceback")
    }

    if gen_result.get("error"):
        # LLM generation failed
        pass
    else:
        try:
            response = gen_result["response"]
            evaluator_path = os.path.join(full_path, "evaluate.py")

            if hasattr(response, 'model_dump'):
                log_entry["llm_response"] = response.model_dump()
            elif hasattr(response, '__dict__'):
                log_entry["llm_response"] = {k: str(v) for k, v in response.__dict__.items()}
            else:
                log_entry["llm_response"] = str(response)

            evaluate_fn = load_evaluator(evaluator_path)
            passed, detailed_result, score, _ = evaluate_fn(response)

            log_entry["score"] = float(score) if score else 0.0
            log_entry["passed"] = bool(passed)
            log_entry["evaluation_result"] = _convert_to_serializable(detailed_result)

        except Exception as e:
            log_entry["error"] = str(e)
            log_entry["error_traceback"] = traceback.format_exc()

    log_file = os.path.join(logs_dir, f"trial_{trial_num}_qwen3_thinker.json")
    with open(log_file, 'w') as f:
        json.dump(log_entry, f, indent=2, default=str)

    return log_entry

def run_single_trial(question_path: str, trial_num: int):
    """Legacy function - generate and evaluate in one call."""
    gen_result = generate_llm_response(question_path, trial_num)
    return evaluate_and_save(gen_result)

def run_trials_for_question(question_path: str):
    results = []
    for trial_num in range(NUM_TRIALS):
        result = run_single_trial(question_path, trial_num)
        results.append(result)
        time.sleep(0.2)

    scores = [r.get('score', 0.0) for r in results]
    return {
        'question_path': question_path,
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

def main():
    global RUN_TIMESTAMP

    parser = argparse.ArgumentParser(description='Qwen3-235B-Thinker Batch Test')
    parser.add_argument('--skip', type=int, default=0, help='Number of questions to skip from the beginning')
    parser.add_argument('--resume', type=str, default=None, help='Resume with existing timestamp (e.g., 20260114_005633)')
    args = parser.parse_args()

    # Set timestamp
    if args.resume:
        RUN_TIMESTAMP = args.resume
    else:
        RUN_TIMESTAMP = datetime.now().strftime("%Y%m%d_%H%M%S")

    print(f"=" * 80)
    print(f"Qwen3-235B-Thinker Batch Test (Direct OpenAI Client)")
    print(f"=" * 80)
    print(f"Model: {MODEL_NAME}")
    print(f"Endpoint: {SGLANG_BASE_URL}")
    print(f"Start time: {datetime.now().isoformat()}")
    print(f"Run timestamp: {RUN_TIMESTAMP}")
    print(f"Trials per question: {NUM_TRIALS}")
    print(f"Max workers: {MAX_WORKERS}")
    if args.skip > 0:
        print(f"Skipping first: {args.skip} questions")
    if args.resume:
        print(f"Resuming with timestamp: {args.resume}")
    print(f"=" * 80)
    print()

    load_existing_results()
    print(f"Loaded {len(QWEN_RESULTS)} Qwen results, {len(GPT_RESULTS)} GPT-OSS results for comparison")
    print()

    all_questions = get_all_questions()
    total_questions = len(all_questions)
    print(f"Total questions: {total_questions}")

    # Apply skip
    if args.skip > 0:
        all_questions = all_questions[args.skip:]
        print(f"Running questions {args.skip + 1} to {total_questions} ({len(all_questions)} remaining)")
    print()

    results = {'questions': {}}
    completed_count = args.skip  # Start counter from skip value
    total_passed = 0

    # Build list of all (question, trial) pairs
    all_tasks = []
    for q in all_questions:
        for trial_num in range(NUM_TRIALS):
            all_tasks.append((q, trial_num))

    print(f"Total tasks (questions x trials): {len(all_tasks)}")
    print(f"Using parallel execution with {MAX_WORKERS} workers")
    print()

    # Parallel execution for both LLM and eval
    question_results = {}  # Collect results per question
    question_results_lock = threading.Lock()

    def get_existing_trial_result(q, trial_num):
        """Check if trial already exists and return its result if so."""
        full_path = os.path.join(BASE_DIR, q)
        log_file = os.path.join(full_path, "logs", RUN_TIMESTAMP, f"trial_{trial_num}_qwen3_thinker.json")
        if os.path.exists(log_file):
            try:
                with open(log_file) as f:
                    return json.load(f)
            except:
                pass
        return None

    def process_single_task(task_info):
        """Process a single (question, trial) task - LLM gen + eval."""
        q, trial_num = task_info

        # Check if this trial already exists (for resume)
        existing = get_existing_trial_result(q, trial_num)
        if existing:
            return q, trial_num, existing, True  # True = was cached

        gen_result = generate_llm_response(q, trial_num)
        log_entry = evaluate_and_save(gen_result)
        return q, trial_num, log_entry, False  # False = was new

    # Filter out tasks that already have results
    tasks_to_run = []
    cached_results = []
    for task in all_tasks:
        q, trial_num = task
        existing = get_existing_trial_result(q, trial_num)
        if existing:
            cached_results.append((q, trial_num, existing))
        else:
            tasks_to_run.append(task)

    if cached_results:
        print(f"Found {len(cached_results)} existing trial results, {len(tasks_to_run)} remaining to run")
        print()

    # Process cached results first
    for q, trial_num, log_entry in cached_results:
        score = log_entry.get('score', 0)
        with question_results_lock:
            if q not in question_results:
                question_results[q] = []
            question_results[q].append(log_entry)

            if len(question_results[q]) == NUM_TRIALS:
                scores = [r.get('score', 0.0) for r in question_results[q]]
                result = {
                    'question_path': q,
                    'scores': scores,
                    'mean': statistics.mean(scores) if scores else 0,
                    'max': max(scores) if scores else 0,
                    'passed': max(scores) >= 0.5 if scores else False,
                }
                results['questions'][q] = result
                completed_count += 1
                if result['passed']:
                    total_passed += 1

    if cached_results:
        print(f"Loaded {len(cached_results)} cached results, {completed_count} questions complete")
        print(f"Current pass rate: {total_passed}/{completed_count} ({100*total_passed/completed_count:.1f}%)" if completed_count > 0 else "")
        print()

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        future_to_task = {executor.submit(process_single_task, task): task for task in tasks_to_run}

        task_done = 0
        for future in as_completed(future_to_task):
            task = future_to_task[future]
            task_done += 1
            try:
                q, trial_num, log_entry, was_cached = future.result()
                score = log_entry.get('score', 0)
                safe_print(f"  [TASK {task_done}/{len(tasks_to_run)}] {q} trial {trial_num}: score={score:.2f}")

                with question_results_lock:
                    if q not in question_results:
                        question_results[q] = []
                    question_results[q].append(log_entry)

                    # Check if all trials for this question are done
                    if len(question_results[q]) == NUM_TRIALS:
                        scores = [r.get('score', 0.0) for r in question_results[q]]
                        result = {
                            'question_path': q,
                            'scores': scores,
                            'mean': statistics.mean(scores) if scores else 0,
                            'max': max(scores) if scores else 0,
                            'passed': max(scores) >= 0.5 if scores else False,
                        }
                        results['questions'][q] = result

                        completed_count += 1
                        if result['passed']:
                            total_passed += 1

                        status = "PASS" if result['passed'] else "FAIL"
                        scores_str = ",".join([f"{s:.2f}" for s in scores])

                        running_total = completed_count - args.skip
                        qwen_thinker_rate = 100 * total_passed / running_total if running_total > 0 else 0

                        safe_print(f"[{completed_count}/{total_questions}] {q}: {status} (scores=[{scores_str}], max={result['max']:.2f}) | Qwen-Thinker:{qwen_thinker_rate:.1f}%")
            except Exception as e:
                safe_print(f"[ERROR] {task}: {e}")

    running_total = completed_count - args.skip
    print(f"\n{'='*80}")
    print(f"COMPLETED - {running_total} questions (skipped {args.skip})")
    print(f"{'='*80}")
    print(f"Qwen3-Thinker Pass Rate: {total_passed}/{running_total} ({100*total_passed/running_total:.1f}%)" if running_total > 0 else "No questions run")

    qwen_passed = sum(1 for r in QWEN_RESULTS.values() if r.get('passed', False))
    gpt_passed = sum(1 for r in GPT_RESULTS.values() if r.get('passed', False))
    print(f"Qwen3-235B Pass Rate: {qwen_passed}/{len(QWEN_RESULTS)} ({100*qwen_passed/len(QWEN_RESULTS):.1f}%)" if QWEN_RESULTS else "Qwen: N/A")
    print(f"GPT-OSS-120B Pass Rate: {gpt_passed}/{len(GPT_RESULTS)} ({100*gpt_passed/len(GPT_RESULTS):.1f}%)" if GPT_RESULTS else "GPT: N/A")
    print(f"{'='*80}")

    output_file = f"/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/analysis/batch_test_results_qwen3_thinker_{RUN_TIMESTAMP}.json"
    final_results = {
        "timestamp": datetime.now().isoformat(),
        "run_timestamp": RUN_TIMESTAMP,
        "model": MODEL,
        "model_name": MODEL_NAME,
        "num_trials": NUM_TRIALS,
        "skip": args.skip,
        "questions": results['questions'],
        "summary": {
            "total_questions": running_total,
            "total_passed": total_passed,
            "pass_rate": total_passed / running_total if running_total > 0 else 0,
        }
    }

    with open(output_file, 'w') as f:
        json.dump(final_results, f, indent=2, default=str)

    print(f"\nResults saved to: {output_file}")

if __name__ == '__main__':
    main()
