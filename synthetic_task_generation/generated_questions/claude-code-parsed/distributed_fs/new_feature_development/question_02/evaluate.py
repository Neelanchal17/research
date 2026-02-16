#!/usr/bin/env python3
"""
Evaluation script for File Versioning with Version Vectors Implementation.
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

#define MAX_REPLICAS 8
#define MAX_REPLICA_ID 32
#define MAX_FILES 16
#define MAX_VERSIONS_PER_FILE 8
#define MAX_DATA_SIZE 128

/* Version comparison results */
#define VR_EQUAL     0
#define VR_DOMINATES 1
#define VR_DOMINATED 2
#define VR_CONCURRENT 3

typedef struct {
    char replica_ids[MAX_REPLICAS][MAX_REPLICA_ID];
    int counters[MAX_REPLICAS];
    int num_replicas;
} version_vector_t;

typedef struct {
    int version_id;
    version_vector_t vector;
    uint8_t data[MAX_DATA_SIZE];
    size_t data_len;
    double created_at;
    char created_by[MAX_REPLICA_ID];
    bool valid;
} file_version_t;

typedef struct {
    uint32_t inode_num;
    file_version_t versions[MAX_VERSIONS_PER_FILE];
    int version_count;
    bool in_use;
} versioned_file_t;

typedef struct {
    char replica_id[MAX_REPLICA_ID];
    versioned_file_t files[MAX_FILES];
    int file_count;
} versioned_fs_t;

/* Helper function to get current time as double */
static inline double get_current_time(void) {
    struct timespec ts;
    clock_gettime(CLOCK_REALTIME, &ts);
    return ts.tv_sec + ts.tv_nsec / 1e9;
}

/* Helper to find or add replica in version vector */
static inline int vv_get_or_add_replica(version_vector_t *vv, const char *replica_id) {
    for (int i = 0; i < vv->num_replicas; i++) {
        if (strcmp(vv->replica_ids[i], replica_id) == 0) {
            return i;
        }
    }
    if (vv->num_replicas < MAX_REPLICAS) {
        strncpy(vv->replica_ids[vv->num_replicas], replica_id, MAX_REPLICA_ID - 1);
        vv->counters[vv->num_replicas] = 0;
        return vv->num_replicas++;
    }
    return -1;
}

/* Helper to get counter for a replica (0 if not present) */
static inline int vv_get_counter(version_vector_t *vv, const char *replica_id) {
    for (int i = 0; i < vv->num_replicas; i++) {
        if (strcmp(vv->replica_ids[i], replica_id) == 0) {
            return vv->counters[i];
        }
    }
    return 0;
}

"""

