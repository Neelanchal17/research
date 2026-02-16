#!/usr/bin/env python3
"""
Evaluation script for: Request Merging and Splitting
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


TEST_HARNESS = '''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <time.h>

#define MAX_REQUESTS 256
#define SECTOR_SIZE 512

typedef struct {
    int start_sector;
    int num_sectors;
    bool is_read;
    int request_id;
    bool active;
} DiskRequest;

typedef struct {
    int requests_submitted;
    int requests_merged;
    int requests_split;
    int current_pending;
} MergeStats;

typedef struct {
    DiskRequest requests[MAX_REQUESTS];
    int next_id;
    int max_request_size;
    int min_merge_gap;
    MergeStats stats;
} DiskRequestManager;

__STUDENT_CODE__

int main() {
    DiskRequestManager mgr;
    DiskRequest pending[MAX_REQUESTS];
    int passed = 0;

    /* Test 1: Merge adjacent */
    reqmgr_init(&mgr, 1048576, 0);
    reqmgr_submit_request(&mgr, 0, 8, true);
    reqmgr_submit_request(&mgr, 8, 8, true);
    int count = reqmgr_get_pending_requests(&mgr, pending, MAX_REQUESTS);
    if (count == 1 && pending[0].num_sectors == 16) {
        printf("Test 1 (merge adjacent): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (merge adjacent): FAIL (count=%d, sectors=%d)\\n", count, count > 0 ? pending[0].num_sectors : 0);
    }

    /* Test 2: Don't merge with gap */
    reqmgr_init(&mgr, 1048576, 0);
    reqmgr_submit_request(&mgr, 0, 8, true);
    reqmgr_submit_request(&mgr, 100, 8, true);
    count = reqmgr_get_pending_requests(&mgr, pending, MAX_REQUESTS);
    if (count == 2) {
        printf("Test 2 (no merge with gap): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (no merge with gap): FAIL (count=%d)\\n", count);
    }

    /* Test 3: Split large request */
    reqmgr_init(&mgr, 4096, 0);  /* 8 sectors max */
    reqmgr_submit_request(&mgr, 0, 16, true);
    count = reqmgr_get_pending_requests(&mgr, pending, MAX_REQUESTS);
    if (count >= 2) {
        printf("Test 3 (split large): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (split large): FAIL (count=%d)\\n", count);
    }

    /* Test 4: Stats */
    MergeStats stats = reqmgr_get_merge_stats(&mgr);
    if (stats.requests_submitted > 0) {
        printf("Test 4 (stats): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (stats): FAIL\\n");
    }

    /* Test 5: Don't merge different types (read vs write) */
    reqmgr_init(&mgr, 1048576, 0);
    reqmgr_submit_request(&mgr, 0, 8, true);   /* Read */
    reqmgr_submit_request(&mgr, 8, 8, false);  /* Write - should not merge */
    count = reqmgr_get_pending_requests(&mgr, pending, MAX_REQUESTS);
    if (count == 2) {
        printf("Test 5 (no merge read/write): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (no merge read/write): FAIL (count=%d)\\n", count);
    }

    /* Test 6: Edge case - single sector request */
    reqmgr_init(&mgr, 1048576, 0);
    reqmgr_submit_request(&mgr, 100, 1, true);
    count = reqmgr_get_pending_requests(&mgr, pending, MAX_REQUESTS);
    if (count == 1 && pending[0].num_sectors == 1 && pending[0].start_sector == 100) {
        printf("Test 6 (single sector): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (single sector): FAIL (count=%d, sectors=%d)\\n",
               count, count > 0 ? pending[0].num_sectors : 0);
    }

    /* Test 7: Large workload - many merges */
    reqmgr_init(&mgr, 1048576, 0);
    for (int i = 0; i < 50; i++) {
        reqmgr_submit_request(&mgr, i * 2, 2, true);  /* All adjacent */
    }
    stats = reqmgr_get_merge_stats(&mgr);
    count = reqmgr_get_pending_requests(&mgr, pending, MAX_REQUESTS);
    if (count == 1 && pending[0].num_sectors == 100 && stats.requests_merged >= 49) {
        printf("Test 7 (many merges): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (many merges): FAIL (count=%d, sectors=%d, merged=%d)\\n",
               count, count > 0 ? pending[0].num_sectors : 0, stats.requests_merged);
    }

    /* Test 8: Stress test - 200 requests with splits and merges */
    reqmgr_init(&mgr, 8 * SECTOR_SIZE, 0);  /* Max 8 sectors per request */
    for (int i = 0; i < 200; i++) {
        reqmgr_submit_request(&mgr, i * 4, 4, true);  /* 4 sectors each, adjacent */
    }
    stats = reqmgr_get_merge_stats(&mgr);
    count = reqmgr_get_pending_requests(&mgr, pending, MAX_REQUESTS);
    /* Should have merged some since all adjacent */
    if (stats.requests_submitted == 200 && count > 0 && (stats.requests_merged > 0 || stats.requests_split > 0)) {
        printf("Test 8 (200 requests stress): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (200 requests stress): FAIL (submitted=%d, count=%d, merged=%d)\\n",
               stats.requests_submitted, count, stats.requests_merged);
    }

    /* Test 9: Mixed read/write workload - no merging across types */
    reqmgr_init(&mgr, 1048576, 0);
    for (int i = 0; i < 100; i++) {
        reqmgr_submit_request(&mgr, i * 8, 8, i % 2 == 0);  /* Alternating read/write */
    }
    count = reqmgr_get_pending_requests(&mgr, pending, MAX_REQUESTS);
    /* Should have 100 requests since we can't merge reads with writes */
    if (count == 100) {
        printf("Test 9 (100 mixed read/write): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (100 mixed read/write): FAIL (count=%d)\\n", count);
    }

    /* Test 10: Large request splitting into many chunks */
    reqmgr_init(&mgr, 4 * SECTOR_SIZE, 0);  /* Max 4 sectors */
    reqmgr_submit_request(&mgr, 0, 100, true);  /* 100 sectors - needs 25 chunks */
    count = reqmgr_get_pending_requests(&mgr, pending, MAX_REQUESTS);
    stats = reqmgr_get_merge_stats(&mgr);
    if (count == 25 && stats.requests_split >= 1) {
        printf("Test 10 (large split): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (large split): FAIL (count=%d, splits=%d)\\n", count, stats.requests_split);
    }

    /* Test 11: Merge with gap tolerance */
    reqmgr_init(&mgr, 1048576, 4);  /* Allow 4-sector gap */
    reqmgr_submit_request(&mgr, 0, 8, true);
    reqmgr_submit_request(&mgr, 10, 8, true);  /* 2-sector gap (within tolerance) */
    reqmgr_submit_request(&mgr, 20, 8, true);  /* 2-sector gap (within tolerance) */
    count = reqmgr_get_pending_requests(&mgr, pending, MAX_REQUESTS);
    /* Depending on implementation, might merge or not - accept both valid outcomes */
    if (count >= 1 && count <= 3) {
        printf("Test 11 (merge with gap): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (merge with gap): FAIL (count=%d)\\n", count);
    }

    printf("Score: %d/11\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 10000; iter++) {
        DiskRequestManager perf_mgr;
        DiskRequest perf_pending[MAX_REQUESTS];
        reqmgr_init(&perf_mgr, 1048576, 0);
        for (int i = 0; i < 50; i++) {
            reqmgr_submit_request(&perf_mgr, i * 4, 4, i % 2 == 0);
        }
        reqmgr_get_pending_requests(&perf_mgr, perf_pending, MAX_REQUESTS);
        reqmgr_get_merge_stats(&perf_mgr);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed == 11 ? 0 : 1;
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


def run_code_and_get_result(code: str, tmpdir: str, prefix: str = "solution"):
    """Compile and run C code, returning (success, output, error)."""
    src_file = os.path.join(tmpdir, f'{prefix}.c')
    exe_file = os.path.join(tmpdir, prefix)

    with open(src_file, 'w') as f:
        f.write(code)

    try:
        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm', '-O2'],
            capture_output=True,
            text=True,
            timeout=30
        )
    except subprocess.TimeoutExpired:
        return (False, "", "Compilation timed out")

    if compile_result.returncode != 0:
        return (False, "", compile_result.stderr)

    try:
        run_result = subprocess.run(
            [exe_file],
            capture_output=True,
            text=True,
            timeout=60
        )
        return (True, run_result.stdout, "")
    except subprocess.TimeoutExpired:
        return (False, "", "Execution timed out")
    except Exception as e:
        return (False, "", str(e))


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's C code implementation."""
    response_str = response.code

    student_code = extract_c_code(response_str)
    reference_code = get_reference_code()

    student_full_code = TEST_HARNESS.replace('__STUDENT_CODE__', student_code)
    reference_full_code = TEST_HARNESS.replace('__STUDENT_CODE__', reference_code)

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_success, ref_output, ref_error = run_code_and_get_result(
            reference_full_code, tmpdir, "reference"
        )
        ref_time = parse_perf_time(ref_output) if ref_success else float('inf')

        # Run student code
        student_success, student_output, student_error = run_code_and_get_result(
            student_full_code, tmpdir, "student"
        )

        if not student_success:
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": student_error
            }
            return (False, _result, 0.0, None)

        # Parse correctness score
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', student_output)
        if score_match:
            passed = int(score_match.group(1))
            total = int(score_match.group(2))
            correctness_score = passed / total
        else:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": "Could not parse score from output",
                "output": student_output
            }
            return (False, _result, 0.0, None)

        # Calculate performance score
        student_time = parse_perf_time(student_output)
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
            ratio = float('inf')

        # Final score: 70% correctness + 30% performance
        final_score = 0.7 * correctness_score + 0.3 * perf_score
        _passed = final_score >= 0.5

        _result = {
            "score": final_score,
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "passed": passed,
            "total": total,
            "compiled": True,
            "output": student_output,
            "student_time": student_time,
            "reference_time": ref_time,
            "time_ratio": ratio
        }
        return (_passed, _result, final_score, None)


if __name__ == "__main__":
    # Simple test
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
