#!/usr/bin/env python3
"""
Re-run fixed questions for GPT-OSS and DeepSeek models.
Replaces existing logs with new results.
"""

import os
import sys
import json
import time
import statistics
import re
import shutil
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
NUM_TRIALS = 5
MAX_WORKERS = 8

# Model configurations
MODELS = {
    "gpt_oss_120b": {
        "name": "openai/gpt-oss-120b",
        "base_url": "http://192.17.101.39:30000/v1",
        "api_key": "dummy",
        "log_suffix": "gpt_oss_120b",
        "extra_body": {"thinking": {"type": "enabled"}}
    },
    "deepseek_v3": {
        "name": "deepseek-chat",
        "base_url": "https://api.deepseek.com/v1",
        "api_key": os.getenv("DEEPSEEK_API_KEY", ""),
        "log_suffix": "deepseek_v3_2",
        "extra_body": {}
    }
}

# Fixed questions to re-run
FIXED_QUESTIONS = [
    # file_system_api/performance_modeling (12 questions) - input.txt restored
    *[f"file_system_api/performance_modeling/question_{i:02d}" for i in range(1, 13)],

    # input.txt error code fixes
    "data_integrity/basic_implementation/question_03",
    "data_integrity/basic_implementation/question_06",
    "data_integrity/basic_implementation/question_07",
    "data_integrity/new_feature_development/question_01",
    "data_integrity/new_feature_development/question_02",
    "data_integrity/new_feature_development/question_09",
    "file_system_api/basic_implementation/question_02",
    "file_system_api/basic_implementation/question_03",
    "file_system_api/basic_implementation/question_04",
    "file_system_api/basic_implementation/question_05",
    "file_system_api/basic_implementation/question_07",
    "file_system_api/basic_implementation/question_08",
    "file_system_api/basic_implementation/question_09",
    "file_system_api/basic_implementation/question_10",
    "file_system_api/basic_implementation/question_11",
    "file_system_api/new_feature_development/question_01",
    "file_system_api/new_feature_development/question_02",
    "file_system_api/new_feature_development/question_03",
    "file_system_api/new_feature_development/question_04",
    "file_system_api/new_feature_development/question_05",
    "file_system_api/new_feature_development/question_07",
    "file_system_api/new_feature_development/question_08",
    "file_system_api/new_feature_development/question_09",
    "file_system_api/new_feature_development/question_10",
    "file_system_api/new_feature_development/question_11",
    "file_system_api/performance_optimizations/question_08",
    "file_system_api/performance_optimizations/question_09",
    "file_system_api/performance_optimizations/question_10",
    "file_system_implementation/debugging/question_04",
    "file_system_implementation/debugging/question_05",
    "file_system_implementation/debugging/question_07",
    "file_system_implementation/debugging/question_08",
    "file_system_implementation/debugging/question_09",
    "file_system_implementation/debugging/question_11",
    "hard_disk_drives/basic_implementation/question_06",
    "io_devices/basic_implementation/question_05",
    "io_devices/basic_implementation/question_10",
    "io_devices/new_feature_development/question_05",
    "log_structured_fs/new_feature_development/question_01",

    # evaluate.py error code check fixes
    "fast_file_system/new_feature_development/question_04",
    "data_integrity/new_feature_development/question_08",
    "distributed_fs/debugging/question_11",

    # distributed_fs/basic_implementation output_structure fixes
    *[f"distributed_fs/basic_implementation/question_{i:02d}" for i in range(5, 13)],

    # NEW: evaluate.py errno mismatch fixes (2026-01-18)
    # distributed_fs - 17 files with == -1 changed to < 0
    "distributed_fs/debugging/question_02",
    "distributed_fs/debugging/question_05",
    "distributed_fs/debugging/question_06",
    "distributed_fs/debugging/question_08",
    "distributed_fs/debugging/question_09",
    "distributed_fs/basic_implementation/question_02",
    "distributed_fs/basic_implementation/question_03",
    "distributed_fs/basic_implementation/question_09",
    "distributed_fs/performance_optimizations/question_08",
    "distributed_fs/new_feature_development/question_01",
    "distributed_fs/new_feature_development/question_02",
    "distributed_fs/new_feature_development/question_03",
    "distributed_fs/new_feature_development/question_04",
    "distributed_fs/new_feature_development/question_05",
    "distributed_fs/new_feature_development/question_09",
    "distributed_fs/new_feature_development/question_10",
    "distributed_fs/new_feature_development/question_12",
    # raid - 1 file
    "raid/basic_implementation/question_06",
]

# Remove duplicates
FIXED_QUESTIONS = list(set(FIXED_QUESTIONS))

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

