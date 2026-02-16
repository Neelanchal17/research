#!/usr/bin/env python3
"""
Evaluation script for: Performance Optimizations Question 10: Copy-Checksum Fusion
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
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <time.h>

typedef struct {
    uint32_t accumulated_checksum;
    size_t total_bytes;
} CopyChecksumCtx;
'''

TEST_HARNESS = '''
/* Helper to compute expected checksum */
static uint32_t test_compute_checksum(const uint8_t *data, size_t len) {
    uint32_t cs = 0;
    const uint32_t *words = (const uint32_t *)data;
    for (size_t i = 0; i < len / 4; i++) {
        cs ^= words[i];
    }
    return cs;
}

int main() {
    int passed = 0;
    CopyChecksumCtx ctx;
    uint8_t src[1024];
    uint8_t dst[1024];

    /* Initialize test data */
    for (int i = 0; i < 1024; i++) {
        src[i] = (uint8_t)(i * 17 + 3);
    }
    uint32_t expected_cs = test_compute_checksum(src, 256);

    /* Test 1: Basic copy with checksum */
    copy_checksum_init(&ctx);
    uint32_t cs = copy_with_checksum(&ctx, dst, src, 256);
    if (cs == expected_cs && memcmp(dst, src, 256) == 0) {
        printf("Test 1 (basic copy): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (basic copy): FAIL\\n");
    }

    /* Test 2: Verify with correct checksum */
    copy_checksum_init(&ctx);
    int result = copy_checksum_verify(&ctx, dst, src, 256, expected_cs);
    if (result == 0 && memcmp(dst, src, 256) == 0) {
        printf("Test 2 (verify correct): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (verify correct): FAIL\\n");
    }

    /* Test 3: Verify with wrong checksum */
    copy_checksum_init(&ctx);
    result = copy_checksum_verify(&ctx, dst, src, 256, 0xDEADBEEF);
    if (result != 0) {
        printf("Test 3 (verify wrong): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (verify wrong): FAIL\\n");
    }

    /* Test 4: Streaming - single chunk equals direct */
    copy_checksum_init(&ctx);
    copy_checksum_streaming_start(&ctx);
    copy_checksum_streaming_add(&ctx, dst, src, 256);
    uint32_t streaming_cs = copy_checksum_streaming_finish(&ctx);
    if (streaming_cs == expected_cs) {
        printf("Test 4 (streaming single): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (streaming single): FAIL\\n");
    }

    /* Test 5: Streaming - multiple chunks */
    copy_checksum_init(&ctx);
    copy_checksum_streaming_start(&ctx);
    copy_checksum_streaming_add(&ctx, dst, src, 128);
    copy_checksum_streaming_add(&ctx, dst + 128, src + 128, 128);
    streaming_cs = copy_checksum_streaming_finish(&ctx);
    if (streaming_cs == expected_cs && memcmp(dst, src, 256) == 0) {
        printf("Test 5 (streaming multi): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (streaming multi): FAIL\\n");
    }

    /* Test 6: Large buffer copy */
    uint32_t large_cs_expected = test_compute_checksum(src, 1024);
    copy_checksum_init(&ctx);
    cs = copy_with_checksum(&ctx, dst, src, 1024);
    if (cs == large_cs_expected && memcmp(dst, src, 1024) == 0) {
        printf("Test 6 (large buffer): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (large buffer): FAIL\\n");
    }

    /* Test 7: Empty copy returns 0 checksum */
    copy_checksum_init(&ctx);
    cs = copy_with_checksum(&ctx, dst, src, 0);
    if (cs == 0) {
        printf("Test 7 (empty copy): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (empty copy): FAIL\\n");
    }

    printf("Score: %d/7\\n", passed);

    /* Performance measurement */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 50000; iter++) {
        CopyChecksumCtx perf_ctx;
        copy_checksum_init(&perf_ctx);
        copy_with_checksum(&perf_ctx, dst, src, 256);
        copy_checksum_streaming_start(&perf_ctx);
        copy_checksum_streaming_add(&perf_ctx, dst, src, 128);
        copy_checksum_streaming_add(&perf_ctx, dst + 128, src + 128, 128);
        copy_checksum_streaming_finish(&perf_ctx);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed >= 5 ? 0 : 1;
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
