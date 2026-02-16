#!/usr/bin/env python3
"""
Evaluation script for: Extent-Based Allocation (ext4 extents)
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
typedef uint16_t __le16;
typedef uint32_t __le32;
typedef uint64_t __le64;
typedef uint32_t u32;
typedef uint16_t u16;

#define EXT4_EXTENT_MAGIC 0xF30A
#define EXT4_EXTENT_THRESHOLD 12  /* Convert after 12 direct blocks */
#define EXT4_EXT_MAX_LEN 32768
#define MAX_EXTENTS_PER_INODE 64
#define MAX_INODES 128

/* Based on ext4_extent from fs/ext4/ext4_extents.h */
struct ext4_extent {
    __le32 ee_block;    /* First logical block */
    __le16 ee_len;      /* Number of blocks (max 32K) */
    __le16 ee_start_hi; /* High 16 bits of physical block */
    __le32 ee_start_lo; /* Low 32 bits of physical block */
};

struct ext4_extent_header {
    __le16 eh_magic;    /* Magic number (0xF30A) */
    __le16 eh_entries;  /* Number of valid entries */
    __le16 eh_max;      /* Maximum entries */
    __le16 eh_depth;    /* Tree depth (0 = leaf) */
    __le32 eh_generation;
};

struct ext4_extent_alloc {
    struct ext4_extent_header *trees;  /* Per-inode extent trees */
    struct ext4_extent *extents;       /* Extent storage: MAX_EXTENTS_PER_INODE per inode */
    u32 max_inodes;
};

/* Function declarations */
void ext4_ext_init_tree(struct ext4_extent_alloc *ea, u32 inode);
int ext4_ext_map_blocks(struct ext4_extent_alloc *ea, u32 inode,
                        u32 logical_block, u32 *physical_block);
int ext4_ext_insert_extent(struct ext4_extent_alloc *ea, u32 inode,
                           struct ext4_extent *extent);
int ext4_ext_try_to_merge(struct ext4_extent_alloc *ea, u32 inode,
                          struct ext4_extent *extent);
int ext4_convert_to_extents(struct ext4_extent_alloc *ea, u32 inode,
                            u32 *block_pointers, u32 count);
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 17;

    printf("Test 1: Initialize extent tree... ");
    {
        struct ext4_extent_header trees[MAX_INODES];
        struct ext4_extent extents[MAX_INODES * MAX_EXTENTS_PER_INODE];
        struct ext4_extent_alloc ea = {trees, extents, MAX_INODES};
        memset(trees, 0, sizeof(trees));
        memset(extents, 0, sizeof(extents));
        ext4_ext_init_tree(&ea, 0);
        if (trees[0].eh_magic == EXT4_EXTENT_MAGIC &&
            trees[0].eh_entries == 0 &&
            trees[0].eh_depth == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Insert single extent... ");
    {
        struct ext4_extent_header trees[MAX_INODES];
        struct ext4_extent extents[MAX_INODES * MAX_EXTENTS_PER_INODE];
        struct ext4_extent_alloc ea = {trees, extents, MAX_INODES};
        memset(trees, 0, sizeof(trees));
        memset(extents, 0, sizeof(extents));
        ext4_ext_init_tree(&ea, 0);
        struct ext4_extent ext = {0, 10, 0, 100};  /* logical 0, len 10, phys 100 */
        int ret = ext4_ext_insert_extent(&ea, 0, &ext);
        if (ret == 0 && trees[0].eh_entries == 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Map blocks after insert... ");
    {
        struct ext4_extent_header trees[MAX_INODES];
        struct ext4_extent extents[MAX_INODES * MAX_EXTENTS_PER_INODE];
        struct ext4_extent_alloc ea = {trees, extents, MAX_INODES};
        memset(trees, 0, sizeof(trees));
        memset(extents, 0, sizeof(extents));
        ext4_ext_init_tree(&ea, 0);
        struct ext4_extent ext = {0, 10, 0, 100};
        ext4_ext_insert_extent(&ea, 0, &ext);
        u32 phys = 0;
        int ret = ext4_ext_map_blocks(&ea, 0, 5, &phys);
        if (ret == 0 && phys == 105) {  /* logical 5 -> physical 105 */
            printf("PASS\\n"); passed++;
        } else printf("FAIL (ret=%d, phys=%u)\\n", ret, phys);
    }

    printf("Test 4: Map blocks outside extent returns error... ");
    {
        struct ext4_extent_header trees[MAX_INODES];
        struct ext4_extent extents[MAX_INODES * MAX_EXTENTS_PER_INODE];
        struct ext4_extent_alloc ea = {trees, extents, MAX_INODES};
        memset(trees, 0, sizeof(trees));
        memset(extents, 0, sizeof(extents));
        ext4_ext_init_tree(&ea, 0);
        struct ext4_extent ext = {0, 10, 0, 100};
        ext4_ext_insert_extent(&ea, 0, &ext);
        u32 phys = 0;
        int ret = ext4_ext_map_blocks(&ea, 0, 20, &phys);  /* outside range */
        if (ret != 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Merge adjacent extents... ");
    {
        struct ext4_extent_header trees[MAX_INODES];
        struct ext4_extent extents[MAX_INODES * MAX_EXTENTS_PER_INODE];
        struct ext4_extent_alloc ea = {trees, extents, MAX_INODES};
        memset(trees, 0, sizeof(trees));
        memset(extents, 0, sizeof(extents));
        ext4_ext_init_tree(&ea, 0);
        struct ext4_extent ext1 = {0, 10, 0, 100};  /* logical 0-9, phys 100-109 */
        ext4_ext_insert_extent(&ea, 0, &ext1);
        struct ext4_extent ext2 = {10, 5, 0, 110};  /* logical 10-14, phys 110-114 (contiguous) */
        int ret = ext4_ext_try_to_merge(&ea, 0, &ext2);
        /* After merge: single extent logical 0-14, phys 100-114, len=15 */
        u32 phys = 0;
        ext4_ext_map_blocks(&ea, 0, 12, &phys);
        if (ret == 0 && phys == 112) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (ret=%d, phys=%u)\\n", ret, phys);
    }

    printf("Test 6: Convert block pointers to extents... ");
    {
        struct ext4_extent_header trees[MAX_INODES];
        struct ext4_extent extents[MAX_INODES * MAX_EXTENTS_PER_INODE];
        struct ext4_extent_alloc ea = {trees, extents, MAX_INODES};
        memset(trees, 0, sizeof(trees));
        memset(extents, 0, sizeof(extents));
        ext4_ext_init_tree(&ea, 1);
        u32 blocks[] = {50, 51, 52, 53, 54};  /* 5 contiguous blocks */
        int ret = ext4_convert_to_extents(&ea, 1, blocks, 5);
        u32 phys = 0;
        ext4_ext_map_blocks(&ea, 1, 3, &phys);
        if (ret == 0 && phys == 53 && trees[1].eh_entries == 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (ret=%d, phys=%u, entries=%u)\\n", ret, phys, trees[1].eh_entries);
    }

    printf("Test 7: Convert non-contiguous blocks creates multiple extents... ");
    {
        struct ext4_extent_header trees[MAX_INODES];
        struct ext4_extent extents[MAX_INODES * MAX_EXTENTS_PER_INODE];
        struct ext4_extent_alloc ea = {trees, extents, MAX_INODES};
        memset(trees, 0, sizeof(trees));
        memset(extents, 0, sizeof(extents));
        ext4_ext_init_tree(&ea, 2);
        u32 blocks[] = {10, 11, 12, 50, 51, 52};  /* two groups: 10-12 and 50-52 */
        int ret = ext4_convert_to_extents(&ea, 2, blocks, 6);
        u32 phys1 = 0, phys2 = 0;
        ext4_ext_map_blocks(&ea, 2, 1, &phys1);   /* should be 11 */
        ext4_ext_map_blocks(&ea, 2, 4, &phys2);   /* should be 51 */
        if (ret == 0 && phys1 == 11 && phys2 == 51 && trees[2].eh_entries == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (ret=%d, phys1=%u, phys2=%u, entries=%u)\\n", ret, phys1, phys2, trees[2].eh_entries);
    }

    printf("Test 8: Multiple extents for same inode... ");
    {
        struct ext4_extent_header trees[MAX_INODES];
        struct ext4_extent extents[MAX_INODES * MAX_EXTENTS_PER_INODE];
        struct ext4_extent_alloc ea = {trees, extents, MAX_INODES};
        memset(trees, 0, sizeof(trees));
        memset(extents, 0, sizeof(extents));
        ext4_ext_init_tree(&ea, 3);
        struct ext4_extent ext1 = {0, 5, 0, 200};   /* logical 0-4, phys 200-204 */
        struct ext4_extent ext2 = {10, 5, 0, 300};  /* logical 10-14, phys 300-304 */
        ext4_ext_insert_extent(&ea, 3, &ext1);
        ext4_ext_insert_extent(&ea, 3, &ext2);
        u32 phys1 = 0, phys2 = 0;
        int r1 = ext4_ext_map_blocks(&ea, 3, 2, &phys1);
        int r2 = ext4_ext_map_blocks(&ea, 3, 12, &phys2);
        if (r1 == 0 && r2 == 0 && phys1 == 202 && phys2 == 302 && trees[3].eh_entries == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (phys1=%u, phys2=%u, entries=%u)\\n", phys1, phys2, trees[3].eh_entries);
    }

    printf("Test 9: Map blocks at logical 0 returns first physical block... ");
    {
        struct ext4_extent_header trees[MAX_INODES];
        struct ext4_extent extents[MAX_INODES * MAX_EXTENTS_PER_INODE];
        struct ext4_extent_alloc ea = {trees, extents, MAX_INODES};
        memset(trees, 0, sizeof(trees));
        memset(extents, 0, sizeof(extents));
        ext4_ext_init_tree(&ea, 4);
        struct ext4_extent ext = {0, 10, 0, 500};
        ext4_ext_insert_extent(&ea, 4, &ext);
        u32 phys = 0;
        int ret = ext4_ext_map_blocks(&ea, 4, 0, &phys);
        if (ret == 0 && phys == 500) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (ret=%d, phys=%u)\\n", ret, phys);
    }

    printf("Test 10: Convert empty block list... ");
    {
        struct ext4_extent_header trees[MAX_INODES];
        struct ext4_extent extents[MAX_INODES * MAX_EXTENTS_PER_INODE];
        struct ext4_extent_alloc ea = {trees, extents, MAX_INODES};
        memset(trees, 0, sizeof(trees));
        memset(extents, 0, sizeof(extents));
        ext4_ext_init_tree(&ea, 5);
        int ret = ext4_convert_to_extents(&ea, 5, NULL, 0);
        /* Should handle gracefully */
        if (ret == 0 && trees[5].eh_entries == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 11: Insert extent to invalid inode... ");
    {
        struct ext4_extent_header trees[MAX_INODES];
        struct ext4_extent extents[MAX_INODES * MAX_EXTENTS_PER_INODE];
        struct ext4_extent_alloc ea = {trees, extents, MAX_INODES};
        memset(trees, 0, sizeof(trees));
        memset(extents, 0, sizeof(extents));
        struct ext4_extent ext = {0, 10, 0, 100};
        int ret = ext4_ext_insert_extent(&ea, MAX_INODES + 10, &ext);
        if (ret != 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (out of bounds inode should fail)\\n");
    }

    /* HARDER TESTS */
    printf("Test 12: Stress test - insert MAX_EXTENTS_PER_INODE extents... ");
    {
        struct ext4_extent_header trees[MAX_INODES];
        struct ext4_extent extents[MAX_INODES * MAX_EXTENTS_PER_INODE];
        struct ext4_extent_alloc ea = {trees, extents, MAX_INODES};
        memset(trees, 0, sizeof(trees));
        memset(extents, 0, sizeof(extents));
        ext4_ext_init_tree(&ea, 10);
        int success = 1;
        /* Insert many non-contiguous extents */
        for (u32 i = 0; i < MAX_EXTENTS_PER_INODE && success; i++) {
            struct ext4_extent ext = {i * 100, 10, 0, i * 1000};
            int ret = ext4_ext_insert_extent(&ea, 10, &ext);
            if (ret != 0) success = 0;
        }
        if (success && trees[10].eh_entries == MAX_EXTENTS_PER_INODE) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (entries=%u)\\n", trees[10].eh_entries);
    }

    printf("Test 13: Map blocks across multiple extents... ");
    {
        struct ext4_extent_header trees[MAX_INODES];
        struct ext4_extent extents[MAX_INODES * MAX_EXTENTS_PER_INODE];
        struct ext4_extent_alloc ea = {trees, extents, MAX_INODES};
        memset(trees, 0, sizeof(trees));
        memset(extents, 0, sizeof(extents));
        ext4_ext_init_tree(&ea, 11);
        /* Insert 10 extents */
        for (u32 i = 0; i < 10; i++) {
            struct ext4_extent ext = {i * 20, 15, 0, 1000 + i * 100};
            ext4_ext_insert_extent(&ea, 11, &ext);
        }
        /* Map blocks in different extents */
        int success = 1;
        for (u32 i = 0; i < 10 && success; i++) {
            u32 phys = 0;
            int ret = ext4_ext_map_blocks(&ea, 11, i * 20 + 5, &phys);
            u32 expected = 1000 + i * 100 + 5;
            if (ret != 0 || phys != expected) {
                success = 0;
            }
        }
        if (success) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 14: Convert 20 non-contiguous blocks... ");
    {
        struct ext4_extent_header trees[MAX_INODES];
        struct ext4_extent extents[MAX_INODES * MAX_EXTENTS_PER_INODE];
        struct ext4_extent_alloc ea = {trees, extents, MAX_INODES};
        memset(trees, 0, sizeof(trees));
        memset(extents, 0, sizeof(extents));
        ext4_ext_init_tree(&ea, 12);
        /* Create alternating pattern: 10, 20, 30, 40, ... (non-contiguous) */
        u32 blocks[20];
        for (int i = 0; i < 20; i++) {
            blocks[i] = (i + 1) * 10;
        }
        int ret = ext4_convert_to_extents(&ea, 12, blocks, 20);
        /* Should create 20 single-block extents */
        if (ret == 0 && trees[12].eh_entries == 20) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (ret=%d, entries=%u)\\n", ret, trees[12].eh_entries);
    }

    printf("Test 15: Extent merge at boundary... ");
    {
        struct ext4_extent_header trees[MAX_INODES];
        struct ext4_extent extents[MAX_INODES * MAX_EXTENTS_PER_INODE];
        struct ext4_extent_alloc ea = {trees, extents, MAX_INODES};
        memset(trees, 0, sizeof(trees));
        memset(extents, 0, sizeof(extents));
        ext4_ext_init_tree(&ea, 13);
        /* Create extent at logical 0-99, physical 1000-1099 */
        struct ext4_extent ext1 = {0, 100, 0, 1000};
        ext4_ext_insert_extent(&ea, 13, &ext1);
        /* Try to merge adjacent extent: logical 100-149, physical 1100-1149 */
        struct ext4_extent ext2 = {100, 50, 0, 1100};
        ext4_ext_try_to_merge(&ea, 13, &ext2);
        /* Verify mapping works across merged extent */
        u32 phys1 = 0, phys2 = 0;
        ext4_ext_map_blocks(&ea, 13, 50, &phys1);
        ext4_ext_map_blocks(&ea, 13, 125, &phys2);
        if (phys1 == 1050 && phys2 == 1125) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (phys1=%u, phys2=%u)\\n", phys1, phys2);
    }

    printf("Test 16: Multiple inodes with different extents... ");
    {
        struct ext4_extent_header trees[MAX_INODES];
        struct ext4_extent extents[MAX_INODES * MAX_EXTENTS_PER_INODE];
        struct ext4_extent_alloc ea = {trees, extents, MAX_INODES};
        memset(trees, 0, sizeof(trees));
        memset(extents, 0, sizeof(extents));
        int success = 1;
        /* Initialize and add extents to multiple inodes */
        for (u32 inode = 20; inode < 30 && success; inode++) {
            ext4_ext_init_tree(&ea, inode);
            struct ext4_extent ext = {0, 10, 0, inode * 1000};
            if (ext4_ext_insert_extent(&ea, inode, &ext) != 0) {
                success = 0;
            }
        }
        /* Verify each inode maps correctly */
        for (u32 inode = 20; inode < 30 && success; inode++) {
            u32 phys = 0;
            if (ext4_ext_map_blocks(&ea, inode, 5, &phys) != 0 ||
                phys != inode * 1000 + 5) {
                success = 0;
            }
        }
        if (success) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 17: Map blocks at extent boundary... ");
    {
        struct ext4_extent_header trees[MAX_INODES];
        struct ext4_extent extents[MAX_INODES * MAX_EXTENTS_PER_INODE];
        struct ext4_extent_alloc ea = {trees, extents, MAX_INODES};
        memset(trees, 0, sizeof(trees));
        memset(extents, 0, sizeof(extents));
        ext4_ext_init_tree(&ea, 14);
        struct ext4_extent ext = {0, 10, 0, 500};  /* logical 0-9 */
        ext4_ext_insert_extent(&ea, 14, &ext);
        u32 phys = 0;
        /* Map last valid block */
        int ret1 = ext4_ext_map_blocks(&ea, 14, 9, &phys);
        if (ret1 != 0 || phys != 509) {
            printf("FAIL (last block: ret=%d, phys=%u)\\n", ret1, phys);
        } else {
            /* Map first invalid block */
            int ret2 = ext4_ext_map_blocks(&ea, 14, 10, &phys);
            if (ret2 != 0) {
                printf("PASS\\n"); passed++;
            } else printf("FAIL (block 10 should fail)\\n");
        }
    }

    printf("\\nScore: %d/%d\\n", passed, total);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 5000; iter++) {
        struct ext4_extent_header trees[MAX_INODES];
        struct ext4_extent extents[MAX_INODES * MAX_EXTENTS_PER_INODE];
        struct ext4_extent_alloc ea = {trees, extents, MAX_INODES};
        memset(trees, 0, sizeof(trees));
        memset(extents, 0, sizeof(extents));
        ext4_ext_init_tree(&ea, 0);
        for (int i = 0; i < 10; i++) {
            struct ext4_extent ext = {i * 20, 15, 0, 1000 + i * 100};
            ext4_ext_insert_extent(&ea, 0, &ext);
        }
        for (int i = 0; i < 10; i++) {
            u32 phys = 0;
            ext4_ext_map_blocks(&ea, 0, i * 20 + 5, &phys);
        }
        u32 blocks[] = {50, 51, 52, 53, 54};
        ext4_ext_init_tree(&ea, 1);
        ext4_convert_to_extents(&ea, 1, blocks, 5);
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
    from ref_answer.ref_answer import get_reference_answer_response_structure
    ref_response = get_reference_answer_response_structure()
    result = evaluate_llm_response(ref_response)
    print(f"Reference answer test result: {result}")
