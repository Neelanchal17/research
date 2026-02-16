#!/usr/bin/env python3
"""
Evaluation script for: RAID Hot Data Detection
Compiles and runs the student's C code with the test harness.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re
import subprocess
import tempfile

def get_reference_code():
    """Load reference code from ref_answer.py"""
    ref_answer_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ref_answer', 'ref_answer.py')
    import importlib.util
    spec = importlib.util.spec_from_file_location("ref_answer", ref_answer_path)
    ref_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ref_module)
    return ref_module.get_reference_answer()


def parse_perf_time(output: str) -> float:
    """Parse PERF_TIME from output."""
    match = re.search(r'PERF_TIME:\s*([\d.]+)', output)
    if match:
        return float(match.group(1))
    return float('inf')


TEST_HARNESS = '''
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <stdlib.h>
#include <time.h>

#define NUM_BLOCKS 256
#define HOT_THRESHOLD 10
#define TOP_K 16

struct block_stats {
    int access_count;
    int last_access;
    bool marked_hot;
};

struct hot_tracker {
    struct block_stats blocks[NUM_BLOCKS];
    int current_time;
    int hot_predictions;
    int correct_predictions;
};

__STUDENT_CODE__

int main() {
    struct hot_tracker ht;
    int passed = 0;

    /* Generate workload with known hot blocks */
    tracker_init(&ht);

    /* Blocks 0-15 are "hot" - accessed frequently */
    srand(42);
    for (int i = 0; i < 1000; i++) {
        int block;
        if (rand() % 100 < 80) {
            block = rand() % 16;  /* 80% to hot blocks */
        } else {
            block = 16 + rand() % (NUM_BLOCKS - 16);  /* 20% to cold */
        }
        tracker_access(&ht, block);
    }

    tracker_identify_hot(&ht);

    /* Test 1: Check that actual hot blocks are identified */
    int hot_found = 0;
    for (int i = 0; i < 16; i++) {
        if (tracker_is_hot(&ht, i)) hot_found++;
    }

    double accuracy = (double)hot_found / 16 * 100;
    if (accuracy >= 85) {
        printf("Test 1 (hot identification %.0f%%): PASS\\n", accuracy);
        passed++;
    } else {
        printf("Test 1 (hot identification %.0f%%): FAIL\\n", accuracy);
    }

    /* Test 2: Cold blocks not marked as hot */
    int false_positives = 0;
    for (int i = 16; i < NUM_BLOCKS; i++) {
        if (tracker_is_hot(&ht, i)) false_positives++;
    }

    double fp_rate = (double)false_positives / (NUM_BLOCKS - 16) * 100;
    if (fp_rate < 20) {
        printf("Test 2 (false positive rate %.1f%%): PASS\\n", fp_rate);
        passed++;
    } else {
        printf("Test 2 (false positive rate %.1f%%): FAIL\\n", fp_rate);
    }

    /* Test 3: Access counts tracked correctly */
    tracker_init(&ht);
    for (int i = 0; i < 50; i++) {
        tracker_access(&ht, 5);
    }

    if (ht.blocks[5].access_count >= 45) {
        printf("Test 3 (access tracking): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (access tracking): FAIL\\n");
    }

    printf("Score: %d/3\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_iter = 0; perf_iter < 1000; perf_iter++) {
        struct hot_tracker perf_ht;
        tracker_init(&perf_ht);
        srand(42);
        for (int i = 0; i < 1000; i++) {
            int block;
            if (rand() % 100 < 80) {
                block = rand() % 16;
            } else {
                block = 16 + rand() % (NUM_BLOCKS - 16);
            }
            tracker_access(&perf_ht, block);
        }
        tracker_identify_hot(&perf_ht);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed >= 2 ? 0 : 1;
}
'''

def extract_c_code(response: str) -> str:
    """Extract C code from markdown code blocks or raw text."""
    pattern = r'```c\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)

    pattern = r'```\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)

    return response


def parse_test_results(output: str) -> dict:
    """Parse test output to extract individual test results."""
    passed_tests = []
    failed_tests = []
    
    for line in output.split('\n'):
        # Match patterns like "Test 1 (basic write): PASS" or "Test 1: PASS"
        match = re.match(r'Test\s+(\d+)(?:\s*\(([^)]+)\))?:\s*(PASS|FAIL)', line)
        if match:
            test_num = match.group(1)
            test_name = match.group(2) if match.group(2) else f"test_{test_num}"
            result = match.group(3)
            
            test_info = f"{test_name}"
            if result == 'PASS':
                passed_tests.append(test_info)
            else:
                failed_tests.append(test_info)
    
    return {"passed_tests": passed_tests, "failed_tests": failed_tests}


def run_code(code: str, tmpdir: str, suffix: str = "") -> tuple:
    """Compile and run C code, return (success, output, error)."""
    src_file = os.path.join(tmpdir, f'solution{suffix}.c')
    exe_file = os.path.join(tmpdir, f'solution{suffix}')

    full_code = TEST_HARNESS.replace('__STUDENT_CODE__', code)

    with open(src_file, 'w') as f:
        f.write(full_code)

    try:
        compile_result = subprocess.run(
            ['gcc', '-O2', '-o', exe_file, src_file, '-lm'],
            capture_output=True,
            text=True,
            timeout=30
        )
        if compile_result.returncode != 0:
            return (False, None, compile_result.stderr)
    except subprocess.TimeoutExpired:
        return (False, None, "Compilation timed out")

    try:
        run_result = subprocess.run(
            [exe_file],
            capture_output=True,
            text=True,
            timeout=60
        )
        return (True, run_result.stdout, None)
    except subprocess.TimeoutExpired:
        return (False, None, "Execution timed out")
    except Exception as e:
        return (False, None, str(e))


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's C code implementation with performance comparison."""
    response_str = response.code
    student_code = extract_c_code(response_str)

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_code = get_reference_code()
        ref_success, ref_output, ref_error = run_code(ref_code, tmpdir, "_ref")
        ref_time = parse_perf_time(ref_output) if ref_success else float('inf')

        # Run student code
        student_success, student_output, student_error = run_code(student_code, tmpdir, "_student")

        if not student_success:
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": student_error
            }
            return (False, _result, 0.0, None)

        # Parse correctness score
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', student_output)
        if not score_match:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": "Could not parse score from output",
                "output": student_output
            }
            return (False, _result, 0.0, None)

        passed = int(score_match.group(1))
        total = int(score_match.group(2))
        correctness_score = passed / total

        # Parse performance time
        student_time = parse_perf_time(student_output)

        # Calculate performance score based on ratio to reference
        if ref_time > 0 and student_time < float('inf'):
            ratio = student_time / ref_time
            if ratio <= 1.5:
                perf_score = 1.0
            elif ratio <= 2.0:
                perf_score = 0.75
            elif ratio <= 3.0:
                perf_score = 0.5
            else:
                perf_score = 0.0
        else:
            perf_score = 0.0

        # Final score: 70% correctness + 30% performance
        final_score = 0.7 * correctness_score + 0.3 * perf_score

        _result = {
            "score": final_score,
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "passed": passed,
            "total": total,
            "compiled": True,
            "output": student_output,
            "student_time": student_time,
            "ref_time": ref_time,
            "time_ratio": student_time / ref_time if ref_time > 0 else float('inf')
        }

        _passed = final_score >= 0.5

        return (_passed, _result, final_score, None)



if __name__ == "__main__":
    # Simple test
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
