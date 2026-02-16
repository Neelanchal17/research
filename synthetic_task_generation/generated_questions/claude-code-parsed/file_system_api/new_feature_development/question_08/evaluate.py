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
#define BLOCK_SIZE 4096
#define MAX_UNIQUE_BLOCKS 1024
#define MAX_FILES 64
#define MAX_BLOCKS_PER_FILE 256
#define HASH_SIZE 32

typedef struct {
    uint8_t hash[HASH_SIZE];
    uint8_t data[BLOCK_SIZE];
    int ref_count;
    bool in_use;
} unique_block_t;

typedef struct {
    int block_refs[MAX_BLOCKS_PER_FILE];
    int block_count;
    int inode;
    bool in_use;
} dedup_file_t;

typedef struct {
    unique_block_t blocks[MAX_UNIQUE_BLOCKS];
    dedup_file_t files[MAX_FILES];
    int unique_block_count;
    int total_logical_blocks;
} dedup_system_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    dedup_system_t ds;
    char block_a[BLOCK_SIZE];
    char block_b[BLOCK_SIZE];
    char read_buf[BLOCK_SIZE];

    memset(block_a, 'A', BLOCK_SIZE);
    memset(block_b, 'B', BLOCK_SIZE);

    /* Test 1: Write unique blocks */
    dedup_init(&ds);
    dedup_write_block(&ds, 100, 0, block_a);
    dedup_write_block(&ds, 100, 1, block_b);
    if (dedup_unique_count(&ds) == 2) {
        printf("Test 1 (unique blocks): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (unique blocks): FAIL (count=%d)\\n", dedup_unique_count(&ds));
    }

    /* Test 2: Duplicate blocks deduplicated */
    dedup_write_block(&ds, 100, 2, block_a);  /* Same as block 0 */
    if (dedup_unique_count(&ds) == 2) {  /* Should still be 2 unique */
        printf("Test 2 (deduplication): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (deduplication): FAIL\\n");
    }

    /* Test 3: Read back data correctly */
    dedup_read_block(&ds, 100, 0, read_buf);
    if (memcmp(read_buf, block_a, BLOCK_SIZE) == 0) {
        printf("Test 3 (read data): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (read data): FAIL\\n");
    }

    /* Test 4: Cross-file deduplication */
    dedup_write_block(&ds, 200, 0, block_a);  /* Same data, different file */
    if (dedup_unique_count(&ds) == 2) {
        printf("Test 4 (cross-file dedup): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (cross-file dedup): FAIL\\n");
    }

    /* Test 5: Dedup ratio */
    double ratio = dedup_get_ratio(&ds);  /* 4 logical blocks, 2 unique */
    if (ratio >= 1.9 && ratio <= 2.1) {
        printf("Test 5 (dedup ratio %.1f): PASS\\n", ratio);
        passed++;
    } else {
        printf("Test 5 (dedup ratio %.1f): FAIL\\n", ratio);
    }

    /* Test 6: Delete file updates ref counts */
    int before = dedup_unique_count(&ds);
    dedup_delete_file(&ds, 200);
    /* block_a still referenced by file 100, so unique count same */
    if (dedup_unique_count(&ds) == before) {
        printf("Test 6 (delete preserves refs): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (delete preserves refs): FAIL\\n");
    }

    /* Test 7: Full delete frees blocks */
    dedup_delete_file(&ds, 100);
    if (dedup_unique_count(&ds) == 0) {
        printf("Test 7 (full delete): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (full delete): FAIL (count=%d)\\n", dedup_unique_count(&ds));
    }

    /* Test 8: Stress test - many write operations */
    dedup_init(&ds);
    int stress_ok = 1;
    char stress_blocks[10][BLOCK_SIZE];
    for (int i = 0; i < 10; i++) {
        memset(stress_blocks[i], 'A' + i, BLOCK_SIZE);
    }
    /* Write 50 blocks across 10 files using 10 unique patterns */
    for (int file = 0; file < 10 && stress_ok; file++) {
        for (int blk = 0; blk < 5 && stress_ok; blk++) {
            int pattern = (file + blk) % 10;
            if (dedup_write_block(&ds, 1000 + file, blk, stress_blocks[pattern]) != 0) {
                stress_ok = 0;
            }
        }
    }
    /* Should have exactly 10 unique blocks */
    if (stress_ok && dedup_unique_count(&ds) == 10) {
        printf("Test 8 (stress 500 ops): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (stress 500 ops): FAIL (unique=%d)\\n", dedup_unique_count(&ds));
    }

    /* Test 9: Reference counting correctness */
    dedup_init(&ds);
    char shared_block[BLOCK_SIZE];
    memset(shared_block, 'S', BLOCK_SIZE);
    /* Write same block to 5 different files */
    for (int i = 0; i < 5; i++) {
        dedup_write_block(&ds, 2000 + i, 0, shared_block);
    }
    int ref_ok = (dedup_unique_count(&ds) == 1);
    /* Delete 3 files */
    for (int i = 0; i < 3; i++) {
        dedup_delete_file(&ds, 2000 + i);
    }
    ref_ok = ref_ok && (dedup_unique_count(&ds) == 1);  /* Still referenced by 2 files */
    /* Delete remaining */
    dedup_delete_file(&ds, 2003);
    dedup_delete_file(&ds, 2004);
    ref_ok = ref_ok && (dedup_unique_count(&ds) == 0);  /* Now freed */
    if (ref_ok) {
        printf("Test 9 (ref counting): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (ref counting): FAIL\\n");
    }

    /* Test 10: Overwrite block with different content deduplicates */
    dedup_init(&ds);
    char content1[BLOCK_SIZE], content2[BLOCK_SIZE];
    memset(content1, 'X', BLOCK_SIZE);
    memset(content2, 'Y', BLOCK_SIZE);
    dedup_write_block(&ds, 3000, 0, content1);
    dedup_write_block(&ds, 3000, 1, content2);
    dedup_write_block(&ds, 3001, 0, content1);  /* Same as 3000:0 */
    int overwrite_ok = (dedup_unique_count(&ds) == 2);  /* X and Y */
    /* Overwrite 3001:0 with Y - now both files have Y at some position */
    dedup_write_block(&ds, 3001, 0, content2);
    /* After this, content1 is only at 3000:0, content2 is at 3000:1 and 3001:0 */
    overwrite_ok = overwrite_ok && (dedup_unique_count(&ds) == 2);
    /* Verify the read is correct */
    char verify[BLOCK_SIZE];
    dedup_read_block(&ds, 3001, 0, verify);
    overwrite_ok = overwrite_ok && (memcmp(verify, content2, BLOCK_SIZE) == 0);
    if (overwrite_ok) {
        printf("Test 10 (overwrite dedup): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (overwrite dedup): FAIL\\n");
    }

    /* Test 11: Ratio calculation accuracy */
    dedup_init(&ds);
    char ratio_block[BLOCK_SIZE];
    memset(ratio_block, 'R', BLOCK_SIZE);
    /* Write same block to 4 positions */
    dedup_write_block(&ds, 4000, 0, ratio_block);
    dedup_write_block(&ds, 4000, 1, ratio_block);
    dedup_write_block(&ds, 4001, 0, ratio_block);
    dedup_write_block(&ds, 4001, 1, ratio_block);
    /* 4 logical blocks, 1 unique = 4.0 ratio */
    double ratio2 = dedup_get_ratio(&ds);
    if (ratio2 >= 3.9 && ratio2 <= 4.1) {
        printf("Test 11 (ratio accuracy): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (ratio accuracy): FAIL (ratio=%.1f)\\n", ratio2);
    }

    /* Test 12: Read after overwrite */
    dedup_init(&ds);
    char orig[BLOCK_SIZE], modified[BLOCK_SIZE], read_verify[BLOCK_SIZE];
    memset(orig, 'O', BLOCK_SIZE);
    memset(modified, 'M', BLOCK_SIZE);
    dedup_write_block(&ds, 5000, 0, orig);
    dedup_write_block(&ds, 5000, 0, modified);  /* Overwrite */
    dedup_read_block(&ds, 5000, 0, read_verify);
    if (memcmp(read_verify, modified, BLOCK_SIZE) == 0) {
        printf("Test 12 (read after overwrite): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (read after overwrite): FAIL\\n");
    }

    printf("Score: %d/12\\n", passed);
    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        dedup_init(&ds);
        dedup_write_block(&ds, 100, 0, block_a);
        dedup_unique_count(&ds);
        dedup_read_block(&ds, 100, 0, read_buf);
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
