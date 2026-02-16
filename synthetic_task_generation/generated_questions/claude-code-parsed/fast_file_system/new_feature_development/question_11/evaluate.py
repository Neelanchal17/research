#!/usr/bin/env python3
"""
Evaluation script for: Hot/Cold Data Separation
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
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <errno.h>
#include <time.h>

/* Kernel type mappings */
typedef uint8_t u8;
typedef uint32_t u32;
typedef uint64_t u64;

#define EXT4_TEMP_HOT    3
#define EXT4_TEMP_WARM   2
#define EXT4_TEMP_COLD   1
#define EXT4_TEMP_FROZEN 0

#define EXT4_TEMP_DECAY_INTERVAL 3600  /* 1 hour in seconds */

#define MAX_BLOCKS 1024
#define MAX_FILES 256
#define MAX_GROUPS 16

struct ext4_temp_info {
    u8 temperature;
    u64 last_access;    /* simulated jiffies */
    u32 access_count;
};

struct ext4_temp_tracker {
    struct ext4_temp_info *block_temps;
    struct ext4_temp_info *file_temps;
    u32 block_count;
    u32 file_count;
};

struct ext4_tiered_alloc {
    struct ext4_temp_tracker tracker;
    u32 *hot_groups;
    u32 *warm_groups;
    u32 *cold_groups;
    u32 hot_group_count;
    u32 warm_group_count;
    u32 cold_group_count;
};

/* Global simulated time for testing */
static u64 g_current_jiffies = 0;

/* Function declarations */
void ext4_record_access(struct ext4_tiered_alloc *ta, u32 inode,
                        u32 block, u8 is_write);
u8 ext4_calculate_temperature(struct ext4_temp_info *ti);
int ext4_allocate_tiered(struct ext4_tiered_alloc *ta, u32 inode,
                         u32 num_blocks);
int ext4_migrate_data(struct ext4_tiered_alloc *ta, u32 inode, u8 target_tier);
'''

TEST_HARNESS = '''
/* Helper to initialize tiered allocator for testing */
static void init_tiered_alloc(struct ext4_tiered_alloc *ta) {
    memset(ta, 0, sizeof(*ta));

    ta->tracker.block_temps = calloc(MAX_BLOCKS, sizeof(struct ext4_temp_info));
    ta->tracker.file_temps = calloc(MAX_FILES, sizeof(struct ext4_temp_info));
    ta->tracker.block_count = MAX_BLOCKS;
    ta->tracker.file_count = MAX_FILES;

    ta->hot_groups = calloc(MAX_GROUPS, sizeof(u32));
    ta->warm_groups = calloc(MAX_GROUPS, sizeof(u32));
    ta->cold_groups = calloc(MAX_GROUPS, sizeof(u32));

    /* Initialize groups: hot=0-3, warm=4-7, cold=8-11 */
    for (int i = 0; i < 4; i++) {
        ta->hot_groups[i] = i;
        ta->warm_groups[i] = i + 4;
        ta->cold_groups[i] = i + 8;
    }
    ta->hot_group_count = 4;
    ta->warm_group_count = 4;
    ta->cold_group_count = 4;
}

static void free_tiered_alloc(struct ext4_tiered_alloc *ta) {
    free(ta->tracker.block_temps);
    free(ta->tracker.file_temps);
    free(ta->hot_groups);
    free(ta->warm_groups);
    free(ta->cold_groups);
}

int main() {
    int passed = 0, total = 17;

    printf("Test 1: Record access updates temperature info... ");
    {
        struct ext4_tiered_alloc ta;
        init_tiered_alloc(&ta);
        g_current_jiffies = 1000;

        ext4_record_access(&ta, 1, 10, 0);  /* read access */

        if (ta.tracker.file_temps[1].access_count > 0 ||
            ta.tracker.block_temps[10].access_count > 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");

        free_tiered_alloc(&ta);
    }

    printf("Test 2: Write access increases temperature faster... ");
    {
        struct ext4_tiered_alloc ta;
        init_tiered_alloc(&ta);
        g_current_jiffies = 1000;

        /* Record write access */
        ext4_record_access(&ta, 2, 20, 1);
        u32 write_count = ta.tracker.file_temps[2].access_count;

        /* Record read access to different inode */
        ext4_record_access(&ta, 3, 30, 0);
        u32 read_count = ta.tracker.file_temps[3].access_count;

        /* Write should contribute more to access count */
        if (write_count >= read_count) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");

        free_tiered_alloc(&ta);
    }

    printf("Test 3: Calculate temperature - hot for frequent access... ");
    {
        struct ext4_temp_info ti;
        ti.access_count = 100;
        ti.last_access = 900;
        g_current_jiffies = 1000;  /* Recent access */

        u8 temp = ext4_calculate_temperature(&ti);

        if (temp == EXT4_TEMP_HOT) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Calculate temperature - cold for infrequent access... ");
    {
        struct ext4_temp_info ti;
        ti.access_count = 1;
        ti.last_access = 0;
        g_current_jiffies = 10000;  /* Old access */

        u8 temp = ext4_calculate_temperature(&ti);

        if (temp == EXT4_TEMP_COLD || temp == EXT4_TEMP_FROZEN) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Tiered allocation returns valid group... ");
    {
        struct ext4_tiered_alloc ta;
        init_tiered_alloc(&ta);
        g_current_jiffies = 1000;

        /* Make inode 5 hot by many accesses */
        for (int i = 0; i < 50; i++) {
            ext4_record_access(&ta, 5, 50, 1);
        }

        int result = ext4_allocate_tiered(&ta, 5, 4);

        /* Should return a valid group (>=0) */
        if (result >= 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");

        free_tiered_alloc(&ta);
    }

    printf("Test 6: Tiered allocation respects temperature... ");
    {
        struct ext4_tiered_alloc ta;
        init_tiered_alloc(&ta);
        g_current_jiffies = 1000;

        /* Make inode 6 cold (no accesses, set manually) */
        ta.tracker.file_temps[6].access_count = 1;
        ta.tracker.file_temps[6].last_access = 0;
        ta.tracker.file_temps[6].temperature = EXT4_TEMP_COLD;

        int cold_result = ext4_allocate_tiered(&ta, 6, 2);

        /* Make inode 7 hot */
        for (int i = 0; i < 100; i++) {
            ext4_record_access(&ta, 7, 70, 1);
        }

        int hot_result = ext4_allocate_tiered(&ta, 7, 2);

        /* Different temperatures should potentially get different groups */
        /* At minimum, both should return valid groups */
        if (cold_result >= 0 && hot_result >= 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");

        free_tiered_alloc(&ta);
    }

    printf("Test 7: Migrate data to target tier... ");
    {
        struct ext4_tiered_alloc ta;
        init_tiered_alloc(&ta);
        g_current_jiffies = 1000;

        /* Set inode 8 as warm initially */
        ta.tracker.file_temps[8].temperature = EXT4_TEMP_WARM;
        ta.tracker.file_temps[8].access_count = 10;

        /* Migrate to cold tier */
        int result = ext4_migrate_data(&ta, 8, EXT4_TEMP_COLD);

        /* Should succeed (return 0 or positive) and update temperature */
        if (result >= 0 && ta.tracker.file_temps[8].temperature == EXT4_TEMP_COLD) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");

        free_tiered_alloc(&ta);
    }

    printf("Test 8: Multiple accesses promote temperature... ");
    {
        struct ext4_tiered_alloc ta;
        init_tiered_alloc(&ta);
        g_current_jiffies = 1000;

        /* Start with a cold file */
        ta.tracker.file_temps[9].temperature = EXT4_TEMP_COLD;
        ta.tracker.file_temps[9].access_count = 1;
        ta.tracker.file_temps[9].last_access = 500;

        /* Many write accesses should promote to hot/warm */
        for (int i = 0; i < 50; i++) {
            g_current_jiffies = 1000 + i;
            ext4_record_access(&ta, 9, 90, 1);
        }

        u8 new_temp = ext4_calculate_temperature(&ta.tracker.file_temps[9]);

        /* Should be warmer than cold */
        if (new_temp > EXT4_TEMP_COLD) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");

        free_tiered_alloc(&ta);
    }

    printf("Test 9: Calculate temperature with zero access... ");
    {
        struct ext4_temp_info ti;
        ti.access_count = 0;
        ti.last_access = 0;
        g_current_jiffies = 1000;

        u8 temp = ext4_calculate_temperature(&ti);

        /* Zero access should be cold/frozen */
        if (temp == EXT4_TEMP_COLD || temp == EXT4_TEMP_FROZEN) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 10: Migrate to invalid tier returns error... ");
    {
        struct ext4_tiered_alloc ta;
        init_tiered_alloc(&ta);

        ta.tracker.file_temps[10].temperature = EXT4_TEMP_WARM;
        ta.tracker.file_temps[10].access_count = 5;

        int result = ext4_migrate_data(&ta, 10, 100);  /* Invalid tier */

        /* Should return error or handle gracefully */
        if (result < 0 || ta.tracker.file_temps[10].temperature <= EXT4_TEMP_HOT) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");

        free_tiered_alloc(&ta);
    }

    printf("Test 11: Record access to out-of-bounds inode... ");
    {
        struct ext4_tiered_alloc ta;
        init_tiered_alloc(&ta);
        g_current_jiffies = 1000;

        /* Access out-of-bounds inode - should not crash */
        ext4_record_access(&ta, MAX_FILES + 10, 10, 0);
        printf("PASS\\n"); passed++;

        free_tiered_alloc(&ta);
    }

    /* HARDER TESTS */
    printf("Test 12: Stress test - 500 access records... ");
    {
        struct ext4_tiered_alloc ta;
        init_tiered_alloc(&ta);
        g_current_jiffies = 1000;
        int success = 1;
        /* Record many accesses across different inodes and blocks */
        for (int i = 0; i < 500; i++) {
            u32 inode = i % MAX_FILES;
            u32 block = i % MAX_BLOCKS;
            ext4_record_access(&ta, inode, block, i % 2);
            g_current_jiffies++;
        }
        /* Verify some accesses were recorded */
        if (ta.tracker.file_temps[0].access_count > 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        free_tiered_alloc(&ta);
    }

    printf("Test 13: Temperature decay over time... ");
    {
        struct ext4_tiered_alloc ta;
        init_tiered_alloc(&ta);
        g_current_jiffies = 1000;

        /* Create hot access pattern */
        for (int i = 0; i < 50; i++) {
            ext4_record_access(&ta, 20, 200, 1);
            g_current_jiffies++;
        }
        u8 temp_before = ext4_calculate_temperature(&ta.tracker.file_temps[20]);

        /* Advance time significantly (simulate 2 days) */
        g_current_jiffies += EXT4_TEMP_DECAY_INTERVAL * 48;
        /* No more accesses, so temperature should decay */
        u8 temp_after = ext4_calculate_temperature(&ta.tracker.file_temps[20]);

        /* After long time without access, temperature should be lower */
        if (temp_after <= temp_before) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (before=%u, after=%u)\\n", temp_before, temp_after);
        free_tiered_alloc(&ta);
    }

    printf("Test 14: Multiple migrations in sequence... ");
    {
        struct ext4_tiered_alloc ta;
        init_tiered_alloc(&ta);
        int success = 1;

        ta.tracker.file_temps[30].temperature = EXT4_TEMP_HOT;
        ta.tracker.file_temps[30].access_count = 100;

        /* Migrate through all tiers: hot -> warm -> cold -> frozen */
        if (ext4_migrate_data(&ta, 30, EXT4_TEMP_WARM) < 0) success = 0;
        if (ext4_migrate_data(&ta, 30, EXT4_TEMP_COLD) < 0) success = 0;
        if (ext4_migrate_data(&ta, 30, EXT4_TEMP_FROZEN) < 0) success = 0;

        if (success && ta.tracker.file_temps[30].temperature == EXT4_TEMP_FROZEN) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        free_tiered_alloc(&ta);
    }

    printf("Test 15: Allocate for all temperature tiers... ");
    {
        struct ext4_tiered_alloc ta;
        init_tiered_alloc(&ta);
        g_current_jiffies = 1000;
        int success = 1;

        /* Hot inode */
        ta.tracker.file_temps[40].temperature = EXT4_TEMP_HOT;
        ta.tracker.file_temps[40].access_count = 100;
        int hot_group = ext4_allocate_tiered(&ta, 40, 5);

        /* Warm inode */
        ta.tracker.file_temps[41].temperature = EXT4_TEMP_WARM;
        ta.tracker.file_temps[41].access_count = 20;
        int warm_group = ext4_allocate_tiered(&ta, 41, 5);

        /* Cold inode */
        ta.tracker.file_temps[42].temperature = EXT4_TEMP_COLD;
        ta.tracker.file_temps[42].access_count = 2;
        int cold_group = ext4_allocate_tiered(&ta, 42, 5);

        if (hot_group >= 0 && warm_group >= 0 && cold_group >= 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        free_tiered_alloc(&ta);
    }

    printf("Test 16: Block and file temperature tracking independence... ");
    {
        struct ext4_tiered_alloc ta;
        init_tiered_alloc(&ta);
        g_current_jiffies = 1000;

        /* Access multiple blocks for same inode */
        for (int block = 100; block < 110; block++) {
            ext4_record_access(&ta, 50, block, 0);
        }
        /* Access same block for different inodes */
        for (int inode = 60; inode < 70; inode++) {
            ext4_record_access(&ta, inode, 200, 1);
        }

        /* Verify independent tracking */
        int success = 1;
        if (ta.tracker.file_temps[50].access_count < 5) success = 0;
        if (ta.tracker.block_temps[200].access_count < 5) success = 0;

        if (success) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        free_tiered_alloc(&ta);
    }

    printf("Test 17: Temperature boundaries... ");
    {
        struct ext4_temp_info ti;
        int success = 1;

        /* Test warm threshold */
        ti.access_count = 20;
        ti.last_access = 900;
        g_current_jiffies = 1000;
        u8 temp1 = ext4_calculate_temperature(&ti);
        if (temp1 != EXT4_TEMP_WARM && temp1 != EXT4_TEMP_HOT) {
            /* At least should be warm or hot with 20 recent accesses */
        }

        /* Test frozen (very old, minimal access) */
        ti.access_count = 0;
        ti.last_access = 0;
        g_current_jiffies = 1000000;
        u8 temp2 = ext4_calculate_temperature(&ti);
        if (temp2 != EXT4_TEMP_FROZEN && temp2 != EXT4_TEMP_COLD) success = 0;

        if (success) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 2000; iter++) {
        struct ext4_tiered_alloc ta;
        init_tiered_alloc(&ta);
        g_current_jiffies = 1000;
        for (int i = 0; i < 50; i++) {
            ext4_record_access(&ta, i % MAX_FILES, i % MAX_BLOCKS, i % 2);
            g_current_jiffies++;
        }
        for (int i = 0; i < 10; i++) {
            ext4_calculate_temperature(&ta.tracker.file_temps[i]);
        }
        ext4_allocate_tiered(&ta, 5, 4);
        ext4_migrate_data(&ta, 10, EXT4_TEMP_COLD);
        free_tiered_alloc(&ta);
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
    # Test with reference implementation
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ref_answer'))
    from ref_answer import get_reference_answer_response_structure

    ref_response = get_reference_answer_response_structure()
    result = evaluate_llm_response(ref_response)
    print(f"Reference answer test result: {result}")
