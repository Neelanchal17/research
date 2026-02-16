#!/usr/bin/env python3
"""
Continue DeepSeek-V3.2 batch test from where it stopped.
Uses fresh evaluator imports to pick up fixes.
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

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from openai import OpenAI
import instructor
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed"
MODEL = "sglang-deepseek-v3.2"
MODEL_NAME = "deepseek-ai/DeepSeek-V3.2"
SGLANG_BASE_URL = "http://192.17.100.191:30000/v1"
NUM_TRIALS = 2
MAX_WORKERS = 1

GPT_OSS_RESULTS_FILE = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/analysis/batch_test_results.json"

def load_gpt_oss_results():
    try:
        with open(GPT_OSS_RESULTS_FILE) as f:
            data = json.load(f)
        return data.get('questions', {})
    except:
        return {}

GPT_OSS_RESULTS = load_gpt_oss_results()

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
        time.sleep(0.5)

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
    for log_path in glob.glob(f"{BASE_DIR}/*/*/question_*/logs/trial_0_deepseek_v3_2.json"):
        parts = log_path.replace(BASE_DIR + "/", "").split("/")
        q_path = "/".join(parts[:3])
        completed.add(q_path)
    return completed

def compare_with_gpt_oss(question_path, deepseek_result):
    gpt_result = GPT_OSS_RESULTS.get(question_path, {})
    gpt_passed = gpt_result.get('passed', False)
    ds_passed = deepseek_result['passed']

    if ds_passed and not gpt_passed:
        return "DS_BETTER"
    elif gpt_passed and not ds_passed:
        return "GPT_BETTER"
    elif ds_passed and gpt_passed:
        return "BOTH_PASS"
    else:
        return "BOTH_FAIL"

def main():
    print(f"=" * 80)
    print(f"DeepSeek-V3.2 Batch Test - CONTINUATION")
    print(f"=" * 80)
    print(f"Start time: {datetime.now().isoformat()}")
    print(f"Trials per question: {NUM_TRIALS}")
    print(f"=" * 80)
    print()

    all_questions = get_all_questions()
    completed = get_completed_questions()
    remaining = [q for q in all_questions if q not in completed]
    
    print(f"Total questions: {len(all_questions)}")
    print(f"Already completed: {len(completed)}")
    print(f"Remaining: {len(remaining)}")
    print()

    # Load existing results
    results = {'questions': {}, 'comparison': {'DS_BETTER': 0, 'GPT_BETTER': 0, 'BOTH_PASS': 0, 'BOTH_FAIL': 0}}
    
    # Count existing results
    for q in completed:
        logs = glob.glob(f"{BASE_DIR}/{q}/logs/trial_*_deepseek_v3_2.json")
        scores = []
        for log_path in logs:
            try:
                with open(log_path) as f:
                    log = json.load(f)
                scores.append(log.get('score', 0))
            except:
                pass
        if scores:
            results['questions'][q] = {'max': max(scores), 'passed': max(scores) >= 0.5}
            cmp = compare_with_gpt_oss(q, results['questions'][q])
            results['comparison'][cmp] += 1

    total_passed = sum(1 for r in results['questions'].values() if r.get('passed', False))
    total_done = len(results['questions'])
    gpt_total_passed = sum(1 for q in GPT_OSS_RESULTS.values() if q.get('passed', False))

    for i, q in enumerate(remaining):
        result = run_trials_for_question(q)
        results['questions'][q] = result
        
        total_done += 1
        if result['passed']:
            total_passed += 1

        comparison = compare_with_gpt_oss(q, result)
        results['comparison'][comparison] += 1

        status = "PASS" if result['passed'] else "FAIL"
        scores_str = ",".join([f"{s:.2f}" for s in result['scores']])
        cmp_icon = {"DS_BETTER": "▲", "GPT_BETTER": "▼", "BOTH_PASS": "=", "BOTH_FAIL": "-"}[comparison]
        ds_rate = 100 * total_passed / total_done
        gpt_rate = 100 * gpt_total_passed / len(GPT_OSS_RESULTS) if GPT_OSS_RESULTS else 0

        print(f"[{total_done}/{len(all_questions)}] {q}: {status} {cmp_icon} (scores=[{scores_str}], avg={result['mean']:.2f}, max={result['max']:.2f}) | DS:{ds_rate:.1f}% vs GPT:{gpt_rate:.1f}%", flush=True)

    print(f"\n{'='*80}")
    print(f"DONE - {total_done} questions completed")
    print(f"{'='*80}")

if __name__ == '__main__':
    main()
