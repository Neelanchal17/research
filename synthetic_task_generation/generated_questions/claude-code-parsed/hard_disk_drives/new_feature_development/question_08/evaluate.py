#!/usr/bin/env python3
"""
Evaluation script for: Disk Write Verification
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

#define MODE_NONE 0
#define MODE_SAMPLE 1
#define MODE_ALL 2
#define MAX_SECTORS 1024
#define SECTOR_SIZE 512

typedef struct {
    int writes_total;
    int writes_verified;
    int verification_failures;
    int verification_passes;
} VerifyStats;

typedef struct {
    bool success;
    bool verified;
    bool verification_passed;
} WriteResult;

typedef struct {
    int mode;
    int verify_percentage;
    uint8_t storage[MAX_SECTORS][SECTOR_SIZE];
    bool sector_written[MAX_SECTORS];
    VerifyStats stats;
    unsigned int random_seed;
} DiskWriteVerifier;

__STUDENT_CODE__

int main() {
    DiskWriteVerifier v;
    int passed = 0;
    uint8_t test_data[SECTOR_SIZE];
    memset(test_data, 0xAB, SECTOR_SIZE);

    /* Test 1: Write without verify */
    verifier_init(&v, MODE_NONE);
    WriteResult result = verifier_write_with_verify(&v, 100, test_data, SECTOR_SIZE);
    if (result.success && !result.verified) {
        printf("Test 1 (write no verify): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (write no verify): FAIL\\n");
    }

    /* Test 2: Write with verify */
    verifier_init(&v, MODE_ALL);
    result = verifier_write_with_verify(&v, 100, test_data, SECTOR_SIZE);
    if (result.success && result.verified) {
        printf("Test 2 (write with verify): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (write with verify): FAIL\\n");
    }

    /* Test 3: Sample verification */
    verifier_init(&v, MODE_SAMPLE);
    verifier_set_verify_percentage(&v, 50);
    for (int i = 0; i < 100; i++) {
        verifier_write_with_verify(&v, i, test_data, SECTOR_SIZE);
    }
    VerifyStats stats = verifier_get_stats(&v);
    if (stats.writes_verified >= 30 && stats.writes_verified <= 70) {
        printf("Test 3 (sample verify): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (sample verify): FAIL (verified %d)\\n", stats.writes_verified);
    }

    /* Test 4: Force verify */
    verifier_init(&v, MODE_NONE);
    verifier_write_with_verify(&v, 200, test_data, SECTOR_SIZE);
    if (verifier_force_verify(&v, 200)) {
        printf("Test 4 (force verify): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (force verify): FAIL\\n");
    }

    /* Test 5: Edge case - invalid sector number */
    verifier_init(&v, MODE_ALL);
    result = verifier_write_with_verify(&v, -1, test_data, SECTOR_SIZE);
    WriteResult result2 = verifier_write_with_verify(&v, MAX_SECTORS + 100, test_data, SECTOR_SIZE);
    if (!result.success && !result2.success) {
        printf("Test 5 (invalid sector): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (invalid sector): FAIL\\n");
    }

    /* Test 6: Force verify on unwritten sector should fail */
    verifier_init(&v, MODE_NONE);
    if (!verifier_force_verify(&v, 500)) {  /* Never written */
        printf("Test 6 (force verify unwritten): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (force verify unwritten): FAIL\\n");
    }

    /* Test 7: Large workload - all writes verified in MODE_ALL */
    verifier_init(&v, MODE_ALL);
    for (int i = 0; i < 100; i++) {
        uint8_t data[SECTOR_SIZE];
        memset(data, i, SECTOR_SIZE);
        verifier_write_with_verify(&v, i % MAX_SECTORS, data, SECTOR_SIZE);
    }
    stats = verifier_get_stats(&v);
    if (stats.writes_total == 100 && stats.writes_verified == 100 && stats.verification_passes == 100) {
        printf("Test 7 (all verified MODE_ALL): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (all verified MODE_ALL): FAIL (total=%d, verified=%d, passes=%d)\\n",
               stats.writes_total, stats.writes_verified, stats.verification_passes);
    }

    /* Test 8: Stress test - 800 writes across all sectors */
    verifier_init(&v, MODE_ALL);
    for (int i = 0; i < 800; i++) {
        uint8_t data[SECTOR_SIZE];
        memset(data, i % 256, SECTOR_SIZE);
        verifier_write_with_verify(&v, i % MAX_SECTORS, data, SECTOR_SIZE);
    }
    stats = verifier_get_stats(&v);
    if (stats.writes_total == 800 && stats.writes_verified == 800 && stats.verification_passes == 800) {
        printf("Test 8 (800 writes stress): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (800 writes stress): FAIL (total=%d, verified=%d, passes=%d)\\n",
               stats.writes_total, stats.writes_verified, stats.verification_passes);
    }

    /* Test 9: Sample mode with various percentages */
    verifier_init(&v, MODE_SAMPLE);
    verifier_set_verify_percentage(&v, 25);  /* 25% */
    for (int i = 0; i < 400; i++) {
        verifier_write_with_verify(&v, i % MAX_SECTORS, test_data, SECTOR_SIZE);
    }
    stats = verifier_get_stats(&v);
    /* With 25% sampling, expect ~100 verified (with some variance) */
    if (stats.writes_total == 400 && stats.writes_verified >= 50 && stats.writes_verified <= 150) {
        printf("Test 9 (25%% sampling 400 writes): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (25%% sampling 400 writes): FAIL (total=%d, verified=%d)\\n",
               stats.writes_total, stats.writes_verified);
    }

    /* Test 10: Force verify on multiple sectors */
    verifier_init(&v, MODE_NONE);
    for (int i = 0; i < 100; i++) {
        uint8_t data[SECTOR_SIZE];
        memset(data, i, SECTOR_SIZE);
        verifier_write_with_verify(&v, i, data, SECTOR_SIZE);  /* No verify on write */
    }
    int force_verified = 0;
    for (int i = 0; i < 100; i++) {
        if (verifier_force_verify(&v, i)) {
            force_verified++;
        }
    }
    if (force_verified == 100) {
        printf("Test 10 (100 force verifies): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (100 force verifies): FAIL (verified=%d)\\n", force_verified);
    }

    /* Test 11: Boundary sector handling */
    verifier_init(&v, MODE_ALL);
    /* Write to boundary sectors */
    WriteResult r1 = verifier_write_with_verify(&v, 0, test_data, SECTOR_SIZE);  /* First sector */
    WriteResult r2 = verifier_write_with_verify(&v, MAX_SECTORS - 1, test_data, SECTOR_SIZE);  /* Last sector */
    WriteResult r3 = verifier_write_with_verify(&v, MAX_SECTORS, test_data, SECTOR_SIZE);  /* Out of bounds */
    if (r1.success && r2.success && !r3.success) {
        printf("Test 11 (boundary sectors): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (boundary sectors): FAIL (s0=%d, sMax-1=%d, sMax=%d)\\n",
               r1.success, r2.success, r3.success);
    }

    printf("Score: %d/11\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 10000; iter++) {
        DiskWriteVerifier perf_v;
        uint8_t perf_data[SECTOR_SIZE];
        memset(perf_data, 0xAB, SECTOR_SIZE);
        verifier_init(&perf_v, MODE_ALL);
        for (int i = 0; i < 50; i++) {
            verifier_write_with_verify(&perf_v, i % MAX_SECTORS, perf_data, SECTOR_SIZE);
        }
        verifier_get_stats(&perf_v);
        for (int i = 0; i < 10; i++) {
            verifier_force_verify(&perf_v, i);
        }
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
