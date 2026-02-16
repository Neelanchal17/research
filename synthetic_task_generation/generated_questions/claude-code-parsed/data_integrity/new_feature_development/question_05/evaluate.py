#!/usr/bin/env python3
"""
Evaluation script for: Block Integrity Checker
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
typedef uint32_t (*checksum_func_t)(const uint8_t *data, size_t len);

struct block_integrity_checker {
    checksum_func_t checksum_func;
};


uint32_t simple_checksum(const uint8_t *data, size_t len) {
    uint32_t sum = 0;
    for (size_t i = 0; i < len; i++) {
        sum += data[i];
    }
    return sum;
}
"""

TEST_HARNESS = """
int main() {
    int passed = 0;
    int total = 11;
    struct block_integrity_checker checker;

    checker_init(&checker, simple_checksum);

    /* Test 1: Store and get checksum */
    printf("Test 1: Store and get checksum... ");
    uint8_t data1[] = "Hello World";
    uint32_t cs = checker_store_block(&checker, data1, 11);
    if (cs == simple_checksum(data1, 11)) {
        printf("PASS\\n");
        passed++;
    } else {
        printf("FAIL\\n");
    }

    /* Test 2: Verify valid block */
    printf("Test 2: Verify valid block... ");
    if (checker_verify_block(&checker, data1, 11, cs)) {
        printf("PASS\\n");
        passed++;
    } else {
        printf("FAIL\\n");
    }

    /* Test 3: Detect corruption */
    printf("Test 3: Detect corruption... ");
    uint8_t corrupted[] = "Hello Warld";
    if (!checker_verify_block(&checker, corrupted, 11, cs)) {
        printf("PASS\\n");
        passed++;
    } else {
        printf("FAIL\\n");
    }

    /* Test 4: Detect corruption with details */
    printf("Test 4: Detect corruption with details... ");
    bool is_valid;
    checker_detect_corruption(&checker, corrupted, 11, cs, &is_valid);
    if (!is_valid) {
        printf("PASS\\n");
        passed++;
    } else {
        printf("FAIL\\n");
    }

    /* Test 5: Edge case - single byte change detection */
    printf("Test 5: Edge case - single byte change detection... ");
    {
        uint8_t original[] = {0x00, 0x00, 0x00, 0x00};
        uint8_t modified[] = {0x01, 0x00, 0x00, 0x00};  /* Single bit flip */
        uint32_t orig_cs = checker_store_block(&checker, original, 4);
        if (!checker_verify_block(&checker, modified, 4, orig_cs)) {
            printf("PASS\\n");
            passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    /* Test 6: Edge case - empty data handling */
    printf("Test 6: Edge case - zero-length data... ");
    {
        uint8_t empty[] = {0};
        uint32_t empty_cs = checker_store_block(&checker, empty, 0);
        if (checker_verify_block(&checker, empty, 0, empty_cs)) {
            printf("PASS\\n");
            passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    /* Test 7: Edge case - detect_corruption returns computed checksum */
    printf("Test 7: Edge case - detect_corruption returns computed checksum... ");
    {
        uint8_t testdata[] = "testdata";
        uint32_t stored_cs = checker_store_block(&checker, testdata, 8);
        bool valid_flag;
        uint32_t returned_cs = checker_detect_corruption(&checker, testdata, 8, stored_cs, &valid_flag);
        if (valid_flag && returned_cs == stored_cs) {
            printf("PASS\\n");
            passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    /* HARDER TESTS */
    printf("Test 8: STRESS - verify 500 blocks with unique data... ");
    {
        int stress_pass = 1;
        for (int i = 0; i < 500 && stress_pass; i++) {
            uint8_t data[256];
            for (int j = 0; j < 256; j++) {
                data[j] = (uint8_t)((i + j) & 0xFF);
            }
            uint32_t cs = checker_store_block(&checker, data, 256);
            if (!checker_verify_block(&checker, data, 256, cs)) {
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
                data[j] = (uint8_t)((i * 7 + j) & 0xFF);
            }
            uint32_t cs = checker_store_block(&checker, data, 128);
            data[i % 128] ^= 0xFF;  /* Corrupt */
            if (checker_verify_block(&checker, data, 128, cs)) {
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

    printf("Test 10: Checksum determinism - same input same output... ");
    {
        uint8_t data[64];
        for (int i = 0; i < 64; i++) data[i] = (uint8_t)(i * 3);
        uint32_t cs1 = checker_store_block(&checker, data, 64);
        uint32_t cs2 = checker_store_block(&checker, data, 64);
        uint32_t cs3 = checker_store_block(&checker, data, 64);
        if (cs1 == cs2 && cs2 == cs3) {
            printf("PASS\\n");
            passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 11: Large block (4KB) integrity... ");
    {
        uint8_t largedata[4096];
        for (int i = 0; i < 4096; i++) {
            largedata[i] = (uint8_t)((i * 17 + 31) & 0xFF);
        }
        uint32_t cs = checker_store_block(&checker, largedata, 4096);
        if (checker_verify_block(&checker, largedata, 4096, cs)) {
            /* Now corrupt and verify detection */
            largedata[2048] ^= 0x01;
            if (!checker_verify_block(&checker, largedata, 4096, cs)) {
                printf("PASS\\n");
                passed++;
            } else {
                printf("FAIL (corruption not detected)\\n");
            }
        } else {
            printf("FAIL (valid block failed)\\n");
        }
    }

    printf("\\nScore: %d/%d\\n", passed, total);

    /* Performance test */
    {
        struct timespec perf_ts_start, perf_ts_end;
        double perf_time;
        struct block_integrity_checker perf_checker;
        uint8_t perf_data[1024];
        int perf_iterations = 50000;

        checker_init(&perf_checker, simple_checksum);
        memset(perf_data, 0x55, sizeof(perf_data));

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < perf_iterations; i++) {
            perf_data[i % 1024] = (uint8_t)i;
            uint32_t cs = checker_store_block(&perf_checker, perf_data, 1024);
            checker_verify_block(&perf_checker, perf_data, 1024, cs);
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
            # ref_time is 0 or very small - both implementations are fast enough
            perf_score = 1.0 if student_time != float('inf') else 0.0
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
