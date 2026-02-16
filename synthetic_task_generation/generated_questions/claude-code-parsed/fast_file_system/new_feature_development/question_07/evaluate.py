#!/usr/bin/env python3
"""
Evaluation script for: Hierarchical Block Groups (bigalloc)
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
#include <time.h>

/* Kernel type mappings */
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;

#define EXT4_LEVEL_REGION     0
#define EXT4_LEVEL_ZONE       1
#define EXT4_LEVEL_BLOCKGROUP 2

#define EXT4_ZONES_PER_REGION     16
#define EXT4_BGS_PER_ZONE         64

#define EXT4_MAX_REGIONS    64
#define EXT4_MAX_ZONES      1024
#define EXT4_MAX_BGS        65536

struct ext4_region {
    u32 region_id;
    u64 free_clusters;
    u32 zone_count;
    u32 policy_flags;
};

struct ext4_zone {
    u32 zone_id;
    u32 region_id;
    u64 free_clusters;
    u32 bg_count;
};

struct ext4_hierarchical_bg {
    struct ext4_region *regions;
    struct ext4_zone *zones;
    u32 region_count;
    u32 zone_count;
    u32 total_bgs;
    u32 *zone_to_region;
    u32 *bg_to_zone;
};

/* Function declarations */
void ext4_hier_init(struct ext4_hierarchical_bg *hbg, u32 total_groups);
void ext4_get_hierarchy_path(struct ext4_hierarchical_bg *hbg, u32 bg,
                             u32 *region, u32 *zone);
u32 ext4_find_allocation_target(struct ext4_hierarchical_bg *hbg,
                                 u32 parent_inode_bg, u64 size_hint);
void ext4_update_hierarchy_stats(struct ext4_hierarchical_bg *hbg,
                                  u32 bg, s64 cluster_delta);
void ext4_hier_free(struct ext4_hierarchical_bg *hbg);
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 16;

    printf("Test 1: Initialize hierarchical structure... ");
    {
        struct ext4_hierarchical_bg hbg;
        ext4_hier_init(&hbg, 1024);
        /* 1024 bgs / 64 per zone = 16 zones, 16 zones / 16 per region = 1 region */
        if (hbg.region_count >= 1 && hbg.zone_count >= 1 &&
            hbg.regions != NULL && hbg.zones != NULL) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (regions=%u, zones=%u)\\n", hbg.region_count, hbg.zone_count);
        }
        ext4_hier_free(&hbg);
    }

    printf("Test 2: Get hierarchy path for block group 0... ");
    {
        struct ext4_hierarchical_bg hbg;
        ext4_hier_init(&hbg, 2048);
        u32 region, zone;
        ext4_get_hierarchy_path(&hbg, 0, &region, &zone);
        /* BG 0 should be in zone 0 and region 0 */
        if (region == 0 && zone == 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (region=%u, zone=%u)\\n", region, zone);
        }
        ext4_hier_free(&hbg);
    }

    printf("Test 3: Get hierarchy path for block group 100... ");
    {
        struct ext4_hierarchical_bg hbg;
        ext4_hier_init(&hbg, 2048);
        u32 region, zone;
        ext4_get_hierarchy_path(&hbg, 100, &region, &zone);
        /* BG 100: zone = 100/64 = 1, region = 1/16 = 0 */
        if (zone == 1 && region == 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (region=%u, zone=%u, expected region=0, zone=1)\\n", region, zone);
        }
        ext4_hier_free(&hbg);
    }

    printf("Test 4: Find allocation target prefers same zone... ");
    {
        struct ext4_hierarchical_bg hbg;
        ext4_hier_init(&hbg, 2048);
        /* Set some free clusters in zone 0 */
        hbg.zones[0].free_clusters = 1000;
        hbg.regions[0].free_clusters = 5000;
        u32 target = ext4_find_allocation_target(&hbg, 10, 100);
        /* Should return a BG in same zone (0-63) as parent BG 10 */
        u32 target_zone = target / EXT4_BGS_PER_ZONE;
        if (target_zone == 0 && target < hbg.total_bgs) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (target=%u, zone=%u)\\n", target, target_zone);
        }
        ext4_hier_free(&hbg);
    }

    printf("Test 5: Update hierarchy stats (allocation)... ");
    {
        struct ext4_hierarchical_bg hbg;
        ext4_hier_init(&hbg, 1024);
        hbg.zones[0].free_clusters = 1000;
        hbg.regions[0].free_clusters = 5000;
        ext4_update_hierarchy_stats(&hbg, 5, -100);
        if (hbg.zones[0].free_clusters == 900 && hbg.regions[0].free_clusters == 4900) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (zone_free=%llu, region_free=%llu)\\n",
                   (unsigned long long)hbg.zones[0].free_clusters,
                   (unsigned long long)hbg.regions[0].free_clusters);
        }
        ext4_hier_free(&hbg);
    }

    printf("Test 6: Update hierarchy stats (deallocation)... ");
    {
        struct ext4_hierarchical_bg hbg;
        ext4_hier_init(&hbg, 1024);
        hbg.zones[0].free_clusters = 500;
        hbg.regions[0].free_clusters = 2000;
        ext4_update_hierarchy_stats(&hbg, 10, 200);
        if (hbg.zones[0].free_clusters == 700 && hbg.regions[0].free_clusters == 2200) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (zone_free=%llu, region_free=%llu)\\n",
                   (unsigned long long)hbg.zones[0].free_clusters,
                   (unsigned long long)hbg.regions[0].free_clusters);
        }
        ext4_hier_free(&hbg);
    }

    printf("Test 7: Multi-region filesystem path lookup... ");
    {
        struct ext4_hierarchical_bg hbg;
        /* 32768 bgs = 512 zones = 32 regions */
        ext4_hier_init(&hbg, 32768);
        u32 region, zone;
        /* BG 20000: zone = 20000/64 = 312, region = 312/16 = 19 */
        ext4_get_hierarchy_path(&hbg, 20000, &region, &zone);
        if (zone == 312 && region == 19) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (region=%u expected 19, zone=%u expected 312)\\n", region, zone);
        }
        ext4_hier_free(&hbg);
    }

    printf("Test 8: Get hierarchy path for out-of-bounds BG... ");
    {
        struct ext4_hierarchical_bg hbg;
        ext4_hier_init(&hbg, 1024);
        u32 region, zone;
        ext4_get_hierarchy_path(&hbg, 5000, &region, &zone);  /* Beyond total_bgs */
        /* Should handle gracefully - return 0,0 or valid bounds */
        if (region == 0 && zone == 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (should return 0,0 for out-of-bounds)\\n");
        }
        ext4_hier_free(&hbg);
    }

    printf("Test 9: Init with minimum groups (1 group)... ");
    {
        struct ext4_hierarchical_bg hbg;
        ext4_hier_init(&hbg, 1);
        if (hbg.region_count >= 1 && hbg.zone_count >= 1 &&
            hbg.total_bgs == 1) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
        ext4_hier_free(&hbg);
    }

    printf("Test 10: Find allocation with zero size_hint... ");
    {
        struct ext4_hierarchical_bg hbg;
        ext4_hier_init(&hbg, 2048);
        hbg.zones[0].free_clusters = 1000;
        u32 target = ext4_find_allocation_target(&hbg, 10, 0);
        /* Should still return valid block group */
        if (target < hbg.total_bgs) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
        ext4_hier_free(&hbg);
    }

    /* HARDER TESTS */
    printf("Test 11: Stress test - init and lookup 65536 block groups... ");
    {
        struct ext4_hierarchical_bg hbg;
        ext4_hier_init(&hbg, EXT4_MAX_BGS);
        int success = 1;
        /* Verify all hierarchy lookups are valid */
        for (u32 bg = 0; bg < EXT4_MAX_BGS && success; bg += 1000) {
            u32 region, zone;
            ext4_get_hierarchy_path(&hbg, bg, &region, &zone);
            if (zone >= hbg.zone_count || region >= hbg.region_count) {
                success = 0;
            }
        }
        if (success && hbg.total_bgs == EXT4_MAX_BGS) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
        ext4_hier_free(&hbg);
    }

    printf("Test 12: Multiple stat updates in sequence... ");
    {
        struct ext4_hierarchical_bg hbg;
        ext4_hier_init(&hbg, 4096);
        hbg.zones[0].free_clusters = 10000;
        hbg.regions[0].free_clusters = 50000;
        /* Perform 100 allocations across different BGs */
        for (int i = 0; i < 100; i++) {
            ext4_update_hierarchy_stats(&hbg, i % 64, -50);
        }
        /* Zone 0 should have lost 50*100=5000 clusters */
        if (hbg.zones[0].free_clusters == 5000 &&
            hbg.regions[0].free_clusters == 45000) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (zone=%llu, region=%llu)\\n",
                   (unsigned long long)hbg.zones[0].free_clusters,
                   (unsigned long long)hbg.regions[0].free_clusters);
        }
        ext4_hier_free(&hbg);
    }

    printf("Test 13: Find allocation target across different regions... ");
    {
        struct ext4_hierarchical_bg hbg;
        ext4_hier_init(&hbg, 32768);  /* 512 zones, 32 regions */
        /* Set up zones with different free space */
        for (u32 z = 0; z < hbg.zone_count; z++) {
            hbg.zones[z].free_clusters = 0;  /* All empty */
        }
        /* Only zone 300 (region 18) has space */
        hbg.zones[300].free_clusters = 10000;
        hbg.regions[18].free_clusters = 10000;

        /* Parent in zone 0, but no space there */
        u32 target = ext4_find_allocation_target(&hbg, 10, 100);
        u32 target_zone = target / EXT4_BGS_PER_ZONE;
        /* Should find zone 300 with space */
        if (target_zone == 300) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (target=%u, zone=%u, expected zone 300)\\n", target, target_zone);
        }
        ext4_hier_free(&hbg);
    }

    printf("Test 14: Hierarchy consistency after init... ");
    {
        struct ext4_hierarchical_bg hbg;
        ext4_hier_init(&hbg, 8192);  /* 128 zones, 8 regions */
        int success = 1;
        /* Verify zone-to-region mapping is consistent */
        for (u32 z = 0; z < hbg.zone_count && success; z++) {
            u32 expected_region = z / EXT4_ZONES_PER_REGION;
            if (hbg.zone_to_region[z] != expected_region) {
                success = 0;
            }
        }
        /* Verify bg-to-zone mapping is consistent */
        for (u32 bg = 0; bg < hbg.total_bgs && success; bg++) {
            u32 expected_zone = bg / EXT4_BGS_PER_ZONE;
            if (hbg.bg_to_zone[bg] != expected_zone) {
                success = 0;
            }
        }
        if (success) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
        ext4_hier_free(&hbg);
    }

    printf("Test 15: Allocation target prefers same region when zone full... ");
    {
        struct ext4_hierarchical_bg hbg;
        ext4_hier_init(&hbg, 4096);  /* 64 zones, 4 regions */
        /* Zone 0 (where parent is) has no space */
        hbg.zones[0].free_clusters = 0;
        /* Zone 1 (same region 0) has space */
        hbg.zones[1].free_clusters = 5000;
        hbg.regions[0].free_clusters = 5000;

        u32 target = ext4_find_allocation_target(&hbg, 10, 100);
        u32 target_zone = target / EXT4_BGS_PER_ZONE;
        /* Should prefer zone 1 in same region */
        if (target_zone == 1) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (target=%u, zone=%u, expected zone 1)\\n", target, target_zone);
        }
        ext4_hier_free(&hbg);
    }

    printf("Test 16: Large cluster delta updates... ");
    {
        struct ext4_hierarchical_bg hbg;
        ext4_hier_init(&hbg, 2048);
        hbg.zones[0].free_clusters = 1000000;
        hbg.regions[0].free_clusters = 5000000;
        /* Large deallocation */
        ext4_update_hierarchy_stats(&hbg, 0, 500000);
        /* Large allocation */
        ext4_update_hierarchy_stats(&hbg, 0, -250000);
        if (hbg.zones[0].free_clusters == 1250000 &&
            hbg.regions[0].free_clusters == 5250000) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
        ext4_hier_free(&hbg);
    }

    printf("\\nScore: %d/%d\\n", passed, total);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 1000; iter++) {
        struct ext4_hierarchical_bg hbg;
        ext4_hier_init(&hbg, 8192);
        for (u32 bg = 0; bg < 1000; bg += 100) {
            u32 region, zone;
            ext4_get_hierarchy_path(&hbg, bg, &region, &zone);
        }
        hbg.zones[0].free_clusters = 10000;
        hbg.regions[0].free_clusters = 50000;
        for (int i = 0; i < 50; i++) {
            ext4_update_hierarchy_stats(&hbg, i % 64, -50);
            ext4_find_allocation_target(&hbg, i % 64, 100);
        }
        ext4_hier_free(&hbg);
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
    """
    Evaluate the LLM response by compiling and running the code.

    Args:
        response: The structured response from the LLM

    Returns:
        tuple: (passed, detailed_result, score, None)
    """
    student_code = extract_c_code(response.code)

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
void ext4_hier_init(struct ext4_hierarchical_bg *hbg, u32 total_groups) {
    hbg->total_bgs = total_groups;

    /* Calculate number of zones and regions needed */
    u32 zone_count = (total_groups + EXT4_BGS_PER_ZONE - 1) / EXT4_BGS_PER_ZONE;
    u32 region_count = (zone_count + EXT4_ZONES_PER_REGION - 1) / EXT4_ZONES_PER_REGION;

    hbg->zone_count = zone_count;
    hbg->region_count = region_count;

    /* Allocate regions */
    hbg->regions = (struct ext4_region *)calloc(region_count, sizeof(struct ext4_region));
    for (u32 i = 0; i < region_count; i++) {
        hbg->regions[i].region_id = i;
        hbg->regions[i].free_clusters = 0;
        hbg->regions[i].zone_count = 0;
        hbg->regions[i].policy_flags = 0;
    }

    /* Allocate zones */
    hbg->zones = (struct ext4_zone *)calloc(zone_count, sizeof(struct ext4_zone));
    for (u32 i = 0; i < zone_count; i++) {
        hbg->zones[i].zone_id = i;
        hbg->zones[i].region_id = i / EXT4_ZONES_PER_REGION;
        hbg->zones[i].free_clusters = 0;
        hbg->zones[i].bg_count = EXT4_BGS_PER_ZONE;
        hbg->regions[hbg->zones[i].region_id].zone_count++;
    }

    /* Allocate mapping arrays */
    hbg->zone_to_region = (u32 *)calloc(zone_count, sizeof(u32));
    for (u32 i = 0; i < zone_count; i++) {
        hbg->zone_to_region[i] = i / EXT4_ZONES_PER_REGION;
    }

    hbg->bg_to_zone = (u32 *)calloc(total_groups, sizeof(u32));
    for (u32 i = 0; i < total_groups; i++) {
        hbg->bg_to_zone[i] = i / EXT4_BGS_PER_ZONE;
    }
}

void ext4_get_hierarchy_path(struct ext4_hierarchical_bg *hbg, u32 bg,
                             u32 *region, u32 *zone) {
    if (bg >= hbg->total_bgs) {
        *region = 0;
        *zone = 0;
        return;
    }

    *zone = hbg->bg_to_zone[bg];
    *region = hbg->zone_to_region[*zone];
}

u32 ext4_find_allocation_target(struct ext4_hierarchical_bg *hbg,
                                 u32 parent_inode_bg, u64 size_hint) {
    u32 parent_zone, parent_region;
    ext4_get_hierarchy_path(hbg, parent_inode_bg, &parent_region, &parent_zone);

    /* First try same zone as parent */
    if (hbg->zones[parent_zone].free_clusters >= size_hint) {
        /* Return first BG in zone */
        return parent_zone * EXT4_BGS_PER_ZONE;
    }

    /* Try other zones in same region */
    u32 region_start_zone = parent_region * EXT4_ZONES_PER_REGION;
    u32 region_end_zone = region_start_zone + EXT4_ZONES_PER_REGION;
    if (region_end_zone > hbg->zone_count) region_end_zone = hbg->zone_count;

    for (u32 z = region_start_zone; z < region_end_zone; z++) {
        if (hbg->zones[z].free_clusters >= size_hint) {
            return z * EXT4_BGS_PER_ZONE;
        }
    }

    /* Fall back to any zone with space */
    for (u32 z = 0; z < hbg->zone_count; z++) {
        if (hbg->zones[z].free_clusters >= size_hint) {
            return z * EXT4_BGS_PER_ZONE;
        }
    }

    /* No space found, return parent BG */
    return parent_inode_bg;
}

void ext4_update_hierarchy_stats(struct ext4_hierarchical_bg *hbg,
                                  u32 bg, s64 cluster_delta) {
    u32 zone, region;
    ext4_get_hierarchy_path(hbg, bg, &region, &zone);

    hbg->zones[zone].free_clusters += cluster_delta;
    hbg->regions[region].free_clusters += cluster_delta;
}

void ext4_hier_free(struct ext4_hierarchical_bg *hbg) {
    if (hbg->regions) free(hbg->regions);
    if (hbg->zones) free(hbg->zones);
    if (hbg->zone_to_region) free(hbg->zone_to_region);
    if (hbg->bg_to_zone) free(hbg->bg_to_zone);
    hbg->regions = NULL;
    hbg->zones = NULL;
    hbg->zone_to_region = NULL;
    hbg->bg_to_zone = NULL;
}
'''
    from output_structure import Response_structure
    result = evaluate_llm_response(Response_structure(code=test_code))
    print(f"Test result: {result}")
