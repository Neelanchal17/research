#!/usr/bin/env python3
"""
Evaluation script for: CRC-32 Implementation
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
#define CRC32_POLYNOMIAL 0xEDB88320

struct crc32_context {
    uint32_t table[256];
};

"""

TEST_HARNESS = """
int main() {
    int passed = 0;
    int total = 12;
    struct crc32_context ctx;

    crc32_init(&ctx);

    /* Test 1: Standard test vector "123456789" */
    printf("Test 1: Standard test vector 123456789... ");
    uint8_t data1[] = "123456789";
    uint32_t crc1 = crc32_compute(&ctx, data1, 9);
    if (crc1 == 0xCBF43926) {
        printf("PASS\\n");
        passed++;
    } else {
        printf("FAIL (got 0x%08X)\\n", crc1);
    }

    /* Test 2: Empty data */
    printf("Test 2: Empty data... ");
    uint32_t crc2 = crc32_compute(&ctx, NULL, 0);
    if (crc2 == 0x00000000) {
        printf("PASS\\n");
        passed++;
    } else {
        printf("FAIL\\n");
    }

    /* Test 3: Verify correct CRC */
    printf("Test 3: Verify correct CRC... ");
    if (crc32_verify(&ctx, data1, 9, 0xCBF43926)) {
        printf("PASS\\n");
        passed++;
    } else {
        printf("FAIL\\n");
    }

    /* Test 4: Verify incorrect CRC */
    printf("Test 4: Verify incorrect CRC... ");
    if (!crc32_verify(&ctx, data1, 9, 0xDEADBEEF)) {
        printf("PASS\\n");
        passed++;
    } else {
        printf("FAIL\\n");
    }

    /* Test 5: Edge case - single byte data */
    printf("Test 5: Edge case - single byte data... ");
    {
        uint8_t single_byte[] = {0x41};  /* 'A' */
        uint32_t crc_single = crc32_compute(&ctx, single_byte, 1);
        /* CRC-32 of single 'A' is 0xD3D99E8B */
        if (crc32_verify(&ctx, single_byte, 1, crc_single)) {
            printf("PASS\\n");
            passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    /* Test 6: Edge case - different data produces different CRC */
    printf("Test 6: Edge case - different data produces different CRC... ");
    {
        uint8_t data_a[] = "AAAA";
        uint8_t data_b[] = "BBBB";
        uint32_t crc_a = crc32_compute(&ctx, data_a, 4);
        uint32_t crc_b = crc32_compute(&ctx, data_b, 4);
        if (crc_a != crc_b) {
            printf("PASS\\n");
            passed++;
        } else {
            printf("FAIL (CRC-A: 0x%08X, CRC-B: 0x%08X)\\n", crc_a, crc_b);
        }
    }

    /* Test 7: Edge case - CRC table properly initialized */
    printf("Test 7: Edge case - CRC table consistency... ");
    {
        /* Recompute the same data multiple times should give same result */
        uint8_t test_data[] = "test data";
        uint32_t crc_first = crc32_compute(&ctx, test_data, 9);
        uint32_t crc_second = crc32_compute(&ctx, test_data, 9);
        if (crc_first == crc_second && crc_first != 0) {
            printf("PASS\\n");
            passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    /* HARDER TESTS */
    printf("Test 8: STRESS - compute CRC for 1000 unique blocks... ");
    {
        int stress_pass = 1;
        for (int i = 0; i < 1000 && stress_pass; i++) {
            uint8_t data[256];
            for (int j = 0; j < 256; j++) {
                data[j] = (uint8_t)((i + j * 7) & 0xFF);
            }
            uint32_t crc = crc32_compute(&ctx, data, 256);
            if (!crc32_verify(&ctx, data, 256, crc)) {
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

    printf("Test 9: STRESS - detect 500 corrupted blocks... ");
    {
        int detect_pass = 1;
        for (int i = 0; i < 500 && detect_pass; i++) {
            uint8_t data[128];
            for (int j = 0; j < 128; j++) {
                data[j] = (uint8_t)((i * 3 + j) & 0xFF);
            }
            uint32_t crc = crc32_compute(&ctx, data, 128);
            data[i % 128] ^= 0xFF;  /* Corrupt */
            if (crc32_verify(&ctx, data, 128, crc)) {
                detect_pass = 0;  /* Should have failed */
            }
        }
        if (detect_pass) {
            printf("PASS\\n");
            passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 10: Large block CRC (4KB)... ");
    {
        uint8_t large_data[4096];
        for (int i = 0; i < 4096; i++) {
            large_data[i] = (uint8_t)((i * 17 + 31) & 0xFF);
        }
        uint32_t crc = crc32_compute(&ctx, large_data, 4096);
        if (crc32_verify(&ctx, large_data, 4096, crc)) {
            /* Now corrupt and verify detection */
            large_data[2048] ^= 0x01;
            if (!crc32_verify(&ctx, large_data, 4096, crc)) {
                printf("PASS\\n");
                passed++;
            } else {
                printf("FAIL (corruption not detected)\\n");
            }
        } else {
            printf("FAIL (valid block failed)\\n");
        }
    }

    printf("Test 11: CRC determinism across multiple contexts... ");
    {
        struct crc32_context ctx2;
        crc32_init(&ctx2);
        uint8_t data[] = "determinism test data";
        uint32_t crc1 = crc32_compute(&ctx, data, sizeof(data) - 1);
        uint32_t crc2 = crc32_compute(&ctx2, data, sizeof(data) - 1);
        if (crc1 == crc2) {
            printf("PASS\\n");
            passed++;
        } else {
            printf("FAIL (crc1=0x%08X, crc2=0x%08X)\\n", crc1, crc2);
        }
    }

    printf("Test 12: Single bit flip always detected... ");
    {
        int bit_flip_pass = 1;
        uint8_t data[64];
        for (int i = 0; i < 64; i++) data[i] = (uint8_t)i;
        uint32_t original_crc = crc32_compute(&ctx, data, 64);

        /* Test flipping each bit in first 16 bytes */
        for (int byte = 0; byte < 16 && bit_flip_pass; byte++) {
            for (int bit = 0; bit < 8 && bit_flip_pass; bit++) {
                uint8_t copy[64];
                memcpy(copy, data, 64);
                copy[byte] ^= (1 << bit);
                if (crc32_verify(&ctx, copy, 64, original_crc)) {
                    bit_flip_pass = 0;
                }
            }
        }
        if (bit_flip_pass) {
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
        struct crc32_context perf_ctx;
        uint8_t perf_data[1024];
        int perf_iterations = 50000;
        volatile uint32_t perf_result = 0;

        crc32_init(&perf_ctx);
        memset(perf_data, 0x55, sizeof(perf_data));

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < perf_iterations; i++) {
            perf_data[i % 1024] = (uint8_t)i;
            perf_result += crc32_compute(&perf_ctx, perf_data, 1024);
        }
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);

        perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
        printf("PERF_TIME: %f\\n", perf_time);
        (void)perf_result;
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
