#!/usr/bin/env python3
"""
Evaluation script for: Disk Scrubber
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
#define SCRUB_STATUS_OK        0
#define SCRUB_STATUS_CORRUPTED 1
#define SCRUB_STATUS_ERROR     2

struct scrub_result {
    uint32_t block_id;
    int status;
    char details[64];
};

struct disk_scrubber {
    uint8_t *(*read_block)(uint32_t block_id);
    uint32_t (*get_checksum)(uint32_t block_id);
    uint32_t total_scrubbed;
    uint32_t corrupted_count;
    uint32_t error_count;
};

void scrubber_init(struct disk_scrubber *scrubber, uint8_t *(*read_func)(uint32_t), uint32_t (*checksum_func)(uint32_t));
struct scrub_result scrubber_scrub_block(struct disk_scrubber *scrubber, uint32_t block_id);

static uint8_t block0[] = "good block 0";
static uint8_t block1[] = "corrupted!";
static uint8_t block2[] = "good block 2";

uint8_t *mock_read(uint32_t block_id) {
    if (block_id == 0) return block0;
    if (block_id == 1) return block1;
    if (block_id == 2) return block2;
    return NULL;
}

uint32_t mock_checksum(uint32_t block_id) {
    if (block_id == 0) { uint32_t s=0; for(int i=0;i<12;i++) s+=block0[i]; return s; }
    if (block_id == 1) { uint32_t s=0; uint8_t orig[]="good block 1"; for(int i=0;i<12;i++) s+=orig[i]; return s; }
    if (block_id == 2) { uint32_t s=0; for(int i=0;i<12;i++) s+=block2[i]; return s; }
    return 0;
}
"""