def query_model(prompt: str, response_structure, model_config):
    client = OpenAI(
        api_key=model_config["api_key"],
        base_url=model_config["base_url"],
        timeout=600.0
    )

    schema_prompt = get_json_schema_prompt(response_structure)
    full_prompt = prompt + schema_prompt
    messages = [{"role": "user", "content": full_prompt}]

    kwargs = {
        "model": model_config["name"],
        "messages": messages,
        "max_tokens": 8192,
    }
    if model_config["extra_body"]:
        kwargs["extra_body"] = model_config["extra_body"]

    response = client.chat.completions.create(**kwargs)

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

def run_single_trial(question_path: str, trial_num: int, model_key: str, model_config: dict, timestamp: str):
    full_path = os.path.join(BASE_DIR, question_path)

    log_entry = {
        "trial": trial_num,
        "timestamp": datetime.now().isoformat(),
        "model": model_key,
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
        response, input_tokens, output_tokens = query_model(prompt, Response_structure, model_config)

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
    log_file = os.path.join(logs_dir, f"trial_{trial_num}_{model_config['log_suffix']}.json")
    with open(log_file, 'w') as f:
        json.dump(log_entry, f, indent=2, default=str)

    return log_entry

def find_latest_logs(question_path: str, model_suffix: str):
    """Find the latest log directory for a model."""
    full_path = os.path.join(BASE_DIR, question_path)
    logs_base = os.path.join(full_path, "logs")

    if not os.path.exists(logs_base):
        return None

    # Find directories that have logs for this model
    latest_dir = None
    latest_time = None

    for dirname in os.listdir(logs_base):
        dir_path = os.path.join(logs_base, dirname)
        if not os.path.isdir(dir_path):
            continue

        # Check if this directory has logs for this model
        has_model_logs = any(
            f.endswith(f"_{model_suffix}.json")
            for f in os.listdir(dir_path)
        )

        if has_model_logs:
            try:
                dir_time = datetime.strptime(dirname, "%Y%m%d_%H%M%S")
                if latest_time is None or dir_time > latest_time:
                    latest_time = dir_time
                    latest_dir = dir_path
            except ValueError:
                continue

    return latest_dir

def remove_old_logs(question_path: str, model_suffix: str):
    """Remove old logs for a specific model."""
    full_path = os.path.join(BASE_DIR, question_path)
    logs_base = os.path.join(full_path, "logs")

    if not os.path.exists(logs_base):
        return

    for dirname in os.listdir(logs_base):
        dir_path = os.path.join(logs_base, dirname)
        if not os.path.isdir(dir_path):
            continue

        # Remove model-specific logs
        for filename in os.listdir(dir_path):
            if filename.endswith(f"_{model_suffix}.json"):
                os.remove(os.path.join(dir_path, filename))

def main():
    import argparse
    parser = argparse.ArgumentParser(description='Re-run fixed questions')
    parser.add_argument('--model', type=str, choices=['gpt_oss_120b', 'deepseek_v3', 'both'],
                        default='both', help='Model to run')
    parser.add_argument('--dry-run', action='store_true', help='Show what would be done without running')
    args = parser.parse_args()

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    models_to_run = []
    if args.model == 'both':
        models_to_run = ['gpt_oss_120b', 'deepseek_v3']
    else:
        models_to_run = [args.model]

    print(f"{'='*80}")
    print(f"Re-running {len(FIXED_QUESTIONS)} fixed questions")
    print(f"{'='*80}")
    print(f"Models: {', '.join(models_to_run)}")
    print(f"Trials per question: {NUM_TRIALS}")
    print(f"Timestamp: {timestamp}")
    print(f"{'='*80}\n")

    if args.dry_run:
        print("DRY RUN - would process these questions:")
        for q in sorted(FIXED_QUESTIONS):
            print(f"  {q}")
        return

    for model_key in models_to_run:
        model_config = MODELS[model_key]
        print(f"\n{'='*80}")
        print(f"Running model: {model_key}")
        print(f"{'='*80}\n")

        # Create all tasks
        all_tasks = []
        for q in FIXED_QUESTIONS:
            for trial_num in range(NUM_TRIALS):
                all_tasks.append((q, trial_num, model_key, model_config, timestamp))

        print(f"Total tasks: {len(all_tasks)}")

        # Remove old logs first
        print("Removing old logs...")
        for q in FIXED_QUESTIONS:
            remove_old_logs(q, model_config['log_suffix'])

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
                q, trial_num, _, _, _ = task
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
        print(f"Summary for {model_key}")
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

        avg_max = statistics.mean(all_max_scores) if all_max_scores else 0
        print(f"\nPass rate: {total_passed}/{len(results)} ({100*total_passed/len(results):.1f}%)")
        print(f"Average max score: {avg_max:.3f}")

if __name__ == '__main__':
    main()
