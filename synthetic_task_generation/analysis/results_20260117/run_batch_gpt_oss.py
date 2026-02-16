#!/usr/bin/env python3
"""
Batch test script for GPT-OSS-120B model.
Uses OpenAI-compatible API endpoint.

Usage:
  python run_batch_gpt_oss.py                    # Run all questions
  python run_batch_gpt_oss.py --skip 100         # Skip first 100 questions
  python run_batch_gpt_oss.py --resume TIMESTAMP # Resume with existing timestamp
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
MODEL = "gpt-oss-120b"
MODEL_NAME = "openai/gpt-oss-120b"
BASE_URL = "http://192.17.101.39:30000/v1"
NUM_TRIALS = 5
MAX_WORKERS = 16

# Will be set in main() based on args
RUN_TIMESTAMP = None

# Thread-safe print
print_lock = threading.Lock()

def safe_print(msg):
    with print_lock:
        print(msg, flush=True)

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

def query_model(prompt: str, response_structure):
    """Query GPT-OSS model via OpenAI-compatible API."""
    client = OpenAI(api_key="dummy", base_url=BASE_URL, timeout=600.0)

    schema_prompt = get_json_schema_prompt(response_structure)
    full_prompt = prompt + schema_prompt

    messages = [{"role": "user", "content": full_prompt}]

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=messages,
        max_tokens=10000,
        extra_body={"thinking": {"type": "enabled"}}
    )

    input_tokens = response.usage.prompt_tokens if response.usage else 0
    output_tokens = response.usage.completion_tokens if response.usage else 0

    content = response.choices[0].message.content
    try:
        json_data = json.loads(content)
    except json.JSONDecodeError:
        match = re.search(r'\{.*\}', content, re.DOTALL)
        if match:
            json_data = json.loads(match.group())
        else:
            raise ValueError(f"Could not parse JSON from response: {content}")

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

        response, input_tokens, output_tokens = query_model(prompt, Response_structure)

        result["response"] = response
        result["input_tokens"] = input_tokens
        result["output_tokens"] = output_tokens

    except Exception as e:
        result["error"] = str(e)
        result["error_traceback"] = traceback.format_exc()

    return result

def evaluate_and_save(gen_result: dict):
    """Evaluate LLM response and save results."""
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

    log_file = os.path.join(logs_dir, f"trial_{trial_num}_gpt_oss_120b.json")
    with open(log_file, 'w') as f:
        json.dump(log_entry, f, indent=2, default=str)

    return log_entry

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

    parser = argparse.ArgumentParser(description='GPT-OSS-120B Batch Test')
    parser.add_argument('--skip', type=int, default=0, help='Number of questions to skip from the beginning')
    parser.add_argument('--resume', type=str, default=None, help='Resume with existing timestamp')
    args = parser.parse_args()

    if args.resume:
        RUN_TIMESTAMP = args.resume
    else:
        RUN_TIMESTAMP = datetime.now().strftime("%Y%m%d_%H%M%S")

    print(f"=" * 80)
    print(f"GPT-OSS-120B Batch Test")
    print(f"=" * 80)
    print(f"Model: {MODEL_NAME}")
    print(f"Endpoint: {BASE_URL}")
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

    all_questions = get_all_questions()
    total_questions = len(all_questions)
    print(f"Total questions: {total_questions}")

    if args.skip > 0:
        all_questions = all_questions[args.skip:]
        print(f"Running questions {args.skip + 1} to {total_questions} ({len(all_questions)} remaining)")
    print()

    results = {'questions': {}}
    completed_count = args.skip
    total_passed = 0

    all_tasks = []
    for q in all_questions:
        for trial_num in range(NUM_TRIALS):
            all_tasks.append((q, trial_num))

    print(f"Total tasks (questions x trials): {len(all_tasks)}")
    print(f"Using parallel execution with {MAX_WORKERS} workers")
    print()

    question_results = {}
    question_results_lock = threading.Lock()

    def get_existing_trial_result(q, trial_num):
        """Check if trial already exists and return its result if so."""
        full_path = os.path.join(BASE_DIR, q)
        log_file = os.path.join(full_path, "logs", RUN_TIMESTAMP, f"trial_{trial_num}_gpt_oss_120b.json")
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
                        pass_rate = 100 * total_passed / running_total if running_total > 0 else 0

                        safe_print(f"[{completed_count}/{total_questions}] {q}: {status} (scores=[{scores_str}], max={result['max']:.2f}) | GPT-OSS:{pass_rate:.1f}%")
            except Exception as e:
                safe_print(f"[ERROR] {task}: {e}")

    running_total = completed_count - args.skip
    print(f"\n{'='*80}")
    print(f"COMPLETED - {running_total} questions (skipped {args.skip})")
    print(f"{'='*80}")
    print(f"GPT-OSS-120B Pass Rate: {total_passed}/{running_total} ({100*total_passed/running_total:.1f}%)" if running_total > 0 else "No questions run")
    print(f"{'='*80}")

    output_file = f"/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/analysis/batch_test_results_gpt_oss_{RUN_TIMESTAMP}.json"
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
