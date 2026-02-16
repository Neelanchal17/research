#!/usr/bin/env python3
"""
Reference Answer Validation Script

This script tests that all reference answers pass their corresponding evaluation
pipelines. It validates that:
1. Each ref_answer/ref_answer.py has a get_reference_answer_response_structure() function
2. The reference answer can be loaded and evaluated
3. The reference answer passes the evaluation (score >= 1.0 expected for reference answers)
4. The evaluation pipeline has no programmatic bugs

Usage:
    python test_reference_answers.py                    # Run all questions
    python test_reference_answers.py -n 10              # Run first 10 questions
    python test_reference_answers.py --skip 100 -n 50   # Skip 100, run next 50
    python test_reference_answers.py -f questions.txt   # Run questions from file
    python test_reference_answers.py --topic crash_consistency  # Run specific topic
    python test_reference_answers.py --qtype debugging  # Run specific question type
"""

import os
import sys
import json
import glob
import time
import argparse
import statistics
import traceback
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed, TimeoutError
import importlib.util

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

BASE_DIR = "/home/yuqixue2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed"

# Generate timestamp for this run
RUN_TIMESTAMP = datetime.now().strftime("%Y%m%d_%H%M%S")

# Expected score for reference answers (should be perfect)
EXPECTED_SCORE = 1.0
PASS_THRESHOLD = 0.95  # Allow tiny floating point differences


