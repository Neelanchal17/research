#!/usr/bin/env python3
"""
Evaluation script for Extended Attributes (xattr) Support Implementation.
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
#include <time.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <stdbool.h>

typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;

#define MAX_XATTRS 256
#define MAX_NAME_LEN 255
#define MAX_XATTR_NAME 255
#define MAX_VALUE_SIZE 4096
#define MAX_XATTR_VALUE 4096
#define MAX_XATTR_FULLNAME 320  /* namespace prefix + name */

/* Namespace constants */
#define XATTR_NS_USER     0
#define XATTR_NS_SYSTEM   1
#define XATTR_NS_SECURITY 2
#define XATTR_NS_TRUSTED  3

/* Flags for setxattr */
#define XATTR_CREATE  1  /* Fail if attribute exists */
#define XATTR_REPLACE 2  /* Fail if attribute doesn't exist */

/* Namespace name lookup */
static const char *namespace_names[] = {"user", "system", "security", "trusted"};

typedef struct {
    uint32_t inode_num;
    int namespace;
    char name[MAX_NAME_LEN + 1];
    uint8_t value[MAX_VALUE_SIZE];
    int value_len;
    bool in_use;
} xattr_entry_t;

typedef struct {
    int max_name_len;
    int max_value_size;
    int max_attrs_per_file;
    xattr_entry_t entries[MAX_XATTRS];
} xattr_manager_t;

"""

