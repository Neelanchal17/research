#!/usr/bin/env python3
"""
Evaluation script for Directory Change Notifications Implementation.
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
#include <unistd.h>

typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;

#define MAX_WATCHES 64
#define MAX_CLIENTS 16
#define MAX_EVENTS_PER_CLIENT 100
#define MAX_CLIENT_ID 64
#define MAX_NAME_LEN 128

/* Event type flags */
#define EVENT_CREATE     0x01
#define EVENT_DELETE     0x02
#define EVENT_MODIFY     0x04
#define EVENT_ATTRIB     0x08
#define EVENT_MOVE_FROM  0x10
#define EVENT_MOVE_TO    0x20
#define EVENT_CLOSE_WRITE 0x40
#define EVENT_RENAME     0x80
#define EVENT_ALL        0xFF

typedef struct {
    int wd;                         /* Watch descriptor ID */
    char client_id[MAX_CLIENT_ID];
    uint32_t inode_num;
    uint32_t mask;                  /* Event types to watch for */
    bool recursive;
    bool in_use;
} watch_descriptor_t;

typedef struct {
    int wd;                         /* Watch descriptor that triggered this */
    uint32_t mask;                  /* Event type */
    char name[MAX_NAME_LEN];        /* Name of file/dir that triggered event */
    uint32_t inode_num;             /* Directory being watched */
    double timestamp;
    bool in_use;
} event_t;

typedef struct {
    char client_id[MAX_CLIENT_ID];
    event_t events[MAX_EVENTS_PER_CLIENT];
    int head;                       /* Index of first event */
    int tail;                       /* Index after last event */
    int count;                      /* Number of events in queue */
    void (*callback)(event_t *event, void *user_data);
    void *user_data;
    bool in_use;
} client_queue_t;

typedef struct {
    int max_queued_events;
    int next_wd;
    watch_descriptor_t watches[MAX_WATCHES];
    client_queue_t client_queues[MAX_CLIENTS];
} notification_manager_t;

/* Helper function to get current time as double */
static inline double get_current_time(void) {
    struct timespec ts;
    clock_gettime(CLOCK_REALTIME, &ts);
    return ts.tv_sec + ts.tv_nsec / 1e9;
}

"""

