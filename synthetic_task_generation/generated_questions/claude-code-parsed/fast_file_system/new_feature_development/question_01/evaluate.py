#!/usr/bin/env python3
"""
Evaluation script for: Adaptive Block Group Sizing (ext4 flex_bg)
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
    """Parse performance time from output."""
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

/* Kernel type mappings */
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int64_t atomic64_t;
typedef int32_t atomic_t;
typedef int64_t i64;

#define EXT4_FLEX_SIZE_SMALL   8     /* 8 block groups */
#define EXT4_FLEX_SIZE_MEDIUM  16    /* 16 block groups */
#define EXT4_FLEX_SIZE_LARGE   32    /* 32 block groups */

/* Based on ext4_sb_info flex_bg fields */
struct ext4_flex_group {
    atomic64_t free_clusters;
    atomic_t free_inodes;
    atomic_t used_dirs;
};

struct ext4_adaptive_bg {
    struct ext4_flex_group *flex_groups;
    u32 s_flex_groups_count;
    u32 s_log_groups_per_flex;  /* log2 of groups per flex_bg */
    u32 s_blocks_per_group;
};

void ext4_flex_bg_init(struct ext4_adaptive_bg *abg, u32 total_groups);
u32 ext4_calculate_optimal_flex_size(u64 device_sectors);
int ext4_alloc_in_flex_group(struct ext4_adaptive_bg *abg, u32 flex_group, u32 count);
void ext4_adapt_flex_size(struct ext4_adaptive_bg *abg, u32 new_log_size);
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 17;

    printf("Test 1: Calculate flex size for small device... ");
    {
        u64 small_device = 1000000;  /* ~500MB */
        u32 size = ext4_calculate_optimal_flex_size(small_device);
        if (size == EXT4_FLEX_SIZE_SMALL || size == EXT4_FLEX_SIZE_MEDIUM) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (got %u)\\n", size);
    }

    printf("Test 2: Calculate flex size for large device... ");
    {
        u64 large_device = 100000000;  /* ~50GB */
        u32 size = ext4_calculate_optimal_flex_size(large_device);
        if (size == EXT4_FLEX_SIZE_LARGE || size == EXT4_FLEX_SIZE_MEDIUM) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (got %u)\\n", size);
    }

    printf("Test 3: Initialize flex_bg structure... ");
    {
        struct ext4_adaptive_bg abg;
        memset(&abg, 0, sizeof(abg));
        ext4_flex_bg_init(&abg, 64);
        if (abg.flex_groups != NULL && abg.s_flex_groups_count > 0) {
            printf("PASS\\n"); passed++;
            free(abg.flex_groups);
        } else printf("FAIL\\n");
    }

    printf("Test 4: Flex groups count matches total groups... ");
    {
        struct ext4_adaptive_bg abg;
        memset(&abg, 0, sizeof(abg));
        ext4_flex_bg_init(&abg, 128);
        u32 expected_flex_count = 128 >> abg.s_log_groups_per_flex;
        if (expected_flex_count == 0) expected_flex_count = 1;
        if (abg.s_flex_groups_count >= 1 && abg.s_flex_groups_count <= 128) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (got %u flex groups)\\n", abg.s_flex_groups_count);
        if (abg.flex_groups) free(abg.flex_groups);
    }

    printf("Test 5: Allocate in flex group... ");
    {
        struct ext4_adaptive_bg abg;
        memset(&abg, 0, sizeof(abg));
        ext4_flex_bg_init(&abg, 32);
        if (abg.flex_groups && abg.s_flex_groups_count > 0) {
            abg.flex_groups[0].free_clusters = 1000;
            int result = ext4_alloc_in_flex_group(&abg, 0, 100);
            if (result >= 0 && abg.flex_groups[0].free_clusters < 1000) {
                printf("PASS\\n"); passed++;
            } else printf("FAIL\\n");
            free(abg.flex_groups);
        } else printf("FAIL (init failed)\\n");
    }

    printf("Test 6: Allocation fails when insufficient space... ");
    {
        struct ext4_adaptive_bg abg;
        memset(&abg, 0, sizeof(abg));
        ext4_flex_bg_init(&abg, 32);
        if (abg.flex_groups && abg.s_flex_groups_count > 0) {
            abg.flex_groups[0].free_clusters = 50;
            int result = ext4_alloc_in_flex_group(&abg, 0, 100);
            if (result < 0) {
                printf("PASS\\n"); passed++;
            } else printf("FAIL (should fail but got %d)\\n", result);
            free(abg.flex_groups);
        } else printf("FAIL (init failed)\\n");
    }

    printf("Test 7: Adapt flex size... ");
    {
        struct ext4_adaptive_bg abg;
        memset(&abg, 0, sizeof(abg));
        ext4_flex_bg_init(&abg, 64);
        u32 old_log_size = abg.s_log_groups_per_flex;
        ext4_adapt_flex_size(&abg, 4);  /* 16 groups per flex */
        if (abg.s_log_groups_per_flex == 4 || abg.s_log_groups_per_flex != old_log_size) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        if (abg.flex_groups) free(abg.flex_groups);
    }

    printf("Test 8: Boundary check on flex group allocation... ");
    {
        struct ext4_adaptive_bg abg;
        memset(&abg, 0, sizeof(abg));
        ext4_flex_bg_init(&abg, 16);
        if (abg.flex_groups && abg.s_flex_groups_count > 0) {
            int result = ext4_alloc_in_flex_group(&abg, abg.s_flex_groups_count + 10, 10);
            if (result < 0) {
                printf("PASS\\n"); passed++;
            } else printf("FAIL (out of bounds should fail)\\n");
            free(abg.flex_groups);
        } else printf("FAIL (init failed)\\n");
    }

    printf("Test 9: NULL pointer handling in allocation... ");
    {
        struct ext4_adaptive_bg abg;
        memset(&abg, 0, sizeof(abg));
        abg.flex_groups = NULL;
        abg.s_flex_groups_count = 0;
        int result = ext4_alloc_in_flex_group(&abg, 0, 10);
        if (result < 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (NULL pointer should fail)\\n");
    }

    printf("Test 10: Zero device sectors boundary... ");
    {
        u64 zero_device = 0;
        u32 size = ext4_calculate_optimal_flex_size(zero_device);
        if (size == EXT4_FLEX_SIZE_SMALL) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (got %u, expected SMALL for 0 sectors)\\n", size);
    }

    printf("Test 11: Allocation with zero count... ");
    {
        struct ext4_adaptive_bg abg;
        memset(&abg, 0, sizeof(abg));
        ext4_flex_bg_init(&abg, 32);
        if (abg.flex_groups && abg.s_flex_groups_count > 0) {
            i64 original = abg.flex_groups[0].free_clusters;
            int result = ext4_alloc_in_flex_group(&abg, 0, 0);
            /* Zero allocation should succeed or be handled gracefully */
            if (result >= 0 && abg.flex_groups[0].free_clusters == original) {
                printf("PASS\\n"); passed++;
            } else if (result < 0) {
                /* Rejecting zero count is also acceptable */
                printf("PASS\\n"); passed++;
            } else printf("FAIL\\n");
            free(abg.flex_groups);
        } else printf("FAIL (init failed)\\n");
    }

    /* HARDER TESTS */

    printf("Test 12: Stress test - 1000 consecutive allocations... ");
    {
        struct ext4_adaptive_bg abg;
        memset(&abg, 0, sizeof(abg));
        ext4_flex_bg_init(&abg, 256);
        int success = 1;
        if (abg.flex_groups && abg.s_flex_groups_count > 0) {
            /* Set up large capacity across flex groups */
            for (u32 i = 0; i < abg.s_flex_groups_count; i++) {
                abg.flex_groups[i].free_clusters = 100000;
            }
            /* Perform 1000 allocations across different flex groups */
            for (int i = 0; i < 1000; i++) {
                u32 fg = i % abg.s_flex_groups_count;
                int result = ext4_alloc_in_flex_group(&abg, fg, 10);
                if (result < 0) {
                    success = 0;
                    break;
                }
            }
            if (success) {
                printf("PASS\\n"); passed++;
            } else {
                printf("FAIL (allocation failed during stress test)\\n");
            }
            free(abg.flex_groups);
        } else printf("FAIL (init failed)\\n");
    }

    printf("Test 13: Large filesystem init - 65536 block groups... ");
    {
        struct ext4_adaptive_bg abg;
        memset(&abg, 0, sizeof(abg));
        ext4_flex_bg_init(&abg, 65536);
        if (abg.flex_groups != NULL && abg.s_flex_groups_count > 0) {
            /* Verify flex group count is reasonable for large filesystem */
            u32 expected_min = 65536 / 32;  /* At least this many if log_size <= 5 */
            if (abg.s_flex_groups_count >= expected_min / 4) {
                printf("PASS\\n"); passed++;
            } else {
                printf("FAIL (flex_groups_count=%u, expected >= %u)\\n",
                       abg.s_flex_groups_count, expected_min / 4);
            }
            free(abg.flex_groups);
        } else printf("FAIL (init failed for large filesystem)\\n");
    }

    printf("Test 14: Allocation tracking accuracy - verify cluster count... ");
    {
        struct ext4_adaptive_bg abg;
        memset(&abg, 0, sizeof(abg));
        ext4_flex_bg_init(&abg, 32);
        if (abg.flex_groups && abg.s_flex_groups_count > 0) {
            abg.flex_groups[0].free_clusters = 10000;
            i64 initial = abg.flex_groups[0].free_clusters;
            /* Allocate specific amounts and verify exact tracking */
            ext4_alloc_in_flex_group(&abg, 0, 100);
            ext4_alloc_in_flex_group(&abg, 0, 250);
            ext4_alloc_in_flex_group(&abg, 0, 500);
            i64 expected_remaining = initial - 100 - 250 - 500;
            if (abg.flex_groups[0].free_clusters == expected_remaining) {
                printf("PASS\\n"); passed++;
            } else {
                printf("FAIL (expected %lld, got %lld)\\n",
                       (long long)expected_remaining,
                       (long long)abg.flex_groups[0].free_clusters);
            }
            free(abg.flex_groups);
        } else printf("FAIL (init failed)\\n");
    }

    printf("Test 15: Adapt flex size multiple times... ");
    {
        struct ext4_adaptive_bg abg;
        memset(&abg, 0, sizeof(abg));
        ext4_flex_bg_init(&abg, 64);
        int success = 1;
        /* Adapt through different sizes */
        u32 sizes[] = {3, 4, 5, 3, 4};
        for (int i = 0; i < 5; i++) {
            ext4_adapt_flex_size(&abg, sizes[i]);
            if (abg.s_log_groups_per_flex > 5) {
                success = 0;
                break;
            }
        }
        if (success && abg.s_log_groups_per_flex <= 5) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        if (abg.flex_groups) free(abg.flex_groups);
    }

    printf("Test 16: Exhaust all clusters in a flex group... ");
    {
        struct ext4_adaptive_bg abg;
        memset(&abg, 0, sizeof(abg));
        ext4_flex_bg_init(&abg, 32);
        if (abg.flex_groups && abg.s_flex_groups_count > 0) {
            abg.flex_groups[0].free_clusters = 1000;
            /* Allocate all 1000 clusters */
            int result1 = ext4_alloc_in_flex_group(&abg, 0, 1000);
            /* Try to allocate more - should fail */
            int result2 = ext4_alloc_in_flex_group(&abg, 0, 1);
            if (result1 >= 0 && result2 < 0 && abg.flex_groups[0].free_clusters == 0) {
                printf("PASS\\n"); passed++;
            } else {
                printf("FAIL (result1=%d, result2=%d, remaining=%lld)\\n",
                       result1, result2, (long long)abg.flex_groups[0].free_clusters);
            }
            free(abg.flex_groups);
        } else printf("FAIL (init failed)\\n");
    }

    printf("Test 17: Device size boundary - exactly at threshold... ");
    {
        /* Test sizes exactly at thresholds */
        u64 threshold1 = 2000000;   /* At small/medium boundary */
        u64 threshold2 = 50000000;  /* At medium/large boundary */
        u32 size1 = ext4_calculate_optimal_flex_size(threshold1);
        u32 size2 = ext4_calculate_optimal_flex_size(threshold2);
        u32 size1_below = ext4_calculate_optimal_flex_size(threshold1 - 1);
        u32 size2_below = ext4_calculate_optimal_flex_size(threshold2 - 1);
        /* Should transition at boundaries */
        if ((size1 != size1_below || size1 == EXT4_FLEX_SIZE_SMALL || size1 == EXT4_FLEX_SIZE_MEDIUM) &&
            (size2 != size2_below || size2 == EXT4_FLEX_SIZE_MEDIUM || size2 == EXT4_FLEX_SIZE_LARGE)) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (boundary handling incorrect)\\n");
        }
    }

    printf("\\nScore: %d/%d\\n", passed, total);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 10000; iter++) {
        struct ext4_adaptive_bg test_abg;
        memset(&test_abg, 0, sizeof(test_abg));
        ext4_flex_bg_init(&test_abg, 64);
        ext4_calculate_optimal_flex_size(1000000);
        ext4_calculate_optimal_flex_size(100000000);
        if (test_abg.flex_groups && test_abg.s_flex_groups_count > 0) {
            test_abg.flex_groups[0].free_clusters = 1000;
            ext4_alloc_in_flex_group(&test_abg, 0, 100);
            ext4_adapt_flex_size(&test_abg, 4);
            free(test_abg.flex_groups);
        }
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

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


def run_code_and_get_results(code: str, tmpdir: str, suffix: str = "") -> dict:
    """Compile and run code, returning results including performance time."""
    src_file = os.path.join(tmpdir, f'solution{suffix}.c')
    exe_file = os.path.join(tmpdir, f'solution{suffix}')

    full_code = HEADER_CODE + '\n' + code + '\n' + TEST_HARNESS

    with open(src_file, 'w') as f:
        f.write(full_code)

    try:
        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm', '-w'],
            capture_output=True, text=True, timeout=30
        )
    except subprocess.TimeoutExpired:
        return {"compiled": False, "error": "Compilation timed out"}

    if compile_result.returncode != 0:
        return {"compiled": False, "error": compile_result.stderr[:500]}

    try:
        run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=60)
        output = run_result.stdout

        score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
        perf_time = parse_perf_time(output)

        if score_match:
            passed_tests = int(score_match.group(1))
            total_tests = int(score_match.group(2))
            correctness_score = passed_tests / total_tests if total_tests > 0 else 0.0
            return {
                "compiled": True,
                "correctness_score": correctness_score,
                "passed": passed_tests,
                "total": total_tests,
                "perf_time": perf_time,
                "output": output
            }
        return {"compiled": True, "error": "Could not parse score", "output": output}
    except subprocess.TimeoutExpired:
        return {"compiled": True, "error": "Execution timed out"}
    except Exception as e:
        return {"compiled": True, "error": str(e)}


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's C code implementation."""
    response_str = response.code
    student_code = extract_c_code(response_str)

    if not student_code.strip():
        return (False, {"score": 0.0, "compiled": False, "error": "No code found"}, 0.0, None)

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_code = get_reference_code()
        ref_results = run_code_and_get_results(ref_code, tmpdir, "_ref")

        # Run student code
        student_results = run_code_and_get_results(student_code, tmpdir, "_student")

        if not student_results.get("compiled", False):
            return (False, {"score": 0.0, "compiled": False, "error": student_results.get("error", "Unknown error")}, 0.0, None)

        if "error" in student_results and "correctness_score" not in student_results:
            return (False, {"score": 0.0, "compiled": True, "error": student_results["error"], "output": student_results.get("output", "")}, 0.0, None)

        correctness_score = student_results.get("correctness_score", 0.0)

        # Calculate performance score
        student_time = student_results.get("perf_time", float('inf'))
        ref_time = ref_results.get("perf_time", float('inf'))

        if ref_time > 0 and student_time != float('inf') and ref_time != float('inf'):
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
            ratio = float('inf')

        # Final score: 70% correctness + 30% performance
        final_score = 0.7 * correctness_score + 0.3 * perf_score

        result = {
            "score": final_score,
            "compiled": True,
            "correctness_score": correctness_score,
            "perf_score": perf_score,
            "student_time": student_time,
            "ref_time": ref_time,
            "time_ratio": ratio,
            "passed": student_results.get("passed", 0),
            "total": student_results.get("total", 0),
            "output": student_results.get("output", "")
        }

        return (final_score >= 0.5, result, final_score, None)


