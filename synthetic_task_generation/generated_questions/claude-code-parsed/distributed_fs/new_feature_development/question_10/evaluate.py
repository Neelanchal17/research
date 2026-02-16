#!/usr/bin/env python3
"""
Evaluation script for Atomic Rename Operation Implementation.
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

#define MAX_INODES 256
#define MAX_NAME_LEN 64
#define MAX_CHILDREN 64
#define MAX_OPERATIONS 64

/* File types */
#define FILE_TYPE_REGULAR   0
#define FILE_TYPE_DIRECTORY 1

/* Rename result codes */
#define RENAME_SUCCESS          0
#define RENAME_SOURCE_NOT_FOUND 1
#define RENAME_DEST_EXISTS_DIR  2  /* Cannot overwrite non-empty dir */
#define RENAME_INVALID_OP       3
#define RENAME_CYCLE_DETECTED   4

typedef struct {
    char name[MAX_NAME_LEN];
    int inode_num;
    int file_type;
} dir_entry_t;

typedef struct {
    int op_id;
    int src_dir_inode;
    char src_name[MAX_NAME_LEN];
    int dst_dir_inode;
    char dst_name[MAX_NAME_LEN];
    double timestamp;
    bool completed;
} rename_operation_t;

typedef struct {
    int parent_inode;       /* -1 for root */
    char name[MAX_NAME_LEN];
    int file_type;
    bool in_use;
} inode_info_t;

typedef struct {
    int child_inode;
    char name[MAX_NAME_LEN];
    bool in_use;
} dir_child_t;

typedef struct {
    int next_inode;
    int next_op_id;
    inode_info_t inodes[MAX_INODES];
    dir_child_t dir_children[MAX_INODES][MAX_CHILDREN];  /* dir_inode -> children */
    rename_operation_t operations[MAX_OPERATIONS];
    int operation_count;
} rename_manager_t;

/* Helper function to get current time as double */
static inline double get_current_time(void) {
    struct timespec ts;
    clock_gettime(CLOCK_REALTIME, &ts);
    return ts.tv_sec + ts.tv_nsec / 1e9;
}

/* Helper function to lookup a file/directory by name in a parent directory */
static inline int lookup_by_name(rename_manager_t *mgr, int parent_inode, const char *name) {
    if (parent_inode < 0 || parent_inode >= MAX_INODES) return -1;
    for (int i = 0; i < MAX_CHILDREN; i++) {
        if (mgr->dir_children[parent_inode][i].in_use &&
            strcmp(mgr->dir_children[parent_inode][i].name, name) == 0) {
            return mgr->dir_children[parent_inode][i].child_inode;
        }
    }
    return -1;
}

"""

