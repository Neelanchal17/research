#!/usr/bin/env python3
"""
Re-run specific questions for DeepSeek only.
These questions had fixes applied after the last deepseek run.
"""

import os
import sys
import json
import time
import re
from datetime import datetime
import importlib.util
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

# Configuration
BASE_DIR = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed"
NUM_TRIALS = 5
MAX_WORKERS = 8

# DeepSeek config
MODEL_CONFIG = {
    "name": "deepseek-chat",
    "base_url": "https://api.deepseek.com/v1",
    "api_key": os.getenv("DEEPSEEK_API_KEY", ""),
    "log_suffix": "deepseek_v3_2",
}

# Questions that need deepseek re-run (fix was made after last deepseek log)
QUESTIONS_TO_RERUN = [
    "distributed_fs/debugging/question_02",
    "distributed_fs/debugging/question_05",
    "distributed_fs/debugging/question_06",
    "distributed_fs/debugging/question_08",
    "distributed_fs/debugging/question_09",
    "distributed_fs/basic_implementation/question_02",
    "distributed_fs/basic_implementation/question_03",
    "distributed_fs/performance_optimizations/question_08",
    "distributed_fs/new_feature_development/question_01",
    "distributed_fs/new_feature_development/question_02",
    "distributed_fs/new_feature_development/question_03",
    "distributed_fs/new_feature_development/question_04",
    "distributed_fs/new_feature_development/question_05",
    "distributed_fs/new_feature_development/question_09",
    "distributed_fs/new_feature_development/question_10",
    "distributed_fs/new_feature_development/question_12",
    "file_system_implementation/debugging/question_11",
    "raid/basic_implementation/question_06",
]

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
    client = OpenAI(
        api_key=MODEL_CONFIG["api_key"],
        base_url=MODEL_CONFIG["base_url"],
        timeout=600.0
    )

    schema_prompt = get_json_schema_prompt(response_structure)
    full_prompt = prompt + schema_prompt
    messages = [{"role": "user", "content": full_prompt}]

    response = client.chat.completions.create(
        model=MODEL_CONFIG["name"],
        messages=messages,
        max_tokens=8192,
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
            raise ValueError(f"Could not parse JSON from response: {content[:500]}")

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

def run_single_trial(question_path: str, trial_num: int, timestamp: str):
    full_path = os.path.join(BASE_DIR, question_path)

    log_entry = {
        "trial": trial_num,
        "timestamp": datetime.now().isoformat(),
        "model": "deepseek_v3",
        "run_timestamp": timestamp,
        "question_path": question_path,
        "input_tokens": 0,
        "output_tokens": 0,
        "total_tokens": 0,
        "llm_response": None,
        "score": 0.0,
        "passed": False,
        "evaluation_result": None,
        "error": None,
        "error_traceback": None
    }

    try:
        prompt_path = os.path.join(full_path, "input.txt")
        output_structure_path = os.path.join(full_path, "output_structure.py")
        evaluator_path = os.path.join(full_path, "evaluate.py")

        with open(prompt_path, 'r') as f:
            prompt = f.read().strip()

        Response_structure = load_output_structure(output_structure_path)
        response, input_tokens, output_tokens = query_model(prompt, Response_structure)

        log_entry["input_tokens"] = input_tokens
        log_entry["output_tokens"] = output_tokens
        log_entry["total_tokens"] = input_tokens + output_tokens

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

    # Save log
    logs_dir = os.path.join(full_path, "logs", timestamp)
    os.makedirs(logs_dir, exist_ok=True)
    log_file = os.path.join(logs_dir, f"trial_{trial_num}_{MODEL_CONFIG['log_suffix']}.json")
    with open(log_file, 'w') as f:
        json.dump(log_entry, f, indent=2, default=str)

    return log_entry

def main():
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    print(f"{'='*80}")
    print(f"Re-running {len(QUESTIONS_TO_RERUN)} questions for DeepSeek")
    print(f"{'='*80}")
    print(f"Trials per question: {NUM_TRIALS}")
    print(f"Timestamp: {timestamp}")
    print(f"{'='*80}\n")

    # Create all tasks
    all_tasks = []
    for q in QUESTIONS_TO_RERUN:
        for trial_num in range(NUM_TRIALS):
            all_tasks.append((q, trial_num, timestamp))

    print(f"Total tasks: {len(all_tasks)}")

    # Run tasks
    results = {}
    completed = 0

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        future_to_task = {
            executor.submit(run_single_trial, *task): task
            for task in all_tasks
        }

        for future in as_completed(future_to_task):
            task = future_to_task[future]
            q, trial_num, _ = task
            completed += 1

            try:
                log_entry = future.result()
                score = log_entry.get('score', 0)

                if q not in results:
                    results[q] = []
                results[q].append(log_entry)

                safe_print(f"[{completed}/{len(all_tasks)}] {q} trial {trial_num}: score={score:.2f}")

            except Exception as e:
                safe_print(f"[ERROR] {q} trial {trial_num}: {e}")

    # Print summary
    print(f"\n{'='*80}")
    print(f"Summary")
    print(f"{'='*80}")

    total_passed = 0
    all_max_scores = []

    for q in sorted(results.keys()):
        scores = [r.get('score', 0) for r in results[q]]
        max_score = max(scores) if scores else 0
        passed = max_score >= 0.5
        if passed:
            total_passed += 1
        all_max_scores.append(max_score)

        status = "PASS" if passed else "FAIL"
        scores_str = ",".join([f"{s:.2f}" for s in scores])
        print(f"{q}: {status} (scores=[{scores_str}], max={max_score:.2f})")

    if all_max_scores:
        import statistics
        avg_max = statistics.mean(all_max_scores)
        print(f"\nPass rate: {total_passed}/{len(results)} ({100*total_passed/len(results):.1f}%)")
        print(f"Average max score: {avg_max:.3f}")

if __name__ == '__main__':
    main()
