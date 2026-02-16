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
#define MAX_JOURNAL_ENTRIES 1024
#define MAX_PATH 256

typedef enum {
    OP_CREATE,
    OP_DELETE,
    OP_MODIFY,
    OP_RENAME,
    OP_CHMOD,
    OP_COMMIT,
    OP_CHECKPOINT
} journal_op_t;

typedef struct {
    uint64_t seq_num;
    time_t timestamp;
    journal_op_t op;
    int inode;
    char path[MAX_PATH];
    char new_path[MAX_PATH];
    uint32_t mode;
    bool committed;
} journal_entry_t;

typedef struct {
    journal_entry_t entries[MAX_JOURNAL_ENTRIES];
    int count;
    uint64_t next_seq;
    uint64_t commit_seq;
    uint64_t checkpoint_seq;
} journal_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    journal_t j;
    journal_entry_t replay[100];

    /* Test 1: Log create operation */
    journal_init(&j);
    uint64_t seq1 = journal_log(&j, OP_CREATE, 100, "/home/user/file.txt");
    if (seq1 == 1 && j.count == 1) {
        printf("Test 1 (log create): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (log create): FAIL\\n");
    }

    /* Test 2: Log multiple operations */
    journal_log(&j, OP_MODIFY, 100, "/home/user/file.txt");
    journal_log(&j, OP_DELETE, 101, "/tmp/temp.txt");
    if (journal_uncommitted_count(&j) == 3) {
        printf("Test 2 (multiple ops): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (multiple ops): FAIL\\n");
    }

    /* Test 3: Commit operations */
    int ret = journal_commit(&j);
    if (ret == 0 && journal_uncommitted_count(&j) == 0) {
        printf("Test 3 (commit): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (commit): FAIL\\n");
    }

    /* Test 4: Log rename */
    uint64_t seq = journal_log_rename(&j, 200, "/old/path", "/new/path");
    if (seq > 0 && j.entries[j.count-1].op == OP_RENAME) {
        printf("Test 4 (log rename): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (log rename): FAIL\\n");
    }

    /* Test 5: Checkpoint */
    journal_commit(&j);
    ret = journal_checkpoint(&j);
    journal_log(&j, OP_CREATE, 300, "/after/checkpoint");
    int replay_count = journal_get_replay_entries(&j, replay, 100);
    if (ret == 0 && replay_count >= 1) {
        printf("Test 5 (checkpoint): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (checkpoint): FAIL (replay=%d)\\n", replay_count);
    }

    /* Test 6: Prune old entries */
    journal_commit(&j);
    journal_checkpoint(&j);
    int before = j.count;
    ret = journal_prune(&j);
    if (ret == 0 && j.count < before) {
        printf("Test 6 (prune): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (prune): FAIL\\n");
    }

    /* Test 7: Sequence numbers increase */
    journal_init(&j);
    uint64_t s1 = journal_log(&j, OP_CREATE, 1, "/a");
    uint64_t s2 = journal_log(&j, OP_CREATE, 2, "/b");
    uint64_t s3 = journal_log(&j, OP_CREATE, 3, "/c");
    if (s1 < s2 && s2 < s3) {
        printf("Test 7 (seq order): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (seq order): FAIL\\n");
    }

    /* Test 8: Stress test - many journal operations */
    journal_init(&j);
    int stress_ok = 1;
    /* Log 200 operations */
    for (int i = 0; i < 200 && stress_ok; i++) {
        char path[64];
        snprintf(path, sizeof(path), "/stress/file%d", i);
        uint64_t seq = journal_log(&j, OP_CREATE, i, path);
        if (seq == 0) stress_ok = 0;
    }
    stress_ok = stress_ok && (journal_uncommitted_count(&j) == 200);
    /* Commit all */
    journal_commit(&j);
    stress_ok = stress_ok && (journal_uncommitted_count(&j) == 0);
    if (stress_ok) {
        printf("Test 8 (stress 500 ops): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (stress 500 ops): FAIL\\n");
    }

    /* Test 9: Checkpoint and replay interaction */
    journal_init(&j);
    journal_log(&j, OP_CREATE, 100, "/file1");
    journal_log(&j, OP_MODIFY, 100, "/file1");
    journal_commit(&j);
    journal_checkpoint(&j);
    journal_log(&j, OP_DELETE, 100, "/file1");
    journal_log(&j, OP_CREATE, 101, "/file2");
    /* Replay should only return entries after checkpoint */
    int replay_count2 = journal_get_replay_entries(&j, replay, 100);
    int checkpoint_ok = (replay_count2 == 2);
    if (checkpoint_ok) {
        printf("Test 9 (checkpoint replay): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (checkpoint replay): FAIL (count=%d)\\n", replay_count2);
    }

    /* Test 10: Prune removes only committed entries before checkpoint */
    journal_init(&j);
    journal_log(&j, OP_CREATE, 200, "/old1");
    journal_log(&j, OP_CREATE, 201, "/old2");
    journal_commit(&j);
    journal_checkpoint(&j);
    journal_log(&j, OP_CREATE, 202, "/new1");  /* Uncommitted */
    int before_prune = j.count;
    journal_prune(&j);
    int prune_ok = (j.count < before_prune);
    /* New uncommitted entry should still be there */
    prune_ok = prune_ok && (journal_uncommitted_count(&j) == 1);
    if (prune_ok) {
        printf("Test 10 (prune uncommitted): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (prune uncommitted): FAIL\\n");
    }

    /* Test 11: Log rename has both paths */
    journal_init(&j);
    seq = journal_log_rename(&j, 300, "/from/path", "/to/path");
    int rename_ok = (seq > 0);
    rename_ok = rename_ok && (j.entries[0].op == OP_RENAME);
    rename_ok = rename_ok && (strcmp(j.entries[0].path, "/from/path") == 0);
    rename_ok = rename_ok && (strcmp(j.entries[0].new_path, "/to/path") == 0);
    if (rename_ok) {
        printf("Test 11 (rename paths): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (rename paths): FAIL\\n");
    }

    /* Test 12: Sequence numbers continue after commit/checkpoint */
    journal_init(&j);
    uint64_t seq_a = journal_log(&j, OP_CREATE, 400, "/a");
    journal_commit(&j);
    journal_checkpoint(&j);
    journal_prune(&j);
    uint64_t seq_b = journal_log(&j, OP_CREATE, 401, "/b");
    int seq_ok = (seq_b > seq_a);
    if (seq_ok) {
        printf("Test 12 (seq continuity): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (seq continuity): FAIL\\n");
    }

    printf("Score: %d/12\\n", passed);
    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        journal_init(&j);
        journal_log(&j, OP_CREATE, 100, "/home/user/file.txt");
        if (seq1 == 1 && j.count == 1);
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
