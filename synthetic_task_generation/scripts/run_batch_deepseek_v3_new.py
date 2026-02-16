#!/usr/bin/env python3
"""
Batch test script for DeepSeek-V3.2 model.
Uses timestamp-based log directories for proper versioning.
Runs all questions with 2 trials, compares to existing results.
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
MODEL = "sglang-deepseek-v3.2"
MODEL_NAME = "deepseek-ai/DeepSeek-V3.2"
SGLANG_BASE_URL = "http://192.17.100.191:30000/v1"
NUM_TRIALS = 2
MAX_WORKERS = 1  # Single worker to avoid server issues

# Generate timestamp for this run (used for log folder)
RUN_TIMESTAMP = datetime.now().strftime("%Y%m%d_%H%M%S")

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

    # Load Qwen results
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

    # Load GPT-OSS results (first 2 trials)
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
    # Clear cached modules
    for mod_name in list(sys.modules.keys()):
        if 'output_structure' in mod_name:
            del sys.modules[mod_name]

    spec = importlib.util.spec_from_file_location("output_structure", output_structure_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Response_structure

def load_evaluator(evaluator_path: str):
    # Clear cached modules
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

def query_deepseek(prompt: str, response_structure):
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
    logs_dir = os.path.join(full_path, "logs", RUN_TIMESTAMP)
    os.makedirs(logs_dir, exist_ok=True)

    log_entry = {
        "trial": trial_num,
        "timestamp": datetime.now().isoformat(),
        "model": MODEL,
        "run_timestamp": RUN_TIMESTAMP,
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

        response, input_tokens, output_tokens = query_deepseek(prompt, Response_structure)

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

    log_file = os.path.join(logs_dir, f"trial_{trial_num}_deepseek_v3_2.json")
    with open(log_file, 'w') as f:
        json.dump(log_entry, f, indent=2, default=str)

    return log_entry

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
    print(f"=" * 80)
    print(f"DeepSeek-V3.2 Batch Test")
    print(f"=" * 80)
    print(f"Model: {MODEL_NAME}")
    print(f"Endpoint: {SGLANG_BASE_URL}")
    print(f"Start time: {datetime.now().isoformat()}")
    print(f"Run timestamp: {RUN_TIMESTAMP}")
    print(f"Trials per question: {NUM_TRIALS}")
    print(f"Max workers (batch size): {MAX_WORKERS}")
    print(f"=" * 80)
    print()

    # Load comparison baselines
    load_existing_results()
    print(f"Loaded {len(QWEN_RESULTS)} Qwen results, {len(GPT_RESULTS)} GPT-OSS results for comparison")
    print()

    all_questions = get_all_questions()
    print(f"Total questions: {len(all_questions)}")
    print()

    # Track results
    results = {'questions': {}}
    completed_count = 0
    total_passed = 0

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        future_to_question = {executor.submit(run_trials_for_question, q): q for q in all_questions}

        for future in as_completed(future_to_question):
            q = future_to_question[future]
            try:
                result = future.result()
                results['questions'][q] = result

                completed_count += 1
                if result['passed']:
                    total_passed += 1

                # Compare with baselines
                qwen_pass = QWEN_RESULTS.get(q, {}).get('passed', False)
                gpt_pass = GPT_RESULTS.get(q, {}).get('passed', False)

                status = "PASS" if result['passed'] else "FAIL"
                scores_str = ",".join([f"{s:.2f}" for s in result['scores']])

                # Comparison icons
                cmp = ""
                if result['passed'] and not qwen_pass:
                    cmp = "▲Q"
                elif not result['passed'] and qwen_pass:
                    cmp = "▼Q"

                ds_rate = 100 * total_passed / completed_count
                qwen_rate = 100 * sum(1 for r in QWEN_RESULTS.values() if r.get('passed', False)) / len(QWEN_RESULTS) if QWEN_RESULTS else 0

                safe_print(f"[{completed_count}/{len(all_questions)}] {q}: {status} {cmp} (scores=[{scores_str}], max={result['max']:.2f}) | DS:{ds_rate:.1f}% vs Qwen:{qwen_rate:.1f}%")

            except Exception as e:
                safe_print(f"[ERROR] {q}: {e}")

    # Final summary
    print(f"\n{'='*80}")
    print(f"COMPLETED - {completed_count} questions")
    print(f"{'='*80}")
    print(f"DeepSeek-V3.2 Pass Rate: {total_passed}/{completed_count} ({100*total_passed/completed_count:.1f}%)")

    qwen_passed = sum(1 for r in QWEN_RESULTS.values() if r.get('passed', False))
    gpt_passed = sum(1 for r in GPT_RESULTS.values() if r.get('passed', False))
    print(f"Qwen3-235B Pass Rate: {qwen_passed}/{len(QWEN_RESULTS)} ({100*qwen_passed/len(QWEN_RESULTS):.1f}%)" if QWEN_RESULTS else "Qwen: N/A")
    print(f"GPT-OSS-120B Pass Rate: {gpt_passed}/{len(GPT_RESULTS)} ({100*gpt_passed/len(GPT_RESULTS):.1f}%)" if GPT_RESULTS else "GPT: N/A")
    print(f"{'='*80}")

    # Save results
    output_file = f"/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/analysis/batch_test_results_deepseek_v3_{RUN_TIMESTAMP}.json"
    final_results = {
        "timestamp": datetime.now().isoformat(),
        "run_timestamp": RUN_TIMESTAMP,
        "model": MODEL,
        "model_name": MODEL_NAME,
        "num_trials": NUM_TRIALS,
        "questions": results['questions'],
        "summary": {
            "total_questions": completed_count,
            "total_passed": total_passed,
            "pass_rate": total_passed / completed_count if completed_count > 0 else 0,
        }
    }

    with open(output_file, 'w') as f:
        json.dump(final_results, f, indent=2, default=str)

    print(f"\nResults saved to: {output_file}")

if __name__ == '__main__':
    main()
