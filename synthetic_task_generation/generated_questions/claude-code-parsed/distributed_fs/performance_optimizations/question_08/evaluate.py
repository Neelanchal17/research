#!/usr/bin/env python3
"""
Evaluation script for Optimize File Handle Validation with Hash Table.
Compiles and runs student code with test harness.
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
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <stdbool.h>
#include <time.h>

typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;

#define MAX_FILES 2048
#define MAX_FILENAME 256
#define DEFAULT_HASH_SIZE 1024

typedef struct {
    uint32_t inode;
    uint32_t generation;
    char name[MAX_FILENAME];
    int size;
    bool in_use;
} file_entry_t;

typedef struct {
    int validation_count;
    double total_validation_time_ms;
    double avg_validation_time_ms;
} validation_stats_t;

typedef struct {
    int hash_table_size;
    int validation_count;
    double validation_time_ms;
    uint32_t next_inode;
    file_entry_t files[MAX_FILES];  /* Hash table with linear probing */
} file_handle_validator_t;

/* Helper function to get current time in milliseconds */
static inline double get_time_ms(void) {
    struct timespec ts;
    clock_gettime(CLOCK_REALTIME, &ts);
    return ts.tv_sec * 1000.0 + ts.tv_nsec / 1e6;
}

"""

TEST_HARNESS = """

int main() {
    int passed = 0;
    file_handle_validator_t validator;
    file_entry_t entry;
    uint32_t inode, generation;
    validation_stats_t stats;

    /* Test 1: Basic validation functionality */
    validator_init(&validator, DEFAULT_HASH_SIZE);
    if (create_file(&validator, "test.txt", 100, &inode, &generation) == 0) {
        if (validate_handle(&validator, inode, generation, &entry) == 0 &&
            strcmp(entry.name, "test.txt") == 0 && entry.size == 100) {
            printf("Test 1 (Basic validation): PASS\\n");
            passed++;
        } else {
            printf("Test 1 (Basic validation): FAIL - Could not validate handle\\n");
        }
    } else {
        printf("Test 1 (Basic validation): FAIL - Could not create file\\n");
    }

    /* Test 2: Generation check works - old generation should be rejected */
    file_handle_validator_t validator2;
    validator_init(&validator2, DEFAULT_HASH_SIZE);
    uint32_t inode2, gen2;
    create_file(&validator2, "gen.txt", 50, &inode2, &gen2);
    delete_file(&validator2, inode2, gen2);  /* Increments generation */
    if (validate_handle(&validator2, inode2, gen2, &entry) < 0) {
        printf("Test 2 (Generation check): PASS - Old generation rejected\\n");
        passed++;
    } else {
        printf("Test 2 (Generation check): FAIL - Old generation accepted\\n");
    }

    /* Test 3: Invalid handle returns -1 */
    file_handle_validator_t validator3;
    validator_init(&validator3, DEFAULT_HASH_SIZE);
    if (validate_handle(&validator3, 99999, 1, &entry) < 0) {
        printf("Test 3 (Invalid handle): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (Invalid handle): FAIL - Invalid handle not rejected\\n");
    }

    /* Test 4: Performance with many files - O(1) lookup */
    file_handle_validator_t validator4;
    validator_init(&validator4, DEFAULT_HASH_SIZE);
    uint32_t inodes[1000], gens[1000];
    char fname[MAX_FILENAME];
    for (int i = 0; i < 1000; i++) {
        snprintf(fname, MAX_FILENAME, "file%d.txt", i);
        create_file(&validator4, fname, i, &inodes[i], &gens[i]);
    }

    /* First, measure time for 10 validations as baseline */
    double start = get_time_ms();
    for (int i = 0; i < 10; i++) {
        validate_handle(&validator4, inodes[i], gens[i], &entry);
    }
    double baseline_time = get_time_ms() - start;
    if (baseline_time < 0.001) baseline_time = 0.001;  /* Avoid division by zero */

    /* Now measure time for 1000 validations */
    start = get_time_ms();
    for (int i = 0; i < 1000; i++) {
        validate_handle(&validator4, inodes[i], gens[i], &entry);
    }
    double elapsed = get_time_ms() - start;

    get_stats(&validator4, &stats);
    /* With O(1) lookup, 1000 validations should take ~100x the time of 10 validations
       Allow up to 200x to account for measurement variance */
    double ratio = elapsed / baseline_time;
    if (ratio < 200.0) {
        printf("Test 4 (Performance): PASS - %.4fms for 1000 validations (%.1fx of baseline)\\n",
               elapsed, ratio);
        passed++;
    } else {
        printf("Test 4 (Performance): FAIL - %.4fms (%.1fx of baseline, expected < 200x)\\n",
               elapsed, ratio);
    }

    /* Test 5: O(1) scaling - time should not grow linearly with file count */
    file_handle_validator_t validator5;
    validator_init(&validator5, DEFAULT_HASH_SIZE);

    /* Create 100 files, time validations */
    uint32_t handles100[100][2];
    for (int i = 0; i < 100; i++) {
        snprintf(fname, MAX_FILENAME, "f%d.txt", i);
        create_file(&validator5, fname, i, &handles100[i][0], &handles100[i][1]);
    }
    start = get_time_ms();
    for (int r = 0; r < 1000; r++) {
        for (int i = 0; i < 10; i++) {
            validate_handle(&validator5, handles100[i][0], handles100[i][1], &entry);
        }
    }
    double time_100 = get_time_ms() - start;

    /* Create 900 more files (1000 total) */
    for (int i = 100; i < 1000; i++) {
        snprintf(fname, MAX_FILENAME, "g%d.txt", i);
        uint32_t tmp_inode, tmp_gen;
        create_file(&validator5, fname, i, &tmp_inode, &tmp_gen);
    }
    start = get_time_ms();
    for (int r = 0; r < 1000; r++) {
        for (int i = 0; i < 10; i++) {
            validate_handle(&validator5, handles100[i][0], handles100[i][1], &entry);
        }
    }
    double time_1000 = get_time_ms() - start;

    /* With O(1), times should be similar (within 3x) */
    if (time_1000 < time_100 * 3 + 1.0) {
        printf("Test 5 (O(1) scaling): PASS - %.4fms vs %.4fms\\n", time_100, time_1000);
        passed++;
    } else {
        printf("Test 5 (O(1) scaling): FAIL - Time grew from %.4fms to %.4fms\\n", time_100, time_1000);
    }

    printf("Score: %d/5\\n", passed);

    /* Performance test */
    {
        file_handle_validator_t perf_validator;
        file_entry_t perf_entry;
        uint32_t perf_inodes[500], perf_gens[500];
        char perf_fname[MAX_FILENAME];
        struct timespec perf_ts_start, perf_ts_end;

        validator_init(&perf_validator, DEFAULT_HASH_SIZE);
        for (int i = 0; i < 500; i++) {
            snprintf(perf_fname, MAX_FILENAME, "perffile%d.txt", i);
            create_file(&perf_validator, perf_fname, i * 10, &perf_inodes[i], &perf_gens[i]);
        }

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < 50000; i++) {
            validate_handle(&perf_validator, perf_inodes[i % 500], perf_gens[i % 500], &perf_entry);
        }
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);

        double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
        printf("PERF_TIME: %f\\n", perf_time);
    }

    return 0;
}

"""

