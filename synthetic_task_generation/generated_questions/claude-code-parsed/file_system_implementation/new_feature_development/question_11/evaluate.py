#!/usr/bin/env python3
"""Evaluation script for: New Feature Development Question 11"""

import subprocess
import tempfile
import os
import re
import sys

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

TEST_HARNESS = """
#include <stdio.h>
#include <time.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>


/* Kernel-style types */
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;
#define MAX_WATCHES 16
#define MAX_EVENTS 32

typedef enum {
    EVENT_CREATE = 0x01,
    EVENT_DELETE = 0x02,
    EVENT_MODIFY = 0x04,
    EVENT_ACCESS = 0x08,
    EVENT_MOVE   = 0x10
} EventMask;

struct watch_entry {
    int inode;
    uint32_t mask;
    bool valid;
};

struct fs_event {
    int watch_id;
    int inode;
    uint32_t event_type;
    bool valid;
};

struct notify_system {
    struct watch_entry watches[MAX_WATCHES];
    struct fs_event events[MAX_EVENTS];
    int watch_count;
    int event_head;
    int event_tail;
};

__STUDENT_CODE__

int main() {
    struct notify_system ns;
    struct fs_event event;
    int passed = 0;
    int total = 9;

    notify_init(&ns);

    /* Test 1: Add watch */
    int wd = notify_add_watch(&ns, 100, EVENT_MODIFY | EVENT_DELETE);
    if (wd >= 0) {
        printf("Test 1 (add watch): PASS\\n"); passed++;
    } else { printf("Test 1 (add watch): FAIL\\n"); }

    /* Test 2: Emit matching event */
    notify_emit(&ns, 100, EVENT_MODIFY);
    if (notify_pending(&ns) == 1) {
        printf("Test 2 (emit event): PASS\\n"); passed++;
    } else { printf("Test 2 (emit event): FAIL\\n"); }

    /* Test 3: Poll event */
    int ret = notify_poll(&ns, &event);
    if (ret == 0 && event.inode == 100 && event.event_type == EVENT_MODIFY) {
        printf("Test 3 (poll): PASS\\n"); passed++;
    } else { printf("Test 3 (poll): FAIL\\n"); }

    /* Test 4: Non-matching event filtered */
    notify_emit(&ns, 100, EVENT_ACCESS);  /* Not in mask */
    if (notify_pending(&ns) == 0) {
        printf("Test 4 (filter): PASS\\n"); passed++;
    } else { printf("Test 4 (filter): FAIL\\n"); }

    /* Test 5: Stress - 200 watch adds and event emissions */
    struct notify_system ns_stress;
    notify_init(&ns_stress);
    int stress_ok = 1;
    for (int batch = 0; batch < 20; batch++) {
        notify_init(&ns_stress);
        for (int i = 0; i < 10 && i < MAX_WATCHES; i++) {
            notify_add_watch(&ns_stress, 1000 + i, EVENT_CREATE | EVENT_MODIFY);
        }
        for (int i = 0; i < 10; i++) {
            notify_emit(&ns_stress, 1000 + (i % 10), EVENT_MODIFY);
        }
        /* Drain all events */
        while (notify_pending(&ns_stress) > 0) {
            struct fs_event e;
            notify_poll(&ns_stress, &e);
        }
    }
    if (stress_ok) { printf("Test 5 (stress): PASS\\n"); passed++; }
    else { printf("Test 5 (stress): FAIL\\n"); }

    /* Test 6: Fill watch table */
    struct notify_system ns_full;
    notify_init(&ns_full);
    int full_ok = 1;
    for (int i = 0; i < MAX_WATCHES; i++) {
        int r = notify_add_watch(&ns_full, 2000 + i, EVENT_CREATE);
        if (r < 0) full_ok = 0;
    }
    /* Should fail - table full */
    int extra = notify_add_watch(&ns_full, 9999, EVENT_CREATE);
    if (extra >= 0) full_ok = 0;
    if (full_ok && ns_full.watch_count == MAX_WATCHES) {
        printf("Test 6 (full watches): PASS\\n"); passed++;
    } else { printf("Test 6 (full watches): FAIL\\n"); }

    /* Test 7: Remove watch */
    struct notify_system ns_rm;
    notify_init(&ns_rm);
    int wd1 = notify_add_watch(&ns_rm, 3000, EVENT_MODIFY);
    notify_add_watch(&ns_rm, 3001, EVENT_MODIFY);
    int before = ns_rm.watch_count;
    notify_remove_watch(&ns_rm, wd1);
    int after = ns_rm.watch_count;
    /* After remove, events for that inode should not be generated */
    notify_emit(&ns_rm, 3000, EVENT_MODIFY);
    if (before == 2 && after == 1 && notify_pending(&ns_rm) == 0) {
        printf("Test 7 (remove watch): PASS\\n"); passed++;
    } else { printf("Test 7 (remove watch): FAIL\\n"); }

    /* Test 8: Multiple events in queue */
    struct notify_system ns_queue;
    notify_init(&ns_queue);
    notify_add_watch(&ns_queue, 4000, EVENT_CREATE | EVENT_DELETE | EVENT_MODIFY);
    notify_emit(&ns_queue, 4000, EVENT_CREATE);
    notify_emit(&ns_queue, 4000, EVENT_MODIFY);
    notify_emit(&ns_queue, 4000, EVENT_DELETE);
    if (notify_pending(&ns_queue) == 3) {
        struct fs_event e1, e2, e3;
        notify_poll(&ns_queue, &e1);
        notify_poll(&ns_queue, &e2);
        notify_poll(&ns_queue, &e3);
        if (e1.event_type == EVENT_CREATE && e2.event_type == EVENT_MODIFY && e3.event_type == EVENT_DELETE) {
            printf("Test 8 (event order): PASS\\n"); passed++;
        } else { printf("Test 8 (event order): FAIL\\n"); }
    } else { printf("Test 8 (event order): FAIL\\n"); }

    /* Test 9: All event types */
    struct notify_system ns_types;
    notify_init(&ns_types);
    notify_add_watch(&ns_types, 5000, EVENT_CREATE | EVENT_DELETE | EVENT_MODIFY | EVENT_ACCESS | EVENT_MOVE);
    uint32_t types[] = {EVENT_CREATE, EVENT_DELETE, EVENT_MODIFY, EVENT_ACCESS, EVENT_MOVE};
    for (int i = 0; i < 5; i++) {
        notify_emit(&ns_types, 5000, types[i]);
    }
    if (notify_pending(&ns_types) == 5) {
        printf("Test 9 (all types): PASS\\n"); passed++;
    } else { printf("Test 9 (all types): FAIL\\n"); }

    printf("Score: %d/%d\\n", passed, total);

    /* Performance measurement */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 5000; perf_i++) {
        struct notify_system perf_ns;
        notify_init(&perf_ns);
        for (int j = 0; j < MAX_WATCHES; j++) {
            notify_add_watch(&perf_ns, 1000 + j, EVENT_CREATE | EVENT_MODIFY | EVENT_DELETE);
        }
        for (int j = 0; j < MAX_WATCHES; j++) {
            notify_emit(&perf_ns, 1000 + j, EVENT_MODIFY);
        }
        struct fs_event perf_event;
        while (notify_pending(&perf_ns) > 0) {
            notify_poll(&perf_ns, &perf_event);
        }
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed == total ? 0 : 1;
}
"""


