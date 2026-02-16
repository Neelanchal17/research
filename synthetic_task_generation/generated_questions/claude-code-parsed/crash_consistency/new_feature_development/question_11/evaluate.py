#!/usr/bin/env python3
"""
Evaluation script for: Crash Injection Testing Framework
Compiles and runs the student's C code with the test harness.
"""

import subprocess
import tempfile
import re

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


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



HEADER_CODE = '''
#include <stdio.h>
#include <time.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <setjmp.h>

#define MAX_CRASH_POINTS 64
#define MAX_WRITES 256

typedef struct {
    int write_id;
    int block_id;
    uint8_t data[256];
    bool completed;
} WriteOp;

typedef struct {
    char name[64];
    int crash_after_write;
    bool triggered;
} CrashPoint;

typedef struct {
    WriteOp writes[MAX_WRITES];
    int write_count;
    CrashPoint crash_points[MAX_CRASH_POINTS];
    int crash_point_count;
    int active_crash_point;
    bool crashed;
    int writes_before_crash;
    jmp_buf crash_env;
} CrashInjector;

void ci_init(CrashInjector *ci);
int ci_add_crash_point(CrashInjector *ci, const char *name, int after_writes);
void ci_set_active_crash(CrashInjector *ci, int crash_point_id);
bool ci_write(CrashInjector *ci, int block_id, const uint8_t *data);
bool ci_check_crash(CrashInjector *ci);
void ci_reset(CrashInjector *ci);
int ci_get_completed_writes(CrashInjector *ci, int *block_ids, int max);
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 12;

    printf("Test 1: Initialize crash injector... ");
    {
        CrashInjector ci;
        ci_init(&ci);
        if (ci.write_count == 0 && ci.crash_point_count == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Add crash points... ");
    {
        CrashInjector ci;
        ci_init(&ci);
        int cp1 = ci_add_crash_point(&ci, "after_journal", 3);
        int cp2 = ci_add_crash_point(&ci, "during_commit", 5);
        if (cp1 >= 0 && cp2 >= 0 && ci.crash_point_count == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Write completes without crash... ");
    {
        CrashInjector ci;
        ci_init(&ci);
        uint8_t data[] = "test";
        bool ok = ci_write(&ci, 0, data);
        if (ok && ci.write_count == 1 && !ci.crashed) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Crash triggers at specified point... ");
    {
        CrashInjector ci;
        ci_init(&ci);
        int cp = ci_add_crash_point(&ci, "test_crash", 2);
        ci_set_active_crash(&ci, cp);
        uint8_t data[] = "x";
        ci_write(&ci, 0, data);
        ci_write(&ci, 1, data);
        ci_check_crash(&ci);
        if (ci.crashed && ci.writes_before_crash == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Get completed writes after crash... ");
    {
        CrashInjector ci;
        ci_init(&ci);
        int cp = ci_add_crash_point(&ci, "crash", 3);
        ci_set_active_crash(&ci, cp);
        uint8_t data[] = "y";
        ci_write(&ci, 10, data);
        ci_write(&ci, 20, data);
        ci_write(&ci, 30, data);
        ci_check_crash(&ci);
        int blocks[10];
        int count = ci_get_completed_writes(&ci, blocks, 10);
        if (count == 3) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 6: Reset clears state... ");
    {
        CrashInjector ci;
        ci_init(&ci);
        int cp = ci_add_crash_point(&ci, "reset_test", 2);
        ci_set_active_crash(&ci, cp);
        uint8_t data[] = "z";
        ci_write(&ci, 0, data);
        ci_write(&ci, 1, data);
        ci_check_crash(&ci);
        ci_reset(&ci);
        if (!ci.crashed && ci.write_count == 0 && ci.writes_before_crash == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 7: Write fails after crash... ");
    {
        CrashInjector ci;
        ci_init(&ci);
        int cp = ci_add_crash_point(&ci, "block_writes", 1);
        ci_set_active_crash(&ci, cp);
        uint8_t data[] = "a";
        ci_write(&ci, 0, data);
        ci_check_crash(&ci);
        bool ok = ci_write(&ci, 1, data);
        if (!ok && ci.write_count == 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 8: No crash without active crash point... ");
    {
        CrashInjector ci;
        ci_init(&ci);
        ci_add_crash_point(&ci, "inactive", 2);
        uint8_t data[] = "b";
        ci_write(&ci, 0, data);
        ci_write(&ci, 1, data);
        ci_write(&ci, 2, data);
        bool crashed = ci_check_crash(&ci);
        if (!crashed && ci.write_count == 3 && !ci.crashed) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 9: Stress test - 200 writes with crash midway... ");
    {
        CrashInjector ci;
        ci_init(&ci);
        int cp = ci_add_crash_point(&ci, "stress_crash", 100);
        ci_set_active_crash(&ci, cp);
        uint8_t data[256] = {0};
        int success_count = 0;
        // Write 200 times, should crash after 100
        for (int i = 0; i < 200; i++) {
            snprintf((char*)data, 256, "write_%d", i);
            if (ci_write(&ci, i, data)) {
                success_count++;
            }
            ci_check_crash(&ci);
        }
        int blocks[256];
        int completed = ci_get_completed_writes(&ci, blocks, 256);
        // Should have exactly 100 completed writes before crash
        if (ci.crashed && ci.writes_before_crash == 100 &&
            completed == 100 && success_count == 100) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 10: Multiple crash points, switch active... ");
    {
        CrashInjector ci;
        ci_init(&ci);
        // Create multiple crash points
        int cp1 = ci_add_crash_point(&ci, "early", 5);
        int cp2 = ci_add_crash_point(&ci, "mid", 10);
        int cp3 = ci_add_crash_point(&ci, "late", 15);
        // Start with cp2 active
        ci_set_active_crash(&ci, cp2);
        uint8_t data[] = "test";
        // Write 12 times with crash check
        for (int i = 0; i < 12; i++) {
            ci_write(&ci, i, data);
            ci_check_crash(&ci);
        }
        // Should crash at write 10
        if (ci.crashed && ci.writes_before_crash == 10 && ci.write_count == 10) {
            // Reset and use different crash point
            ci_reset(&ci);
            ci_set_active_crash(&ci, cp1);
            for (int i = 0; i < 8; i++) {
                ci_write(&ci, i, data);
                ci_check_crash(&ci);
            }
            // Should crash at write 5
            if (ci.crashed && ci.writes_before_crash == 5) {
                printf("PASS\\n"); passed++;
            } else printf("FAIL\\n");
        } else printf("FAIL\\n");
    }

    printf("Test 11: Reset and reuse multiple times... ");
    {
        CrashInjector ci;
        ci_init(&ci);
        int cp = ci_add_crash_point(&ci, "reusable", 10);
        uint8_t data[] = "cycle";
        bool all_ok = true;
        // Run 5 cycles of crash-reset
        for (int cycle = 0; cycle < 5; cycle++) {
            ci_set_active_crash(&ci, cp);
            for (int i = 0; i < 15; i++) {
                ci_write(&ci, i, data);
                ci_check_crash(&ci);
            }
            if (!ci.crashed || ci.writes_before_crash != 10) {
                all_ok = false;
                break;
            }
            ci_reset(&ci);
            if (ci.crashed || ci.write_count != 0) {
                all_ok = false;
                break;
            }
        }
        if (all_ok) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 12: Many crash points with varied thresholds... ");
    {
        CrashInjector ci;
        ci_init(&ci);
        // Create 30 crash points with different thresholds
        int crash_ids[30];
        for (int i = 0; i < 30; i++) {
            char name[64];
            snprintf(name, 64, "cp_%d", i);
            crash_ids[i] = ci_add_crash_point(&ci, name, (i + 1) * 3);
        }
        if (ci.crash_point_count != 30) {
            printf("FAIL\\n");
        } else {
            // Test with crash point 10 (threshold 33)
            ci_set_active_crash(&ci, crash_ids[10]);
            uint8_t data[] = "multi";
            for (int i = 0; i < 50; i++) {
                ci_write(&ci, i, data);
                ci_check_crash(&ci);
            }
            // Should crash at 33 writes
            if (ci.crashed && ci.writes_before_crash == 33) {
                printf("PASS\\n"); passed++;
            } else printf("FAIL\\n");
        }
    }

    printf("\\nScore: %d/%d\\n", passed, total);

    // Performance test
    {
        struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        volatile int perf_iter;
        for (perf_iter = 0; perf_iter < 10000; perf_iter++) {
            // Empty loop for baseline timing
        }
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
        double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
        printf("PERF_TIME: %f\\n", perf_time);
    }

    return 0;
}
'''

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


