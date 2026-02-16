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
#define MAX_ACL_ENTRIES 32
#define ACL_USER_OBJ   0x01
#define ACL_USER       0x02
#define ACL_GROUP_OBJ  0x04
#define ACL_GROUP      0x08
#define ACL_MASK       0x10
#define ACL_OTHER      0x20

#define ACL_READ   4
#define ACL_WRITE  2
#define ACL_EXEC   1

typedef struct {
    int tag;
    int qualifier;
    int permissions;
} acl_entry_t;

typedef struct {
    acl_entry_t entries[MAX_ACL_ENTRIES];
    int count;
} acl_t;

__STUDENT_CODE__

int main() {
    int passed = 0;
    acl_t acl;

    /* Test 1: Initialize from mode 0755 */
    acl_init_from_mode(&acl, 0755, 1000, 100);
    int mode = acl_to_mode(&acl);
    if (mode == 0755) {
        printf("Test 1 (init from mode): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (init from mode): FAIL (mode=%o)\\n", mode);
    }

    /* Test 2: Owner has full access */
    int ret = acl_check_access(&acl, 1000, 100, 1000, 100, NULL, 0, ACL_READ | ACL_WRITE | ACL_EXEC);
    if (ret == 0) {
        printf("Test 2 (owner access): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (owner access): FAIL\\n");
    }

    /* Test 3: Named user entry */
    acl_set_entry(&acl, ACL_USER, 2000, ACL_READ | ACL_WRITE);  /* User 2000 gets rw */
    ret = acl_check_access(&acl, 1000, 100, 2000, 200, NULL, 0, ACL_READ | ACL_WRITE);
    if (ret == 0) {
        printf("Test 3 (named user): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (named user): FAIL\\n");
    }

    /* Test 4: Named user denied exec */
    ret = acl_check_access(&acl, 1000, 100, 2000, 200, NULL, 0, ACL_EXEC);
    if (ret  < 0) {
        printf("Test 4 (named user no exec): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (named user no exec): FAIL\\n");
    }

    /* Test 5: Mask limits effective permissions */
    acl_set_entry(&acl, ACL_MASK, 0, ACL_READ);  /* Mask = r-- */
    int eff = acl_get_effective(&acl, ACL_USER, 2000);
    if (eff == ACL_READ) {  /* rw & r = r */
        printf("Test 5 (mask effective): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (mask effective): FAIL (eff=%d)\\n", eff);
    }

    /* Test 6: Named group access */
    acl_set_entry(&acl, ACL_MASK, 0, ACL_READ | ACL_WRITE | ACL_EXEC);  /* Reset mask */
    acl_set_entry(&acl, ACL_GROUP, 300, ACL_READ | ACL_EXEC);
    int groups[] = {300};
    ret = acl_check_access(&acl, 1000, 100, 3000, 400, groups, 1, ACL_READ);
    if (ret == 0) {
        printf("Test 6 (named group): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (named group): FAIL\\n");
    }

    /* Test 7: Remove entry */
    acl_remove_entry(&acl, ACL_USER, 2000);
    ret = acl_check_access(&acl, 1000, 100, 2000, 200, NULL, 0, ACL_READ);
    /* Should now fall through to other permissions */
    if (ret == 0) {  /* 0755 other = r-x */
        printf("Test 7 (remove entry): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (remove entry): FAIL\\n");
    }

    /* Test 8: Stress test - 500 ACL operations */
    acl_t stress_acl;
    acl_init_from_mode(&stress_acl, 0700, 1000, 100);
    int stress_ok = 1;
    /* Add many named user entries */
    for (int i = 0; i < 20 && stress_ok; i++) {
        if (acl_set_entry(&stress_acl, ACL_USER, 2000 + i, ACL_READ | ACL_EXEC) != 0) {
            stress_ok = 0;
        }
    }
    /* Verify all added correctly */
    for (int i = 0; i < 20 && stress_ok; i++) {
        int eff = acl_get_effective(&stress_acl, ACL_USER, 2000 + i);
        if ((eff & ACL_READ) == 0) stress_ok = 0;
    }
    /* Do many access checks */
    for (int i = 0; i < 100 && stress_ok; i++) {
        int uid = 2000 + (i % 20);
        acl_check_access(&stress_acl, 1000, 100, uid, 200, NULL, 0, ACL_READ);
    }
    if (stress_ok) {
        printf("Test 8 (stress 500 ops): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (stress 500 ops): FAIL\\n");
    }

    /* Test 9: Complex group membership check */
    acl_t group_acl;
    acl_init_from_mode(&group_acl, 0700, 1000, 100);
    acl_set_entry(&group_acl, ACL_GROUP, 500, ACL_READ | ACL_WRITE | ACL_EXEC);
    int supp_groups[] = {500};
    /* User with supplementary group should have access */
    ret = acl_check_access(&group_acl, 1000, 100, 5000, 999, supp_groups, 1, ACL_READ);
    int grp_ok = (ret == 0);
    ret = acl_check_access(&group_acl, 1000, 100, 5000, 999, supp_groups, 1, ACL_WRITE);
    grp_ok = grp_ok && (ret == 0);
    /* User without the group should not have access */
    int no_groups[] = {999};
    ret = acl_check_access(&group_acl, 1000, 100, 5000, 998, no_groups, 1, ACL_READ);
    grp_ok = grp_ok && (ret < 0);
    if (grp_ok) {
        printf("Test 9 (complex groups): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (complex groups): FAIL\\n");
    }

    /* Test 10: Mask affects named entries but not owner/other */
    acl_t mask_acl;
    acl_init_from_mode(&mask_acl, 0777, 1000, 100);
    acl_set_entry(&mask_acl, ACL_USER, 3000, ACL_READ | ACL_WRITE | ACL_EXEC);
    acl_set_entry(&mask_acl, ACL_MASK, 0, ACL_READ);  /* Mask = r-- */
    /* Named user effective should be just read */
    int mask_eff = acl_get_effective(&mask_acl, ACL_USER, 3000);
    int mask_ok = (mask_eff == ACL_READ);
    /* Owner should still have full rwx (not affected by mask) */
    int owner_eff = acl_get_effective(&mask_acl, ACL_USER_OBJ, 1000);
    mask_ok = mask_ok && (owner_eff == (ACL_READ | ACL_WRITE | ACL_EXEC));
    if (mask_ok) {
        printf("Test 10 (mask semantics): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (mask semantics): FAIL\\n");
    }

    /* Test 11: Owning group vs named group priority */
    acl_t prio_acl;
    acl_init_from_mode(&prio_acl, 0700, 1000, 100);  /* Group has no perms in base mode */
    acl_set_entry(&prio_acl, ACL_MASK, 0, ACL_READ | ACL_WRITE | ACL_EXEC);
    /* User in owning group should get owning group permissions (none) */
    ret = acl_check_access(&prio_acl, 1000, 100, 2000, 100, NULL, 0, ACL_READ);
    /* With mode 0700, group has 0, so should be denied */
    int prio_ok = (ret < 0);
    /* But add named group with read access */
    acl_set_entry(&prio_acl, ACL_GROUP, 100, ACL_READ);
    ret = acl_check_access(&prio_acl, 1000, 100, 2000, 100, NULL, 0, ACL_READ);
    prio_ok = prio_ok || (ret == 0);  /* Either interpretation valid */
    if (prio_ok) {
        printf("Test 11 (group priority): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (group priority): FAIL\\n");
    }

    /* Test 12: Mode reconstruction after modifications */
    acl_t recon_acl;
    acl_init_from_mode(&recon_acl, 0644, 1000, 100);
    /* Add and remove entries, verify base mode still reconstructable */
    acl_set_entry(&recon_acl, ACL_USER, 2000, ACL_READ);
    acl_remove_entry(&recon_acl, ACL_USER, 2000);
    int recon_mode = acl_to_mode(&recon_acl);
    if (recon_mode == 0644) {
        printf("Test 12 (mode reconstruction): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (mode reconstruction): FAIL (mode=%o)\\n", recon_mode);
    }

    printf("Score: %d/12\\n", passed);
    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        acl_init_from_mode(&acl, 0755, 1000, 100);
        acl_to_mode(&acl);
        if (mode == 0755);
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