def run_code(code: str, tmpdir: str, suffix: str = "") -> tuple:
    """Compile and run code, return (success, output, error)"""
    full_code = TEST_HARNESS.replace("__STUDENT_CODE__", code)
    src_file = os.path.join(tmpdir, f'solution{suffix}.c')
    exe_file = os.path.join(tmpdir, f'solution{suffix}')

    with open(src_file, 'w') as f:
        f.write(full_code)

    try:
        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm', '-w', '-O2'],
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
    student_code = response.code

    if not student_code.strip():
        return (False, {"score": 0.0, "compiled": False, "error": "No code found"}, 0.0, None)

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_code = get_reference_code()
        ref_success, ref_output, ref_error = run_code(ref_code, tmpdir, "_ref")
        ref_time = parse_perf_time(ref_output) if ref_success else float('inf')

        # Run student code
        student_success, student_output, student_error = run_code(student_code, tmpdir, "_student")

        if not student_success:
            return (False, {"score": 0.0, "compiled": False, "error": student_error}, 0.0, None)

        # Parse correctness score
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', student_output)
        if not score_match:
            return (False, {"score": 0.0, "compiled": True, "error": "Could not parse score", "output": student_output}, 0.0, None)

        passed_tests = int(score_match.group(1))
        total = int(score_match.group(2))
        correctness_score = passed_tests / total if total > 0 else 0.0

        # Parse performance time
        student_time = parse_perf_time(student_output)

        # Calculate performance score based on ratio to reference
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
        else:
            perf_score = 0.0

        # Final score: 70% correctness + 30% performance
        final_score = 0.7 * correctness_score + 0.3 * perf_score
        passed = final_score >= 0.5

        return (passed, {
            "score": final_score,
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "student_time": student_time,
            "ref_time": ref_time,
            "time_ratio": student_time / ref_time if ref_time > 0 else float('inf'),
            "compiled": True,
            "passed": passed_tests,
            "total": total,
            "output": student_output
        }, final_score, None)


if __name__ == "__main__":
    test_response = Response_structure(code="// Sample code")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