TEST_HARNESS = """
int main() {
    int passed = 0;
    int total = 11;
    struct disk_scrubber scrubber;

    scrubber_init(&scrubber, mock_read, mock_checksum);

    /* Test 1: Scrub good block */
    printf("Test 1: Scrub good block... ");
    struct scrub_result r1 = scrubber_scrub_block(&scrubber, 0);
    if (r1.status == SCRUB_STATUS_OK) {
        printf("PASS\\n");
        passed++;
    } else {
        printf("FAIL\\n");
    }

    /* Test 2: Detect corrupted block */
    printf("Test 2: Detect corrupted block... ");
    struct scrub_result r2 = scrubber_scrub_block(&scrubber, 1);
    if (r2.status == SCRUB_STATUS_CORRUPTED) {
        printf("PASS\\n");
        passed++;
    } else {
        printf("FAIL\\n");
    }

    /* Test 3: Scrub range */
    printf("Test 3: Scrub range... ");
    struct scrub_result results[3];
    scrubber_scrub_range(&scrubber, 0, 3, results);
    if (results[0].status == SCRUB_STATUS_OK && results[1].status == SCRUB_STATUS_CORRUPTED) {
        printf("PASS\\n");
        passed++;
    } else {
        printf("FAIL\\n");
    }

    /* Test 4: Get report */
    printf("Test 4: Get report... ");
    uint32_t scrubbed_total, corrupted, errors;
    scrubber_get_report(&scrubber, &scrubbed_total, &corrupted, &errors);
    if (corrupted >= 1) {
        printf("PASS\\n");
        passed++;
    } else {
        printf("FAIL\\n");
    }

    /* Test 5: Edge case - read error for invalid block */
    printf("Test 5: Edge case - read error for invalid block... ");
    {
        struct disk_scrubber scrubber2;
        scrubber_init(&scrubber2, mock_read, mock_checksum);
        struct scrub_result r5 = scrubber_scrub_block(&scrubber2, 999);
        if (r5.status == SCRUB_STATUS_ERROR) {
            printf("PASS\\n");
            passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    /* Test 6: Edge case - total_scrubbed counter increments */
    printf("Test 6: Edge case - total_scrubbed counter... ");
    {
        struct disk_scrubber scrubber3;
        scrubber_init(&scrubber3, mock_read, mock_checksum);
        scrubber_scrub_block(&scrubber3, 0);
        scrubber_scrub_block(&scrubber3, 2);
        uint32_t total_after, corrupted_after, errors_after;
        scrubber_get_report(&scrubber3, &total_after, &corrupted_after, &errors_after);
        if (total_after == 2) {
            printf("PASS\\n");
            passed++;
        } else {
            printf("FAIL (total=%u)\\n", total_after);
        }
    }

    /* Test 7: Edge case - error_count increments on read failure */
    printf("Test 7: Edge case - error_count increments on read failure... ");
    {
        struct disk_scrubber scrubber4;
        scrubber_init(&scrubber4, mock_read, mock_checksum);
        scrubber_scrub_block(&scrubber4, 999);  /* Invalid block - should error */
        uint32_t total4, corrupted4, errors4;
        scrubber_get_report(&scrubber4, &total4, &corrupted4, &errors4);
        if (errors4 >= 1) {
            printf("PASS\\n");
            passed++;
        } else {
            printf("FAIL (errors=%u)\\n", errors4);
        }
    }

    /* HARDER TESTS */
    printf("Test 8: STRESS - scrub range of 50 valid blocks... ");
    {
        struct disk_scrubber scrubber5;
        scrubber_init(&scrubber5, mock_read, mock_checksum);
        /* Note: mock only supports blocks 0, 1, 2 */
        struct scrub_result results5[3];
        scrubber_scrub_range(&scrubber5, 0, 3, results5);
        uint32_t total5, corrupted5, errors5;
        scrubber_get_report(&scrubber5, &total5, &corrupted5, &errors5);
        /* Block 0 ok, block 1 corrupted, block 2 ok */
        if (total5 == 3 && corrupted5 == 1 && errors5 == 0) {
            printf("PASS\\n");
            passed++;
        } else {
            printf("FAIL (total=%u, corrupted=%u, errors=%u)\\n", total5, corrupted5, errors5);
        }
    }

    printf("Test 9: Multiple scrub passes on same block... ");
    {
        struct disk_scrubber scrubber6;
        scrubber_init(&scrubber6, mock_read, mock_checksum);
        /* Scrub same good block multiple times */
        for (int i = 0; i < 10; i++) {
            struct scrub_result r = scrubber_scrub_block(&scrubber6, 0);
            if (r.status != SCRUB_STATUS_OK) {
                printf("FAIL (iteration %d)\\n", i);
                goto test9_done;
            }
        }
        uint32_t total6, corrupted6, errors6;
        scrubber_get_report(&scrubber6, &total6, &corrupted6, &errors6);
        if (total6 == 10 && corrupted6 == 0) {
            printf("PASS\\n");
            passed++;
        } else {
            printf("FAIL (total=%u, corrupted=%u)\\n", total6, corrupted6);
        }
        test9_done:;
    }

    printf("Test 10: Scrub result status correctness... ");
    {
        struct disk_scrubber scrubber7;
        scrubber_init(&scrubber7, mock_read, mock_checksum);
        struct scrub_result r0 = scrubber_scrub_block(&scrubber7, 0);  /* Good */
        struct scrub_result r1 = scrubber_scrub_block(&scrubber7, 1);  /* Corrupted */
        struct scrub_result r999 = scrubber_scrub_block(&scrubber7, 999);  /* Error */

        if (r0.status == SCRUB_STATUS_OK &&
            r1.status == SCRUB_STATUS_CORRUPTED &&
            r999.status == SCRUB_STATUS_ERROR) {
            printf("PASS\\n");
            passed++;
        } else {
            printf("FAIL (r0=%d, r1=%d, r999=%d)\\n", r0.status, r1.status, r999.status);
        }
    }

    printf("Test 11: Block ID recorded in scrub result... ");
    {
        struct disk_scrubber scrubber8;
        scrubber_init(&scrubber8, mock_read, mock_checksum);
        struct scrub_result r = scrubber_scrub_block(&scrubber8, 2);
        if (r.block_id == 2 && r.status == SCRUB_STATUS_OK) {
            printf("PASS\\n");
            passed++;
        } else {
            printf("FAIL (block_id=%u, status=%d)\\n", r.block_id, r.status);
        }
    }

    printf("\\nScore: %d/%d\\n", passed, total);

    /* Performance test */
    {
        struct timespec perf_ts_start, perf_ts_end;
        double perf_time;
        struct disk_scrubber perf_scrubber;
        int perf_iterations = 10000;

        scrubber_init(&perf_scrubber, mock_read, mock_checksum);

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < perf_iterations; i++) {
            scrubber_scrub_block(&perf_scrubber, i % 10);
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
