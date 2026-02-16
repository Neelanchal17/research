#!/usr/bin/env python3
"""
Evaluation script for Client Failover with Session Migration Implementation.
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

#define MAX_SESSIONS 64
#define MAX_OPEN_FILES 32
#define MAX_SESSION_ID 64
#define MAX_CLIENT_ID 64
#define MAX_SERVER_ID 64
#define MAX_MODE_LEN 8

/* Session states */
#define SESSION_STATE_ACTIVE    0
#define SESSION_STATE_MIGRATING 1
#define SESSION_STATE_FAILED    2
#define SESSION_STATE_RECOVERED 3

typedef struct {
    uint32_t volume_id;
    uint32_t inode_num;
    uint32_t generation;
} file_handle_t;

typedef struct {
    file_handle_t file_handle;
    char mode[MAX_MODE_LEN];  /* "r", "w", "rw" */
    int64_t position;
    bool lock_held;
    bool in_use;
} open_file_t;

typedef struct {
    char session_id[MAX_SESSION_ID];
    char client_id[MAX_CLIENT_ID];
    char server_id[MAX_SERVER_ID];
    int state;  /* SESSION_STATE_* */
    double created_at;
    double last_active;
    open_file_t open_files[MAX_OPEN_FILES];
    int open_file_count;
    int sequence_num;
    bool in_use;
} session_t;

typedef struct {
    char server_id[MAX_SERVER_ID];
    int session_count;
    session_t sessions[MAX_SESSIONS];
} session_manager_t;

/* Serialized session for migration */
typedef struct {
    char session_id[MAX_SESSION_ID];
    char client_id[MAX_CLIENT_ID];
    char server_id[MAX_SERVER_ID];
    int state;
    double created_at;
    double last_active;
    int sequence_num;
    int open_file_count;
    open_file_t open_files[MAX_OPEN_FILES];
} serialized_session_t;

/* Helper function to get current time as double */
static inline double get_current_time(void) {
    struct timespec ts;
    clock_gettime(CLOCK_REALTIME, &ts);
    return ts.tv_sec + ts.tv_nsec / 1e9;
}

/* Simple session ID generator */
static int session_id_counter = 0;
static inline void generate_session_id(char *buf, size_t size) {
    snprintf(buf, size, "session_%d_%ld", session_id_counter++, (long)time(NULL));
}

"""

