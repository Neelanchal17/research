#!/usr/bin/env python3
"""
Evaluation script - transformed for test_eval_unified.py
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
    """Parse performance time from output."""
    match = re.search(r'PERF_TIME:\s*([\d.]+)', output)
    if match:
        return float(match.group(1))
    return float('inf')


TEST_HARNESS = """
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <time.h>


/* Kernel-style types */
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;
#define MAX_QUOTAS 256
#define QUOTA_USER  1
#define QUOTA_GROUP 2

typedef struct {
    int type;
    int id;
    uint64_t block_soft;
    uint64_t block_hard;
    uint64_t inode_soft;
    uint64_t inode_hard;
    uint64_t blocks_used;
    uint64_t inodes_used;
    time_t block_grace;
    time_t inode_grace;
    bool in_use;
} quota_entry_t;

typedef struct {
    quota_entry_t quotas[MAX_QUOTAS];
    int count;
    time_t grace_period;
} quota_system_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    quota_system_t qs;
    uint64_t blocks, inodes;

    /* Test 1: Set quotas */
    quota_init(&qs, 604800);  /* 1 week grace */
    int ret = quota_set_limits(&qs, QUOTA_USER, 1000, 1000, 2000, 100, 200);
    if (ret == 0) {
        printf("Test 1 (set quotas): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (set quotas): FAIL\\n");
    }

    /* Test 2: Allocation within limits */
    ret = quota_check_alloc(&qs, 1000, 100, 500, 50);
    if (ret == 0) {
        printf("Test 2 (within limits): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (within limits): FAIL\\n");
    }

    /* Test 3: Record and check usage */
    quota_record_alloc(&qs, 1000, 100, 500, 50);
    quota_get_usage(&qs, QUOTA_USER, 1000, &blocks, &inodes);
    if (blocks == 500 && inodes == 50) {
        printf("Test 3 (usage tracking): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (usage tracking): FAIL\\n");
    }

    /* Test 4: Hard limit enforcement */
    ret = quota_check_alloc(&qs, 1000, 100, 2000, 10);  /* Would exceed hard */
    if (ret  < 0) {
        printf("Test 4 (hard limit): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (hard limit): FAIL\\n");
    }

    /* Test 5: Soft limit warning */
    quota_record_alloc(&qs, 1000, 100, 600, 60);  /* Now at 1100 blocks */
    if (quota_over_soft(&qs, QUOTA_USER, 1000)) {
        printf("Test 5 (soft limit): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (soft limit): FAIL\\n");
    }

    /* Test 6: Free space */
    quota_record_free(&qs, 1000, 100, 400, 40);
    quota_get_usage(&qs, QUOTA_USER, 1000, &blocks, &inodes);
    if (blocks == 700 && inodes == 70) {
        printf("Test 6 (free space): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (free space): FAIL (blocks=%lu)\\n", (unsigned long)blocks);
    }

    /* Test 7: Group quotas */
    quota_set_limits(&qs, QUOTA_GROUP, 100, 5000, 10000, 500, 1000);
    ret = quota_check_alloc(&qs, 2000, 100, 100, 10);
    if (ret == 0) {
        printf("Test 7 (group quota): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (group quota): FAIL\\n");
    }

    /* Test 8: Stress test - 500 quota operations */
    quota_init(&qs, 604800);
    int stress_ok = 1;
    /* Set quotas for many users */
    for (int i = 0; i < 50 && stress_ok; i++) {
        if (quota_set_limits(&qs, QUOTA_USER, 2000 + i, 10000, 20000, 1000, 2000) != 0) {
            stress_ok = 0;
        }
    }
    /* Do many alloc/free cycles */
    for (int cycle = 0; cycle < 200 && stress_ok; cycle++) {
        int uid = 2000 + (cycle % 50);
        quota_check_alloc(&qs, uid, 100, 10, 1);
        quota_record_alloc(&qs, uid, 100, 10, 1);
    }
    /* Free some */
    for (int cycle = 0; cycle < 100 && stress_ok; cycle++) {
        int uid = 2000 + (cycle % 50);
        quota_record_free(&qs, uid, 100, 5, 1);
    }
    if (stress_ok) {
        printf("Test 8 (stress 500 ops): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (stress 500 ops): FAIL\\n");
    }

    /* Test 9: Quota tracking accuracy after many operations */
    quota_init(&qs, 604800);
    quota_set_limits(&qs, QUOTA_USER, 3000, 10000, 20000, 1000, 2000);
    /* Allocate 100 blocks in 10 operations */
    for (int i = 0; i < 10; i++) {
        quota_record_alloc(&qs, 3000, 100, 10, 1);
    }
    /* Free 50 blocks in 5 operations */
    for (int i = 0; i < 5; i++) {
        quota_record_free(&qs, 3000, 100, 10, 2);
    }
    /* Final: 100 - 50 = 50 blocks, 10 - 10 = 0 inodes */
    quota_get_usage(&qs, QUOTA_USER, 3000, &blocks, &inodes);
    if (blocks == 50 && inodes == 0) {
        printf("Test 9 (tracking accuracy): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (tracking accuracy): FAIL (blocks=%lu, inodes=%lu)\\n",
               (unsigned long)blocks, (unsigned long)inodes);
    }

    /* Test 10: Soft limit grace period behavior */
    quota_init(&qs, 604800);
    quota_set_limits(&qs, QUOTA_USER, 4000, 100, 200, 10, 20);
    quota_record_alloc(&qs, 4000, 100, 50, 5);  /* Under soft */
    int under_soft = !quota_over_soft(&qs, QUOTA_USER, 4000);
    quota_record_alloc(&qs, 4000, 100, 60, 6);  /* Now at 110/100, over soft */
    int over_soft = quota_over_soft(&qs, QUOTA_USER, 4000);
    quota_record_free(&qs, 4000, 100, 20, 2);  /* Now at 90/100, under soft */
    int back_under = !quota_over_soft(&qs, QUOTA_USER, 4000);
    if (under_soft && over_soft && back_under) {
        printf("Test 10 (soft limit state): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (soft limit state): FAIL\\n");
    }

    /* Test 11: Hard limit boundary - exactly at limit */
    quota_init(&qs, 604800);
    quota_set_limits(&qs, QUOTA_USER, 5000, 100, 100, 10, 10);  /* Hard = soft */
    /* Can allocate exactly to hard limit */
    ret = quota_check_alloc(&qs, 5000, 100, 100, 10);
    int boundary_ok = (ret == 0);
    quota_record_alloc(&qs, 5000, 100, 100, 10);
    /* Cannot allocate even 1 more */
    ret = quota_check_alloc(&qs, 5000, 100, 1, 0);
    boundary_ok = boundary_ok && (ret < 0);
    if (boundary_ok) {
        printf("Test 11 (hard boundary): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (hard boundary): FAIL\\n");
    }

    /* Test 12: User and group quota both checked */
    quota_init(&qs, 604800);
    quota_set_limits(&qs, QUOTA_USER, 6000, 1000, 2000, 100, 200);
    quota_set_limits(&qs, QUOTA_GROUP, 600, 500, 1000, 50, 100);
    /* Fill up group quota first */
    quota_record_alloc(&qs, 6000, 600, 900, 90);  /* Group now at 900/1000 hard */
    /* User has room (900/2000), but group limit would be exceeded (900+200 > 1000) */
    ret = quota_check_alloc(&qs, 6000, 600, 200, 20);
    if (ret < 0) {
        printf("Test 12 (user+group check): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (user+group check): FAIL\\n");
    }

    printf("Score: %d/12\\n", passed);
    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        quota_init(&qs, 604800);
        quota_set_limits(&qs, QUOTA_USER, 1000, 1000, 2000, 100, 200);
        if (ret == 0);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed == 12 ? 0 : 1;
}
"""

def extract_c_code(response: str) -> str:
    """Extract C code from response."""
    # Try to find code in ```c blocks
    pattern = r'```c\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)
    # Try generic code blocks
    pattern = r'```\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)
    # Return raw response as fallback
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




def compile_and_run(code: str, tmpdir: str, prefix: str = "solution") -> tuple:
    """Compile and run C code, return (success, output, error)."""
    src_file = os.path.join(tmpdir, f'{prefix}.c')
    exe_file = os.path.join(tmpdir, prefix)

    with open(src_file, 'w') as f:
        f.write(code)

    try:
        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm', '-w'],
            capture_output=True, text=True, timeout=30
        )
    except subprocess.TimeoutExpired:
        return (False, "", "Compilation timed out")

    if compile_result.returncode != 0:
        return (False, "", compile_result.stderr[:500])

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
    """Evaluate the response and return a tuple (passed, details, score, None)."""
    response_str = response.code

    student_code = extract_c_code(response_str)

    if not student_code.strip():
        details = {"score": 0.0, "compiled": False, "error": "No code found in response_str"}
        score = details["score"]
        passed = score >= 0.5
        return (passed, details, score, None)

    # Get reference code (also extract C code in case it has markdown fences)
    ref_code_raw = get_reference_code()
    ref_code = extract_c_code(ref_code_raw)

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_full_code = TEST_HARNESS.replace("__STUDENT_CODE__", ref_code)
        ref_success, ref_output, ref_error = compile_and_run(ref_full_code, tmpdir, "reference")

        ref_time = float('inf')
        if ref_success:
            ref_time = parse_perf_time(ref_output)

        # Run student code
        student_full_code = TEST_HARNESS.replace("__STUDENT_CODE__", student_code)
        student_success, student_output, student_error = compile_and_run(student_full_code, tmpdir, "student")

        if not student_success:
            details = {"score": 0.0, "compiled": False, "error": student_error}
            score = details["score"]
            passed = score >= 0.5
            return (passed, details, score, None)

        # Parse correctness score
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', student_output)
        if not score_match:
            details = {
                "score": 0.0,
                "compiled": True,
                "error": "Could not parse score from output",
                "output": student_output
            }
            score = details["score"]
            passed = score >= 0.5
            return (passed, details, score, None)

        passed_count = int(score_match.group(1))
        total = int(score_match.group(2))
        correctness_score = passed_count / total if total > 0 else 0.0

        # Parse performance time
        student_time = parse_perf_time(student_output)

        # Calculate performance score based on ratio
        perf_score = 0.0
        ratio = float('inf')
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

        # Combined score: 70% correctness + 30% performance
        final_score = 0.7 * correctness_score + 0.3 * perf_score

        test_results = parse_test_results(student_output)

        details = {
            "score": final_score,
            "compiled": True,
            "tests_passed": passed_count,
            "tests_total": total,
            "passed_tests": test_results["passed_tests"],
            "failed_tests": test_results["failed_tests"],
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "student_time": student_time,
            "reference_time": ref_time,
            "performance_ratio": ratio,
            "output": student_output
        }

        passed = final_score >= 0.5
        return (passed, details, final_score, None)


if __name__ == "__main__":
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