TEST_HARNESS = """

/* Static allocation to avoid stack overflow */
static versioned_fs_t vfs, vfs2, vfs3;

int main() {
    int passed = 0;
    file_version_t v1, v2, version_out;

    /* Test 1: Create file */
    vfs_init(&vfs, "replica_A");
    if (vfs_create_file(&vfs, 100, (uint8_t*)"initial content", 15, &v1) == 0 &&
        vv_get_counter(&v1.vector, "replica_A") == 1 &&
        v1.data_len == 15 &&
        memcmp(v1.data, "initial content", 15) == 0) {
        printf("Test 1 (Create file): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (Create file): FAIL\\n");
    }

    /* Test 2: Update file */
    if (vfs_update_file(&vfs, 100, (uint8_t*)"updated content", 15, &v2) == 0 &&
        vv_get_counter(&v2.vector, "replica_A") == 2 &&
        v2.version_id > v1.version_id) {
        printf("Test 2 (Update file): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (Update file): FAIL\\n");
    }

    /* Test 3: Version history */
    int count = vfs_get_version_count(&vfs, 100);
    if (count == 2) {
        printf("Test 3 (Version history): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (Version history): FAIL\\n");
    }

    /* Test 4: Compare versions - dominates */
    int rel = vfs_compare_versions(&v2.vector, &v1.vector);
    if (rel == VR_DOMINATES) {
        printf("Test 4 (Compare dominates): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (Compare dominates): FAIL\\n");
    }

    /* Test 5: Compare versions - concurrent */
    version_vector_t vec_a = {0}, vec_b = {0};
    int idx_a = vv_get_or_add_replica(&vec_a, "replica_A");
    int idx_b = vv_get_or_add_replica(&vec_a, "replica_B");
    vec_a.counters[idx_a] = 2;
    vec_a.counters[idx_b] = 1;

    idx_a = vv_get_or_add_replica(&vec_b, "replica_A");
    idx_b = vv_get_or_add_replica(&vec_b, "replica_B");
    vec_b.counters[idx_a] = 1;
    vec_b.counters[idx_b] = 2;

    rel = vfs_compare_versions(&vec_a, &vec_b);
    if (rel == VR_CONCURRENT) {
        printf("Test 5 (Compare concurrent): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (Compare concurrent): FAIL\\n");
    }

    /* Test 6: Receive remote version without conflict */
    memset(&vfs2, 0, sizeof(vfs2));
    vfs_init(&vfs2, "replica_B");
    vfs_create_file(&vfs2, 200, (uint8_t*)"file from B", 11, &v1);

    file_version_t remote_v = {0};
    remote_v.version_id = 2;
    remote_v.vector.num_replicas = 1;
    strncpy(remote_v.vector.replica_ids[0], "replica_B", MAX_REPLICA_ID);
    remote_v.vector.counters[0] = 2;
    memcpy(remote_v.data, "remote data", 11);
    remote_v.data_len = 11;
    remote_v.created_at = get_current_time();
    strncpy(remote_v.created_by, "replica_B", MAX_REPLICA_ID);
    remote_v.valid = true;

    file_version_t conflicting[2];
    int conflict = vfs_receive_remote_version(&vfs2, 200, &remote_v, conflicting);
    if (conflict == 0) {
        printf("Test 6 (Receive without conflict): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (Receive without conflict): FAIL\\n");
    }

    /* Test 7: Detect conflict */
    memset(&vfs3, 0, sizeof(vfs3));
    vfs_init(&vfs3, "replica_C");
    vfs_create_file(&vfs3, 300, (uint8_t*)"initial", 7, &v1);
    vfs_update_file(&vfs3, 300, (uint8_t*)"local update", 12, &v2);

    file_version_t concurrent_v = {0};
    concurrent_v.version_id = 2;
    concurrent_v.vector.num_replicas = 1;
    strncpy(concurrent_v.vector.replica_ids[0], "replica_D", MAX_REPLICA_ID);
    concurrent_v.vector.counters[0] = 2;
    memcpy(concurrent_v.data, "concurrent update", 17);
    concurrent_v.data_len = 17;
    concurrent_v.created_at = get_current_time();
    strncpy(concurrent_v.created_by, "replica_D", MAX_REPLICA_ID);
    concurrent_v.valid = true;

    conflict = vfs_receive_remote_version(&vfs3, 300, &concurrent_v, conflicting);
    if (conflict == 1) {
        printf("Test 7 (Detect conflict): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (Detect conflict): FAIL\\n");
    }

    /* Test 8: Merge versions */
    file_version_t merged;
    if (conflict == 1 &&
        vfs_merge_versions(&vfs3, 300, conflicting, (uint8_t*)"merged", 6, &merged) == 0 &&
        vv_get_counter(&merged.vector, "replica_C") >= 1 &&
        vv_get_counter(&merged.vector, "replica_D") >= 1) {
        printf("Test 8 (Merge versions): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (Merge versions): FAIL\\n");
    }

    /* Test 9: Edge case - compare equal version vectors */
    version_vector_t vec_eq1 = {0}, vec_eq2 = {0};
    int idx_eq = vv_get_or_add_replica(&vec_eq1, "replica_X");
    vec_eq1.counters[idx_eq] = 5;
    idx_eq = vv_get_or_add_replica(&vec_eq2, "replica_X");
    vec_eq2.counters[idx_eq] = 5;
    rel = vfs_compare_versions(&vec_eq1, &vec_eq2);
    if (rel == VR_EQUAL) {
        printf("Test 9 (Compare equal vectors): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (Compare equal vectors): FAIL\\n");
    }

    /* Test 10: Edge case - update non-existent file returns error */
    versioned_fs_t vfs_empty;
    vfs_init(&vfs_empty, "replica_E");
    if (vfs_update_file(&vfs_empty, 999, (uint8_t*)"data", 4, &v1) < 0) {
        printf("Test 10 (Update nonexistent file): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (Update nonexistent file): FAIL\\n");
    }

    /* Test 11: Edge case - get version count of non-existent file returns 0 */
    if (vfs_get_version_count(&vfs_empty, 888) == 0) {
        printf("Test 11 (Version count nonexistent): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (Version count nonexistent): FAIL\\n");
    }

    /* Test 12: Stress test - rapid sequential updates */
    versioned_fs_t vfs_stress;
    vfs_init(&vfs_stress, "stress_replica");
    vfs_create_file(&vfs_stress, 500, (uint8_t*)"initial", 7, &v1);
    int stress_ok = 1;
    for (int i = 0; i < 6; i++) {  /* MAX_VERSIONS_PER_FILE = 8, so 7 updates total */
        char data[32];
        snprintf(data, sizeof(data), "update_%d", i);
        if (vfs_update_file(&vfs_stress, 500, (uint8_t*)data, strlen(data), &v2) != 0) {
            stress_ok = 0;
            break;
        }
    }
    int vc = vfs_get_version_count(&vfs_stress, 500);
    if (stress_ok && vc == 7 && vv_get_counter(&v2.vector, "stress_replica") == 7) {
        printf("Test 12 (Sequential updates stress): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (Sequential updates stress): FAIL\\n");
    }

    /* Test 13: Multi-replica version vector - complex merge scenario */
    versioned_fs_t vfs_merge1, vfs_merge2;
    vfs_init(&vfs_merge1, "merge_A");
    vfs_init(&vfs_merge2, "merge_B");

    /* Create same file on both replicas with independent updates */
    file_version_t ma1, ma2, mb1, mb2;
    vfs_create_file(&vfs_merge1, 600, (uint8_t*)"A_init", 6, &ma1);
    vfs_update_file(&vfs_merge1, 600, (uint8_t*)"A_update1", 9, &ma2);

    vfs_create_file(&vfs_merge2, 600, (uint8_t*)"B_init", 6, &mb1);
    vfs_update_file(&vfs_merge2, 600, (uint8_t*)"B_update1", 9, &mb2);

    /* These should be concurrent */
    rel = vfs_compare_versions(&ma2.vector, &mb2.vector);
    if (rel == VR_CONCURRENT) {
        printf("Test 13 (Multi-replica concurrent detection): PASS\\n");
        passed++;
    } else {
        printf("Test 13 (Multi-replica concurrent detection): FAIL\\n");
    }

    /* Test 14: Version vector dominance chain */
    version_vector_t chain_a = {0}, chain_b = {0}, chain_c = {0};
    int idx;
    /* chain_a: {R1:1, R2:1} */
    idx = vv_get_or_add_replica(&chain_a, "R1");
    chain_a.counters[idx] = 1;
    idx = vv_get_or_add_replica(&chain_a, "R2");
    chain_a.counters[idx] = 1;

    /* chain_b: {R1:2, R2:2} - dominates chain_a */
    idx = vv_get_or_add_replica(&chain_b, "R1");
    chain_b.counters[idx] = 2;
    idx = vv_get_or_add_replica(&chain_b, "R2");
    chain_b.counters[idx] = 2;

    /* chain_c: {R1:3, R2:3} - dominates chain_b */
    idx = vv_get_or_add_replica(&chain_c, "R1");
    chain_c.counters[idx] = 3;
    idx = vv_get_or_add_replica(&chain_c, "R2");
    chain_c.counters[idx] = 3;

    int b_dom_a = (vfs_compare_versions(&chain_b, &chain_a) == VR_DOMINATES);
    int c_dom_b = (vfs_compare_versions(&chain_c, &chain_b) == VR_DOMINATES);
    int c_dom_a = (vfs_compare_versions(&chain_c, &chain_a) == VR_DOMINATES);
    int a_by_c = (vfs_compare_versions(&chain_a, &chain_c) == VR_DOMINATED);

    if (b_dom_a && c_dom_b && c_dom_a && a_by_c) {
        printf("Test 14 (Dominance chain transitivity): PASS\\n");
        passed++;
    } else {
        printf("Test 14 (Dominance chain transitivity): FAIL\\n");
    }

    /* Test 15: Merge creates proper combined vector */
    versioned_fs_t vfs_m;
    vfs_init(&vfs_m, "merger");
    vfs_create_file(&vfs_m, 700, (uint8_t*)"init", 4, &v1);

    /* Create two concurrent versions with different replica counters */
    file_version_t conflict_local, conflict_remote;
    vfs_update_file(&vfs_m, 700, (uint8_t*)"local_v", 7, &conflict_local);

    /* Simulate remote version */
    file_version_t remote_conflict = {0};
    remote_conflict.version_id = 3;
    remote_conflict.vector.num_replicas = 1;
    strncpy(remote_conflict.vector.replica_ids[0], "remote_node", MAX_REPLICA_ID);
    remote_conflict.vector.counters[0] = 5;
    memcpy(remote_conflict.data, "remote_data", 11);
    remote_conflict.data_len = 11;
    remote_conflict.valid = true;

    file_version_t merge_pair[2];
    int conf_ret = vfs_receive_remote_version(&vfs_m, 700, &remote_conflict, merge_pair);

    file_version_t merged_v;
    if (conf_ret == 1) {
        vfs_merge_versions(&vfs_m, 700, merge_pair, (uint8_t*)"merged_result", 13, &merged_v);
        /* Merged vector should have both merger and remote_node counters */
        int has_merger = (vv_get_counter(&merged_v.vector, "merger") >= 1);
        int has_remote = (vv_get_counter(&merged_v.vector, "remote_node") >= 1);
        if (has_merger && has_remote) {
            printf("Test 15 (Merge vector combination): PASS\\n");
            passed++;
        } else {
            printf("Test 15 (Merge vector combination): FAIL\\n");
        }
    } else {
        printf("Test 15 (Merge vector combination): FAIL - no conflict detected\\n");
    }

    /* Test 16: Version limit handling */
    versioned_fs_t vfs_limit;
    vfs_init(&vfs_limit, "limit_test");
    vfs_create_file(&vfs_limit, 800, (uint8_t*)"init", 4, &v1);
    /* Fill up to max versions */
    int update_count = 0;
    for (int i = 0; i < MAX_VERSIONS_PER_FILE; i++) {
        char buf[32];
        snprintf(buf, sizeof(buf), "v%d", i);
        if (vfs_update_file(&vfs_limit, 800, (uint8_t*)buf, strlen(buf), &v2) == 0) {
            update_count++;
        }
    }
    /* Should have created 1 + 7 = 8 max (or stopped at limit) */
    int final_count = vfs_get_version_count(&vfs_limit, 800);
    if (final_count == MAX_VERSIONS_PER_FILE && update_count == MAX_VERSIONS_PER_FILE - 1) {
        printf("Test 16 (Version limit handling): PASS\\n");
        passed++;
    } else {
        printf("Test 16 (Version limit handling): FAIL - count=%d, updates=%d\\n", final_count, update_count);
    }

    printf("Score: %d/16\\n", passed);

    /* Performance test */
    {
        versioned_fs_t perf_vfs;
        file_version_t perf_v;
        struct timespec perf_ts_start, perf_ts_end;

        vfs_init(&perf_vfs, "perf_replica");
        for (int i = 0; i < 50; i++) {
            vfs_create_file(&perf_vfs, 2000 + i, (uint8_t*)"init", 4, &perf_v);
        }

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < 10000; i++) {
            vfs_update_file(&perf_vfs, 2000 + (i % 50), (uint8_t*)"updated", 7, &perf_v);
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
