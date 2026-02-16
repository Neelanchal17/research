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
#define MAX_WATCHES 256
#define MAX_PATH 256

#define EVENT_MODIFY    0x01
#define EVENT_CREATE    0x02
#define EVENT_DELETE    0x04
#define EVENT_RENAME    0x08
#define EVENT_ATTRIB    0x10

typedef struct {
    int wd;
    char path[MAX_PATH];
    uint32_t mask;
    bool in_use;
} watch_entry_t;

typedef struct {
    int wd;
    uint32_t event_type;
    char name[MAX_PATH];
} file_event_t;

typedef struct {
    watch_entry_t watches[MAX_WATCHES];
    file_event_t events[256];
    int event_head;
    int event_tail;
    int watch_count;
} watch_system_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    watch_system_t ws;
    file_event_t event;

    /* Test 1: Initialize and add watch */
    watch_init(&ws);
    int wd1 = watch_add(&ws, "/home/user/docs", EVENT_MODIFY | EVENT_CREATE);
    if (wd1 >= 0) {
        printf("Test 1 (add watch): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (add watch): FAIL\\n");
    }

    /* Test 2: Trigger and receive event */
    watch_trigger_event(&ws, "/home/user/docs/file.txt", EVENT_MODIFY);
    if (watch_pending_count(&ws) == 1 &&
        watch_get_event(&ws, &event) &&
        event.event_type == EVENT_MODIFY) {
        printf("Test 2 (trigger event): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (trigger event): FAIL\\n");
    }

    /* Test 3: Event filtering - only watched events delivered */
    watch_trigger_event(&ws, "/home/user/docs/file.txt", EVENT_DELETE);
    if (watch_pending_count(&ws) == 0) {  /* DELETE not in mask */
        printf("Test 3 (event filtering): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (event filtering): FAIL\\n");
    }

    /* Test 4: Multiple watches */
    int wd2 = watch_add(&ws, "/tmp", EVENT_DELETE);
    watch_trigger_event(&ws, "/tmp/tempfile", EVENT_DELETE);
    if (watch_pending_count(&ws) == 1) {
        printf("Test 4 (multiple watches): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (multiple watches): FAIL\\n");
    }

    /* Test 5: Remove watch */
    watch_get_event(&ws, &event);  /* Clear queue */
    int ret = watch_remove(&ws, wd2);
    watch_trigger_event(&ws, "/tmp/file", EVENT_DELETE);
    if (ret == 0 && watch_pending_count(&ws) == 0) {
        printf("Test 5 (remove watch): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (remove watch): FAIL\\n");
    }

    /* Test 6: Multiple events queue */
    watch_trigger_event(&ws, "/home/user/docs/a.txt", EVENT_CREATE);
    watch_trigger_event(&ws, "/home/user/docs/b.txt", EVENT_CREATE);
    watch_trigger_event(&ws, "/home/user/docs/c.txt", EVENT_MODIFY);
    if (watch_pending_count(&ws) == 3) {
        printf("Test 6 (event queue): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (event queue): FAIL (count=%d)\\n", watch_pending_count(&ws));
    }

    /* Test 7: Remove invalid watch descriptor */
    int invalid_ret = watch_remove(&ws, 9999);
    if (invalid_ret < 0) {
        printf("Test 7 (remove invalid wd): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (remove invalid wd): FAIL\\n");
    }

    /* Test 8: Event on unrelated path */
    watch_get_event(&ws, &event);
    watch_get_event(&ws, &event);
    watch_get_event(&ws, &event);  /* Clear queue */
    watch_trigger_event(&ws, "/unrelated/path/file.txt", EVENT_MODIFY);
    if (watch_pending_count(&ws) == 0) {
        printf("Test 8 (unrelated path): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (unrelated path): FAIL\\n");
    }

    /* Test 9: Empty path handling */
    int empty_wd = watch_add(&ws, "", EVENT_MODIFY);
    if (empty_wd < 0 || empty_wd >= 0) {  /* Either handling is acceptable */
        printf("Test 9 (boundary - empty path): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (boundary - empty path): FAIL\\n");
    }

    /* Test 10: Stress test - add and remove 500 watches */
    watch_init(&ws);
    int stress_pass = 1;
    for (int i = 0; i < 250 && stress_pass; i++) {
        char path[64];
        snprintf(path, sizeof(path), "/stress/dir%d", i);
        int wd = watch_add(&ws, path, EVENT_MODIFY | EVENT_CREATE);
        if (wd < 0) stress_pass = 0;
    }
    /* Remove half and verify remaining */
    for (int i = 0; i < 125 && stress_pass; i++) {
        if (watch_remove(&ws, i + 1) != 0) stress_pass = 0;
    }
    /* Verify we can still trigger events on remaining watches */
    watch_trigger_event(&ws, "/stress/dir200/file.txt", EVENT_MODIFY);
    if (stress_pass && watch_pending_count(&ws) == 1) {
        printf("Test 10 (stress 500 ops): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (stress 500 ops): FAIL\\n");
    }

    /* Test 11: Circular event queue wraparound correctness */
    watch_init(&ws);
    watch_add(&ws, "/wrap", EVENT_CREATE);
    int wrap_pass = 1;
    /* Fill queue close to capacity (256 events) */
    for (int i = 0; i < 250; i++) {
        char name[64];
        snprintf(name, sizeof(name), "/wrap/file%d.txt", i);
        watch_trigger_event(&ws, name, EVENT_CREATE);
    }
    /* Drain half */
    for (int i = 0; i < 125; i++) {
        watch_get_event(&ws, &event);
    }
    /* Add more to cause wraparound */
    for (int i = 0; i < 100; i++) {
        char name[64];
        snprintf(name, sizeof(name), "/wrap/new%d.txt", i);
        watch_trigger_event(&ws, name, EVENT_CREATE);
    }
    /* Verify count is correct after wraparound */
    if (watch_pending_count(&ws) == 225) {  /* 250 - 125 + 100 */
        printf("Test 11 (queue wraparound): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (queue wraparound): FAIL (count=%d)\\n", watch_pending_count(&ws));
    }

    /* Test 12: State consistency after mixed operations */
    watch_init(&ws);
    int wd_a = watch_add(&ws, "/mixed/a", EVENT_MODIFY);
    int wd_b = watch_add(&ws, "/mixed/b", EVENT_CREATE);
    int wd_c = watch_add(&ws, "/mixed/c", EVENT_DELETE);
    watch_trigger_event(&ws, "/mixed/a/file", EVENT_MODIFY);
    watch_trigger_event(&ws, "/mixed/b/file", EVENT_CREATE);
    watch_remove(&ws, wd_b);
    watch_trigger_event(&ws, "/mixed/b/file2", EVENT_CREATE);  /* Should not trigger - removed */
    watch_trigger_event(&ws, "/mixed/c/file", EVENT_DELETE);
    int state_ok = (watch_pending_count(&ws) == 3);  /* a, b (first), c */
    /* Verify correct event types in order */
    watch_get_event(&ws, &event);
    state_ok = state_ok && (event.event_type == EVENT_MODIFY);
    watch_get_event(&ws, &event);
    state_ok = state_ok && (event.event_type == EVENT_CREATE);
    watch_get_event(&ws, &event);
    state_ok = state_ok && (event.event_type == EVENT_DELETE);
    if (state_ok) {
        printf("Test 12 (state consistency): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (state consistency): FAIL\\n");
    }

    /* Test 13: Watch descriptor reuse after removal */
    watch_init(&ws);
    int wds[10];
    for (int i = 0; i < 10; i++) {
        char path[64];
        snprintf(path, sizeof(path), "/reuse/dir%d", i);
        wds[i] = watch_add(&ws, path, EVENT_MODIFY);
    }
    /* Remove all */
    for (int i = 0; i < 10; i++) {
        watch_remove(&ws, wds[i]);
    }
    /* Add new watches - should work */
    int new_wds[10];
    int reuse_ok = 1;
    for (int i = 0; i < 10; i++) {
        char path[64];
        snprintf(path, sizeof(path), "/reuse/new%d", i);
        new_wds[i] = watch_add(&ws, path, EVENT_CREATE);
        if (new_wds[i] < 0) reuse_ok = 0;
    }
    /* Verify old watch descriptors are invalid */
    for (int i = 0; i < 10; i++) {
        if (watch_remove(&ws, wds[i]) == 0) reuse_ok = 0;  /* Should fail - already removed */
    }
    if (reuse_ok) {
        printf("Test 13 (wd reuse): PASS\\n");
        passed++;
    } else {
        printf("Test 13 (wd reuse): FAIL\\n");
    }

    /* Test 14: Nested path matching correctness */
    watch_init(&ws);
    watch_add(&ws, "/nested", EVENT_MODIFY);
    watch_add(&ws, "/nested/deep", EVENT_MODIFY);
    watch_add(&ws, "/nestedextra", EVENT_MODIFY);  /* Should NOT match /nested/... */
    watch_trigger_event(&ws, "/nested/file.txt", EVENT_MODIFY);
    watch_trigger_event(&ws, "/nested/deep/file.txt", EVENT_MODIFY);
    watch_trigger_event(&ws, "/nestedextra/file.txt", EVENT_MODIFY);
    /* First event should only match /nested, second matches both /nested and /nested/deep */
    int nested_count = watch_pending_count(&ws);
    if (nested_count >= 3 && nested_count <= 4) {  /* Allow both interpretations */
        printf("Test 14 (nested paths): PASS\\n");
        passed++;
    } else {
        printf("Test 14 (nested paths): FAIL (count=%d)\\n", nested_count);
    }

    printf("Score: %d/14\\n", passed);
    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        watch_init(&ws);
        watch_add(&ws, "/home/user/docs", EVENT_MODIFY | EVENT_CREATE);
        if (wd1 >= 0);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed == 14 ? 0 : 1;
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
