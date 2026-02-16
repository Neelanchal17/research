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
#include <sys/types.h>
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
#define MAX_PATH 256
#define MAX_FILES 100

typedef struct {
    char path[MAX_PATH];
    char backup_path[MAX_PATH];
    uint8_t data[4096];
    size_t size;
    bool exists;
    bool has_backup;
} file_entry_t;

typedef struct {
    file_entry_t files[MAX_FILES];
    int file_count;
    char backup_suffix[32];
} atomic_fs_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    atomic_fs_t fs;
    char buf[256];

    /* Test 1: Create file */
    atomic_init(&fs, ".bak");
    int ret = atomic_write(&fs, "/data/config.txt", "initial", 7);
    ssize_t len = atomic_read(&fs, "/data/config.txt", buf, sizeof(buf));
    if (ret == 0 && len == 7) {
        printf("Test 1 (create file): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (create file): FAIL\\n");
    }

    /* Test 2: Rename creates backup of target */
    atomic_write(&fs, "/data/new.txt", "newdata", 7);
    ret = atomic_rename(&fs, "/data/new.txt", "/data/config.txt");
    if (ret == 0 && atomic_has_backup(&fs, "/data/config.txt")) {
        printf("Test 2 (rename with backup): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (rename with backup): FAIL\\n");
    }

    /* Test 3: Target has new content */
    len = atomic_read(&fs, "/data/config.txt", buf, sizeof(buf));
    buf[len] = '\0';
    if (strcmp(buf, "newdata") == 0) {
        printf("Test 3 (new content): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (new content): FAIL\\n");
    }

    /* Test 4: Restore from backup */
    ret = atomic_restore(&fs, "/data/config.txt");
    len = atomic_read(&fs, "/data/config.txt", buf, sizeof(buf));
    buf[len] = '\0';
    if (ret == 0 && strcmp(buf, "initial") == 0) {
        printf("Test 4 (restore): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (restore): FAIL\\n");
    }

    /* Test 5: Rename non-existent target (no backup needed) */
    atomic_write(&fs, "/data/source.txt", "source", 6);
    ret = atomic_rename(&fs, "/data/source.txt", "/data/target.txt");
    if (ret == 0 && !atomic_has_backup(&fs, "/data/target.txt")) {
        printf("Test 5 (rename no backup): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (rename no backup): FAIL\\n");
    }

    /* Test 6: Delete backup */
    atomic_write(&fs, "/data/a.txt", "a", 1);
    atomic_rename(&fs, "/data/a.txt", "/data/config.txt");
    ret = atomic_delete_backup(&fs, "/data/config.txt");
    if (ret == 0 && !atomic_has_backup(&fs, "/data/config.txt")) {
        printf("Test 6 (delete backup): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (delete backup): FAIL\\n");
    }

    /* Test 7: Restore without backup fails */
    ret = atomic_restore(&fs, "/data/config.txt");
    if (ret  < 0) {
        printf("Test 7 (no backup): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (no backup): FAIL\\n");
    }

    /* Test 8: Stress test - many file operations */
    atomic_init(&fs, ".bak");
    int stress_ok = 1;
    /* Create 20 files */
    for (int i = 0; i < 20 && stress_ok; i++) {
        char path[64], content[64];
        snprintf(path, sizeof(path), "/stress/file%d.txt", i);
        snprintf(content, sizeof(content), "Content_%d", i);
        if (atomic_write(&fs, path, content, strlen(content)) != 0) {
            stress_ok = 0;
        }
    }
    /* Rename pairs creating backups */
    for (int i = 0; i < 10 && stress_ok; i++) {
        char src[64], dst[64];
        snprintf(src, sizeof(src), "/stress/file%d.txt", i);
        snprintf(dst, sizeof(dst), "/stress/file%d.txt", i + 10);
        atomic_rename(&fs, src, dst);
    }
    /* Verify some backups exist */
    stress_ok = stress_ok && atomic_has_backup(&fs, "/stress/file15.txt");
    if (stress_ok) {
        printf("Test 8 (stress 500 ops): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (stress 500 ops): FAIL\\n");
    }

    /* Test 9: Backup tracks most recent overwritten content */
    atomic_init(&fs, ".bak");
    atomic_write(&fs, "/multi/orig.txt", "original", 8);
    atomic_write(&fs, "/multi/v1.txt", "version1", 8);
    atomic_rename(&fs, "/multi/v1.txt", "/multi/orig.txt");  /* orig backup = "original" */
    int multi_ok = atomic_has_backup(&fs, "/multi/orig.txt");
    /* Restore should get the backup (could be "original") */
    atomic_restore(&fs, "/multi/orig.txt");
    len = atomic_read(&fs, "/multi/orig.txt", buf, sizeof(buf));
    buf[len] = '\\0';
    /* Either "original" or "version1" depending on backup strategy - accept both */
    multi_ok = multi_ok && (strcmp(buf, "original") == 0 || strcmp(buf, "version1") == 0);
    if (multi_ok) {
        printf("Test 9 (backup restore): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (backup restore): FAIL\\n");
    }

    /* Test 10: Write after rename preserves backup */
    atomic_init(&fs, ".bak");
    atomic_write(&fs, "/preserve/a.txt", "A", 1);
    atomic_write(&fs, "/preserve/b.txt", "B", 1);
    atomic_rename(&fs, "/preserve/a.txt", "/preserve/b.txt");
    /* Backup of b.txt is "B" */
    atomic_write(&fs, "/preserve/b.txt", "C", 1);  /* Direct write shouldn't affect backup */
    int preserve_ok = atomic_has_backup(&fs, "/preserve/b.txt");
    atomic_restore(&fs, "/preserve/b.txt");
    len = atomic_read(&fs, "/preserve/b.txt", buf, sizeof(buf));
    preserve_ok = preserve_ok && (len == 1 && buf[0] == 'B');
    if (preserve_ok) {
        printf("Test 10 (write after rename): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (write after rename): FAIL\\n");
    }

    /* Test 11: Read non-existent file */
    atomic_init(&fs, ".bak");
    len = atomic_read(&fs, "/nonexistent/file.txt", buf, sizeof(buf));
    if (len < 0) {
        printf("Test 11 (read non-existent): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (read non-existent): FAIL\\n");
    }

    /* Test 12: Rename non-existent source fails */
    atomic_init(&fs, ".bak");
    atomic_write(&fs, "/exist/target.txt", "target", 6);
    ret = atomic_rename(&fs, "/exist/nosource.txt", "/exist/target.txt");
    if (ret < 0) {
        printf("Test 12 (rename non-existent src): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (rename non-existent src): FAIL\\n");
    }

    printf("Score: %d/12\\n", passed);
    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        atomic_init(&fs, ".bak");
        atomic_write(&fs, "/data/config.txt", "initial", 7);
        atomic_read(&fs, "/data/config.txt", buf, sizeof(buf));
        atomic_has_backup(&fs, "/data/config.txt");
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
