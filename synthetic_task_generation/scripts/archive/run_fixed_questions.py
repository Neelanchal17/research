#!/usr/bin/env python3
"""
Re-run only the questions that had signature fixes.
"""

import os
import sys
import json
import subprocess
import time
import re
import statistics
from datetime import datetime

BASE_DIR = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed"
TEST_SCRIPT = "/home/daixuan2/Storage-System-Design-Benchmark/test_eval_unified.py"
MODEL = "sglang-gpt-oss-120b"
OUTPUT_FILE = "test_results_fixed_questions.json"
NUM_TRIALS = 3

# Questions that were fixed (signature mismatches)
FIXED_QUESTIONS = [
    # From the automatic fix (94 files) - these had return type mismatches
    # Covering basic_implementation, new_feature_development, performance_optimizations, debugging

    # raid
    "raid/basic_implementation/question_03",
    "raid/basic_implementation/question_02",
    "raid/basic_implementation/question_04",
    "raid/basic_implementation/question_05",
    "raid/basic_implementation/question_06",
    "raid/basic_implementation/question_07",
    "raid/basic_implementation/question_08",
    "raid/basic_implementation/question_09",
    "raid/basic_implementation/question_10",
    "raid/basic_implementation/question_11",
    "raid/basic_implementation/question_12",

    # hard_disk_drives (manually fixed)
    "hard_disk_drives/basic_implementation/question_05",
    "hard_disk_drives/basic_implementation/question_08",
    "hard_disk_drives/basic_implementation/question_10",

    # log_structured_fs
    "log_structured_fs/basic_implementation/question_02",
    "log_structured_fs/basic_implementation/question_03",
    "log_structured_fs/basic_implementation/question_05",
    "log_structured_fs/basic_implementation/question_07",
    "log_structured_fs/basic_implementation/question_08",
    "log_structured_fs/basic_implementation/question_09",
    "log_structured_fs/basic_implementation/question_11",
    "log_structured_fs/basic_implementation/question_12",

    # flash_ssd
    "flash_ssd/basic_implementation/question_12",

    # Also test some from other types that were fixed
    "crash_consistency/basic_implementation/question_01",
    "crash_consistency/basic_implementation/question_02",
    "crash_consistency/basic_implementation/question_03",
    "data_integrity/basic_implementation/question_01",
    "data_integrity/basic_implementation/question_02",
    "distributed_fs/basic_implementation/question_01",
    "distributed_fs/basic_implementation/question_02",
    "fast_file_system/basic_implementation/question_01",
    "fast_file_system/basic_implementation/question_02",
    "file_system_api/basic_implementation/question_01",
    "file_system_implementation/basic_implementation/question_01",
]

def run_single_test(task_path):
    """Run a single test and return the result."""
    try:
        working_dir = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation"
        result = subprocess.run(
            [sys.executable, TEST_SCRIPT, '--model', MODEL, '--task_path', task_path],
            capture_output=True,
            text=True,
            timeout=180,
            cwd=working_dir
        )

        output = result.stdout + result.stderr
        score = 0.0
        passed = False

        if 'score=' in output:
            score_match = re.search(r'score=([0-9.]+)', output)
            if score_match:
                score = float(score_match.group(1))
                passed = score >= 0.5

        if 'passed=True' in output:
            passed = True

        return {'status': 'completed', 'score': score, 'passed': passed}

    except subprocess.TimeoutExpired:
        return {'status': 'timeout', 'score': 0.0, 'passed': False}
    except Exception as e:
        return {'status': 'error', 'score': 0.0, 'passed': False, 'error': str(e)}

def run_test_with_trials(task_path, num_trials=3):
    """Run test multiple times and return aggregated results."""
    trials = []
    for i in range(num_trials):
        result = run_single_test(task_path)
        trials.append(result)
        time.sleep(0.5)

    scores = [t['score'] for t in trials]
    passed_any = any(t['passed'] for t in trials)
    passed_count = sum(1 for t in trials if t['passed'])

    return {
        'trials': trials,
        'scores': scores,
        'mean_score': statistics.mean(scores),
        'max_score': max(scores),
        'min_score': min(scores),
        'std_score': statistics.stdev(scores) if len(scores) > 1 else 0,
        'passed_any': passed_any,
        'passed_count': passed_count,
        'pass_rate': passed_count / num_trials
    }

def main():
    results = {
        'timestamp': datetime.now().isoformat(),
        'model': MODEL,
        'num_trials': NUM_TRIALS,
        'description': 'Re-run of questions with signature fixes',
        'details': {}
    }

    total = 0
    passed_any = 0
    total_mean = 0.0
    total_max = 0.0

    for q_path in FIXED_QUESTIONS:
        task_path = f"generated_questions/claude-code-parsed/{q_path}"
        full_path = os.path.join(BASE_DIR, q_path.replace('/', os.sep))

        if not os.path.isfile(os.path.join(full_path, 'input.txt')):
            print(f"Skipping {q_path} - no input.txt")
            continue
        if not os.path.isfile(os.path.join(full_path, 'evaluate.py')):
            print(f"Skipping {q_path} - no evaluate.py")
            continue

        print(f"Testing: {q_path} (3 trials)...", end=" ", flush=True)

        result = run_test_with_trials(task_path, NUM_TRIALS)
        results['details'][q_path] = result

        total += 1
        if result['passed_any']:
            passed_any += 1
        total_mean += result['mean_score']
        total_max += result['max_score']

        status = "PASS" if result['passed_any'] else "FAIL"
        print(f"{status} (scores={[round(s,2) for s in result['scores']]}, mean={result['mean_score']:.2f}, max={result['max_score']:.2f})")

    # Summary
    results['summary'] = {
        'total': total,
        'passed_any': passed_any,
        'pass_rate_any': passed_any / total if total > 0 else 0,
        'avg_mean_score': total_mean / total if total > 0 else 0,
        'avg_max_score': total_max / total if total > 0 else 0
    }

    print(f"\n{'='*70}")
    print(f"FIXED QUESTIONS RESULTS:")
    print(f"  Total: {total}")
    print(f"  Passed (any trial): {passed_any} ({100*passed_any/total:.1f}%)")
    print(f"  Avg mean score: {total_mean/total:.3f}")
    print(f"  Avg max score: {total_max/total:.3f}")
    print(f"{'='*70}\n")

    # Save results
    output_path = os.path.join(os.path.dirname(BASE_DIR), OUTPUT_FILE)
    with open(output_path, 'w') as f:
        json.dump(results, f, indent=2)
    print(f"Results saved to: {output_path}")

if __name__ == '__main__':
    main()