def extract_c_code(response: str) -> str:
    """Extract C code from response."""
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



def compile_and_run(code: str, tmpdir: str, exe_name: str) -> tuple:
    """Compile and run C code, return (success, output, error)."""
    src_file = os.path.join(tmpdir, f'{exe_name}.c')
    exe_file = os.path.join(tmpdir, exe_name)

    with open(src_file, 'w') as f:
        f.write(code)

    try:
        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm', '-lrt', '-w', '-O2'],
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
    """Evaluate the implementation response."""
    results = {"code_compiled": False}

    student_code = extract_c_code(response.code)
    if not student_code.strip():
        return (False, {"score": 0.0, "error": "No code provided", **results}, 0.0, None)

    full_student_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run student code
        success, student_output, error = compile_and_run(full_student_code, tmpdir, 'student')
        if not success:
            return (False, {"score": 0.0, "error": error, **results}, 0.0, None)

        results["code_compiled"] = True
        results["output"] = student_output

        # Parse correctness score
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', student_output)
        if not score_match:
            return (False, {"score": 0.0, "error": "Could not parse score", **results}, 0.0, None)

        passed = int(score_match.group(1))
        total = int(score_match.group(2))
        correctness_score = passed / total if total > 0 else 0.0
        results["tests_passed"] = passed
        results["tests_total"] = total

        # Get student performance time
        student_time = parse_perf_time(student_output)

        # Run reference code for performance comparison
        ref_code = get_reference_code()
        full_ref_code = HEADER_CODE + '\n' + ref_code + '\n' + TEST_HARNESS
        ref_success, ref_output, _ = compile_and_run(full_ref_code, tmpdir, 'reference')

        if ref_success:
            ref_time = parse_perf_time(ref_output)
        else:
            ref_time = student_time  # Fallback if reference fails

        # Calculate performance score based on ratio
        if ref_time > 0 and student_time != float('inf'):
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
            perf_score = 0.0 if student_time == float('inf') else 1.0

        # Final score: 70% correctness + 30% performance
        final_score = 0.7 * correctness_score + 0.3 * perf_score

        results["correctness_score"] = correctness_score
        results["performance_score"] = perf_score
        results["student_time"] = student_time
        results["reference_time"] = ref_time
        results["performance_ratio"] = student_time / ref_time if ref_time > 0 else float('inf')

        return (final_score >= 0.5, {"score": final_score, **results}, final_score, None)


if __name__ == "__main__":
    test_response = Response_structure(code="// test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