TEST_HARNESS = """

/* Use static allocation to avoid stack overflow */
static xattr_manager_t mgr;
static xattr_manager_t mgr2;
static uint8_t value_out[MAX_VALUE_SIZE];
static char names_out[MAX_XATTRS][MAX_XATTR_FULLNAME];

int main() {
    int passed = 0;

    /* Test 1: Set and get xattr */
    xattr_manager_init(&mgr, 255, 4096, 1000);
    if (xattr_setxattr(&mgr, 100, XATTR_NS_USER, "description",
                       (uint8_t*)"test file", 9, 0) == 0) {
        int len = xattr_getxattr(&mgr, 100, XATTR_NS_USER, "description", value_out);
        if (len == 9 && memcmp(value_out, "test file", 9) == 0) {
            printf("Test 1 (Set and get xattr): PASS\\n");
            passed++;
        } else {
            printf("Test 1 (Set and get xattr): FAIL\\n");
        }
    } else {
        printf("Test 1 (Set and get xattr): FAIL\\n");
    }

    /* Test 2: XATTR_CREATE flag - should fail if exists */
    int result = xattr_setxattr(&mgr, 100, XATTR_NS_USER, "description",
                                (uint8_t*)"new", 3, XATTR_CREATE);
    if (result < 0) {
        printf("Test 2 (CREATE flag fails if exists): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (CREATE flag fails if exists): FAIL\\n");
    }

    /* Test 3: XATTR_REPLACE flag - should fail if not exists */
    result = xattr_setxattr(&mgr, 100, XATTR_NS_USER, "newattr",
                            (uint8_t*)"value", 5, XATTR_REPLACE);
    if (result < 0) {
        printf("Test 3 (REPLACE flag fails if not exists): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (REPLACE flag fails if not exists): FAIL\\n");
    }

    /* Test 4: List xattrs */
    xattr_setxattr(&mgr, 100, XATTR_NS_USER, "attr1", (uint8_t*)"val1", 4, 0);
    xattr_setxattr(&mgr, 100, XATTR_NS_SYSTEM, "acl", (uint8_t*)"acl_data", 8, 0);
    int count = xattr_listxattr(&mgr, 100, -1, names_out);
    int found_desc = 0, found_attr1 = 0, found_acl = 0;
    for (int i = 0; i < count; i++) {
        if (strcmp(names_out[i], "user.description") == 0) found_desc = 1;
        if (strcmp(names_out[i], "user.attr1") == 0) found_attr1 = 1;
        if (strcmp(names_out[i], "system.acl") == 0) found_acl = 1;
    }
    if (found_desc && found_attr1 && found_acl) {
        printf("Test 4 (List xattrs): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (List xattrs): FAIL\\n");
    }

    /* Test 5: Filter by namespace */
    count = xattr_listxattr(&mgr, 100, XATTR_NS_USER, names_out);
    int all_user = 1;
    for (int i = 0; i < count; i++) {
        if (strncmp(names_out[i], "user.", 5) != 0) all_user = 0;
    }
    if (all_user && count == 2) {
        printf("Test 5 (Filter by namespace): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (Filter by namespace): FAIL\\n");
    }

    /* Test 6: Remove xattr */
    if (xattr_removexattr(&mgr, 100, XATTR_NS_USER, "attr1") == 0) {
        if (xattr_has_xattr(&mgr, 100, XATTR_NS_USER, "attr1") == 0) {
            printf("Test 6 (Remove xattr): PASS\\n");
            passed++;
        } else {
            printf("Test 6 (Remove xattr): FAIL\\n");
        }
    } else {
        printf("Test 6 (Remove xattr): FAIL\\n");
    }

    /* Test 7: Get xattr size */
    int size = xattr_getxattr_size(&mgr, 100, XATTR_NS_USER, "description");
    if (size == 9) {
        printf("Test 7 (Get xattr size): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (Get xattr size): FAIL\\n");
    }

    /* Test 8: Copy xattrs */
    int copied = xattr_copy_xattrs(&mgr, 100, 200);
    if (copied > 0) {
        int len = xattr_getxattr(&mgr, 200, XATTR_NS_USER, "description", value_out);
        if (len == 9 && memcmp(value_out, "test file", 9) == 0) {
            printf("Test 8 (Copy xattrs): PASS\\n");
            passed++;
        } else {
            printf("Test 8 (Copy xattrs): FAIL\\n");
        }
    } else {
        printf("Test 8 (Copy xattrs): FAIL\\n");
    }

    /* Test 9: Compare and swap */
    xattr_setxattr(&mgr, 300, XATTR_NS_USER, "counter", (uint8_t*)"0", 1, 0);
    if (xattr_compare_and_swap(&mgr, 300, XATTR_NS_USER, "counter",
                                (uint8_t*)"0", 1, (uint8_t*)"1", 1) == 0) {
        int len = xattr_getxattr(&mgr, 300, XATTR_NS_USER, "counter", value_out);
        if (len == 1 && value_out[0] == '1') {
            printf("Test 9 (Compare and swap): PASS\\n");
            passed++;
        } else {
            printf("Test 9 (Compare and swap): FAIL\\n");
        }
    } else {
        printf("Test 9 (Compare and swap): FAIL\\n");
    }

    /* Test 10: Size limit enforcement */
    xattr_manager_init(&mgr2, 255, 10, 1000);  /* max_value_size = 10 */
    uint8_t big_value[20];
    memset(big_value, 'X', 20);
    result = xattr_setxattr(&mgr2, 400, XATTR_NS_USER, "big", big_value, 20, 0);
    if (result < 0) {
        printf("Test 10 (Size limit enforcement): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (Size limit enforcement): FAIL\\n");
    }

    /* Test 11: Multiple xattrs on same inode */
    xattr_setxattr(&mgr, 500, XATTR_NS_USER, "attr_a", (uint8_t*)"val_a", 5, 0);
    xattr_setxattr(&mgr, 500, XATTR_NS_USER, "attr_b", (uint8_t*)"val_b", 5, 0);
    xattr_setxattr(&mgr, 500, XATTR_NS_USER, "attr_c", (uint8_t*)"val_c", 5, 0);
    int len_a = xattr_getxattr(&mgr, 500, XATTR_NS_USER, "attr_a", value_out);
    int len_b = xattr_getxattr(&mgr, 500, XATTR_NS_USER, "attr_b", value_out);
    int len_c = xattr_getxattr(&mgr, 500, XATTR_NS_USER, "attr_c", value_out);
    if (len_a == 5 && len_b == 5 && len_c == 5) {
        printf("Test 11 (Multiple xattrs same inode): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (Multiple xattrs same inode): FAIL\\n");
    }

    /* Test 12: Multiple namespaces on same file */
    xattr_setxattr(&mgr, 600, XATTR_NS_USER, "common", (uint8_t*)"user_value", 10, 0);
    xattr_setxattr(&mgr, 600, XATTR_NS_SYSTEM, "common", (uint8_t*)"system_value", 12, 0);
    xattr_setxattr(&mgr, 600, XATTR_NS_TRUSTED, "common", (uint8_t*)"trusted_value", 13, 0);

    uint8_t ns_out[MAX_VALUE_SIZE];
    int ns_user_len = xattr_getxattr(&mgr, 600, XATTR_NS_USER, "common", ns_out);
    int ns_sys_len = xattr_getxattr(&mgr, 600, XATTR_NS_SYSTEM, "common", ns_out);
    int ns_trust_len = xattr_getxattr(&mgr, 600, XATTR_NS_TRUSTED, "common", ns_out);

    if (ns_user_len == 10 && ns_sys_len == 12 && ns_trust_len == 13) {
        printf("Test 12 (Multiple namespaces): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (Multiple namespaces): FAIL\\n");
    }

    /* Test 13: Overwrite existing xattr */
    xattr_setxattr(&mgr, 700, XATTR_NS_USER, "overwrite_test", (uint8_t*)"original", 8, 0);
    xattr_setxattr(&mgr, 700, XATTR_NS_USER, "overwrite_test", (uint8_t*)"new_data", 8, 0);
    uint8_t ow_out[MAX_VALUE_SIZE];
    int ow_len = xattr_getxattr(&mgr, 700, XATTR_NS_USER, "overwrite_test", ow_out);
    if (ow_len == 8 && memcmp(ow_out, "new_data", 8) == 0) {
        printf("Test 13 (Overwrite xattr): PASS\\n");
        passed++;
    } else {
        printf("Test 13 (Overwrite xattr): FAIL\\n");
    }

    /* Test 14: Get nonexistent xattr */
    uint8_t ne_out[MAX_VALUE_SIZE];
    int ne_len = xattr_getxattr(&mgr, 800, XATTR_NS_USER, "does_not_exist", ne_out);
    if (ne_len < 0) {
        printf("Test 14 (Get nonexistent xattr): PASS\\n");
        passed++;
    } else {
        printf("Test 14 (Get nonexistent xattr): FAIL\\n");
    }

    /* Test 15: Remove and re-add xattr */
    xattr_setxattr(&mgr, 900, XATTR_NS_USER, "temp", (uint8_t*)"original", 8, 0);
    xattr_removexattr(&mgr, 900, XATTR_NS_USER, "temp");

    /* Verify removed */
    uint8_t removed_out[MAX_VALUE_SIZE];
    int removed_len = xattr_getxattr(&mgr, 900, XATTR_NS_USER, "temp", removed_out);
    if (removed_len != -1) {
        printf("Test 15 (Remove and readd): FAIL - not removed\\n");
    } else {
        /* Re-add with different value */
        xattr_setxattr(&mgr, 900, XATTR_NS_USER, "temp", (uint8_t*)"new_value", 9, 0);
        int readd_len = xattr_getxattr(&mgr, 900, XATTR_NS_USER, "temp", removed_out);
        if (readd_len == 9 && memcmp(removed_out, "new_value", 9) == 0) {
            printf("Test 15 (Remove and readd): PASS\\n");
            passed++;
        } else {
            printf("Test 15 (Remove and readd): FAIL - readd failed\\n");
        }
    }

    printf("Score: %d/15\\n", passed);

    /* Performance test - use static allocation to avoid stack overflow */
    {
        static xattr_manager_t perf_mgr;
        static uint8_t perf_value[100];
        static uint8_t perf_out[MAX_VALUE_SIZE];
        struct timespec perf_ts_start, perf_ts_end;

        xattr_manager_init(&perf_mgr, 255, 4096, 1000);
        for (int i = 0; i < 100; i++) perf_value[i] = 'X';
        /* Pre-populate */
        for (int i = 0; i < 100; i++) {
            char name[32];
            snprintf(name, 32, "attr_%d", i);
            xattr_setxattr(&perf_mgr, 9000, XATTR_NS_USER, name, perf_value, 100, 0);
        }

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < 20000; i++) {
            xattr_getxattr(&perf_mgr, 9000, XATTR_NS_USER, "attr_50", perf_out);
            xattr_has_xattr(&perf_mgr, 9000, XATTR_NS_USER, "attr_50");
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