def load_output_structure(output_structure_path: str):
    """Load the output structure from the given path."""
    spec = importlib.util.spec_from_file_location("output_structure", output_structure_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Response_structure


import threading

# Lock for module loading operations (not thread-safe)
_module_lock = threading.Lock()


def load_evaluator(evaluator_path: str):
    """Load the evaluator module from the given path."""
    evaluator_dir = os.path.dirname(evaluator_path)
    module_name = f"evaluator_{hash(evaluator_path)}"

    with _module_lock:
        sys.path.insert(0, evaluator_dir)
        try:
            spec = importlib.util.spec_from_file_location(module_name, evaluator_path)
            evaluator = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(evaluator)
            evaluate_fn = evaluator.evaluate_llm_response
        finally:
            sys.path.pop(0)
    return evaluate_fn


def load_reference_answer(ref_answer_path: str):
    """Load the reference answer from ref_answer/ref_answer.py."""
    ref_answer_dir = os.path.dirname(ref_answer_path)
    question_dir = os.path.dirname(ref_answer_dir)
    output_structure_path = os.path.join(question_dir, "output_structure.py")

    with _module_lock:
        # Clear any cached output_structure BEFORE loading
        modules_to_clear = [k for k in list(sys.modules.keys())
                          if 'output_structure' in k]
        for mod in modules_to_clear:
            try:
                del sys.modules[mod]
            except KeyError:
                pass

        # Add paths for imports
        sys.path.insert(0, question_dir)
        sys.path.insert(0, ref_answer_dir)

        try:
            # First, explicitly load the correct output_structure for this question
            out_spec = importlib.util.spec_from_file_location("output_structure", output_structure_path)
            out_module = importlib.util.module_from_spec(out_spec)
            sys.modules["output_structure"] = out_module  # Register it so ref_answer.py finds it
            out_spec.loader.exec_module(out_module)

            # Now load ref_answer.py - it will find our registered output_structure
            module_name = f"ref_answer_{hash(ref_answer_path)}"
            spec = importlib.util.spec_from_file_location(module_name, ref_answer_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            if not hasattr(module, 'get_reference_answer_response_structure'):
                raise AttributeError(
                    f"ref_answer.py missing get_reference_answer_response_structure() function"
                )

            result = module.get_reference_answer_response_structure()
        finally:
            sys.path.pop(0)
            sys.path.pop(0)
            # Clean up cached modules
            modules_to_remove = [k for k in list(sys.modules.keys())
                               if 'output_structure' in k or 'ref_answer' in k]
            for mod in modules_to_remove:
                try:
                    del sys.modules[mod]
                except KeyError:
                    pass

    return result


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


def test_single_question(question_path: str, save_logs: bool = True):
    """Test a single question's reference answer through the evaluation pipeline."""
    full_path = os.path.join(BASE_DIR, question_path)

    result = {
        "question_path": question_path,
        "timestamp": datetime.now().isoformat(),
        "reference_answer": None,
        "score": 0.0,
        "passed": False,
        "expected_score": EXPECTED_SCORE,
        "evaluation_result": None,
        "error": None,
        "error_type": None
    }

    try:
        # Paths to required files
        ref_answer_path = os.path.join(full_path, "ref_answer", "ref_answer.py")
        output_structure_path = os.path.join(full_path, "output_structure.py")
        evaluator_path = os.path.join(full_path, "evaluate.py")

        # Check all required files exist
        if not os.path.exists(ref_answer_path):
            raise FileNotFoundError(f"Missing ref_answer.py at {ref_answer_path}")
        if not os.path.exists(output_structure_path):
            raise FileNotFoundError(f"Missing output_structure.py")
        if not os.path.exists(evaluator_path):
            raise FileNotFoundError(f"Missing evaluate.py")

        # Load reference answer
        reference_answer = load_reference_answer(ref_answer_path)

        # Store reference answer in result
        if hasattr(reference_answer, 'model_dump'):
            result["reference_answer"] = reference_answer.model_dump()
        elif hasattr(reference_answer, '__dict__'):
            result["reference_answer"] = {k: str(v)[:500] for k, v in reference_answer.__dict__.items()}
        else:
            result["reference_answer"] = str(reference_answer)[:500]

        # Load evaluator and run evaluation
        evaluate_fn = load_evaluator(evaluator_path)
        passed, detailed_result, score, _ = evaluate_fn(reference_answer)

        result["score"] = float(score) if score is not None else 0.0
        result["passed"] = result["score"] >= PASS_THRESHOLD
        result["evaluation_result"] = _convert_to_serializable(detailed_result)

        # Check if reference answer got expected score
        if result["score"] < PASS_THRESHOLD:
            result["error"] = f"Reference answer scored {result['score']:.4f}, expected >= {PASS_THRESHOLD}"
            result["error_type"] = "low_score"

    except FileNotFoundError as e:
        result["error"] = str(e)
        result["error_type"] = "missing_file"
        result["error_traceback"] = traceback.format_exc()
    except AttributeError as e:
        result["error"] = str(e)
        result["error_traceback"] = traceback.format_exc()
        # Only classify as missing_function if it's specifically about our function
        if "get_reference_answer_response_structure" in str(e):
            result["error_type"] = "missing_function"
        else:
            result["error_type"] = "runtime_error"
    except Exception as e:
        result["error"] = str(e)
        result["error_type"] = "runtime_error"
        result["error_traceback"] = traceback.format_exc()

    # Save log file if requested
    if save_logs:
        logs_dir = os.path.join(full_path, "logs", f"ref_answer_test_{RUN_TIMESTAMP}")
        os.makedirs(logs_dir, exist_ok=True)
        log_file = os.path.join(logs_dir, "reference_answer_test.json")
        with open(log_file, 'w') as f:
            json.dump(result, f, indent=2, default=str)

    return result


def get_all_questions(topic_filter: str = None, qtype_filter: str = None):
    """Get all question paths in a consistent sorted order."""
    questions = []
    for topic_dir in sorted(glob.glob(os.path.join(BASE_DIR, "*"))):
        if not os.path.isdir(topic_dir):
            continue
        topic = os.path.basename(topic_dir)

        # Apply topic filter
        if topic_filter and topic != topic_filter:
            continue

        for qtype_dir in sorted(glob.glob(os.path.join(topic_dir, "*"))):
            if not os.path.isdir(qtype_dir):
                continue
            qtype = os.path.basename(qtype_dir)

            # Apply question type filter
            if qtype_filter and qtype != qtype_filter:
                continue

            for q_dir in sorted(glob.glob(os.path.join(qtype_dir, "question_*"))):
                if not os.path.isdir(q_dir):
                    continue
                # Check required files exist
                if os.path.exists(os.path.join(q_dir, 'ref_answer', 'ref_answer.py')) and \
                   os.path.exists(os.path.join(q_dir, 'evaluate.py')) and \
                   os.path.exists(os.path.join(q_dir, 'output_structure.py')):
                    q_name = os.path.basename(q_dir)
                    questions.append(f"{topic}/{qtype}/{q_name}")
    return questions


def load_questions_from_file(file_path: str):
    """Load question paths from a text file (one path per line)."""
    questions = []
    with open(file_path, 'r') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue

            # Convert full path to relative path if needed
            if line.startswith('/'):
                if BASE_DIR in line:
                    rel_path = line.replace(BASE_DIR, '').lstrip('/')
                else:
                    parts = line.rstrip('/').split('/')
                    for i in range(len(parts) - 2):
                        if parts[i+2].startswith('question_'):
                            rel_path = '/'.join(parts[i:i+3])
                            break
                    else:
                        print(f"Warning: Could not parse path: {line}", file=sys.stderr)
                        continue
            else:
                rel_path = line

            # Validate the path exists
            full_path = os.path.join(BASE_DIR, rel_path)
            if os.path.isdir(full_path) and \
               os.path.exists(os.path.join(full_path, 'ref_answer', 'ref_answer.py')) and \
               os.path.exists(os.path.join(full_path, 'evaluate.py')) and \
               os.path.exists(os.path.join(full_path, 'output_structure.py')):
                questions.append(rel_path)
            else:
                print(f"Warning: Invalid or incomplete question path: {line}", file=sys.stderr)

    return questions


def main():
    parser = argparse.ArgumentParser(
        description='Test reference answers through evaluation pipeline',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    parser.add_argument('-n', '--num-questions', type=int, default=None,
                        help='Number of questions to test (default: all)')
    parser.add_argument('--skip', type=int, default=0,
                        help='Number of questions to skip from the beginning')
    parser.add_argument('-f', '--questions-file', type=str, default=None,
                        help='Path to a text file containing question paths')
    parser.add_argument('--topic', type=str, default=None,
                        help='Filter by topic (e.g., crash_consistency)')
    parser.add_argument('--qtype', type=str, default=None,
                        help='Filter by question type (e.g., debugging)')
    parser.add_argument('--workers', type=int, default=1,
                        help='Number of parallel workers (default: 1, use 1 to avoid race conditions)')
    parser.add_argument('--no-logs', action='store_true',
                        help='Do not save individual log files')
    parser.add_argument('--stop-on-error', action='store_true',
                        help='Stop immediately on first error')
    parser.add_argument('-v', '--verbose', action='store_true',
                        help='Show detailed output for each question')
    args = parser.parse_args()

    print(f"{'='*70}")
    print(f"Reference Answer Validation Test")
    print(f"{'='*70}")
    print(f"Started at: {datetime.now().isoformat()}")
    print(f"Base directory: {BASE_DIR}")
    print(f"Expected score: >= {PASS_THRESHOLD}")
    print(f"Parallel workers: {args.workers}")
    if not args.no_logs:
        print(f"Logs will be saved to each question's logs/ref_answer_test_{RUN_TIMESTAMP}/")
    print()

    # Load questions
    if args.questions_file:
        print(f"Loading questions from file: {args.questions_file}")
        questions = load_questions_from_file(args.questions_file)
    else:
        questions = get_all_questions(args.topic, args.qtype)

    total_available = len(questions)

    # Apply skip and limit
    if args.skip > 0:
        questions = questions[args.skip:]
        print(f"Skipping first {args.skip} questions")
    if args.num_questions is not None:
        questions = questions[:args.num_questions]

    print(f"Testing {len(questions)} of {total_available} total questions\n")

    if not questions:
        print("No questions to test!")
        sys.exit(1)

    # Results tracking
    results = {
        'timestamp': datetime.now().isoformat(),
        'run_id': RUN_TIMESTAMP,
        'total_questions': len(questions),
        'questions': {},
        'by_topic': {},
        'by_type': {},
        'errors': {
            'missing_file': [],
            'missing_function': [],
            'runtime_error': [],
            'low_score': []
        }
    }

    passed_count = 0
    failed_count = 0
    error_count = 0

    # Process questions
    save_logs = not args.no_logs

    def process_question(q):
        return q, test_single_question(q, save_logs=save_logs)

    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        if args.stop_on_error:
            # Sequential processing with early exit
            for i, q in enumerate(questions):
                result = test_single_question(q, save_logs=save_logs)
                results['questions'][q] = result

                # Update statistics
                parts = q.split('/')
                topic, qtype = parts[0], parts[1]

                if topic not in results['by_topic']:
                    results['by_topic'][topic] = {'passed': 0, 'failed': 0, 'total': 0}
                results['by_topic'][topic]['total'] += 1

                if qtype not in results['by_type']:
                    results['by_type'][qtype] = {'passed': 0, 'failed': 0, 'total': 0}
                results['by_type'][qtype]['total'] += 1

                if result['passed']:
                    passed_count += 1
                    results['by_topic'][topic]['passed'] += 1
                    results['by_type'][qtype]['passed'] += 1
                    status = "\033[92mPASS\033[0m"
                elif result['error']:
                    error_count += 1
                    results['by_topic'][topic]['failed'] += 1
                    results['by_type'][qtype]['failed'] += 1
                    if result['error_type']:
                        results['errors'][result['error_type']].append(q)
                    status = f"\033[91mERROR\033[0m"

                    if args.verbose:
                        print(f"[{i+1}/{len(questions)}] {q}: {status}")
                        print(f"    Error: {result['error']}")
                    else:
                        print(f"[{i+1}/{len(questions)}] {q}: {status} - {result['error'][:80]}")

                    print("\nStopping due to --stop-on-error flag")
                    break
                else:
                    failed_count += 1
                    results['by_topic'][topic]['failed'] += 1
                    results['by_type'][qtype]['failed'] += 1
                    results['errors']['low_score'].append(q)
                    status = f"\033[93mFAIL\033[0m (score={result['score']:.4f})"

                if args.verbose or not result['passed']:
                    print(f"[{i+1}/{len(questions)}] {q}: {status}")
                elif (i + 1) % 50 == 0:
                    print(f"[{i+1}/{len(questions)}] Progress: {passed_count} passed, {failed_count + error_count} failed")
        else:
            # Parallel processing
            future_to_question = {
                executor.submit(process_question, q): q
                for q in questions
            }

            completed = 0
            for future in as_completed(future_to_question):
                q = future_to_question[future]
                completed += 1

                try:
                    _, result = future.result(timeout=300)
                    results['questions'][q] = result

                    # Update statistics
                    parts = q.split('/')
                    topic, qtype = parts[0], parts[1]

                    if topic not in results['by_topic']:
                        results['by_topic'][topic] = {'passed': 0, 'failed': 0, 'total': 0}
                    results['by_topic'][topic]['total'] += 1

                    if qtype not in results['by_type']:
                        results['by_type'][qtype] = {'passed': 0, 'failed': 0, 'total': 0}
                    results['by_type'][qtype]['total'] += 1

                    if result['passed']:
                        passed_count += 1
                        results['by_topic'][topic]['passed'] += 1
                        results['by_type'][qtype]['passed'] += 1
                        status = "\033[92mPASS\033[0m"
                    elif result['error']:
                        error_count += 1
                        results['by_topic'][topic]['failed'] += 1
                        results['by_type'][qtype]['failed'] += 1
                        if result['error_type']:
                            results['errors'][result['error_type']].append(q)
                        status = f"\033[91mERROR\033[0m"
                    else:
                        failed_count += 1
                        results['by_topic'][topic]['failed'] += 1
                        results['by_type'][qtype]['failed'] += 1
                        results['errors']['low_score'].append(q)
                        status = f"\033[93mFAIL\033[0m (score={result['score']:.4f})"

                    if args.verbose:
                        print(f"[{completed}/{len(questions)}] {q}: {status}")
                        if result['error']:
                            print(f"    Error: {result['error'][:100]}")
                    elif not result['passed']:
                        error_msg = result['error'][:60] if result['error'] else f"score={result['score']:.4f}"
                        print(f"[{completed}/{len(questions)}] {q}: {status} - {error_msg}")
                    elif completed % 100 == 0:
                        print(f"[{completed}/{len(questions)}] Progress: {passed_count} passed, {failed_count + error_count} failed")

                except TimeoutError:
                    print(f"[{completed}/{len(questions)}] {q}: \033[91mTIMEOUT\033[0m")
                    error_count += 1
                    results['questions'][q] = {'error': 'Timeout', 'passed': False}
                    results['errors']['runtime_error'].append(q)
                except Exception as e:
                    print(f"[{completed}/{len(questions)}] {q}: \033[91mERROR\033[0m - {e}")
                    error_count += 1
                    results['questions'][q] = {'error': str(e), 'passed': False}
                    results['errors']['runtime_error'].append(q)

    # Summary
    results['summary'] = {
        'total': len(questions),
        'passed': passed_count,
        'failed': failed_count,
        'errors': error_count,
        'pass_rate': passed_count / len(questions) if questions else 0
    }

    print(f"\n{'='*70}")
    print(f"SUMMARY")
    print(f"{'='*70}")
    print(f"Total questions tested: {len(questions)}")
    print(f"Passed: {passed_count} ({100*passed_count/len(questions):.1f}%)")
    print(f"Failed (low score): {failed_count}")
    print(f"Errors: {error_count}")

    if results['errors']['missing_file']:
        print(f"\nMissing file errors ({len(results['errors']['missing_file'])}):")
        for q in results['errors']['missing_file'][:5]:
            print(f"  - {q}")
        if len(results['errors']['missing_file']) > 5:
            print(f"  ... and {len(results['errors']['missing_file']) - 5} more")

    if results['errors']['missing_function']:
        print(f"\nMissing function errors ({len(results['errors']['missing_function'])}):")
        for q in results['errors']['missing_function'][:5]:
            print(f"  - {q}")
        if len(results['errors']['missing_function']) > 5:
            print(f"  ... and {len(results['errors']['missing_function']) - 5} more")

    if results['errors']['runtime_error']:
        print(f"\nRuntime errors ({len(results['errors']['runtime_error'])}):")
        for q in results['errors']['runtime_error'][:5]:
            print(f"  - {q}")
        if len(results['errors']['runtime_error']) > 5:
            print(f"  ... and {len(results['errors']['runtime_error']) - 5} more")

    if results['errors']['low_score']:
        print(f"\nLow score failures ({len(results['errors']['low_score'])}):")
        for q in results['errors']['low_score'][:5]:
            score = results['questions'].get(q, {}).get('score', 0)
            print(f"  - {q} (score={score:.4f})")
        if len(results['errors']['low_score']) > 5:
            print(f"  ... and {len(results['errors']['low_score']) - 5} more")

    print(f"\nBy Question Type:")
    for qtype in sorted(results['by_type'].keys()):
        data = results['by_type'][qtype]
        pct = 100 * data['passed'] / data['total'] if data['total'] > 0 else 0
        print(f"  {qtype}: {data['passed']}/{data['total']} ({pct:.1f}%)")

    print(f"\nBy Topic:")
    for topic in sorted(results['by_topic'].keys()):
        data = results['by_topic'][topic]
        pct = 100 * data['passed'] / data['total'] if data['total'] > 0 else 0
        print(f"  {topic}: {data['passed']}/{data['total']} ({pct:.1f}%)")

    print(f"{'='*70}")

    # Save results
    output_dir = os.path.join(os.path.dirname(BASE_DIR), '..', 'analysis')
    os.makedirs(output_dir, exist_ok=True)
    output_file = os.path.join(output_dir, f'reference_answer_test_{RUN_TIMESTAMP}.json')
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2, default=str)
    print(f"\nResults saved to: {output_file}")

    # Save failed questions to a file for easy re-testing
    all_failed = (results['errors']['missing_file'] +
                  results['errors']['missing_function'] +
                  results['errors']['runtime_error'] +
                  results['errors']['low_score'])
    if all_failed:
        failed_file = os.path.join(output_dir, f'failed_questions_{RUN_TIMESTAMP}.txt')
        with open(failed_file, 'w') as f:
            for q in sorted(all_failed):
                f.write(q + '\n')
        print(f"Failed questions saved to: {failed_file}")
        print(f"Re-run with: python test_reference_answers.py -f {failed_file}")

    # Exit with error code if any failures
    if failed_count > 0 or error_count > 0:
        sys.exit(1)
    else:
        print("\n\033[92mAll reference answers passed validation!\033[0m")
        sys.exit(0)


if __name__ == '__main__':
    main()
