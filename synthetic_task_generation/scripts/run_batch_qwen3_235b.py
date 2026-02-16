#!/usr/bin/env python3
"""
Batch test script for Qwen3-235B-A22B-Thinking model.
Runs all questions with 2 trials, max batch size 4.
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

# Configuration
BASE_DIR = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed"
MODEL = "sglang-qwen3-235b"
MODEL_NAME = "Qwen/Qwen3-235B-A22B-Thinking-2507-FP8"
SGLANG_BASE_URL = "http://192.17.100.187:30000/v1"
NUM_TRIALS = 2
MAX_WORKERS = 4  # Batch size

# Comparison baseline
DEEPSEEK_RESULTS_FILE = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/analysis/batch_test_results_deepseek_v3.json"

# Thread-safe print
print_lock = threading.Lock()

def safe_print(msg):
    with print_lock:
        print(msg, flush=True)

def load_baseline_results():
    try:
        with open(DEEPSEEK_RESULTS_FILE) as f:
            data = json.load(f)
        return data.get('questions', {})
    except:
        return {}

BASELINE_RESULTS = load_baseline_results()

def load_output_structure(output_structure_path: str):
    # Clear any cached modules
    for mod_name in list(sys.modules.keys()):
        if 'output_structure' in mod_name:
            del sys.modules[mod_name]

    spec = importlib.util.spec_from_file_location("output_structure", output_structure_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Response_structure

def load_evaluator(evaluator_path: str):
    # Clear any cached modules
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

def query_qwen(prompt: str, response_structure):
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

        response, input_tokens, output_tokens = query_qwen(prompt, Response_structure)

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

    log_file = os.path.join(logs_dir, f"trial_{trial_num}_qwen3_235b.json")
    with open(log_file, 'w') as f:
        json.dump(log_entry, f, indent=2, default=str)

    return log_entry

def run_trials_for_question(question_path: str):
    results = []
    for trial_num in range(NUM_TRIALS):
        result = run_single_trial(question_path, trial_num)
        results.append(result)
        time.sleep(0.2)  # Small delay between trials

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

def get_completed_questions():
    completed = set()
    for log_path in glob.glob(f"{BASE_DIR}/*/*/question_*/logs/trial_0_qwen3_235b.json"):
        parts = log_path.replace(BASE_DIR + "/", "").split("/")
        q_path = "/".join(parts[:3])
        completed.add(q_path)
    return completed

def compare_with_baseline(question_path, qwen_result):
    baseline = BASELINE_RESULTS.get(question_path, {})
    baseline_passed = baseline.get('passed', False)
    qwen_passed = qwen_result['passed']

    if qwen_passed and not baseline_passed:
        return "QWEN_BETTER"
    elif baseline_passed and not qwen_passed:
        return "DS_BETTER"
    elif qwen_passed and baseline_passed:
        return "BOTH_PASS"
    else:
        return "BOTH_FAIL"

def main():
    print(f"=" * 80)
    print(f"Qwen3-235B-A22B-Thinking Batch Test")
    print(f"=" * 80)
    print(f"Model: {MODEL_NAME}")
    print(f"Endpoint: {SGLANG_BASE_URL}")
    print(f"Start time: {datetime.now().isoformat()}")
    print(f"Trials per question: {NUM_TRIALS}")
    print(f"Max workers (batch size): {MAX_WORKERS}")
    print(f"=" * 80)
    print()

    all_questions = get_all_questions()
    completed = get_completed_questions()
    remaining = [q for q in all_questions if q not in completed]

    print(f"Total questions: {len(all_questions)}")
    print(f"Already completed: {len(completed)}")
    print(f"Remaining: {len(remaining)}")
    print()

    # Track results
    results = {'questions': {}, 'comparison': {'QWEN_BETTER': 0, 'DS_BETTER': 0, 'BOTH_PASS': 0, 'BOTH_FAIL': 0}}

    # Load existing results
    for q in completed:
        logs = glob.glob(f"{BASE_DIR}/{q}/logs/trial_*_qwen3_235b.json")
        scores = []
        for log_path in logs:
            try:
                with open(log_path) as f:
                    log = json.load(f)
                scores.append(log.get('score', 0))
            except:
                pass
        if scores:
            results['questions'][q] = {'max': max(scores), 'passed': max(scores) >= 0.5, 'scores': scores}
            cmp = compare_with_baseline(q, results['questions'][q])
            results['comparison'][cmp] += 1

    total_passed = sum(1 for r in results['questions'].values() if r.get('passed', False))
    total_done = len(results['questions'])
    baseline_total_passed = sum(1 for q in BASELINE_RESULTS.values() if q.get('passed', False))

    # Process remaining questions with thread pool
    completed_count = total_done

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        future_to_question = {executor.submit(run_trials_for_question, q): q for q in remaining}

        for future in as_completed(future_to_question):
            q = future_to_question[future]
            try:
                result = future.result()
                results['questions'][q] = result

                completed_count += 1
                if result['passed']:
                    total_passed += 1

                comparison = compare_with_baseline(q, result)
                results['comparison'][comparison] += 1

                status = "PASS" if result['passed'] else "FAIL"
                scores_str = ",".join([f"{s:.2f}" for s in result['scores']])
                cmp_icon = {"QWEN_BETTER": "▲", "DS_BETTER": "▼", "BOTH_PASS": "=", "BOTH_FAIL": "-"}[comparison]
                qwen_rate = 100 * total_passed / completed_count
                ds_rate = 100 * baseline_total_passed / len(BASELINE_RESULTS) if BASELINE_RESULTS else 0

                safe_print(f"[{completed_count}/{len(all_questions)}] {q}: {status} {cmp_icon} (scores=[{scores_str}], max={result['max']:.2f}) | Qwen:{qwen_rate:.1f}% vs DS:{ds_rate:.1f}%")

            except Exception as e:
                safe_print(f"[ERROR] {q}: {e}")

    # Final summary
    print(f"\n{'='*80}")
    print(f"COMPLETED - {completed_count} questions")
    print(f"{'='*80}")
    print(f"Qwen3-235B Pass Rate: {total_passed}/{completed_count} ({100*total_passed/completed_count:.1f}%)")
    print(f"DeepSeek-V3 Pass Rate: {baseline_total_passed}/{len(BASELINE_RESULTS)} ({100*baseline_total_passed/len(BASELINE_RESULTS):.1f}%)")
    print(f"\nComparison:")
    print(f"  Qwen Better: {results['comparison']['QWEN_BETTER']}")
    print(f"  DeepSeek Better: {results['comparison']['DS_BETTER']}")
    print(f"  Both Pass: {results['comparison']['BOTH_PASS']}")
    print(f"  Both Fail: {results['comparison']['BOTH_FAIL']}")
    print(f"{'='*80}")

    # Save results
    output_file = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/analysis/batch_test_results_qwen3_235b.json"
    final_results = {
        "timestamp": datetime.now().isoformat(),
        "model": MODEL,
        "model_name": MODEL_NAME,
        "num_trials": NUM_TRIALS,
        "questions": results['questions'],
        "summary": {
            "total_questions": completed_count,
            "total_passed": total_passed,
            "pass_rate": total_passed / completed_count if completed_count > 0 else 0,
            "comparison": results['comparison']
        }
    }

    with open(output_file, 'w') as f:
        json.dump(final_results, f, indent=2, default=str)

    print(f"\nResults saved to: {output_file}")

if __name__ == '__main__':
    main()