TEST_HARNESS = """

/* Helper to find open file by inode in session */
static open_file_t* find_open_file_in_session(session_t *session, uint32_t inode_num) {
    for (int i = 0; i < MAX_OPEN_FILES; i++) {
        if (session->open_files[i].in_use &&
            session->open_files[i].file_handle.inode_num == inode_num) {
            return &session->open_files[i];
        }
    }
    return NULL;
}

int main() {
    int passed = 0;
    session_manager_t mgr;
    session_t session, session_out;
    serialized_session_t serialized_data;
    char expired_ids[MAX_SESSIONS][MAX_SESSION_ID];

    /* Test 1: Create session */
    session_manager_init(&mgr, "server1");
    if (create_session(&mgr, "client1", &session) == 0 &&
        strcmp(session.client_id, "client1") == 0 &&
        session.state == SESSION_STATE_ACTIVE) {
        printf("Test 1 (Create session): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (Create session): FAIL\\n");
    }

    /* Test 2: Open file */
    file_handle_t fh = {1, 100, 1};
    if (open_file(&mgr, session.session_id, &fh, "rw") == 0) {
        if (get_session(&mgr, session.session_id, &session_out) == 0) {
            open_file_t *of = find_open_file_in_session(&session_out, 100);
            if (of != NULL && of->in_use) {
                printf("Test 2 (Open file): PASS\\n");
                passed++;
            } else {
                printf("Test 2 (Open file): FAIL - file not found in session\\n");
            }
        } else {
            printf("Test 2 (Open file): FAIL - get_session failed\\n");
        }
    } else {
        printf("Test 2 (Open file): FAIL - open_file returned error\\n");
    }

    /* Test 3: Update position */
    if (update_position(&mgr, session.session_id, 100, 1024) == 0) {
        if (get_session(&mgr, session.session_id, &session_out) == 0) {
            open_file_t *of = find_open_file_in_session(&session_out, 100);
            if (of != NULL && of->position == 1024) {
                printf("Test 3 (Update position): PASS\\n");
                passed++;
            } else {
                printf("Test 3 (Update position): FAIL - position mismatch\\n");
            }
        } else {
            printf("Test 3 (Update position): FAIL - get_session failed\\n");
        }
    } else {
        printf("Test 3 (Update position): FAIL - update_position returned error\\n");
    }

    /* Test 4: Acquire lock */
    if (acquire_lock(&mgr, session.session_id, 100) == 0) {
        if (get_session(&mgr, session.session_id, &session_out) == 0) {
            open_file_t *of = find_open_file_in_session(&session_out, 100);
            if (of != NULL && of->lock_held) {
                printf("Test 4 (Acquire lock): PASS\\n");
                passed++;
            } else {
                printf("Test 4 (Acquire lock): FAIL - lock not held\\n");
            }
        } else {
            printf("Test 4 (Acquire lock): FAIL - get_session failed\\n");
        }
    } else {
        printf("Test 4 (Acquire lock): FAIL - acquire_lock returned error\\n");
    }

    /* Test 5: Serialize session */
    if (serialize_session(&mgr, session.session_id, &serialized_data) == 0 &&
        strlen(serialized_data.session_id) > 0 &&
        serialized_data.open_file_count > 0) {
        printf("Test 5 (Serialize session): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (Serialize session): FAIL\\n");
    }

    /* Test 6: Initiate migration */
    if (initiate_migration(&mgr, session.session_id, "server2") == 0) {
        if (get_session(&mgr, session.session_id, &session_out) == 0 &&
            session_out.state == SESSION_STATE_MIGRATING) {
            printf("Test 6 (Initiate migration): PASS\\n");
            passed++;
        } else {
            printf("Test 6 (Initiate migration): FAIL - state not MIGRATING\\n");
        }
    } else {
        printf("Test 6 (Initiate migration): FAIL - initiate_migration returned error\\n");
    }

    /* Test 7: Deserialize session on new server */
    session_manager_t mgr2;
    session_manager_init(&mgr2, "server2");
    session_t restored;
    if (deserialize_session(&mgr2, &serialized_data, &restored) == 0 &&
        strcmp(restored.client_id, "client1") == 0) {
        open_file_t *of = find_open_file_in_session(&restored, 100);
        if (of != NULL && of->in_use) {
            printf("Test 7 (Deserialize session): PASS\\n");
            passed++;
        } else {
            printf("Test 7 (Deserialize session): FAIL - open file not restored\\n");
        }
    } else {
        printf("Test 7 (Deserialize session): FAIL\\n");
    }

    /* Test 8: Complete migration */
    if (complete_migration(&mgr2, restored.session_id) == 0) {
        if (get_session(&mgr2, restored.session_id, &session_out) == 0 &&
            session_out.state == SESSION_STATE_RECOVERED) {
            printf("Test 8 (Complete migration): PASS\\n");
            passed++;
        } else {
            printf("Test 8 (Complete migration): FAIL - state not RECOVERED\\n");
        }
    } else {
        printf("Test 8 (Complete migration): FAIL - complete_migration returned error\\n");
    }

    /* Test 9: Heartbeat */
    double old_time = restored.last_active;
    usleep(100000);  /* Sleep 0.1 seconds */
    if (heartbeat(&mgr2, restored.session_id) == 0) {
        if (get_session(&mgr2, restored.session_id, &session_out) == 0 &&
            session_out.last_active > old_time) {
            printf("Test 9 (Heartbeat): PASS\\n");
            passed++;
        } else {
            printf("Test 9 (Heartbeat): FAIL - last_active not updated\\n");
        }
    } else {
        printf("Test 9 (Heartbeat): FAIL - heartbeat returned error\\n");
    }

    /* Test 10: Expire inactive sessions */
    session_manager_t mgr3;
    session_manager_init(&mgr3, "server3");
    session_t old_session;
    create_session(&mgr3, "oldclient", &old_session);
    usleep(200000);  /* Sleep 0.2 seconds */
    int expired_count = expire_inactive_sessions(&mgr3, 0.1, expired_ids, MAX_SESSIONS);
    int found_expired = 0;
    for (int i = 0; i < expired_count; i++) {
        if (strcmp(expired_ids[i], old_session.session_id) == 0) {
            found_expired = 1;
            break;
        }
    }
    session_t check_session;
    if (found_expired && get_session(&mgr3, old_session.session_id, &check_session) < 0) {
        printf("Test 10 (Expire inactive sessions): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (Expire inactive sessions): FAIL\\n");
    }

    /* Test 11: Stress test - 50 sessions with multiple open files */
    session_manager_t mgr_stress;
    session_manager_init(&mgr_stress, "stress_server");
    int stress_ok = 1;
    session_t stress_sessions[50];
    for (int i = 0; i < 50 && stress_ok; i++) {
        char cname[MAX_CLIENT_ID];
        snprintf(cname, MAX_CLIENT_ID, "stress_cli_%d", i);
        if (create_session(&mgr_stress, cname, &stress_sessions[i]) != 0) {
            stress_ok = 0;
            break;
        }
        /* Open 3 files per session */
        for (int f = 0; f < 3; f++) {
            file_handle_t fh = {1, (uint32_t)(i * 100 + f), 1};
            if (open_file(&mgr_stress, stress_sessions[i].session_id, &fh, "rw") != 0) {
                stress_ok = 0;
                break;
            }
        }
    }
    /* Verify a random session */
    session_t verify_stress;
    if (stress_ok && get_session(&mgr_stress, stress_sessions[25].session_id, &verify_stress) == 0 &&
        verify_stress.open_file_count == 3) {
        printf("Test 11 (50 sessions stress): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (50 sessions stress): FAIL\\n");
    }

    /* Test 12: Session with many open files */
    session_manager_t mgr_many_files;
    session_manager_init(&mgr_many_files, "many_files_server");
    session_t many_sess;
    create_session(&mgr_many_files, "many_files_client", &many_sess);
    int files_ok = 1;
    for (int f = 0; f < MAX_OPEN_FILES && files_ok; f++) {
        file_handle_t fh = {1, (uint32_t)(1000 + f), 1};
        if (open_file(&mgr_many_files, many_sess.session_id, &fh, "r") != 0) {
            files_ok = 0;
        }
    }
    session_t verify_many;
    get_session(&mgr_many_files, many_sess.session_id, &verify_many);
    if (files_ok && verify_many.open_file_count == MAX_OPEN_FILES) {
        printf("Test 12 (Max open files): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (Max open files): FAIL - count=%d\\n", verify_many.open_file_count);
    }

    /* Test 13: Migration preserves all state */
    session_manager_t mgr_full;
    session_manager_init(&mgr_full, "full_server");
    session_t full_sess;
    create_session(&mgr_full, "full_client", &full_sess);

    /* Open files and set various states */
    file_handle_t fh1 = {1, 2001, 1};
    file_handle_t fh2 = {1, 2002, 1};
    file_handle_t fh3 = {1, 2003, 1};
    open_file(&mgr_full, full_sess.session_id, &fh1, "rw");
    open_file(&mgr_full, full_sess.session_id, &fh2, "r");
    open_file(&mgr_full, full_sess.session_id, &fh3, "w");
    update_position(&mgr_full, full_sess.session_id, 2001, 1024);
    update_position(&mgr_full, full_sess.session_id, 2002, 512);
    acquire_lock(&mgr_full, full_sess.session_id, 2001);

    /* Serialize */
    serialized_session_t full_serial;
    serialize_session(&mgr_full, full_sess.session_id, &full_serial);

    /* Migrate to new server */
    session_manager_t mgr_new;
    session_manager_init(&mgr_new, "new_server");
    session_t migrated;
    deserialize_session(&mgr_new, &full_serial, &migrated);
    complete_migration(&mgr_new, migrated.session_id);

    /* Verify all state preserved */
    open_file_t *mig_of1 = find_open_file_in_session(&migrated, 2001);
    int state_ok = (mig_of1 != NULL && mig_of1->position == 1024 && mig_of1->lock_held);
    open_file_t *mig_of2 = find_open_file_in_session(&migrated, 2002);
    state_ok = state_ok && (mig_of2 != NULL && mig_of2->position == 512);

    if (state_ok && migrated.open_file_count == 3) {
        printf("Test 13 (Migration state preservation): PASS\\n");
        passed++;
    } else {
        printf("Test 13 (Migration state preservation): FAIL\\n");
    }

    /* Test 14: Get client sessions */
    session_manager_t mgr_multi_sess;
    session_manager_init(&mgr_multi_sess, "multi_server");
    for (int i = 0; i < 5; i++) {
        session_t ms;
        create_session(&mgr_multi_sess, "multi_client", &ms);
    }
    session_t client_sessions[MAX_SESSIONS];
    int client_sess_count = get_client_sessions(&mgr_multi_sess, "multi_client", client_sessions, MAX_SESSIONS);
    if (client_sess_count == 5) {
        printf("Test 14 (Get client sessions): PASS\\n");
        passed++;
    } else {
        printf("Test 14 (Get client sessions): FAIL - count=%d\\n", client_sess_count);
    }

    /* Test 15: Close file and verify count */
    session_manager_t mgr_close;
    session_manager_init(&mgr_close, "close_server");
    session_t close_sess;
    create_session(&mgr_close, "close_client", &close_sess);

    file_handle_t close_fh1 = {1, 3001, 1};
    file_handle_t close_fh2 = {1, 3002, 1};
    file_handle_t close_fh3 = {1, 3003, 1};
    open_file(&mgr_close, close_sess.session_id, &close_fh1, "r");
    open_file(&mgr_close, close_sess.session_id, &close_fh2, "r");
    open_file(&mgr_close, close_sess.session_id, &close_fh3, "r");

    /* Close middle file */
    close_file(&mgr_close, close_sess.session_id, 3002);

    session_t verify_close;
    get_session(&mgr_close, close_sess.session_id, &verify_close);

    /* Should have 2 files, and 3002 should be gone */
    open_file_t *closed_of = find_open_file_in_session(&verify_close, 3002);
    if (verify_close.open_file_count == 2 && closed_of == NULL) {
        printf("Test 15 (Close file): PASS\\n");
        passed++;
    } else {
        printf("Test 15 (Close file): FAIL\\n");
    }

    printf("Score: %d/15\\n", passed);

    /* Performance test - use static allocation to avoid stack overflow */
    {
        static session_manager_t perf_mgr;
        static session_t perf_session, perf_out;
        static file_handle_t perf_fh;
        struct timespec perf_ts_start, perf_ts_end;

        session_manager_init(&perf_mgr, "perf_server");
        /* Pre-populate with sessions */
        for (int i = 0; i < 50; i++) {
            char cname[MAX_CLIENT_ID];
            snprintf(cname, MAX_CLIENT_ID, "perf_cli_%d", i);
            create_session(&perf_mgr, cname, &perf_session);
            perf_fh = (file_handle_t){1, (uint32_t)(5000 + i), 1};
            open_file(&perf_mgr, perf_session.session_id, &perf_fh, "rw");
        }

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < 20000; i++) {
            get_session(&perf_mgr, perf_mgr.sessions[25].session_id, &perf_out);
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
