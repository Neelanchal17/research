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
#include <dirent.h>
#include <sys/stat.h>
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
#define DT_REG 8
#define DT_DIR 4
#define DT_UNKNOWN 0

struct index_stats {
    int files_indexed;
    int dirs_indexed;
    int stat_calls;
    int total_entries;
};

static struct dirent sim_entries[100];
static int sim_entry_count = 0;
static int sim_entry_idx = 0;

void setup_sim_dir(int num_files, int num_dirs, int num_unknown) {
    sim_entry_count = 0;
    sim_entry_idx = 0;

    /* Add . and .. */
    strcpy(sim_entries[sim_entry_count].d_name, ".");
    sim_entries[sim_entry_count].d_type = DT_DIR;
    sim_entry_count++;
    strcpy(sim_entries[sim_entry_count].d_name, "..");
    sim_entries[sim_entry_count].d_type = DT_DIR;
    sim_entry_count++;

    for (int i = 0; i < num_files; i++) {
        snprintf(sim_entries[sim_entry_count].d_name, 256, "file%d.txt", i);
        sim_entries[sim_entry_count].d_type = DT_REG;
        sim_entry_count++;
    }
    for (int i = 0; i < num_dirs; i++) {
        snprintf(sim_entries[sim_entry_count].d_name, 256, "dir%d", i);
        sim_entries[sim_entry_count].d_type = DT_DIR;
        sim_entry_count++;
    }
    for (int i = 0; i < num_unknown; i++) {
        snprintf(sim_entries[sim_entry_count].d_name, 256, "unknown%d", i);
        sim_entries[sim_entry_count].d_type = DT_UNKNOWN;
        sim_entry_count++;
    }
}

DIR* opendir(const char *name) { return (DIR*)1; }
int closedir(DIR *dir) { return 0; }
struct dirent* readdir(DIR *dir) {
    if (sim_entry_idx >= sim_entry_count) return NULL;
    return &sim_entries[sim_entry_idx++];
}
int openat(int fd, const char *path, int flags) { return 10; }
int close(int fd) { return 0; }
int fstatat(int fd, const char *path, struct stat *st, int flag) {
    st->st_mode = S_IFREG;  /* Default to file */
    return 0;
}

__STUDENT_CODE__

int main() {
    int passed = 0;
    struct index_stats stats;

    /* Test 1: Files with known d_type don't need stat */
    setup_sim_dir(50, 0, 0);  /* 50 files, all DT_REG */
    stats_init(&stats);
    index_directory_fast(-1, "/test", &stats);
    double ratio1 = get_stat_ratio(&stats);
    if (ratio1 < 0.1) {  /* Should need almost no stat calls */
        printf("Test 1 (known file types): PASS (ratio=%.2f)\\n", ratio1);
        passed++;
    } else {
        printf("Test 1 (known file types): FAIL (ratio=%.2f)\\n", ratio1);
    }

    /* Test 2: Unknown types need stat */
    setup_sim_dir(0, 0, 20);  /* 20 unknown type */
    stats_init(&stats);
    index_directory_fast(-1, "/test", &stats);
    double ratio2 = get_stat_ratio(&stats);
    if (stats.stat_calls >= 18) {  /* Should stat most unknowns */
        printf("Test 2 (unknown types): PASS (stat_calls=%d)\\n", stats.stat_calls);
        passed++;
    } else {
        printf("Test 2 (unknown types): FAIL\\n");
    }

    /* Test 3: Mixed directory */
    setup_sim_dir(40, 5, 5);  /* 40 files, 5 dirs, 5 unknown */
    stats_init(&stats);
    index_directory_fast(-1, "/test", &stats);
    double ratio3 = get_stat_ratio(&stats);
    if (ratio3 < 0.3) {  /* Should be efficient */
        printf("Test 3 (mixed types): PASS (ratio=%.2f)\\n", ratio3);
        passed++;
    } else {
        printf("Test 3 (mixed types): FAIL (ratio=%.2f)\\n", ratio3);
    }

    /* Test 4: Entry counting */
    if (stats.files_indexed + stats.dirs_indexed >= 45) {
        printf("Test 4 (entry count): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (entry count): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        setup_sim_dir(40, 5, 5);
        stats_init(&stats);
        index_directory_fast(-1, "/test", &stats);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed >= 3 ? 0 : 1;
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
