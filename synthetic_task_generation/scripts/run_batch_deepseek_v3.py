#!/usr/bin/env python3
"""
Batched test runner for DeepSeek-V3.2 with comparison to GPT-OSS results.
Saves logs to each question's logs/ folder without overwriting existing logs.
"""

import os
import sys
import json
import glob
import time
import statistics
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import importlib.util
import traceback

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from openai import OpenAI
import instructor
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed"
MODEL = "sglang-deepseek-v3.2"
MODEL_NAME = "deepseek-ai/DeepSeek-V3.2"  # Actual model name for API
SGLANG_BASE_URL = "http://192.17.100.191:30000/v1"
NUM_TRIALS = 2
MAX_WORKERS = 1  # Single request at a time for this endpoint

# Load GPT-OSS results for comparison
GPT_OSS_RESULTS_FILE = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/analysis/batch_test_results.json"

def load_gpt_oss_results():
    """Load GPT-OSS results for comparison."""
    try:
        with open(GPT_OSS_RESULTS_FILE) as f:
            data = json.load(f)
        return data.get('questions', {})
    except:
        return {}

GPT_OSS_RESULTS = load_gpt_oss_results()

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

def query_deepseek(prompt: str, response_structure):
    """Query DeepSeek-V3.2 model and return response with token counts."""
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

def run_single_trial(question_path: str, trial_num: int):
    """Run a single trial for a question and save detailed log."""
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

    # Save log file with deepseek_v3_2 suffix (different from gpt_oss)
    log_file = os.path.join(logs_dir, f"trial_{trial_num}_deepseek_v3_2.json")
    with open(log_file, 'w') as f:
        json.dump(log_entry, f, indent=2, default=str)

    return log_entry

def run_trials_for_question(question_path: str):
    """Run NUM_TRIALS trials for a single question."""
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
    """Get all question paths."""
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

def compare_with_gpt_oss(question_path, deepseek_result):
    """Compare DeepSeek result with GPT-OSS result."""
    gpt_result = GPT_OSS_RESULTS.get(question_path, {})
    gpt_passed = gpt_result.get('passed', False)
    gpt_max = gpt_result.get('max', 0)

    ds_passed = deepseek_result['passed']
    ds_max = deepseek_result['max']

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
    print(f"DeepSeek-V3.2 Batch Test Runner")
    print(f"=" * 80)
    print(f"Start time: {datetime.now().isoformat()}")
    print(f"Model: {MODEL} ({MODEL_NAME})")
    print(f"Endpoint: {SGLANG_BASE_URL}")
    print(f"Trials per question: {NUM_TRIALS}")
    print(f"Max workers: {MAX_WORKERS}")
    print(f"Comparing with GPT-OSS results: {len(GPT_OSS_RESULTS)} questions loaded")
    print(f"=" * 80)
    print()

    questions = get_all_questions()
    print(f"Found {len(questions)} questions to test\n")

    results = {
        'timestamp': datetime.now().isoformat(),
        'model': MODEL,
        'model_name': MODEL_NAME,
        'endpoint': SGLANG_BASE_URL,
        'num_trials': NUM_TRIALS,
        'questions': {},
        'by_topic': {},
        'by_type': {},
        'comparison': {'DS_BETTER': 0, 'GPT_BETTER': 0, 'BOTH_PASS': 0, 'BOTH_FAIL': 0}
    }

    total_passed = 0
    total_questions = 0
    gpt_total_passed = sum(1 for q in GPT_OSS_RESULTS.values() if q.get('passed', False))

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        future_to_question = {
            executor.submit(run_trials_for_question, q): q
            for q in questions
        }

        for future in as_completed(future_to_question):
            q = future_to_question[future]
            try:
                result = future.result()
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

                # Compare with GPT-OSS
                comparison = compare_with_gpt_oss(q, result)
                results['comparison'][comparison] += 1

                status = "PASS" if result['passed'] else "FAIL"
                tokens = f"in={result['total_input_tokens']}, out={result['total_output_tokens']}"
                scores_str = ",".join([f"{s:.2f}" for s in result['scores']])

                # Show comparison indicator
                cmp_icon = {"DS_BETTER": "▲", "GPT_BETTER": "▼", "BOTH_PASS": "=", "BOTH_FAIL": "-"}[comparison]

                ds_rate = 100 * total_passed / total_questions
                gpt_rate = 100 * gpt_total_passed / len(GPT_OSS_RESULTS) if GPT_OSS_RESULTS else 0

                print(f"[{total_questions}/{len(questions)}] {q}: {status} {cmp_icon} (scores=[{scores_str}], avg={result['mean']:.2f}, max={result['max']:.2f}) | DS:{ds_rate:.1f}% vs GPT:{gpt_rate:.1f}%", flush=True)

            except Exception as e:
                print(f"[{total_questions}/{len(questions)}] {q}: ERROR - {e}", flush=True)
                results['questions'][q] = {'error': str(e), 'passed': False}
                total_questions += 1

    results['summary'] = {
        'total': total_questions,
        'passed': total_passed,
        'pass_rate': total_passed / total_questions if total_questions > 0 else 0
    }

    print(f"\n{'='*80}")
    print(f"FINAL RESULTS - DeepSeek-V3.2")
    print(f"{'='*80}")
    print(f"OVERALL: {total_passed}/{total_questions} passed ({100*total_passed/total_questions:.1f}%)")
    print(f"GPT-OSS: {gpt_total_passed}/{len(GPT_OSS_RESULTS)} passed ({100*gpt_total_passed/len(GPT_OSS_RESULTS):.1f}%)")
    print()
    print(f"Comparison:")
    print(f"  DeepSeek better (DS pass, GPT fail): {results['comparison']['DS_BETTER']}")
    print(f"  GPT-OSS better (GPT pass, DS fail):  {results['comparison']['GPT_BETTER']}")
    print(f"  Both pass:                           {results['comparison']['BOTH_PASS']}")
    print(f"  Both fail:                           {results['comparison']['BOTH_FAIL']}")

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

    print(f"{'='*80}\n")

    # Calculate total tokens
    total_in = sum(r.get('total_input_tokens', 0) for r in results['questions'].values())
    total_out = sum(r.get('total_output_tokens', 0) for r in results['questions'].values())
    print(f"Total tokens: input={total_in:,}, output={total_out:,}, total={total_in+total_out:,}")

    output_file = os.path.join(os.path.dirname(BASE_DIR), '..', 'analysis', 'batch_test_deepseek_v3_results.json')
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2)
    print(f"Results saved to: {output_file}")

if __name__ == '__main__':
    main()
