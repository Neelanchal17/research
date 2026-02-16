#!/usr/bin/env python3
"""
Run all tests on all questions using the gpt-oss model.
"""

import os
import sys
import json
import subprocess
import time
from datetime import datetime
from pathlib import Path

# Configuration
BASE_DIR = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed"
TEST_SCRIPT = "/home/daixuan2/Storage-System-Design-Benchmark/test_eval_unified.py"
MODEL = "sglang-gpt-oss-120b"
OUTPUT_FILE = "test_results.json"

TOPICS = [
    'raid', 'crash_consistency', 'data_integrity', 'distributed_fs',
    'fast_file_system', 'file_system_api', 'file_system_implementation',
    'flash_ssd', 'hard_disk_drives', 'io_devices', 'log_structured_fs'
]

QUESTION_TYPES = [
    'basic_understanding', 'basic_implementation', 'debugging',
    'new_feature_development', 'performance_modeling', 'performance_optimizations'
]

def run_test(task_path):
    """Run a single test and return the result."""
    try:
        # cwd should be synthetic_task_generation/ since task_path starts with generated_questions/
        working_dir = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation"
        result = subprocess.run(
            [sys.executable, TEST_SCRIPT, '--model', MODEL, '--task_path', task_path],
            capture_output=True,
            text=True,
            timeout=180,  # 3 minute timeout per question
            cwd=working_dir
        )

        output = result.stdout + result.stderr

        # Parse score from output
        score = 0.0
        passed = False

        if 'score=' in output:
            import re
            score_match = re.search(r'score=([0-9.]+)', output)
            if score_match:
                score = float(score_match.group(1))
                passed = score >= 0.5

        if 'passed=True' in output:
            passed = True

        return {
            'status': 'completed',
            'score': score,
            'passed': passed,
            'output': output[-500:] if len(output) > 500 else output  # Last 500 chars
        }

    except subprocess.TimeoutExpired:
        return {'status': 'timeout', 'score': 0.0, 'passed': False, 'output': 'Timeout'}
    except Exception as e:
        return {'status': 'error', 'score': 0.0, 'passed': False, 'output': str(e)}

def main():
    results = {
        'timestamp': datetime.now().isoformat(),
        'model': MODEL,
        'summary': {},
        'details': {}
    }

    total_questions = 0
    total_passed = 0
    total_score = 0.0

    for topic in TOPICS:
        topic_dir = os.path.join(BASE_DIR, topic)
        if not os.path.isdir(topic_dir):
            print(f"Skipping {topic} - directory not found")
            continue

        results['details'][topic] = {}
        topic_passed = 0
        topic_total = 0
        topic_score = 0.0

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

                # Check if required files exist
                if not os.path.isfile(os.path.join(full_path, 'input.txt')):
                    continue
                if not os.path.isfile(os.path.join(full_path, 'evaluate.py')):
                    continue

                print(f"Testing: {topic}/{qtype}/{qname}...", end=" ", flush=True)

                result = run_test(task_path)
                results['details'][topic][qtype][qname] = result

                topic_total += 1
                total_questions += 1

                if result['passed']:
                    topic_passed += 1
                    total_passed += 1
                    print(f"PASS (score={result['score']:.2f})")
                else:
                    print(f"FAIL (score={result['score']:.2f}, status={result['status']})")

                topic_score += result['score']
                total_score += result['score']

                # Small delay to avoid overwhelming the API
                time.sleep(0.5)

        # Topic summary
        if topic_total > 0:
            results['summary'][topic] = {
                'total': topic_total,
                'passed': topic_passed,
                'pass_rate': topic_passed / topic_total,
                'avg_score': topic_score / topic_total
            }
            print(f"\n{topic} Summary: {topic_passed}/{topic_total} passed ({100*topic_passed/topic_total:.1f}%), avg_score={topic_score/topic_total:.2f}\n")

    # Overall summary
    results['overall'] = {
        'total': total_questions,
        'passed': total_passed,
        'pass_rate': total_passed / total_questions if total_questions > 0 else 0,
        'avg_score': total_score / total_questions if total_questions > 0 else 0
    }

    print(f"\n{'='*60}")
    print(f"OVERALL: {total_passed}/{total_questions} passed ({100*total_passed/total_questions:.1f}%)")
    print(f"Average Score: {total_score/total_questions:.2f}" if total_questions > 0 else "No questions tested")
    print(f"{'='*60}\n")

    # Save results
    output_path = os.path.join(os.path.dirname(BASE_DIR), OUTPUT_FILE)
    with open(output_path, 'w') as f:
        json.dump(results, f, indent=2)
    print(f"Results saved to: {output_path}")

    return results

if __name__ == '__main__':
    main()
