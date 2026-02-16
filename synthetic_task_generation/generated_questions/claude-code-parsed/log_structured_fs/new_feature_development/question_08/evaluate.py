#!/usr/bin/env python3
"""
Evaluation script for: New Feature Development Question 8: Segment Reservation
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
#include <time.h>
#include <stdint.h>
#include <stdbool.h>

#define MAX_SEGMENTS 32

typedef struct {
    bool is_free[MAX_SEGMENTS];
    bool is_reserved[MAX_SEGMENTS];
    int num_segments;
    int reserved_count;
    int free_count;
    int min_reserved;
} SegmentReserve;
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;
    SegmentReserve sr;

/* Test 1: Initial free count */
    reserve_init(&sr, 10, 2);  /* 10 segments, 2 reserved minimum */
    if (reserve_get_free(&sr) == 8) {  /* 10 - 2 reserved */
        printf("Test 1 (initial free): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (initial free): FAIL\\n");
    }

    /* Test 2: Allocation reduces free */
    int seg = reserve_alloc(&sr);
    if (seg >= 0 && reserve_get_free(&sr) == 7) {
        printf("Test 2 (alloc reduces): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (alloc reduces): FAIL\\n");
    }

    /* Test 3: Cannot alloc from reserved via normal alloc */
    reserve_init(&sr, 5, 3);  /* 5 segments, 3 reserved */
    reserve_alloc(&sr);
    reserve_alloc(&sr);  /* Use both non-reserved */
    if (reserve_alloc(&sr) == -1 && reserve_needs_cleaning(&sr)) {
        printf("Test 3 (reserve protected): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (reserve protected): FAIL\\n");
    }

    /* Test 4: Can alloc from reserved pool */
    int reserved_seg = reserve_alloc_reserved(&sr);
    if (reserved_seg >= 0) {
        printf("Test 4 (alloc reserved): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (alloc reserved): FAIL\\n");
    }

    /* Test 5: Free returns to normal pool */
    reserve_init(&sr, 5, 2);
    int s = reserve_alloc(&sr);
    reserve_free(&sr, s);
    if (reserve_get_free(&sr) == 3) {
        printf("Test 5 (free returns): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (free returns): FAIL\\n");
    }

    /* Test 6: Stress test - 500 alloc/free cycles */
    reserve_init(&sr, 20, 5);
    bool stress_pass = true;
    for (int i = 0; i < 500; i++) {
        int seg = reserve_alloc(&sr);
        if (seg == -1) {
            /* Need to free some segments */
            reserve_free(&sr, i % 20);
            seg = reserve_alloc(&sr);
        }
        if (seg >= 0) {
            reserve_free(&sr, seg);
        }
    }
    /* After all operations, should still have correct free count */
    if (reserve_get_free(&sr) == 15) {  /* 20 - 5 reserved */
        printf("Test 6 (stress 500 cycles): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (stress 500 cycles): FAIL\\n");
    }

    /* Test 7: Reserve pool exhaustion */
    reserve_init(&sr, 10, 3);
    /* Exhaust normal pool */
    while (reserve_alloc(&sr) != -1) { }
    /* Now exhaust reserved pool */
    int reserved_allocs = 0;
    while (reserve_alloc_reserved(&sr) != -1) {
        reserved_allocs++;
    }
    if (reserved_allocs == 3 && reserve_needs_cleaning(&sr)) {
        printf("Test 7 (reserve exhaustion): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (reserve exhaustion): FAIL\\n");
    }

    /* Test 8: Convert free to reserved */
    reserve_init(&sr, 10, 2);
    int free_seg = reserve_alloc(&sr);
    reserve_free(&sr, free_seg);
    int before_free = reserve_get_free(&sr);
    bool converted = reserve_to_reserved(&sr, free_seg);
    if (converted && reserve_get_free(&sr) == before_free - 1) {
        printf("Test 8 (to reserved): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (to reserved): FAIL\\n");
    }

    /* Test 9: Invalid segment handling */
    reserve_init(&sr, 10, 2);
    reserve_free(&sr, -1);
    reserve_free(&sr, 100);
    if (reserve_get_free(&sr) == 8) {  /* Should be unchanged */
        printf("Test 9 (invalid segment): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (invalid segment): FAIL\\n");
    }

    /* Test 10: Large scale allocation tracking */
    reserve_init(&sr, MAX_SEGMENTS, 5);
    int alloc_count = 0;
    while (reserve_alloc(&sr) != -1) {
        alloc_count++;
    }
    if (alloc_count == MAX_SEGMENTS - 5 && reserve_needs_cleaning(&sr)) {
        printf("Test 10 (large scale alloc): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (large scale alloc): FAIL\\n");
    }

    printf("Score: %d/10\\n", passed);

    /* Performance measurement */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 5000; perf_i++) {
        SegmentReserve perf_sr;
        reserve_init(&perf_sr, MAX_SEGMENTS, 5);
        for (int j = 0; j < MAX_SEGMENTS - 5; j++) {
            reserve_alloc(&perf_sr);
        }
        reserve_needs_cleaning(&perf_sr);
        for (int j = 0; j < 3; j++) {
            reserve_alloc_reserved(&perf_sr);
        }
        reserve_get_free(&perf_sr);
        for (int j = 0; j < 10; j++) {
            reserve_free(&perf_sr, j);
        }
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed >= 7 ? 0 : 1;  /* Need 7/10 (70%) to pass */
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
    """Compile and run code, return (success, output, error)"""
    full_code = HEADER_CODE + '\n' + code + '\n' + TEST_HARNESS
    src_file = os.path.join(tmpdir, f'solution{suffix}.c')
    exe_file = os.path.join(tmpdir, f'solution{suffix}')

    with open(src_file, 'w') as f:
        f.write(full_code)

    try:
        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm', '-w', '-O2'],
            capture_output=True, text=True, timeout=30
        )
    except subprocess.TimeoutExpired:
        return (False, "", "Compilation timed out")

    if compile_result.returncode != 0:
        return (False, "", compile_result.stderr[:500])

    try:
        run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=60)
        return (True, run_result.stdout, "")
    except subprocess.TimeoutExpired:
        return (False, "", "Execution timed out")
    except Exception as e:
        return (False, "", str(e))


def evaluate_llm_response(response: Response_structure) -> tuple:
    response_str = response.code

    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response_str)

    if not student_code.strip():
        return (False, {"score": 0.0, "compiled": False, "error": "No code found"}, 0.0, None)

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_code = get_reference_code()
        ref_success, ref_output, ref_error = run_code(ref_code, tmpdir, "_ref")
        ref_time = parse_perf_time(ref_output) if ref_success else float('inf')

        # Run student code
        student_success, student_output, student_error = run_code(student_code, tmpdir, "_student")

        if not student_success:
            return (False, {"score": 0.0, "compiled": False, "error": student_error}, 0.0, None)

        # Parse correctness score
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', student_output)
        if not score_match:
            return (False, {"score": 0.0, "compiled": True, "error": "Could not parse score", "output": student_output}, 0.0, None)

        passed_tests = int(score_match.group(1))
        total = int(score_match.group(2))
        correctness_score = passed_tests / total if total > 0 else 0.0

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
        passed = final_score >= 0.5

        return (passed, {
            "score": final_score,
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "student_time": student_time,
            "ref_time": ref_time,
            "time_ratio": student_time / ref_time if ref_time > 0 else float('inf'),
            "compiled": True,
            "passed": passed_tests,
            "total": total,
            "output": student_output
        }, final_score, None)


if __name__ == "__main__":
    # Simple test
    test_response = Response_structure(code="test code")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