TEST_HARNESS = """

int main() {
    int passed = 0;
    rename_manager_t mgr;
    int inode, type;
    int root = 0;
    dir_entry_t entries[MAX_CHILDREN];

    /* Test 1: Basic rename within same directory */
    rename_manager_init(&mgr);
    int file_inode = create_file(&mgr, root, "oldname.txt", FILE_TYPE_REGULAR);
    int result = rename_file(&mgr, root, "oldname.txt", root, "newname.txt");
    int found_new = (lookup(&mgr, root, "newname.txt", &inode, &type) == 0);
    int not_found_old = (lookup(&mgr, root, "oldname.txt", &inode, &type) < 0);
    if (result == RENAME_SUCCESS && found_new && not_found_old) {
        printf("Test 1 (Basic rename): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (Basic rename): FAIL\\n");
    }

    /* Test 2: Rename with overwrite */
    create_file(&mgr, root, "target.txt", FILE_TYPE_REGULAR);
    create_file(&mgr, root, "source.txt", FILE_TYPE_REGULAR);
    result = rename_file(&mgr, root, "source.txt", root, "target.txt");
    found_new = (lookup(&mgr, root, "target.txt", &inode, &type) == 0);
    not_found_old = (lookup(&mgr, root, "source.txt", &inode, &type) < 0);
    if (result == RENAME_SUCCESS && found_new && not_found_old) {
        printf("Test 2 (Rename with overwrite): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (Rename with overwrite): FAIL\\n");
    }

    /* Test 3: Cross-directory rename */
    int dir1 = create_file(&mgr, root, "dir1", FILE_TYPE_DIRECTORY);
    int dir2 = create_file(&mgr, root, "dir2", FILE_TYPE_DIRECTORY);
    create_file(&mgr, dir1, "moveme.txt", FILE_TYPE_REGULAR);
    result = rename_file(&mgr, dir1, "moveme.txt", dir2, "moved.txt");
    found_new = (lookup(&mgr, dir2, "moved.txt", &inode, &type) == 0);
    not_found_old = (lookup(&mgr, dir1, "moveme.txt", &inode, &type) < 0);
    if (result == RENAME_SUCCESS && found_new && not_found_old) {
        printf("Test 3 (Cross-directory rename): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (Cross-directory rename): FAIL\\n");
    }

    /* Test 4: Directory rename */
    int subdir = create_file(&mgr, root, "olddir", FILE_TYPE_DIRECTORY);
    result = rename_file(&mgr, root, "olddir", root, "newdir");
    found_new = (lookup(&mgr, root, "newdir", &inode, &type) == 0);
    not_found_old = (lookup(&mgr, root, "olddir", &inode, &type) < 0);
    if (result == RENAME_SUCCESS && found_new && not_found_old) {
        printf("Test 4 (Directory rename): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (Directory rename): FAIL\\n");
    }

    /* Test 5: Cannot overwrite non-empty directory */
    int target_dir = create_file(&mgr, root, "targetdir", FILE_TYPE_DIRECTORY);
    create_file(&mgr, target_dir, "child.txt", FILE_TYPE_REGULAR);
    int source_dir = create_file(&mgr, root, "sourcedir", FILE_TYPE_DIRECTORY);
    result = rename_file(&mgr, root, "sourcedir", root, "targetdir");
    if (result == RENAME_DEST_EXISTS_DIR) {
        printf("Test 5 (Cannot overwrite non-empty dir): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (Cannot overwrite non-empty dir): FAIL\\n");
    }

    /* Test 6: Source not found */
    result = rename_file(&mgr, root, "nonexistent", root, "target");
    if (result == RENAME_SOURCE_NOT_FOUND) {
        printf("Test 6 (Source not found): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (Source not found): FAIL\\n");
    }

    /* Test 7: Cycle detection - moving parent into child */
    int parent = create_file(&mgr, root, "parent", FILE_TYPE_DIRECTORY);
    int child = create_file(&mgr, parent, "child", FILE_TYPE_DIRECTORY);
    result = rename_file(&mgr, root, "parent", child, "parent");
    if (result == RENAME_CYCLE_DETECTED) {
        printf("Test 7 (Cycle detection): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (Cycle detection): FAIL\\n");
    }

    /* Test 8: is_ancestor function */
    int grandchild = create_file(&mgr, child, "grandchild", FILE_TYPE_DIRECTORY);
    int is_anc = is_ancestor(&mgr, parent, grandchild);
    int not_anc = !is_ancestor(&mgr, grandchild, parent);
    if (is_anc && not_anc) {
        printf("Test 8 (is_ancestor): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (is_ancestor): FAIL\\n");
    }

    /* Test 9: is_directory_empty */
    int empty_dir = create_file(&mgr, root, "emptydir", FILE_TYPE_DIRECTORY);
    int nonempty_dir = create_file(&mgr, root, "nonempty", FILE_TYPE_DIRECTORY);
    create_file(&mgr, nonempty_dir, "file.txt", FILE_TYPE_REGULAR);
    int is_empty = is_directory_empty(&mgr, empty_dir);
    int is_notempty = !is_directory_empty(&mgr, nonempty_dir);
    if (is_empty && is_notempty) {
        printf("Test 9 (is_directory_empty): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (is_directory_empty): FAIL\\n");
    }

    /* Test 10: list_directory */
    int count = list_directory(&mgr, root, entries, MAX_CHILDREN);
    int found_newdir = 0;
    for (int i = 0; i < count; i++) {
        if (strcmp(entries[i].name, "newdir") == 0) {
            found_newdir = 1;
            break;
        }
    }
    if (count > 0 && found_newdir) {
        printf("Test 10 (list_directory): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (list_directory): FAIL\\n");
    }

    /* Test 11: Stress test - create deep directory structure */
    rename_manager_t mgr_stress;
    rename_manager_init(&mgr_stress);
    int stress_root = 0;  /* Use root directory */
    int stress_parent = create_file(&mgr_stress, stress_root, "stress_root", FILE_TYPE_DIRECTORY);
    int stress_ok = (stress_parent >= 0) ? 1 : 0;
    int stress_deepest = stress_parent;
    for (int i = 0; i < 30 && stress_ok; i++) {
        char dname[MAX_NAME_LEN];
        snprintf(dname, MAX_NAME_LEN, "dir_%d", i);
        int new_dir = create_file(&mgr_stress, stress_deepest, dname, FILE_TYPE_DIRECTORY);
        if (new_dir < 0) {
            stress_ok = 0;
            break;
        }
        stress_deepest = new_dir;
    }
    /* Verify ancestry */
    if (stress_ok && is_ancestor(&mgr_stress, stress_parent, stress_deepest)) {
        printf("Test 11 (Deep directory stress): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (Deep directory stress): FAIL\\n");
    }

    /* Test 12: Wide directory - many siblings */
    rename_manager_t mgr_wide;
    rename_manager_init(&mgr_wide);
    int wide_root = create_file(&mgr_wide, 0, "wide_root", FILE_TYPE_DIRECTORY);
    for (int i = 0; i < 50; i++) {
        char fname[MAX_NAME_LEN];
        snprintf(fname, MAX_NAME_LEN, "file_%d.txt", i);
        create_file(&mgr_wide, wide_root, fname, FILE_TYPE_REGULAR);
    }
    dir_entry_t wide_entries[MAX_CHILDREN];
    int wide_count = list_directory(&mgr_wide, wide_root, wide_entries, MAX_CHILDREN);
    if (wide_count == 50) {
        printf("Test 12 (Wide directory 50 files): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (Wide directory 50 files): FAIL - count=%d\\n", wide_count);
    }

    /* Test 13: Rename chain - multiple sequential renames */
    rename_manager_t mgr_chain;
    rename_manager_init(&mgr_chain);
    int chain_root = create_file(&mgr_chain, 0, "chain_root", FILE_TYPE_DIRECTORY);
    int chain_file = create_file(&mgr_chain, chain_root, "original.txt", FILE_TYPE_REGULAR);
    int chain_ok = (chain_root >= 0 && chain_file >= 0) ? 1 : 0;
    char prev_name[MAX_NAME_LEN] = "original.txt";
    for (int i = 0; i < 20 && chain_ok; i++) {
        char new_name[MAX_NAME_LEN];
        snprintf(new_name, MAX_NAME_LEN, "renamed_%d.txt", i);
        int res = rename_file(&mgr_chain, chain_root, prev_name, chain_root, new_name);
        if (res != RENAME_SUCCESS) {
            chain_ok = 0;
            break;
        }
        strncpy(prev_name, new_name, MAX_NAME_LEN);
    }
    /* Verify final name exists */
    int final_found = lookup_by_name(&mgr_chain, chain_root, "renamed_19.txt");
    if (chain_ok && final_found == chain_file) {
        printf("Test 13 (Rename chain 20 renames): PASS\\n");
        passed++;
    } else {
        printf("Test 13 (Rename chain 20 renames): FAIL\\n");
    }

    /* Test 14: Cross-directory rename in complex tree */
    rename_manager_t mgr_cross;
    rename_manager_init(&mgr_cross);
    int cross_root = create_file(&mgr_cross, 0, "cross_root", FILE_TYPE_DIRECTORY);
    int dir_a = create_file(&mgr_cross, cross_root, "dir_a", FILE_TYPE_DIRECTORY);
    int dir_b = create_file(&mgr_cross, cross_root, "dir_b", FILE_TYPE_DIRECTORY);
    int subdir_a1 = create_file(&mgr_cross, dir_a, "sub1", FILE_TYPE_DIRECTORY);
    int subdir_b1 = create_file(&mgr_cross, dir_b, "sub1", FILE_TYPE_DIRECTORY);

    int move_file = create_file(&mgr_cross, subdir_a1, "deep_file.txt", FILE_TYPE_REGULAR);
    int cross_result = rename_file(&mgr_cross, subdir_a1, "deep_file.txt", subdir_b1, "moved_file.txt");

    int moved_found = lookup_by_name(&mgr_cross, subdir_b1, "moved_file.txt");
    int orig_gone = lookup_by_name(&mgr_cross, subdir_a1, "deep_file.txt");

    if (cross_result == RENAME_SUCCESS && moved_found == move_file && orig_gone < 0) {
        printf("Test 14 (Cross-directory rename): PASS\\n");
        passed++;
    } else {
        printf("Test 14 (Cross-directory rename): FAIL\\n");
    }

    /* Test 15: Rename directory with contents */
    rename_manager_t mgr_dir_content;
    rename_manager_init(&mgr_dir_content);
    int dc_root = create_file(&mgr_dir_content, 0, "dc_root", FILE_TYPE_DIRECTORY);
    int dc_dir = create_file(&mgr_dir_content, dc_root, "container", FILE_TYPE_DIRECTORY);
    for (int i = 0; i < 5; i++) {
        char fname[MAX_NAME_LEN];
        snprintf(fname, MAX_NAME_LEN, "content_%d.txt", i);
        create_file(&mgr_dir_content, dc_dir, fname, FILE_TYPE_REGULAR);
    }
    /* Rename the directory */
    rename_file(&mgr_dir_content, dc_root, "container", dc_root, "renamed_container");

    /* Contents should still be accessible */
    int renamed_dir = lookup_by_name(&mgr_dir_content, dc_root, "renamed_container");
    dir_entry_t dc_entries[MAX_CHILDREN];
    int dc_count = list_directory(&mgr_dir_content, renamed_dir, dc_entries, MAX_CHILDREN);

    if (renamed_dir == dc_dir && dc_count == 5) {
        printf("Test 15 (Rename dir with contents): PASS\\n");
        passed++;
    } else {
        printf("Test 15 (Rename dir with contents): FAIL\\n");
    }

    printf("Score: %d/15\\n", passed);

    /* Performance test - use static allocation to avoid stack overflow */
    {
        static rename_manager_t perf_mgr;
        int perf_inode, perf_type;
        struct timespec perf_ts_start, perf_ts_end;

        rename_manager_init(&perf_mgr);
        /* Create directory structure */
        int perf_dir = create_file(&perf_mgr, 0, "perf_dir", FILE_TYPE_DIRECTORY);
        for (int i = 0; i < 50; i++) {
            char fname[MAX_NAME_LEN];
            snprintf(fname, MAX_NAME_LEN, "file_%d", i);
            create_file(&perf_mgr, perf_dir, fname, FILE_TYPE_REGULAR);
        }

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < 20000; i++) {
            lookup(&perf_mgr, perf_dir, "file_25", &perf_inode, &perf_type);
            is_ancestor(&perf_mgr, 0, perf_dir);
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