TEST_HARNESS = """

/* Global variable for callback test */
static event_t callback_events[100];
static int callback_event_count = 0;

void test_callback(event_t *event, void *user_data) {
    if (callback_event_count < 100) {
        callback_events[callback_event_count] = *event;
        callback_event_count++;
    }
}

int main() {
    int passed = 0;
    notification_manager_t *mgr = malloc(sizeof(notification_manager_t));
    notification_manager_t *mgr2 = malloc(sizeof(notification_manager_t));
    notification_manager_t *mgr3 = malloc(sizeof(notification_manager_t));
    watch_descriptor_t wd;
    watch_descriptor_t watches[MAX_WATCHES];
    event_t events[100];

    /* Test 1: Add watch */
    notification_manager_init(mgr, 1000);
    if (add_watch(mgr, "client1", 100, EVENT_CREATE | EVENT_DELETE, false, &wd) == 0 &&
        wd.wd > 0 &&
        strcmp(wd.client_id, "client1") == 0) {
        printf("Test 1 (Add watch): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (Add watch): FAIL\\n");
    }

    /* Test 2: Generate and receive event */
    int count = generate_event(mgr, 100, EVENT_CREATE, "newfile.txt");
    int event_count = get_pending_events(mgr, "client1", events, 100);
    if (count == 1 && event_count == 1 && strcmp(events[0].name, "newfile.txt") == 0) {
        printf("Test 2 (Generate/receive event): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (Generate/receive event): FAIL\\n");
    }

    /* Test 3: Event mask filtering - MODIFY not in mask */
    generate_event(mgr, 100, EVENT_MODIFY, "modified.txt");
    event_count = get_pending_events(mgr, "client1", events, 100);
    if (event_count == 0) {
        printf("Test 3 (Event mask filtering): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (Event mask filtering): FAIL\\n");
    }

    /* Test 4: Multiple watchers */
    add_watch(mgr, "client2", 100, EVENT_ALL, false, &wd);
    count = generate_event(mgr, 100, EVENT_DELETE, "deleted.txt");
    int e1_count = get_pending_events(mgr, "client1", events, 100);
    event_t events2[100];
    int e2_count = get_pending_events(mgr, "client2", events2, 100);
    if (count == 2 && e1_count == 1 && e2_count == 1) {
        printf("Test 4 (Multiple watchers): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (Multiple watchers): FAIL\\n");
    }

    /* Test 5: Remove watch */
    /* Save the wd from Test 1's watch */
    int saved_wd = 1;  /* First watch created */
    if (remove_watch(mgr, saved_wd) == 0) {
        generate_event(mgr, 100, EVENT_CREATE, "test.txt");
        event_count = get_pending_events(mgr, "client1", events, 100);
        if (event_count == 0) {
            printf("Test 5 (Remove watch): PASS\\n");
            passed++;
        } else {
            printf("Test 5 (Remove watch): FAIL\\n");
        }
    } else {
        printf("Test 5 (Remove watch): FAIL\\n");
    }

    /* Test 6: Get client watches */
    notification_manager_init(mgr2, 1000);
    add_watch(mgr2, "clientA", 200, EVENT_CREATE, false, &wd);
    add_watch(mgr2, "clientA", 201, EVENT_DELETE, false, &wd);
    add_watch(mgr2, "clientA", 202, EVENT_MODIFY, false, &wd);
    int watch_count = get_watches_for_client(mgr2, "clientA", watches, MAX_WATCHES);
    if (watch_count == 3) {
        printf("Test 6 (Get client watches): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (Get client watches): FAIL\\n");
    }

    /* Test 7: Peek events */
    generate_event(mgr2, 200, EVENT_CREATE, "peeked.txt");
    int peeked = peek_pending_events(mgr2, "clientA", events, 100);
    int remaining = get_pending_event_count(mgr2, "clientA");
    if (peeked == 1 && remaining == 1) {
        printf("Test 7 (Peek events): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (Peek events): FAIL\\n");
    }

    /* Test 8: Clear events */
    generate_event(mgr2, 200, EVENT_CREATE, "another.txt");
    int cleared = clear_events(mgr2, "clientA");
    remaining = get_pending_event_count(mgr2, "clientA");
    if (cleared >= 1 && remaining == 0) {
        printf("Test 8 (Clear events): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (Clear events): FAIL\\n");
    }

    /* Test 9: Callback */
    callback_event_count = 0;
    notification_manager_init(mgr3, 1000);
    add_watch(mgr3, "cb_client", 300, EVENT_ALL, false, &wd);
    set_event_callback(mgr3, "cb_client", test_callback, NULL);
    generate_event(mgr3, 300, EVENT_CREATE, "callback_test.txt");
    if (callback_event_count == 1 && strcmp(callback_events[0].name, "callback_test.txt") == 0) {
        printf("Test 9 (Callback): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (Callback): FAIL\\n");
    }

    /* Test 10: Remove client watches */
    int removed = remove_client_watches(mgr2, "clientA");
    watch_count = get_watches_for_client(mgr2, "clientA", watches, MAX_WATCHES);
    if (removed == 3 && watch_count == 0) {
        printf("Test 10 (Remove client watches): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (Remove client watches): FAIL\\n");
    }

    /* Test 11: Stress test - many watches and events */
    notification_manager_t *mgr_stress = (notification_manager_t*)calloc(1, sizeof(notification_manager_t));
    notification_manager_init(mgr_stress, 5000);
    int stress_ok = 1;
    /* Create 50 clients with 2 watches each */
    for (int i = 0; i < 50 && stress_ok; i++) {
        char client_name[MAX_CLIENT_ID];
        snprintf(client_name, MAX_CLIENT_ID, "stress_client_%d", i);
        watch_descriptor_t stress_wd;
        if (add_watch(mgr_stress, client_name, 400 + i, EVENT_ALL, false, &stress_wd) != 0) {
            stress_ok = 0;
        }
        if (add_watch(mgr_stress, client_name, 500 + i, EVENT_CREATE, false, &stress_wd) != 0) {
            stress_ok = 0;
        }
    }
    /* Generate events on several files */
    for (int i = 0; i < 25 && stress_ok; i++) {
        char fname[32];
        snprintf(fname, sizeof(fname), "stress_%d.txt", i);
        generate_event(mgr_stress, 400 + i, EVENT_CREATE, fname);
        generate_event(mgr_stress, 400 + i, EVENT_MODIFY, fname);
    }
    /* Verify first client got events */
    int stress_events = get_pending_event_count(mgr_stress, "stress_client_0");
    if (stress_ok && stress_events >= 2) {
        printf("Test 11 (Stress test watches/events): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (Stress test watches/events): FAIL\\n");
    }
    free(mgr_stress);

    /* Test 12: Event mask filtering */
    notification_manager_t *mgr_filter = (notification_manager_t*)calloc(1, sizeof(notification_manager_t));
    notification_manager_init(mgr_filter, 1000);
    watch_descriptor_t filter_wd;
    /* Watch only CREATE events */
    add_watch(mgr_filter, "filter_client", 600, EVENT_CREATE, false, &filter_wd);
    /* Generate all types of events */
    generate_event(mgr_filter, 600, EVENT_CREATE, "created.txt");
    generate_event(mgr_filter, 600, EVENT_MODIFY, "modified.txt");
    generate_event(mgr_filter, 600, EVENT_DELETE, "deleted.txt");
    generate_event(mgr_filter, 600, EVENT_RENAME, "renamed.txt");
    /* Should only have CREATE event */
    int filter_count = get_pending_event_count(mgr_filter, "filter_client");
    if (filter_count == 1) {
        event_t filter_events[10];
        get_pending_events(mgr_filter, "filter_client", filter_events, 10);
        if (filter_events[0].mask == EVENT_CREATE) {
            printf("Test 12 (Event mask filtering): PASS\\n");
            passed++;
        } else {
            printf("Test 12 (Event mask filtering): FAIL - wrong mask\\n");
        }
    } else {
        printf("Test 12 (Event mask filtering): FAIL - count=%d\\n", filter_count);
    }
    free(mgr_filter);

    /* Test 13: Multiple clients same inode */
    notification_manager_t *mgr_multi = (notification_manager_t*)calloc(1, sizeof(notification_manager_t));
    notification_manager_init(mgr_multi, 1000);
    watch_descriptor_t multi_wd;
    for (int i = 0; i < 10; i++) {
        char cname[MAX_CLIENT_ID];
        snprintf(cname, MAX_CLIENT_ID, "multi_cli_%d", i);
        add_watch(mgr_multi, cname, 700, EVENT_ALL, false, &multi_wd);
    }
    /* Generate one event - all 10 clients should receive it */
    int notified = generate_event(mgr_multi, 700, EVENT_CREATE, "shared.txt");
    int all_received = 1;
    for (int i = 0; i < 10; i++) {
        char cname[MAX_CLIENT_ID];
        snprintf(cname, MAX_CLIENT_ID, "multi_cli_%d", i);
        if (get_pending_event_count(mgr_multi, cname) != 1) {
            all_received = 0;
            break;
        }
    }
    if (notified == 10 && all_received) {
        printf("Test 13 (Multiple clients same inode): PASS\\n");
        passed++;
    } else {
        printf("Test 13 (Multiple clients same inode): FAIL\\n");
    }
    free(mgr_multi);

    /* Test 14: Event queue overflow handling */
    notification_manager_t *mgr_overflow = (notification_manager_t*)calloc(1, sizeof(notification_manager_t));
    notification_manager_init(mgr_overflow, 5);  /* Max 5 queued events */
    watch_descriptor_t overflow_wd;
    add_watch(mgr_overflow, "overflow_client", 800, EVENT_ALL, false, &overflow_wd);
    /* Generate more events than max */
    for (int i = 0; i < 10; i++) {
        char fname[32];
        snprintf(fname, sizeof(fname), "overflow_%d.txt", i);
        generate_event(mgr_overflow, 800, EVENT_CREATE, fname);
    }
    /* Should have at most max_queued_events */
    int overflow_count = get_pending_event_count(mgr_overflow, "overflow_client");
    if (overflow_count <= 5) {
        printf("Test 14 (Queue overflow handling): PASS\\n");
        passed++;
    } else {
        printf("Test 14 (Queue overflow handling): FAIL - count=%d\\n", overflow_count);
    }
    free(mgr_overflow);

    /* Test 15: Watch on different inodes independent */
    notification_manager_t *mgr_indep = (notification_manager_t*)calloc(1, sizeof(notification_manager_t));
    notification_manager_init(mgr_indep, 1000);
    watch_descriptor_t indep_wd1, indep_wd2;
    add_watch(mgr_indep, "indep_client", 900, EVENT_ALL, false, &indep_wd1);
    add_watch(mgr_indep, "indep_client", 901, EVENT_ALL, false, &indep_wd2);
    /* Event on 900 only */
    generate_event(mgr_indep, 900, EVENT_CREATE, "only900.txt");
    int indep_count = get_pending_event_count(mgr_indep, "indep_client");
    event_t indep_events[10];
    int got = get_pending_events(mgr_indep, "indep_client", indep_events, 10);
    int correct_inode = (got == 1 && indep_events[0].inode_num == 900);
    if (correct_inode) {
        printf("Test 15 (Independent watches): PASS\\n");
        passed++;
    } else {
        printf("Test 15 (Independent watches): FAIL\\n");
    }
    free(mgr_indep);

    free(mgr);
    free(mgr2);
    free(mgr3);

    printf("Score: %d/15\\n", passed);

    /* Performance test - use static allocation to avoid stack overflow */
    {
        static notification_manager_t *perf_mgr;
        perf_mgr = (notification_manager_t*)calloc(1, sizeof(notification_manager_t));
        watch_descriptor_t perf_wd;
        event_t perf_events[100];
        struct timespec perf_ts_start, perf_ts_end;

        notification_manager_init(perf_mgr, 5000);
        /* Create some watches */
        for (int i = 0; i < 50; i++) {
            char cname[MAX_CLIENT_ID];
            snprintf(cname, MAX_CLIENT_ID, "perf_cli_%d", i);
            add_watch(perf_mgr, cname, 1000 + i, EVENT_ALL, false, &perf_wd);
        }

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < 20000; i++) {
            generate_event(perf_mgr, 1000 + (i % 50), EVENT_CREATE, "test.txt");
            get_pending_event_count(perf_mgr, "perf_cli_25");
        }
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);

        double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
        printf("PERF_TIME: %f\\n", perf_time);
        free(perf_mgr);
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
