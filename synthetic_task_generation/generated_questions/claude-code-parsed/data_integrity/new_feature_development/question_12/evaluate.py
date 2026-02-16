#!/usr/bin/env python3
"""
Evaluation script for: Lost Write Detection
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
#include <stdlib.h>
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
struct block_info {
    uint32_t checksum;
    uint32_t version;
};

struct lost_write_detector {
    uint8_t *data_blocks[1024];
    size_t block_sizes[1024];
    struct block_info parent_info[1024];
};

"""

TEST_HARNESS = """
int main() {
    int passed = 0;
    int total = 12;
    struct lost_write_detector det;

    lwd_init(&det);

    /* Test 1: Write block */
    printf("Test 1: Write block... ");
    uint8_t data[] = "test data";
    if (lwd_write_block(&det, 10, data, 9)) {
        printf("PASS\\n");
        passed++;
    } else {
        printf("FAIL\\n");
    }

    /* Test 2: Read and verify */
    printf("Test 2: Read and verify... ");
    uint8_t *read_data;
    size_t read_len;
    if (lwd_read_and_verify(&det, 10, &read_data, &read_len) && read_len == 9) {
        printf("PASS\\n");
        passed++;
    } else {
        printf("FAIL\\n");
    }

    /* Test 3: Simulate and detect lost write */
    printf("Test 3: Simulate and detect lost write... ");
    lwd_simulate_lost_write(&det, 10);
    if (lwd_detect_lost_write(&det, 10)) {
        printf("PASS\\n");
        passed++;
    } else {
        printf("FAIL\\n");
    }

    /* Test 4: Verify detects the lost write */
    printf("Test 4: Verify detects the lost write... ");
    if (!lwd_read_and_verify(&det, 10, &read_data, &read_len)) {
        printf("PASS\\n");
        passed++;
    } else {
        printf("FAIL\\n");
    }

    /* Test 5: Edge case - boundary block_id (0) */
    printf("Test 5: Edge case - boundary block_id (0)... ");
    {
        struct lost_write_detector det2;
        lwd_init(&det2);
        uint8_t data5[] = "block zero";
        if (lwd_write_block(&det2, 0, data5, 10)) {
            uint8_t *rd;
            size_t rl;
            if (lwd_read_and_verify(&det2, 0, &rd, &rl) && rl == 10) {
                printf("PASS\\n");
                passed++;
            } else {
                printf("FAIL (verify)\\n");
            }
        } else {
            printf("FAIL (write)\\n");
        }
    }

    /* Test 6: Edge case - overwrite existing block */
    printf("Test 6: Edge case - overwrite existing block... ");
    {
        struct lost_write_detector det3;
        lwd_init(&det3);
        uint8_t data6a[] = "first";
        uint8_t data6b[] = "second";
        lwd_write_block(&det3, 50, data6a, 5);
        lwd_write_block(&det3, 50, data6b, 6);  /* Overwrite */
        uint8_t *rd;
        size_t rl;
        if (lwd_read_and_verify(&det3, 50, &rd, &rl) && rl == 6) {
            printf("PASS\\n");
            passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    /* Test 7: Edge case - read from non-existent block */
    printf("Test 7: Edge case - read from non-existent block... ");
    {
        struct lost_write_detector det4;
        lwd_init(&det4);
        uint8_t *rd;
        size_t rl;
        if (!lwd_read_and_verify(&det4, 100, &rd, &rl)) {
            printf("PASS\\n");
            passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    /* HARDER TESTS */
    printf("Test 8: STRESS - write and verify 200 blocks... ");
    {
        struct lost_write_detector det5;
        lwd_init(&det5);
        int stress_pass = 1;
        for (int i = 0; i < 200 && stress_pass; i++) {
            uint8_t data[64];
            for (int j = 0; j < 64; j++) {
                data[j] = (uint8_t)((i + j) & 0xFF);
            }
            if (!lwd_write_block(&det5, (u32)i, data, 64)) {
                stress_pass = 0;
                break;
            }
            uint8_t *rd;
            size_t rl;
            if (!lwd_read_and_verify(&det5, (u32)i, &rd, &rl) || rl != 64) {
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

    printf("Test 9: STRESS - detect 100 lost writes... ");
    {
        struct lost_write_detector det6;
        lwd_init(&det6);
        int detect_pass = 1;
        for (int i = 0; i < 100 && detect_pass; i++) {
            uint8_t data[32];
            memset(data, (uint8_t)(i + 0x30), 32);
            lwd_write_block(&det6, (u32)(i + 500), data, 32);
            lwd_simulate_lost_write(&det6, (u32)(i + 500));
            if (!lwd_detect_lost_write(&det6, (u32)(i + 500))) {
                detect_pass = 0;
            }
        }
        if (detect_pass) {
            printf("PASS\\n");
            passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 10: Version tracking across multiple writes... ");
    {
        struct lost_write_detector det7;
        lwd_init(&det7);
        uint8_t data1[] = "version 1";
        uint8_t data2[] = "version 2";
        uint8_t data3[] = "version 3";
        lwd_write_block(&det7, 42, data1, 9);
        lwd_write_block(&det7, 42, data2, 9);
        lwd_write_block(&det7, 42, data3, 9);
        uint8_t *rd;
        size_t rl;
        if (lwd_read_and_verify(&det7, 42, &rd, &rl) && rl == 9 &&
            memcmp(rd, "version 3", 9) == 0) {
            printf("PASS\\n");
            passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 11: Checksum correctness after data update... ");
    {
        struct lost_write_detector det8;
        lwd_init(&det8);
        uint8_t data1[] = "initial data block";
        uint8_t data2[] = "updated data block";
        lwd_write_block(&det8, 99, data1, 18);
        lwd_write_block(&det8, 99, data2, 18);
        uint8_t *rd;
        size_t rl;
        /* Verify should pass with new data */
        if (lwd_read_and_verify(&det8, 99, &rd, &rl) && rl == 18 &&
            memcmp(rd, "updated data block", 18) == 0) {
            printf("PASS\\n");
            passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 12: Lost write detection accuracy... ");
    {
        struct lost_write_detector det9;
        lwd_init(&det9);
        /* Write 10 blocks, simulate lost write on 5 of them */
        for (int i = 0; i < 10; i++) {
            uint8_t data[16];
            memset(data, (uint8_t)(i + 0x40), 16);
            lwd_write_block(&det9, (u32)(i + 700), data, 16);
            if (i % 2 == 0) {
                lwd_simulate_lost_write(&det9, (u32)(i + 700));
            }
        }

        int lost_count = 0, valid_count = 0;
        for (int i = 0; i < 10; i++) {
            if (lwd_detect_lost_write(&det9, (u32)(i + 700))) {
                lost_count++;
            } else {
                uint8_t *rd;
                size_t rl;
                if (lwd_read_and_verify(&det9, (u32)(i + 700), &rd, &rl)) {
                    valid_count++;
                }
            }
        }
        /* Should have 5 lost writes and 5 valid reads */
        if (lost_count == 5 && valid_count == 5) {
            printf("PASS\\n");
            passed++;
        } else {
            printf("FAIL (lost=%d, valid=%d)\\n", lost_count, valid_count);
        }
    }

    printf("\\nScore: %d/%d\\n", passed, total);

    /* Performance test */
    {
        struct timespec perf_ts_start, perf_ts_end;
        double perf_time;
        struct lost_write_detector perf_det;
        uint8_t perf_data[256];
        uint8_t *perf_read_data;
        size_t perf_read_len;
        int perf_iterations = 10000;

        lwd_init(&perf_det);
        memset(perf_data, 0x55, sizeof(perf_data));

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < perf_iterations; i++) {
            perf_data[i % 256] = (uint8_t)i;
            lwd_write_block(&perf_det, i % 100, perf_data, 256);
            lwd_read_and_verify(&perf_det, i % 100, &perf_read_data, &perf_read_len);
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