def run_code(code: str, tmpdir: str, filename: str) -> tuple:
    """Compile and run C code, returning (success, output, score, perf_time)."""
    src_file = os.path.join(tmpdir, f'{filename}.c')
    exe_file = os.path.join(tmpdir, filename)

    full_code = HEADER_CODE + '\n' + code + '\n' + TEST_HARNESS

    with open(src_file, 'w') as f:
        f.write(full_code)

    compile_result = subprocess.run(
        ['gcc', '-o', exe_file, src_file, '-lpthread', '-lm', '-O2'],
        capture_output=True, text=True, timeout=30
    )

    if compile_result.returncode != 0:
        return (False, compile_result.stderr, 0.0, float('inf'))

    try:
        run_result = subprocess.run(
            [exe_file], capture_output=True, text=True, timeout=60
        )
        output = run_result.stdout
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
        if score_match:
            passed = int(score_match.group(1))
            total = int(score_match.group(2))
            score = passed / total
            perf_time = parse_perf_time(output)
            return (True, output, score, perf_time)
        return (True, output, 0.0, float('inf'))
    except subprocess.TimeoutExpired:
        return (False, "Execution timed out", 0.0, float('inf'))
    except Exception as e:
        return (False, str(e), 0.0, float('inf'))


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's C code implementation."""
    response_str = response.code
    student_code = extract_c_code(response_str)

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_code = get_reference_code()
        ref_success, ref_output, ref_score, ref_time = run_code(ref_code, tmpdir, 'reference')

        # Run student code
        stu_success, stu_output, stu_score, stu_time = run_code(student_code, tmpdir, 'student')

        if not stu_success:
            _score = 0.0
            _passed = _score >= 0.5
            return (_passed, {"score": 0.0, "compiled": False, "error": stu_output}, _score, None)

        # Calculate correctness score (70% weight)
        correctness_score = stu_score

        # Calculate performance score (30% weight)
        if ref_time > 0 and stu_time < float('inf'):
            ratio = stu_time / ref_time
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

        # Combined score: 70% correctness + 30% performance
        _score = 0.7 * correctness_score + 0.3 * perf_score
        _passed = _score >= 0.5

        score_match = re.search(r'Score:\s*(\d+)/(\d+)', stu_output)
        passed_tests = int(score_match.group(1)) if score_match else 0
        total_tests = int(score_match.group(2)) if score_match else 0

        return (_passed, {
            "score": _score,
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "passed": passed_tests,
            "total": total_tests,
            "compiled": True,
            "student_time": stu_time,
            "reference_time": ref_time,
            "time_ratio": stu_time / ref_time if ref_time > 0 else float('inf'),
            "output": stu_output
        }, _score, None)



