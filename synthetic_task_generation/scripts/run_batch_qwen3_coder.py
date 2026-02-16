#!/usr/bin/env python3
"""
Qwen3-Coder-480B batch test with parallel execution.
"""

import os
import sys
import json
import glob
import time
import statistics
from datetime import datetime
import importlib.util
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from openai import OpenAI
import instructor
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed"
MODEL = "qwen3-coder-480b"
MODEL_NAME = "Qwen/Qwen3-Coder-480B-A35B-Instruct-FP8"
SGLANG_BASE_URL = "http://192.17.100.191:30000/v1"
NUM_TRIALS = 5
MAX_WORKERS = 16

GPT_OSS_RESULTS_FILE = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/analysis/batch_test_results.json"

print_lock = threading.Lock()

def safe_print(*args, **kwargs):
    with print_lock:
        print(*args, **kwargs, flush=True)

def load_gpt_oss_results():
    try:
        with open(GPT_OSS_RESULTS_FILE) as f:
            data = json.load(f)
        return data.get('questions', {})
    except:
        return {}

GPT_OSS_RESULTS = load_gpt_oss_results()

def load_output_structure(output_structure_path: str):
    spec = importlib.util.spec_from_file_location(
        f"output_structure_{hash(output_structure_path)}",
        output_structure_path
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Response_structure

def load_evaluator(evaluator_path: str):
    evaluator_dir = os.path.dirname(evaluator_path)
    sys.path.insert(0, evaluator_dir)
    spec = importlib.util.spec_from_file_location(
        f"evaluator_{hash(evaluator_path)}",
        evaluator_path
    )
    evaluator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(evaluator)
    evaluate_fn = evaluator.evaluate_llm_response
    sys.path.remove(evaluator_dir)
    return evaluate_fn

def query_model(prompt: str, response_structure):
    client = instructor.from_openai(
        OpenAI(api_key="EMPTY", base_url=SGLANG_BASE_URL),
        mode=instructor.Mode.JSON,
    )
    messages = [{"role": "user", "content": prompt}]
    response = client.chat.completions.create(
        model=MODEL_NAME,
        response_model=response_structure,
        messages=messages,
        max_tokens=4096,
    )
    input_tokens = output_tokens = 0
    try:
        if hasattr(response, '_raw_response') and hasattr(response._raw_response, 'usage'):
            usage = response._raw_response.usage
            input_tokens = getattr(usage, 'prompt_tokens', 0)
            output_tokens = getattr(usage, 'completion_tokens', 0)
    except:
        pass
    return response, input_tokens, output_tokens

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

def run_single_trial(question_path: str, trial_num: int):
    full_path = os.path.join(BASE_DIR, question_path)
    logs_dir = os.path.join(full_path, "logs")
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
        prompt_path = os.path.join(full_path, "input.txt")
        output_structure_path = os.path.join(full_path, "output_structure.py")
        evaluator_path = os.path.join(full_path, "evaluate.py")

        with open(prompt_path, 'r') as f:
            prompt = f.read().strip()

        log_entry["prompt_length"] = len(prompt)

        Response_structure = load_output_structure(output_structure_path)
        evaluate_fn = load_evaluator(evaluator_path)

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

        passed, detailed_result, score, _ = evaluate_fn(response)

        log_entry["score"] = float(score) if score else 0.0
        log_entry["passed"] = bool(passed)
        log_entry["evaluation_result"] = _convert_to_serializable(detailed_result)

    except Exception as e:
        log_entry["error"] = str(e)
        log_entry["error_traceback"] = traceback.format_exc()

    log_file = os.path.join(logs_dir, f"trial_{trial_num}_{MODEL}.json")
    with open(log_file, 'w') as f:
        json.dump(log_entry, f, indent=2, default=str)

    return log_entry

def run_trials_for_question(question_path: str):
    results = []
    for trial_num in range(NUM_TRIALS):
        result = run_single_trial(question_path, trial_num)
        results.append(result)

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

def compare_with_gpt_oss(question_path, result):
    gpt_result = GPT_OSS_RESULTS.get(question_path, {})
    gpt_passed = gpt_result.get('passed', False)
    ds_passed = result['passed']

    if ds_passed and not gpt_passed:
        return "QWEN_BETTER"
    elif gpt_passed and not ds_passed:
        return "GPT_BETTER"
    elif ds_passed and gpt_passed:
        return "BOTH_PASS"
    else:
        return "BOTH_FAIL"

def main():
    print(f"=" * 80)
    print(f"Qwen3-Coder-480B Batch Test")
    print(f"=" * 80)
    print(f"Start time: {datetime.now().isoformat()}")
    print(f"Model: {MODEL_NAME}")
    print(f"Trials per question: {NUM_TRIALS}")
    print(f"Max workers: {MAX_WORKERS}")
    print(f"=" * 80)
    print()

    all_questions = get_all_questions()

    print(f"Total questions: {len(all_questions)}")
    print()

    results = {
        'questions': {},
        'comparison': {'QWEN_BETTER': 0, 'GPT_BETTER': 0, 'BOTH_PASS': 0, 'BOTH_FAIL': 0}
    }

    completed_count = 0
    total_passed = 0
    gpt_total_passed = sum(1 for q in GPT_OSS_RESULTS.values() if q.get('passed', False))

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        future_to_question = {
            executor.submit(run_trials_for_question, q): q
            for q in all_questions
        }

        for future in as_completed(future_to_question):
            question_path = future_to_question[future]
            try:
                result = future.result()
                results['questions'][question_path] = result

                completed_count += 1
                if result['passed']:
                    total_passed += 1

                comparison = compare_with_gpt_oss(question_path, result)
                results['comparison'][comparison] += 1

                status = "PASS" if result['passed'] else "FAIL"
                scores_str = ",".join([f"{s:.2f}" for s in result['scores']])
                cmp_icon = {"QWEN_BETTER": "▲", "GPT_BETTER": "▼", "BOTH_PASS": "=", "BOTH_FAIL": "-"}[comparison]
                qwen_rate = 100 * total_passed / completed_count
                gpt_rate = 100 * gpt_total_passed / len(GPT_OSS_RESULTS) if GPT_OSS_RESULTS else 0

                safe_print(f"[{completed_count}/{len(all_questions)}] {question_path}: {status} {cmp_icon} (scores=[{scores_str}], avg={result['mean']:.2f}, max={result['max']:.2f}) | QWEN:{qwen_rate:.1f}% vs GPT:{gpt_rate:.1f}%")

            except Exception as e:
                safe_print(f"[ERROR] {question_path}: {e}")
                completed_count += 1

    # Save final results
    results_file = f"/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/analysis/batch_test_results_{MODEL}.json"
    results['summary'] = {
        'model': MODEL_NAME,
        'total_questions': len(all_questions),
        'total_passed': total_passed,
        'pass_rate': total_passed / len(all_questions) if all_questions else 0,
        'comparison': results['comparison'],
        'timestamp': datetime.now().isoformat()
    }
    with open(results_file, 'w') as f:
        json.dump(results, f, indent=2, default=str)

    print(f"\n{'='*80}")
    print(f"DONE - {completed_count} questions completed")
    print(f"Pass rate: {total_passed}/{len(all_questions)} ({100*total_passed/len(all_questions):.1f}%)")
    print(f"Results saved to: {results_file}")
    print(f"{'='*80}")

if __name__ == '__main__':
    main()