if __name__ == "__main__":
    test_code = '''
void ext4_flex_bg_init(struct ext4_adaptive_bg *abg, u32 total_groups) {
    abg->s_log_groups_per_flex = 3;  /* Default 8 groups per flex */
    u32 groups_per_flex = 1 << abg->s_log_groups_per_flex;
    abg->s_flex_groups_count = (total_groups + groups_per_flex - 1) / groups_per_flex;
    abg->flex_groups = calloc(abg->s_flex_groups_count, sizeof(struct ext4_flex_group));
    abg->s_blocks_per_group = 32768;
    for (u32 i = 0; i < abg->s_flex_groups_count; i++) {
        abg->flex_groups[i].free_clusters = 8000;
        abg->flex_groups[i].free_inodes = 2048;
        abg->flex_groups[i].used_dirs = 0;
    }
}

u32 ext4_calculate_optimal_flex_size(u64 device_sectors) {
    if (device_sectors < 2000000) return EXT4_FLEX_SIZE_SMALL;
    if (device_sectors < 50000000) return EXT4_FLEX_SIZE_MEDIUM;
    return EXT4_FLEX_SIZE_LARGE;
}

int ext4_alloc_in_flex_group(struct ext4_adaptive_bg *abg, u32 flex_group, u32 count) {
    if (flex_group >= abg->s_flex_groups_count) return -1;
    struct ext4_flex_group *fg = &abg->flex_groups[flex_group];
    if (fg->free_clusters < (int64_t)count) return -1;
    fg->free_clusters -= count;
    return count;
}

void ext4_adapt_flex_size(struct ext4_adaptive_bg *abg, u32 new_log_size) {
    if (new_log_size > 5) new_log_size = 5;
    abg->s_log_groups_per_flex = new_log_size;
}
'''
    result = evaluate_llm_response(Response_structure(code=test_code))
    print(f"Test result: {result}")
