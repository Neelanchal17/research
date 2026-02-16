#!/usr/bin/env python3
"""
Evaluation script for: Performance Optimizations Question 4: Inline Checksum Storage
Evaluates C implementation of inline checksum storage for reduced I/O.
Uses 70% correctness + 30% performance scoring.
"""

import sys
import os
import subprocess
import tempfile
import re

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


HEADER_CODE = """
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <time.h>

/* Inline block manager structure */
typedef struct {
    int block_size;    /* Size of data portion */
    int tag_size;      /* Size of checksum tag (typically 8) */
} InlineBlockManager;

/* Result of reading an inline block */
typedef struct {
    bool success;
    const uint8_t *data;
    uint32_t checksum;
} InlineReadResult;

/* Function prototypes - student must implement these */
void inline_block_init(InlineBlockManager *mgr, int block_size, int tag_size);
int inline_block_get_total_size(InlineBlockManager *mgr);
void inline_block_write(InlineBlockManager *mgr, uint8_t *buffer, const uint8_t *data, uint32_t checksum);
InlineReadResult inline_block_read(InlineBlockManager *mgr, const uint8_t *buffer);
bool inline_block_verify(InlineBlockManager *mgr, const uint8_t *buffer, uint32_t (*compute_checksum)(const uint8_t*, size_t));
double inline_block_calculate_overhead(InlineBlockManager *mgr);

"""

TEST_HARNESS = """
__STUDENT_CODE__

/* Simple checksum for testing */
static uint32_t test_checksum(const uint8_t *data, size_t len) {
    uint32_t sum = 0;
    for (size_t i = 0; i < len; i++) {
        sum = sum * 31 + data[i];
    }
    return sum;
}

int main() {
    int passed = 0;
    int total = 7;

    /* Test 1: Initialization */
    InlineBlockManager mgr1;
    inline_block_init(&mgr1, 4096, 8);
    if (mgr1.block_size == 4096 && mgr1.tag_size == 8) {
        printf("Test 1 PASSED: Initialization correct\\n");
        passed++;
    } else {
        printf("Test 1 FAILED: Expected block_size=4096, tag_size=8\\n");
    }

    /* Test 2: Total size calculation */
    int total_size = inline_block_get_total_size(&mgr1);
    if (total_size == 4104) {
        printf("Test 2 PASSED: Total size = %d\\n", total_size);
        passed++;
    } else {
        printf("Test 2 FAILED: Expected 4104, got %d\\n", total_size);
    }

    /* Test 3: Write and read back */
    uint8_t *buffer = (uint8_t *)malloc(4104);
    uint8_t *test_data = (uint8_t *)malloc(4096);
    for (int i = 0; i < 4096; i++) test_data[i] = (uint8_t)(i & 0xFF);
    uint32_t test_cs = 0xDEADBEEF;

    inline_block_write(&mgr1, buffer, test_data, test_cs);
    InlineReadResult result3 = inline_block_read(&mgr1, buffer);

    if (result3.success && result3.checksum == test_cs &&
        memcmp(result3.data, test_data, 4096) == 0) {
        printf("Test 3 PASSED: Write and read back correct\\n");
        passed++;
    } else {
        printf("Test 3 FAILED: Write/read mismatch\\n");
    }

    /* Test 4: Checksum stored in little-endian */
    /* DEADBEEF in little-endian: EF BE AD DE */
    if (buffer[4096] == 0xEF && buffer[4097] == 0xBE &&
        buffer[4098] == 0xAD && buffer[4099] == 0xDE) {
        printf("Test 4 PASSED: Checksum in little-endian format\\n");
        passed++;
    } else {
        printf("Test 4 FAILED: Checksum not in little-endian (got %02X %02X %02X %02X)\\n",
               buffer[4096], buffer[4097], buffer[4098], buffer[4099]);
    }

    /* Test 5: Verification with matching checksum */
    uint32_t computed_cs = test_checksum(test_data, 4096);
    inline_block_write(&mgr1, buffer, test_data, computed_cs);
    bool verified = inline_block_verify(&mgr1, buffer, test_checksum);
    if (verified) {
        printf("Test 5 PASSED: Verification succeeds with correct checksum\\n");
        passed++;
    } else {
        printf("Test 5 FAILED: Verification should succeed\\n");
    }

    /* Test 6: Verification with mismatched checksum */
    inline_block_write(&mgr1, buffer, test_data, 0x12345678);
    bool verified_bad = inline_block_verify(&mgr1, buffer, test_checksum);
    if (!verified_bad) {
        printf("Test 6 PASSED: Verification fails with wrong checksum\\n");
        passed++;
    } else {
        printf("Test 6 FAILED: Verification should fail\\n");
    }

    /* Test 7: Overhead calculation */
    double overhead = inline_block_calculate_overhead(&mgr1);
    /* 8 / 4104 * 100 = 0.195% */
    if (overhead >= 0.19 && overhead <= 0.20) {
        printf("Test 7 PASSED: Overhead = %.4f%%\\n", overhead);
        passed++;
    } else {
        printf("Test 7 FAILED: Expected ~0.195%%, got %.4f%%\\n", overhead);
    }

    printf("Score: %d/%d\\n", passed, total);

    /* Performance test */
    InlineBlockManager perf_mgr;
    inline_block_init(&perf_mgr, 4096, 8);
    uint8_t *perf_buffer = (uint8_t *)malloc(4104);
    uint8_t *perf_data = (uint8_t *)malloc(4096);
    for (int i = 0; i < 4096; i++) perf_data[i] = (uint8_t)(i * 7);

    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    volatile uint32_t dummy = 0;
    for (int iter = 0; iter < 100000; iter++) {
        uint32_t cs = test_checksum(perf_data, 4096);
        inline_block_write(&perf_mgr, perf_buffer, perf_data, cs);
        InlineReadResult r = inline_block_read(&perf_mgr, perf_buffer);
        if (r.success) dummy ^= r.checksum;
        bool v = inline_block_verify(&perf_mgr, perf_buffer, test_checksum);
        if (v) dummy++;
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);

    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    free(buffer);
    free(test_data);
    free(perf_buffer);
    free(perf_data);

    return 0;
}
"""