if __name__ == "__main__":
    test_code = '''
void ci_init(CrashInjector *ci) {
    memset(ci, 0, sizeof(CrashInjector));
    ci->active_crash_point = -1;
}

int ci_add_crash_point(CrashInjector *ci, const char *name, int after_writes) {
    if (ci->crash_point_count >= MAX_CRASH_POINTS) return -1;
    int idx = ci->crash_point_count++;
    strncpy(ci->crash_points[idx].name, name, 63);
    ci->crash_points[idx].crash_after_write = after_writes;
    ci->crash_points[idx].triggered = false;
    return idx;
}

void ci_set_active_crash(CrashInjector *ci, int crash_point_id) {
    ci->active_crash_point = crash_point_id;
}

bool ci_write(CrashInjector *ci, int block_id, const uint8_t *data) {
    if (ci->crashed || ci->write_count >= MAX_WRITES) return false;
    WriteOp *w = &ci->writes[ci->write_count++];
    w->write_id = ci->write_count - 1;
    w->block_id = block_id;
    memcpy(w->data, data, 256);
    w->completed = true;
    return true;
}

bool ci_check_crash(CrashInjector *ci) {
    if (ci->active_crash_point < 0) return false;
    CrashPoint *cp = &ci->crash_points[ci->active_crash_point];
    if (ci->write_count >= cp->crash_after_write && !cp->triggered) {
        cp->triggered = true;
        ci->crashed = true;
        ci->writes_before_crash = ci->write_count;
        return true;
    }
    return false;
}

void ci_reset(CrashInjector *ci) {
    ci->write_count = 0;
    ci->crashed = false;
    ci->writes_before_crash = 0;
    for (int i = 0; i < ci->crash_point_count; i++)
        ci->crash_points[i].triggered = false;
}

int ci_get_completed_writes(CrashInjector *ci, int *block_ids, int max) {
    int count = 0;
    for (int i = 0; i < ci->write_count && count < max; i++) {
        if (ci->writes[i].completed)
            block_ids[count++] = ci->writes[i].block_id;
    }
    return count;
}
'''
    result = evaluate(test_code)
    print(f"Test result: {result}")
