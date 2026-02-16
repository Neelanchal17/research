#!/usr/bin/env python3
"""
Evaluation script for Symbolic Links Support Implementation.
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

#define MAX_ENTRIES 256
#define MAX_NAME_LEN 64
#define MAX_PATH_LEN 256
#define MAX_CHILDREN 64
#define DEFAULT_VOLUME_ID 1

/* File types */
typedef enum {
    FILE_TYPE_REGULAR = 0,
    FILE_TYPE_DIRECTORY = 1,
    FILE_TYPE_SYMLINK = 2
} file_type_t;

/* File handle structure */
typedef struct {
    int volume_id;
    int inode_num;
    int generation;
} file_handle_t;

/* File entry - represents a file, directory, or symlink */
typedef struct {
    file_handle_t handle;
    char name[MAX_NAME_LEN];
    file_type_t file_type;
    int parent_inode;
    char target_path[MAX_PATH_LEN];  /* For symlinks only */
    bool in_use;
} file_entry_t;

/* Directory entry for lookup: (parent_inode, name) -> inode */
typedef struct {
    int parent_inode;
    char name[MAX_NAME_LEN];
    int inode;
    bool in_use;
} dir_entry_t;

/* Symlink manager */
typedef struct {
    int max_symlink_depth;
    int next_inode;
    file_entry_t entries[MAX_ENTRIES];
    dir_entry_t dir_entries[MAX_ENTRIES];
} symlink_manager_t;

"""

