#!/usr/bin/env python3
"""
Evaluation script for: New Feature Development Question 9: Segment Summary Compression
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
#include <math.h>
#include <time.h>

#define MAX_BLOCKS 64

typedef struct {
    int32_t inode;
    int32_t start_offset;
    int32_t count;
} SummaryRun;

typedef struct {
    SummaryRun runs[MAX_BLOCKS];
    int num_runs;
    int total_blocks;
} CompressedSummary;
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;
    CompressedSummary cs;

    /* Test 1: Sequential blocks from same inode = 1 run */
    csum_init(&cs);
    for (int i = 0; i < 10; i++) {
        csum_add_block(&cs, 1, i);
    }
    if (csum_get_runs(&cs) == 1 && csum_get_total(&cs) == 10) {
        printf("Test 1 (single run): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (single run): FAIL\\n");
    }

    /* Test 2: Different inode = new run */
    csum_add_block(&cs, 2, 0);
    if (csum_get_runs(&cs) == 2) {
        printf("Test 2 (new run): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (new run): FAIL\\n");
    }

    /* Test 3: Get inode by index */
    if (csum_get_inode(&cs, 5) == 1 && csum_get_inode(&cs, 10) == 2) {
        printf("Test 3 (get inode): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (get inode): FAIL\\n");
    }

    /* Test 4: Compression ratio */
    double ratio = csum_get_ratio(&cs);
    if (fabs(ratio - 5.5) < 0.1) {  /* 11 blocks / 2 runs */
        printf("Test 4 (ratio %.1f): PASS\\n", ratio);
        passed++;
    } else {
        printf("Test 4 (ratio %.1f): FAIL\\n", ratio);
    }

    /* Test 5: Out of range lookup */
    if (csum_get_inode(&cs, 100) == -1) {
        printf("Test 5 (out of range): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (out of range): FAIL\\n");
    }

    /* Test 6: Stress test - 500 sequential blocks */
    csum_init(&cs);
    for (int i = 0; i < 500; i++) {
        csum_add_block(&cs, 1, i);
    }
    /* Should compress to 1 run */
    if (csum_get_runs(&cs) == 1 && csum_get_total(&cs) == 500) {
        printf("Test 6 (stress 500 sequential): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (stress 500 sequential): FAIL\\n");
    }

    /* Test 7: Alternating inodes - maximum fragmentation */
    csum_init(&cs);
    for (int i = 0; i < MAX_BLOCKS; i++) {
        csum_add_block(&cs, i % 4, i);  /* 4 different inodes */
    }
    /* Each block is a new run (non-contiguous due to different inodes) */
    if (csum_get_runs(&cs) == csum_get_total(&cs)) {
        printf("Test 7 (max fragmentation): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (max fragmentation): FAIL\\n");
    }

    /* Test 8: Lookup efficiency across many runs */
    csum_init(&cs);
    /* Create runs of different sizes */
    int inode = 0;
    int offset = 0;
    for (int run_size = 1; run_size <= 10 && csum_get_runs(&cs) < MAX_BLOCKS; run_size++) {
        for (int i = 0; i < run_size && csum_get_runs(&cs) < MAX_BLOCKS; i++) {
            csum_add_block(&cs, inode, offset++);
        }
        inode++;
        offset = 0;  /* Reset offset for new inode */
    }
    /* Verify lookups work correctly */
    bool lookup_pass = true;
    if (csum_get_inode(&cs, 0) != 0) lookup_pass = false;  /* First block */
    if (csum_get_inode(&cs, 1) != 1) lookup_pass = false;  /* Second run start */
    if (lookup_pass) {
        printf("Test 8 (lookup efficiency): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (lookup efficiency): FAIL\\n");
    }

    /* Test 9: Compression ratio calculation edge cases */
    csum_init(&cs);
    double empty_ratio = csum_get_ratio(&cs);
    csum_add_block(&cs, 1, 0);
    double single_ratio = csum_get_ratio(&cs);
    if (fabs(empty_ratio - 0.0) < 0.01 && fabs(single_ratio - 1.0) < 0.01) {
        printf("Test 9 (ratio edge cases): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (ratio edge cases): FAIL\\n");
    }

    /* Test 10: Large contiguous runs from multiple inodes */
    csum_init(&cs);
    /* 3 inodes, each with 10 contiguous blocks */
    for (int inode = 0; inode < 3; inode++) {
        for (int off = 0; off < 10; off++) {
            csum_add_block(&cs, inode, off);
        }
    }
    /* Should be 3 runs, 30 blocks, ratio 10.0 */
    bool large_run_pass = (csum_get_runs(&cs) == 3 &&
                           csum_get_total(&cs) == 30 &&
                           fabs(csum_get_ratio(&cs) - 10.0) < 0.1);
    if (large_run_pass) {
        printf("Test 10 (large runs): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (large runs): FAIL\\n");
    }

    printf("Score: %d/10\\n", passed);

    /* Performance measurement */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 5000; perf_i++) {
        CompressedSummary perf_cs;
        csum_init(&perf_cs);
        for (int j = 0; j < 30; j++) {
            csum_add_block(&perf_cs, j / 10, j % 10);
        }
        csum_get_runs(&perf_cs);
        csum_get_total(&perf_cs);
        csum_get_ratio(&perf_cs);
        for (int j = 0; j < 30; j++) {
            csum_get_inode(&perf_cs, j);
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
