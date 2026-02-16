#!/usr/bin/env python3
"""
Batched test runner - runs 5 trials per question with concurrent API calls.
"""

import os
import sys
import json
import re
import glob
import time
import statistics
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import subprocess

BASE_DIR = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed"
TEST_SCRIPT = "/home/daixuan2/Storage-System-Design-Benchmark/test_eval_unified.py"
MODEL = "sglang-gpt-oss-120b"
WORKING_DIR = "/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation"
NUM_TRIALS = 5
MAX_WORKERS = 10  # Concurrent API calls

def run_single_test(task_path):
    """Run a single test and return the result."""
    try:
        result = subprocess.run(
            [sys.executable, TEST_SCRIPT, '--model', MODEL, '--task_path', task_path],
            capture_output=True,
            text=True,
            timeout=180,
            cwd=WORKING_DIR
        )
        output = result.stdout + result.stderr
        score = 0.0
        if 'score=' in output:
            score_match = re.search(r'score=([0-9.]+)', output)
            if score_match:
                score = float(score_match.group(1))
        return score
    except subprocess.TimeoutExpired:
        return 0.0
    except Exception as e:
        return 0.0

def run_trials_for_question(question_path):
    """Run NUM_TRIALS trials for a single question."""
    task_path = f"generated_questions/claude-code-parsed/{question_path}"
    scores = []

    # Run trials concurrently using thread pool
    with ThreadPoolExecutor(max_workers=NUM_TRIALS) as executor:
        futures = [executor.submit(run_single_test, task_path) for _ in range(NUM_TRIALS)]
        for future in as_completed(futures):
            scores.append(future.result())

    return {
        'scores': scores,
        'mean': statistics.mean(scores),
        'max': max(scores),
        'min': min(scores),
        'std': statistics.stdev(scores) if len(scores) > 1 else 0,
        'passed': max(scores) >= 0.5,
        'pass_count': sum(1 for s in scores if s >= 0.5)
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
                # Check if it has required files
                if os.path.exists(os.path.join(q_dir, 'input.txt')) and \
                   os.path.exists(os.path.join(q_dir, 'evaluate.py')):
                    q_name = os.path.basename(q_dir)
                    questions.append(f"{topic}/{qtype}/{q_name}")
    return questions

def main():
    print(f"Starting batched test run at {datetime.now().isoformat()}", flush=True)
    print(f"Model: {MODEL}, Trials per question: {NUM_TRIALS}, Max workers: {MAX_WORKERS}", flush=True)

    questions = get_all_questions()
    print(f"Found {len(questions)} questions to test\n", flush=True)

    results = {
        'timestamp': datetime.now().isoformat(),
        'model': MODEL,
        'num_trials': NUM_TRIALS,
        'questions': {},
        'by_topic': {},
        'by_type': {}
    }

    # Process questions with a thread pool for concurrent question testing
    total_passed = 0
    total_questions = 0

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

                # Parse topic and type
                parts = q.split('/')
                topic = parts[0]
                qtype = parts[1]

                # Aggregate by topic
                if topic not in results['by_topic']:
                    results['by_topic'][topic] = {'passed': 0, 'total': 0, 'scores': []}
                results['by_topic'][topic]['total'] += 1
                results['by_topic'][topic]['scores'].append(result['max'])
                if result['passed']:
                    results['by_topic'][topic]['passed'] += 1

                # Aggregate by type
                if qtype not in results['by_type']:
                    results['by_type'][qtype] = {'passed': 0, 'total': 0, 'scores': []}
                results['by_type'][qtype]['total'] += 1
                results['by_type'][qtype]['scores'].append(result['max'])
                if result['passed']:
                    results['by_type'][qtype]['passed'] += 1

                total_questions += 1
                if result['passed']:
                    total_passed += 1

                status = "PASS" if result['passed'] else "FAIL"
                print(f"[{total_questions}/{len(questions)}] {q}: {status} (scores={[round(s,2) for s in result['scores']]}, max={result['max']:.2f})", flush=True)

            except Exception as e:
                print(f"[{total_questions}/{len(questions)}] {q}: ERROR - {e}", flush=True)
                results['questions'][q] = {'error': str(e), 'passed': False}

    # Calculate summary stats
    results['summary'] = {
        'total': total_questions,
        'passed': total_passed,
        'pass_rate': total_passed / total_questions if total_questions > 0 else 0
    }

    # Print summary
    print(f"\n{'='*70}")
    print(f"OVERALL: {total_passed}/{total_questions} passed ({100*total_passed/total_questions:.1f}%)")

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

    print(f"{'='*70}\n")

    # Save results
    output_file = os.path.join(WORKING_DIR, 'batch_test_results.json')
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2)
    print(f"Results saved to: {output_file}")

if __name__ == '__main__':
    main()
