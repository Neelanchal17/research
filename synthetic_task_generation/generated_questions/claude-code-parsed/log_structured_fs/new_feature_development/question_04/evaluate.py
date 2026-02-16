#!/usr/bin/env python3
"""
Evaluation script for: New Feature Development Question 4: Extent-Based Block Tracking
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
    match = re.search(r'PERF_TIME:\s*([\d.]+)', output)
    if match:
        return float(match.group(1))
    return float('inf')


HEADER_CODE = '''
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <time.h>

#define MAX_EXTENTS 8

typedef struct {
    int32_t start_block;
    int32_t length;
} Extent;

typedef struct {
    Extent extents[MAX_EXTENTS];
    int num_extents;
    uint32_t total_blocks;
} ExtentMap;
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;
    ExtentMap em;

/* Test 1: Single extent */
    extent_init(&em);
    extent_add_blocks(&em, 100, 10);
    if (extent_get_count(&em) == 1 && extent_get_total(&em) == 10) {
        printf("Test 1 (single extent): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (single extent): FAIL\\n");
    }

    /* Test 2: Contiguous blocks extend existing */
    extent_add_blocks(&em, 110, 5);  /* Contiguous with first */
    if (extent_get_count(&em) == 1 && extent_get_total(&em) == 15) {
        printf("Test 2 (contiguous): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (contiguous): FAIL\\n");
    }

    /* Test 3: Non-contiguous creates new extent */
    extent_add_blocks(&em, 200, 3);  /* Not contiguous */
    if (extent_get_count(&em) == 2 && extent_get_total(&em) == 18) {
        printf("Test 3 (new extent): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (new extent): FAIL\\n");
    }

    /* Test 4: Block lookup in first extent */
    int32_t addr = extent_get_block(&em, 5);  /* 6th logical block */
    if (addr == 105) {
        printf("Test 4 (lookup first): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (lookup first): FAIL (got %d)\\n", addr);
    }

    /* Test 5: Block lookup in second extent */
    addr = extent_get_block(&em, 16);  /* In second extent */
    if (addr == 201) {
        printf("Test 5 (lookup second): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (lookup second): FAIL (got %d)\\n", addr);
    }

    /* Test 6: Out of range lookup */
    if (extent_get_block(&em, 100) == -1) {
        printf("Test 6 (out of range): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (out of range): FAIL\\n");
    }

    /* Test 7: Maximum extents boundary */
    extent_init(&em);
    bool max_test = true;
    for (int i = 0; i < MAX_EXTENTS; i++) {
        if (!extent_add_blocks(&em, i * 100, 10)) {
            max_test = false;
        }
    }
    /* One more should fail */
    if (extent_add_blocks(&em, MAX_EXTENTS * 100, 10) != false) {
        max_test = false;
    }
    if (max_test && extent_get_count(&em) == MAX_EXTENTS) {
        printf("Test 7 (max extents): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (max extents): FAIL\\n");
    }

    /* Test 8: Negative logical block */
    extent_init(&em);
    extent_add_blocks(&em, 50, 10);
    if (extent_get_block(&em, -1) == -1) {
        printf("Test 8 (negative block): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (negative block): FAIL\\n");
    }

    /* Test 9: Zero count add */
    extent_init(&em);
    extent_add_blocks(&em, 0, 5);
    int prev_count = extent_get_count(&em);
    extent_add_blocks(&em, 100, 0);  /* Zero count */
    if (extent_get_count(&em) == prev_count && extent_get_total(&em) == 5) {
        printf("Test 9 (zero count add): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (zero count add): FAIL\\n");
    }

    /* Test 10: Stress test - 500 block operations */
    extent_init(&em);
    bool stress_pass = true;
    int expected_total = 0;
    for (int i = 0; i < 500 && extent_get_count(&em) < MAX_EXTENTS; i++) {
        /* Alternate between contiguous and non-contiguous to test merging */
        int start = (i % 2 == 0) ? i * 10 : (i - 1) * 10 + 5;
        if (extent_add_blocks(&em, start, 3)) {
            expected_total += 3;
        }
    }
    if (extent_get_total(&em) == expected_total) {
        printf("Test 10 (stress 500 ops): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (stress 500 ops): FAIL\\n");
    }

    /* Test 11: Large extent with 1000 blocks */
    extent_init(&em);
    extent_add_blocks(&em, 0, 1000);
    bool large_pass = true;
    /* Verify lookups at various points */
    if (extent_get_block(&em, 0) != 0) large_pass = false;
    if (extent_get_block(&em, 500) != 500) large_pass = false;
    if (extent_get_block(&em, 999) != 999) large_pass = false;
    if (extent_get_block(&em, 1000) != -1) large_pass = false;
    if (large_pass && extent_get_count(&em) == 1) {
        printf("Test 11 (1000 block extent): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (1000 block extent): FAIL\\n");
    }

    /* Test 12: Multi-extent efficient lookup */
    extent_init(&em);
    /* Create extents at various locations */
    extent_add_blocks(&em, 0, 100);
    extent_add_blocks(&em, 200, 50);
    extent_add_blocks(&em, 400, 75);
    extent_add_blocks(&em, 600, 25);
    /* Total: 250 blocks in 4 extents */
    bool lookup_pass = true;
    /* Block 99 -> in extent 0, offset 99 -> addr 99 */
    if (extent_get_block(&em, 99) != 99) lookup_pass = false;
    /* Block 100 -> in extent 1, offset 0 -> addr 200 */
    if (extent_get_block(&em, 100) != 200) lookup_pass = false;
    /* Block 150 -> in extent 2, offset 0 -> addr 400 */
    if (extent_get_block(&em, 150) != 400) lookup_pass = false;
    /* Block 224 -> in extent 2, offset 74 -> addr 474 */
    if (extent_get_block(&em, 224) != 474) lookup_pass = false;
    /* Block 225 -> in extent 3, offset 0 -> addr 600 */
    if (extent_get_block(&em, 225) != 600) lookup_pass = false;
    if (lookup_pass && extent_get_count(&em) == 4) {
        printf("Test 12 (multi-extent lookup): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (multi-extent lookup): FAIL\\n");
    }

    /* Test 13: Contiguous extension at maximum extents */
    extent_init(&em);
    /* Fill all extent slots with small extents */
    for (int i = 0; i < MAX_EXTENTS; i++) {
        extent_add_blocks(&em, i * 1000, 10);
    }
    /* Now try to extend the last one (should succeed) */
    int prev_total = extent_get_total(&em);
    extent_add_blocks(&em, (MAX_EXTENTS - 1) * 1000 + 10, 5);  /* Contiguous */
    if (extent_get_count(&em) == MAX_EXTENTS && extent_get_total(&em) == prev_total + 5) {
        printf("Test 13 (extend at max): PASS\\n");
        passed++;
    } else {
        printf("Test 13 (extend at max): FAIL\\n");
    }

    /* Test 14: Boundary conditions for block lookup */
    extent_init(&em);
    extent_add_blocks(&em, 1000, 1);  /* Single block extent */
    extent_add_blocks(&em, 2000, 1);  /* Another single block */
    bool boundary_pass = true;
    if (extent_get_block(&em, 0) != 1000) boundary_pass = false;
    if (extent_get_block(&em, 1) != 2000) boundary_pass = false;
    if (extent_get_block(&em, 2) != -1) boundary_pass = false;
    if (boundary_pass) {
        printf("Test 14 (single block extents): PASS\\n");
        passed++;
    } else {
        printf("Test 14 (single block extents): FAIL\\n");
    }

    printf("Score: %d/14\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 20000; iter++) {
        extent_init(&em);
        for (int j = 0; j < 4; j++) {
            extent_add_blocks(&em, j * 100, 20);
        }
        for (int j = 0; j < 50; j++) {
            extent_get_block(&em, j);
        }
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed >= 10 ? 0 : 1;  /* Need 10/14 (71%) to pass */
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


def run_code_and_get_results(code: str):
    """Compile and run C code, return output and success status."""
    full_code = HEADER_CODE + '\n' + code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm', '-O2'],
            capture_output=True, text=True, timeout=30
        )

        if compile_result.returncode != 0:
            return None, None, compile_result.stderr

        try:
            run_result = subprocess.run(
                [exe_file], capture_output=True, text=True, timeout=60
            )
            return run_result.stdout, run_result.returncode, None
        except subprocess.TimeoutExpired:
            return None, None, "Timeout"
        except Exception as e:
            return None, None, str(e)


def evaluate_llm_response(response: Response_structure) -> tuple:
    response_str = response.code

    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response_str)

    # Run reference code first to get baseline performance
    ref_code = get_reference_code()
    ref_output, ref_rc, ref_err = run_code_and_get_results(ref_code)
    ref_time = parse_perf_time(ref_output) if ref_output else float('inf')

    # Run student code
    student_output, student_rc, student_err = run_code_and_get_results(student_code)

    if student_output is None:
        result_score = 0.0
        passed = result_score >= 0.5
        return (passed, {"score": result_score, "error": student_err}, result_score, None)

    # Parse correctness score
    score_match = re.search(r'Score:\s*(\d+)/(\d+)', student_output)
    if score_match:
        passed_tests = int(score_match.group(1))
        total_tests = int(score_match.group(2))
        correctness_score = passed_tests / total_tests
    else:
        correctness_score = 0.0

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
        # ref_time is 0 or very small - both implementations are fast enough
        perf_score = 1.0 if student_time != float('inf') else 0.0

    # Final score: 70% correctness + 30% performance
    result_score = 0.7 * correctness_score + 0.3 * perf_score
    passed = result_score >= 0.5

    return (passed, {
        "score": result_score,
        "correctness_score": correctness_score,
        "perf_score": perf_score,
        "student_time": student_time,
        "ref_time": ref_time,
        "ratio": student_time / ref_time if ref_time > 0 else float('inf')
    }, result_score, None)


if __name__ == "__main__":
    # Simple test
    test_response = Response_structure(code="test code")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
