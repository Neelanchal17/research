#!/usr/bin/env python3
"""
Evaluation script for: Physical ID Storage
Compiles and runs the student's C code with the test harness.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import subprocess
import tempfile
import re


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


HEADER_CODE = """
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <string.h>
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
#define BLOCK_HEADER_SIZE 12

struct physical_block {
    uint32_t disk_id;
    uint32_t sector;
    uint32_t checksum;
    uint8_t data[4096 - BLOCK_HEADER_SIZE];
    size_t data_len;
};

"""

TEST_HARNESS = """
int main() {
    int passed = 0;
    int total = 12;
    struct physical_block block, restored;
    uint8_t buffer[4096];

    /* Test 1: Serialize block */
    printf("Test 1: Serialize block... ");
    uint8_t data[] = "test data";
    physical_block_init(&block, 5, 1000, data, 9);
    size_t size = physical_block_serialize(&block, buffer);
    if (size >= BLOCK_HEADER_SIZE + 9) {
        printf("PASS\\n");
        passed++;
    } else {
        printf("FAIL\\n");
    }

    /* Test 2: Deserialize block */
    printf("Test 2: Deserialize block... ");
    if (physical_block_deserialize(&restored, buffer, size) &&
        memcmp(restored.data, data, 9) == 0) {
        printf("PASS\\n");
        passed++;
    } else {
        printf("FAIL\\n");
    }

    /* Test 3: Verify correct location */
    printf("Test 3: Verify correct location... ");
    if (physical_block_verify_location(&restored, 5, 1000)) {
        printf("PASS\\n");
        passed++;
    } else {
        printf("FAIL\\n");
    }

    /* Test 4: Detect misdirected write */
    printf("Test 4: Detect misdirected write... ");
    if (!physical_block_verify_location(&restored, 5, 999)) {
        printf("PASS\\n");
        passed++;
    } else {
        printf("FAIL\\n");
    }

    /* Test 5: Edge case - boundary disk_id values */
    printf("Test 5: Edge case - boundary disk_id (0xFFFFFFFF)... ");
    {
        struct physical_block boundary_block, boundary_restored;
        uint8_t boundary_buffer[4096];
        uint8_t bdata[] = "boundary";
        physical_block_init(&boundary_block, 0xFFFFFFFF, 0, bdata, 8);
        size_t bsize = physical_block_serialize(&boundary_block, boundary_buffer);
        physical_block_deserialize(&boundary_restored, boundary_buffer, bsize);
        if (physical_block_verify_location(&boundary_restored, 0xFFFFFFFF, 0)) {
            printf("PASS\\n");
            passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    /* Test 6: Edge case - wrong disk_id detection */
    printf("Test 6: Edge case - wrong disk_id detection... ");
    if (!physical_block_verify_location(&restored, 6, 1000)) {
        printf("PASS\\n");
        passed++;
    } else {
        printf("FAIL\\n");
    }

    /* Test 7: Edge case - deserialize with insufficient buffer */
    printf("Test 7: Edge case - deserialize with too small buffer... ");
    {
        struct physical_block small_restored;
        uint8_t small_buffer[8] = {0}; /* Less than BLOCK_HEADER_SIZE */
        if (!physical_block_deserialize(&small_restored, small_buffer, 8)) {
            printf("PASS\\n");
            passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    /* HARDER TESTS */
    printf("Test 8: STRESS - serialize/deserialize 200 blocks... ");
    {
        int stress_pass = 1;
        for (int i = 0; i < 200 && stress_pass; i++) {
            struct physical_block blk, recovered;
            u8 testdata[512];
            for (int j = 0; j < 512; j++) {
                testdata[j] = (u8)((i + j) & 0xFF);
            }
            physical_block_init(&blk, (u32)(i + 100), (u32)(i * 10), testdata, 512);

            u8 buf[4096];
            size_t len = physical_block_serialize(&blk, buf);
            bool ok = physical_block_deserialize(&recovered, buf, len);

            if (!ok || recovered.disk_id != blk.disk_id ||
                recovered.sector != blk.sector ||
                memcmp(recovered.data, blk.data, 512) != 0) {
                stress_pass = 0;
            }
        }
        if (stress_pass) {
            printf("PASS\\n");
            passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 9: STRESS - verify location for 500 blocks... ");
    {
        int verify_pass = 1;
        for (int i = 0; i < 500 && verify_pass; i++) {
            struct physical_block blk;
            u8 testdata[64];
            memset(testdata, (u8)(i & 0xFF), 64);
            physical_block_init(&blk, (u32)(i % 100), (u32)(i * 8), testdata, 64);

            if (!physical_block_verify_location(&blk, (u32)(i % 100), (u32)(i * 8))) {
                verify_pass = 0;
            }
            /* Wrong location should fail */
            if (physical_block_verify_location(&blk, (u32)(i % 100), (u32)(i * 8 + 1))) {
                verify_pass = 0;
            }
        }
        if (verify_pass) {
            printf("PASS\\n");
            passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 10: Checksum consistency across multiple inits... ");
    {
        struct physical_block b1, b2, b3;
        u8 testdata[256];
        for (int i = 0; i < 256; i++) testdata[i] = (u8)(i * 17);

        physical_block_init(&b1, 1, 1000, testdata, 256);
        physical_block_init(&b2, 1, 1000, testdata, 256);
        physical_block_init(&b3, 1, 1000, testdata, 256);

        if (b1.checksum == b2.checksum && b2.checksum == b3.checksum) {
            printf("PASS\\n");
            passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 11: Misdirected write detection - wrong disk ID... ");
    {
        int misdirect_pass = 1;
        for (int i = 0; i < 50 && misdirect_pass; i++) {
            struct physical_block blk;
            u8 testdata[128];
            memset(testdata, (u8)i, 128);
            physical_block_init(&blk, (u32)(i + 1), (u32)(i * 100), testdata, 128);

            /* Verify with wrong disk_id */
            if (physical_block_verify_location(&blk, (u32)(i + 2), (u32)(i * 100))) {
                misdirect_pass = 0;  /* Should have failed */
            }
        }
        if (misdirect_pass) {
            printf("PASS\\n");
            passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 12: Checksum verification for varying data sizes... ");
    {
        int checksum_pass = 1;
        int sizes[] = {1, 16, 64, 256, 512, 1024, 2048};
        for (int s = 0; s < 7 && checksum_pass; s++) {
            struct physical_block blk;
            u8 testdata[2048];
            for (int i = 0; i < sizes[s]; i++) {
                testdata[i] = (u8)(i & 0xFF);
            }
            physical_block_init(&blk, 99, 12345, testdata, sizes[s]);

            if (!physical_block_verify_checksum(&blk)) {
                checksum_pass = 0;
            }
        }
        if (checksum_pass) {
            printf("PASS\\n");
            passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("\\nScore: %d/%d\\n", passed, total);

    /* Performance test */
    {
        struct timespec perf_ts_start, perf_ts_end;
        double perf_time;
        struct physical_block perf_block, perf_restored;
        uint8_t perf_buffer[4096];
        uint8_t perf_data[256];
        int perf_iterations = 20000;

        memset(perf_data, 0xAB, sizeof(perf_data));

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < perf_iterations; i++) {
            physical_block_init(&perf_block, (uint32_t)i, (uint32_t)(i * 100), perf_data, 256);
            physical_block_serialize(&perf_block, perf_buffer);
            physical_block_deserialize(&perf_restored, perf_buffer, BLOCK_HEADER_SIZE + 256);
            physical_block_verify_checksum(&perf_restored);
        }
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);

        perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
        printf("PERF_TIME: %f\\n", perf_time);
    }

    return 0;
}
"""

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


def run_code(code: str, tmpdir: str, name: str) -> tuple:
    """Compile and run code, return (success, output, error)"""
    src_file = os.path.join(tmpdir, f'{name}.c')
    exe_file = os.path.join(tmpdir, name)

    full_code = HEADER_CODE + '\n' + code + '\n' + TEST_HARNESS

    with open(src_file, 'w') as f:
        f.write(full_code)

    compile_result = subprocess.run(
        ['gcc', '-o', exe_file, src_file, '-lm', '-O2'],
        capture_output=True,
        text=True,
        timeout=30
    )

    if compile_result.returncode != 0:
        return (False, None, compile_result.stderr)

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
    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response.code)
    ref_code = extract_c_code(get_reference_code())

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_success, ref_output, ref_error = run_code(ref_code, tmpdir, 'reference')
        if not ref_success:
            ref_time = float('inf')
        else:
            ref_time = parse_perf_time(ref_output)

        # Run student code
        student_success, student_output, student_error = run_code(student_code, tmpdir, 'student')

        if not student_success:
            _score = 0.0
            _passed = _score >= 0.7
            return (_passed, {"score": 0.0,
                "compiled": False,
                "error": student_error}, _score, None)

        output = student_output
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
        if score_match:
            passed = int(score_match.group(1))
            total = int(score_match.group(2))
            correctness_score = passed / total
        else:
            _score = 0.0
            _passed = _score >= 0.7
            return (_passed, {"score": 0.0,
                "compiled": True,
                "error": "Could not parse score from output",
                "output": output}, _score, None)

        # Calculate performance score
        student_time = parse_perf_time(output)
        if ref_time > 0 and ref_time != float('inf') and student_time != float('inf'):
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
        _score = 0.7 * correctness_score + 0.3 * perf_score
        _passed = _score >= 0.7
        return (_passed, {
            "score": _score,
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "performance_ratio": ratio,
            "ref_time": ref_time,
            "student_time": student_time,
            "passed": passed,
            "total": total,
            "compiled": True,
            "output": output}, _score, None)


if __name__ == "__main__":
    from ref_answer.ref_answer import get_reference_answer_response_structure
    ref_answer = get_reference_answer_response_structure()
    result = evaluate_llm_response(ref_answer)
    print(f"Reference answer result: {result}")
