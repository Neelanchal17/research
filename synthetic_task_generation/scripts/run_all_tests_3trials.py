#!/usr/bin/env python3
"""
Run all tests on all questions using the gpt-oss model, 3 trials each.
"""

import os
import sys
import json
import subprocess
import time
import re
import statistics
from datetime import datetime
from pathlib import Path

# Configuration
BASE_DIR = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed"
TEST_SCRIPT = "/home/daixuan2/Storage-System-Design-Benchmark/test_eval_unified.py"
MODEL = "sglang-gpt-oss-120b"
OUTPUT_FILE = "test_results_3trials.json"
NUM_TRIALS = 3

TOPICS = [
    'raid', 'crash_consistency', 'data_integrity', 'distributed_fs',
    'fast_file_system', 'file_system_api', 'file_system_implementation',
    'flash_ssd', 'hard_disk_drives', 'io_devices', 'log_structured_fs'
]

QUESTION_TYPES = [
    'basic_understanding', 'basic_implementation', 'debugging',
    'new_feature_development', 'performance_modeling', 'performance_optimizations'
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
        return {'status': 'error', 'score': 0.0, 'passed': False}

def run_test_with_trials(task_path, num_trials=3):
    """Run test multiple times and return aggregated results."""
    trials = []
    for i in range(num_trials):
        result = run_single_test(task_path)
        trials.append(result)
        time.sleep(0.5)  # Small delay between trials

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
        'summary': {},
        'by_type': {},
        'details': {}
    }

    total_questions = 0
    total_passed_any = 0
    total_mean_score = 0.0
    total_max_score = 0.0

    # Track by question type
    by_type_stats = {qt: {'count': 0, 'passed_any': 0, 'mean_scores': [], 'max_scores': []}
                     for qt in QUESTION_TYPES}

    for topic in TOPICS:
        topic_dir = os.path.join(BASE_DIR, topic)
        if not os.path.isdir(topic_dir):
            print(f"Skipping {topic} - directory not found")
            continue

        results['details'][topic] = {}
        topic_passed_any = 0
        topic_total = 0
        topic_mean_score = 0.0
        topic_max_score = 0.0

        for qtype in QUESTION_TYPES:
            qtype_dir = os.path.join(topic_dir, qtype)
            if not os.path.isdir(qtype_dir):
                continue

            results['details'][topic][qtype] = {}

            questions = sorted([d for d in os.listdir(qtype_dir)
                              if os.path.isdir(os.path.join(qtype_dir, d)) and d.startswith('question_')])

            for qname in questions:
                task_path = f"generated_questions/claude-code-parsed/{topic}/{qtype}/{qname}"
                full_path = os.path.join(BASE_DIR, topic, qtype, qname)

                if not os.path.isfile(os.path.join(full_path, 'input.txt')):
                    continue
                if not os.path.isfile(os.path.join(full_path, 'evaluate.py')):
                    continue

                print(f"Testing: {topic}/{qtype}/{qname} (3 trials)...", end=" ", flush=True)

                result = run_test_with_trials(task_path, NUM_TRIALS)
                results['details'][topic][qtype][qname] = result

                topic_total += 1
                total_questions += 1

                if result['passed_any']:
                    topic_passed_any += 1
                    total_passed_any += 1

                topic_mean_score += result['mean_score']
                topic_max_score += result['max_score']
                total_mean_score += result['mean_score']
                total_max_score += result['max_score']

                # Track by type
                by_type_stats[qtype]['count'] += 1
                by_type_stats[qtype]['mean_scores'].append(result['mean_score'])
                by_type_stats[qtype]['max_scores'].append(result['max_score'])
                if result['passed_any']:
                    by_type_stats[qtype]['passed_any'] += 1

                status = "PASS" if result['passed_any'] else "FAIL"
                print(f"{status} (scores={result['scores']}, mean={result['mean_score']:.2f}, max={result['max_score']:.2f})")

        # Topic summary
        if topic_total > 0:
            results['summary'][topic] = {
                'total': topic_total,
                'passed_any': topic_passed_any,
                'pass_rate_any': topic_passed_any / topic_total,
                'avg_mean_score': topic_mean_score / topic_total,
                'avg_max_score': topic_max_score / topic_total
            }
            print(f"\n{topic} Summary: {topic_passed_any}/{topic_total} passed_any ({100*topic_passed_any/topic_total:.1f}%), "
                  f"avg_mean={topic_mean_score/topic_total:.2f}, avg_max={topic_max_score/topic_total:.2f}\n")

    # By type summary
    for qtype, stats in by_type_stats.items():
        if stats['count'] > 0:
            results['by_type'][qtype] = {
                'total': stats['count'],
                'passed_any': stats['passed_any'],
                'pass_rate_any': stats['passed_any'] / stats['count'],
                'avg_mean_score': statistics.mean(stats['mean_scores']),
                'avg_max_score': statistics.mean(stats['max_scores'])
            }

    # Overall summary
    results['overall'] = {
        'total': total_questions,
        'passed_any': total_passed_any,
        'pass_rate_any': total_passed_any / total_questions if total_questions > 0 else 0,
        'avg_mean_score': total_mean_score / total_questions if total_questions > 0 else 0,
        'avg_max_score': total_max_score / total_questions if total_questions > 0 else 0
    }

    print(f"\n{'='*70}")
    print(f"OVERALL (3 trials each):")
    print(f"  Total questions: {total_questions}")
    print(f"  Passed (any trial): {total_passed_any} ({100*total_passed_any/total_questions:.1f}%)")
    print(f"  Average mean score: {total_mean_score/total_questions:.3f}")
    print(f"  Average max score: {total_max_score/total_questions:.3f}")
    print(f"{'='*70}")

    print(f"\nBY QUESTION TYPE:")
    print(f"{'-'*70}")
    for qtype in QUESTION_TYPES:
        if qtype in results['by_type']:
            s = results['by_type'][qtype]
            print(f"  {qtype:30} {s['passed_any']:3}/{s['total']:3} ({s['pass_rate_any']*100:5.1f}%) "
                  f"mean={s['avg_mean_score']:.2f} max={s['avg_max_score']:.2f}")
    print(f"{'='*70}\n")

    # Save results
    output_path = os.path.join(os.path.dirname(BASE_DIR), OUTPUT_FILE)
    with open(output_path, 'w') as f:
        json.dump(results, f, indent=2)
    print(f"Results saved to: {output_path}")

    return results

if __name__ == '__main__':
    main()