def get_reference_code():
    """Return the reference implementation for performance comparison."""
    ref_answer_dir = os.path.join(os.path.dirname(__file__), 'ref_answer')
    sys.path.insert(0, ref_answer_dir)
    import importlib.util
    spec = importlib.util.spec_from_file_location("ref_answer", os.path.join(ref_answer_dir, "ref_answer.py"))
    ref_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ref_module)
    return ref_module.get_reference_answer()


def parse_perf_time(output):
    """Extract PERF_TIME value from program output."""
    match = re.search(r'PERF_TIME:\s*([0-9.]+)', output)
    if match:
        return float(match.group(1))
    return None


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the C code implementation."""

    student_code = response.code

    # Check for common issues
    if not student_code or len(student_code.strip()) < 50:
        return (False, {"error": "Code too short or empty"}, 0.0, None)

    # Remove markdown code blocks if present
    student_code = re.sub(r'```c\s*', '', student_code)
    student_code = re.sub(r'```\s*', '', student_code)

    # Remove any #include statements from student code (we provide them)
    student_code = re.sub(r'#include\s*<[^>]+>\s*\n?', '', student_code)
    student_code = re.sub(r'#include\s*"[^"]+"\s*\n?', '', student_code)

    # Build complete program
    full_program = HEADER_CODE + TEST_HARNESS.replace("__STUDENT_CODE__", student_code)

    results = {
        "compilation": False,
        "correctness_score": 0.0,
        "performance_score": 0.0,
        "tests_passed": 0,
        "tests_total": 7,
        "perf_time": None,
        "ref_perf_time": None,
        "error": None
    }

    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            src_file = os.path.join(tmpdir, "test.c")
            exe_file = os.path.join(tmpdir, "test")

            with open(src_file, 'w') as f:
                f.write(full_program)

            # Compile
            compile_result = subprocess.run(
                ["gcc", "-O2", "-o", exe_file, src_file, "-lm"],
                capture_output=True,
                text=True,
                timeout=30
            )

            if compile_result.returncode != 0:
                results["error"] = f"Compilation failed: {compile_result.stderr[:500]}"
                return (False, results, 0.0, None)

            results["compilation"] = True

            # Run student code
            run_result = subprocess.run(
                [exe_file],
                capture_output=True,
                text=True,
                timeout=60
            )

            output = run_result.stdout
            results["output"] = output[:2000]

            # Parse test results
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                results["tests_passed"] = passed
                results["tests_total"] = total
                results["correctness_score"] = passed / total if total > 0 else 0.0

            # Parse performance
            results["perf_time"] = parse_perf_time(output)

            # Get reference performance
            ref_code = get_reference_code()
            ref_code = re.sub(r'```c\s*', '', ref_code)
            ref_code = re.sub(r'```\s*', '', ref_code)
            ref_code = re.sub(r'#include\s*<[^>]+>\s*\n?', '', ref_code)
            ref_code = re.sub(r'#include\s*"[^"]+"\s*\n?', '', ref_code)

            ref_program = HEADER_CODE + TEST_HARNESS.replace("__STUDENT_CODE__", ref_code)
            ref_src = os.path.join(tmpdir, "ref.c")
            ref_exe = os.path.join(tmpdir, "ref")

            with open(ref_src, 'w') as f:
                f.write(ref_program)

            ref_compile = subprocess.run(
                ["gcc", "-O2", "-o", ref_exe, ref_src, "-lm"],
                capture_output=True,
                text=True,
                timeout=30
            )

            if ref_compile.returncode == 0:
                ref_run = subprocess.run(
                    [ref_exe],
                    capture_output=True,
                    text=True,
                    timeout=60
                )
                results["ref_perf_time"] = parse_perf_time(ref_run.stdout)

            # Calculate performance score
            if results["perf_time"] and results["ref_perf_time"]:
                ratio = results["ref_perf_time"] / results["perf_time"]
                results["performance_score"] = min(1.0, ratio)
            elif results["perf_time"]:
                results["performance_score"] = 0.5

            # Final score: 70% correctness + 30% performance
            final_score = 0.7 * results["correctness_score"] + 0.3 * results["performance_score"]

            _passed = final_score >= 0.5
            return (_passed, results, final_score, None)

    except subprocess.TimeoutExpired:
        results["error"] = "Execution timed out"
        return (False, results, 0.0, None)
    except Exception as e:
        results["error"] = str(e)
        return (False, results, 0.0, None)


if __name__ == "__main__":
    # Test with reference answer
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'ref_answer'))
    from ref_answer import get_reference_answer_response_structure

    ref_response = get_reference_answer_response_structure()
    passed, details, score, _ = evaluate_llm_response(ref_response)

    print(f"Reference answer test:")
    print(f"  Passed: {passed}")
    print(f"  Score: {score:.2f}")
    print(f"  Details: {details}")