TEST_HARNESS = """

int main() {
    int passed = 0;
    symlink_manager_t sm;
    file_handle_t target_fh, link_fh, fh, dir_fh, nested_file, dir_link;
    file_handle_t resolved_fh;
    char target_path[MAX_PATH_LEN];
    char paths_followed[MAX_ENTRIES][MAX_PATH_LEN];
    int paths_count;
    int is_sym;

    /* Test 1: Create symlink and verify it's a symlink */
    symlink_manager_init(&sm, 40);
    create_file(&sm, 0, "target_file", &target_fh);
    if (create_symlink(&sm, 0, "link", "/target_file", &link_fh) == 0 &&
        is_symlink(&sm, &link_fh)) {
        printf("Test 1 (Create symlink): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (Create symlink): FAIL\\n");
    }

    /* Test 2: Read symlink target */
    if (read_symlink(&sm, &link_fh, target_path) == 0 &&
        strcmp(target_path, "/target_file") == 0) {
        printf("Test 2 (Read symlink): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (Read symlink): FAIL\\n");
    }

    /* Test 3: Resolve symlink to target */
    if (resolve_symlink(&sm, &link_fh, &resolved_fh, paths_followed, &paths_count) == 0 &&
        resolved_fh.inode_num == target_fh.inode_num) {
        printf("Test 3 (Resolve symlink): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (Resolve symlink): FAIL\\n");
    }

    /* Test 4: Resolve path through symlink */
    if (resolve_path(&sm, "/link", 1, &resolved_fh, &is_sym) == 0 &&
        resolved_fh.inode_num == target_fh.inode_num) {
        printf("Test 4 (Resolve path): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (Resolve path): FAIL\\n");
    }

    /* Test 5: Nested symlinks - symlink to directory */
    create_directory(&sm, 0, "mydir", &dir_fh);
    create_file(&sm, dir_fh.inode_num, "nested.txt", &nested_file);
    create_symlink(&sm, 0, "mylink", "/mydir", &dir_link);
    if (resolve_path(&sm, "/mylink/nested.txt", 1, &resolved_fh, &is_sym) == 0 &&
        resolved_fh.inode_num == nested_file.inode_num) {
        printf("Test 5 (Nested symlinks): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (Nested symlinks): FAIL\\n");
    }

    /* Test 6: Chain of symlinks */
    file_handle_t link1_fh, link2_fh;
    create_symlink(&sm, 0, "link2", "/target_file", &link2_fh);
    create_symlink(&sm, 0, "link1", "/link2", &link1_fh);
    if (resolve_path(&sm, "/link1", 1, &resolved_fh, &is_sym) == 0 &&
        resolved_fh.inode_num == target_fh.inode_num) {
        printf("Test 6 (Chain of symlinks): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (Chain of symlinks): FAIL\\n");
    }

    /* Test 7: Detect symlink loop */
    symlink_manager_t sm2;
    symlink_manager_init(&sm2, 10);
    file_handle_t loopA_fh, loopB_fh, loop_fh;
    create_symlink(&sm2, 0, "loopA", "/loopB", &loopA_fh);
    create_symlink(&sm2, 0, "loopB", "/loopA", &loopB_fh);
    lookup(&sm2, 0, "loopA", &loop_fh);
    if (resolve_symlink(&sm2, &loop_fh, &resolved_fh, paths_followed, &paths_count) < 0) {
        printf("Test 7 (Detect loop): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (Detect loop): FAIL\\n");
    }

    /* Test 8: No follow final symlink */
    if (resolve_path(&sm, "/link", 0, &resolved_fh, &is_sym) == 0 &&
        is_sym == 1 && resolved_fh.inode_num == link_fh.inode_num) {
        printf("Test 8 (No follow final): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (No follow final): FAIL\\n");
    }

    /* Test 9: Broken symlink */
    file_handle_t broken_link;
    create_symlink(&sm, 0, "broken", "/nonexistent", &broken_link);
    if (resolve_symlink(&sm, &broken_link, &resolved_fh, paths_followed, &paths_count) < 0) {
        printf("Test 9 (Broken symlink): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (Broken symlink): FAIL\\n");
    }

    /* Test 10: Delete symlink */
    file_handle_t to_delete;
    create_symlink(&sm, 0, "to_delete", "/target_file", &to_delete);
    file_handle_t lookup_result;
    if (delete_symlink(&sm, &to_delete) == 0 &&
        lookup(&sm, 0, "to_delete", &lookup_result) < 0) {
        printf("Test 10 (Delete symlink): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (Delete symlink): FAIL\\n");
    }

    /* Test 11: Edge case - lookup non-existent file returns error */
    file_handle_t nonexistent_fh;
    if (lookup(&sm, 0, "nonexistent_file", &nonexistent_fh) < 0) {
        printf("Test 11 (Lookup nonexistent): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (Lookup nonexistent): FAIL\\n");
    }

    /* Test 12: Edge case - read_symlink on non-symlink returns error */
    char dummy_target[MAX_PATH_LEN];
    if (read_symlink(&sm, &target_fh, dummy_target) < 0) {
        printf("Test 12 (Read non-symlink): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (Read non-symlink): FAIL\\n");
    }

    /* Test 13: Edge case - delete_symlink on non-symlink returns error */
    if (delete_symlink(&sm, &target_fh) < 0) {
        printf("Test 13 (Delete non-symlink): PASS\\n");
        passed++;
    } else {
        printf("Test 13 (Delete non-symlink): FAIL\\n");
    }

    /* Test 14: Deep directory structure with symlinks */
    symlink_manager_t sm_deep;
    symlink_manager_init(&sm_deep, 40);
    file_handle_t deep_dirs[10], deep_file, deep_link;
    /* Create deep directory structure: /d0/d1/d2/.../d9/file.txt */
    int parent = 0;
    for (int i = 0; i < 10; i++) {
        char dname[16];
        snprintf(dname, sizeof(dname), "d%d", i);
        create_directory(&sm_deep, parent, dname, &deep_dirs[i]);
        parent = deep_dirs[i].inode_num;
    }
    create_file(&sm_deep, parent, "file.txt", &deep_file);
    /* Create symlink at root pointing to deepest dir */
    create_symlink(&sm_deep, 0, "shortcut", "/d0/d1/d2/d3/d4/d5/d6/d7/d8/d9", &deep_link);

    int deep_is_sym;
    file_handle_t deep_resolved;
    if (resolve_path(&sm_deep, "/shortcut/file.txt", 1, &deep_resolved, &deep_is_sym) == 0 &&
        deep_resolved.inode_num == deep_file.inode_num) {
        printf("Test 14 (Deep directory structure): PASS\\n");
        passed++;
    } else {
        printf("Test 14 (Deep directory structure): FAIL\\n");
    }

    /* Test 15: Multiple symlinks in single path */
    symlink_manager_t sm_multi;
    symlink_manager_init(&sm_multi, 40);
    file_handle_t ma, mb, mc, multi_target, multi_link_a, multi_link_b;
    create_directory(&sm_multi, 0, "a", &ma);
    create_directory(&sm_multi, ma.inode_num, "b", &mb);
    create_directory(&sm_multi, mb.inode_num, "c", &mc);
    create_file(&sm_multi, mc.inode_num, "target.txt", &multi_target);
    /* Create symlinks: /link_a -> /a, /a/link_b -> /a/b */
    create_symlink(&sm_multi, 0, "link_a", "/a", &multi_link_a);
    create_symlink(&sm_multi, ma.inode_num, "link_b", "/a/b", &multi_link_b);

    file_handle_t multi_resolved;
    int multi_is_sym;
    /* Path /link_a/link_b/c/target.txt should resolve through two symlinks */
    if (resolve_path(&sm_multi, "/link_a/link_b/c/target.txt", 1, &multi_resolved, &multi_is_sym) == 0 &&
        multi_resolved.inode_num == multi_target.inode_num) {
        printf("Test 15 (Multiple symlinks in path): PASS\\n");
        passed++;
    } else {
        printf("Test 15 (Multiple symlinks in path): FAIL\\n");
    }

    /* Test 16: Long symlink chain (not a loop) */
    symlink_manager_t sm_chain;
    symlink_manager_init(&sm_chain, 30);
    file_handle_t chain_target, chain_links[20];
    create_file(&sm_chain, 0, "chain_target", &chain_target);
    /* Create chain: link0 -> link1 -> link2 -> ... -> chain_target */
    char prev_target[MAX_PATH_LEN] = "/chain_target";
    for (int i = 0; i < 15; i++) {
        char lname[32];
        snprintf(lname, sizeof(lname), "chain_%d", i);
        create_symlink(&sm_chain, 0, lname, prev_target, &chain_links[i]);
        snprintf(prev_target, MAX_PATH_LEN, "/%s", lname);
    }
    /* Resolve from chain_14 (points to chain_13 -> ... -> chain_target) */
    file_handle_t chain_resolved;
    int chain_count;
    if (resolve_symlink(&sm_chain, &chain_links[14], &chain_resolved, paths_followed, &chain_count) == 0 &&
        chain_resolved.inode_num == chain_target.inode_num) {
        printf("Test 16 (Long symlink chain): PASS\\n");
        passed++;
    } else {
        printf("Test 16 (Long symlink chain): FAIL\\n");
    }

    /* Test 17: Stress test - create many files and symlinks */
    symlink_manager_t sm_stress;
    symlink_manager_init(&sm_stress, 40);
    int stress_ok = 1;
    file_handle_t stress_fh;
    /* Create 50 files */
    for (int i = 0; i < 50; i++) {
        char fname[32];
        snprintf(fname, sizeof(fname), "file_%d", i);
        if (create_file(&sm_stress, 0, fname, &stress_fh) != 0) {
            stress_ok = 0;
            break;
        }
    }
    /* Create 50 symlinks */
    for (int i = 0; i < 50 && stress_ok; i++) {
        char lname[32], tpath[64];
        snprintf(lname, sizeof(lname), "link_%d", i);
        snprintf(tpath, sizeof(tpath), "/file_%d", i);
        if (create_symlink(&sm_stress, 0, lname, tpath, &stress_fh) != 0) {
            stress_ok = 0;
            break;
        }
    }
    /* Verify all symlinks resolve correctly */
    for (int i = 0; i < 50 && stress_ok; i++) {
        char lname[32];
        snprintf(lname, sizeof(lname), "link_%d", i);
        file_handle_t lh, resolved;
        int sym;
        if (lookup(&sm_stress, 0, lname, &lh) != 0 ||
            resolve_path(&sm_stress, lname, 1, &resolved, &sym) != 0) {
            stress_ok = 0;
        }
    }
    if (stress_ok) {
        printf("Test 17 (Stress test 100 entries): PASS\\n");
        passed++;
    } else {
        printf("Test 17 (Stress test 100 entries): FAIL\\n");
    }

    /* Test 18: Get symlink chain returns correct paths */
    symlink_manager_t sm_chain2;
    symlink_manager_init(&sm_chain2, 20);
    file_handle_t ch_target, ch_l1, ch_l2, ch_l3;
    create_file(&sm_chain2, 0, "final", &ch_target);
    create_symlink(&sm_chain2, 0, "c1", "/final", &ch_l1);
    create_symlink(&sm_chain2, 0, "c2", "/c1", &ch_l2);
    create_symlink(&sm_chain2, 0, "c3", "/c2", &ch_l3);

    char chain_paths[MAX_ENTRIES][MAX_PATH_LEN];
    int chain_path_count = get_symlink_chain(&sm_chain2, &ch_l3, chain_paths);
    /* Should follow: /c2 -> /c1 -> /final = 3 paths */
    if (chain_path_count >= 2) {
        printf("Test 18 (Get symlink chain): PASS\\n");
        passed++;
    } else {
        printf("Test 18 (Get symlink chain): FAIL - count=%d\\n", chain_path_count);
    }

    printf("Score: %d/18\\n", passed);

    /* Performance test - use static allocation to avoid stack overflow */
    {
        static symlink_manager_t perf_mgr;
        static file_handle_t perf_fh, perf_resolved;
        static char perf_paths[MAX_ENTRIES][MAX_PATH_LEN];
        int perf_count, perf_is_sym;
        struct timespec perf_ts_start, perf_ts_end;

        symlink_manager_init(&perf_mgr, 40);
        /* Create some files and symlinks */
        for (int i = 0; i < 50; i++) {
            char fname[32], lname[32], tpath[64];
            snprintf(fname, sizeof(fname), "pfile_%d", i);
            snprintf(lname, sizeof(lname), "plink_%d", i);
            snprintf(tpath, sizeof(tpath), "/pfile_%d", i);
            create_file(&perf_mgr, 0, fname, &perf_fh);
            create_symlink(&perf_mgr, 0, lname, tpath, &perf_fh);
        }

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < 20000; i++) {
            lookup(&perf_mgr, 0, "plink_25", &perf_fh);
            resolve_path(&perf_mgr, "/plink_25", 1, &perf_resolved, &perf_is_sym);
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
