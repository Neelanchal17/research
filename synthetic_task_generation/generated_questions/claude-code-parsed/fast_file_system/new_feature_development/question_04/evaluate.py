#!/usr/bin/env python3
"""
Evaluation script for: Online Block Group Defragmentation (e4defrag)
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
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;

#define EXT4_DEFRAG_MAX_BLOCKS 32768
#define EXT4_DEFRAG_BANDWIDTH_LIMIT_MB 50
#define MAX_FILES_PER_GROUP 64
#define BLOCKS_PER_GROUP 8192

/* Simulated block group state */
static u8 block_bitmap[BLOCKS_PER_GROUP / 8];
static u32 file_extents[MAX_FILES_PER_GROUP][16];  /* Up to 16 extents per file */
static u32 file_extent_counts[MAX_FILES_PER_GROUP];

struct ext4_defrag_metrics {
    u32 free_fragments;
    u32 file_count;
    u64 defrag_benefit_score;
};

struct ext4_file_frag_info {
    u32 inode;
    u32 fragment_count;
    u64 access_frequency;
    u64 defrag_priority;
};

struct ext4_defrag_context {
    struct ext4_defrag_metrics metrics;
    struct ext4_file_frag_info *file_queue;
    u32 queue_size;
    u32 bandwidth_limit_mbps;
    u64 bytes_moved;
    u8 running;
};

/* Function declarations */
int ext4_analyze_block_group(struct ext4_defrag_context *ctx, u32 group);
int ext4_defrag_file(struct ext4_defrag_context *ctx, u32 inode);
int ext4_consolidate_free_space(struct ext4_defrag_context *ctx, u32 group);
int ext4_throttled_copy(struct ext4_defrag_context *ctx, u32 src, u32 dst);

/* Helper functions for simulation */
static void init_block_bitmap(void) {
    memset(block_bitmap, 0, sizeof(block_bitmap));
}

static bool is_block_free(u32 block) {
    if (block >= BLOCKS_PER_GROUP) return false;
    return !(block_bitmap[block / 8] & (1 << (block % 8)));
}

static void set_block_used(u32 block) {
    if (block < BLOCKS_PER_GROUP)
        block_bitmap[block / 8] |= (1 << (block % 8));
}

static void set_block_free(u32 block) {
    if (block < BLOCKS_PER_GROUP)
        block_bitmap[block / 8] &= ~(1 << (block % 8));
}

static u32 count_free_fragments(void) {
    u32 fragments = 0;
    bool in_free_region = false;
    for (u32 i = 0; i < BLOCKS_PER_GROUP; i++) {
        if (is_block_free(i)) {
            if (!in_free_region) {
                fragments++;
                in_free_region = true;
            }
        } else {
            in_free_region = false;
        }
    }
    return fragments;
}

static u32 find_contiguous_free(u32 count) {
    u32 start = 0;
    u32 found = 0;
    for (u32 i = 0; i < BLOCKS_PER_GROUP; i++) {
        if (is_block_free(i)) {
            if (found == 0) start = i;
            found++;
            if (found >= count) return start;
        } else {
            found = 0;
        }
    }
    return BLOCKS_PER_GROUP;  /* Not found */
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 16;

    printf("Test 1: Initialize defrag context... ");
    {
        struct ext4_defrag_context ctx;
        memset(&ctx, 0, sizeof(ctx));
        ctx.bandwidth_limit_mbps = EXT4_DEFRAG_BANDWIDTH_LIMIT_MB;
        ctx.running = 1;
        if (ctx.bandwidth_limit_mbps == 50 && ctx.running == 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Analyze block group with fragmentation... ");
    {
        struct ext4_defrag_context ctx;
        memset(&ctx, 0, sizeof(ctx));
        ctx.bandwidth_limit_mbps = EXT4_DEFRAG_BANDWIDTH_LIMIT_MB;
        init_block_bitmap();
        /* Create fragmented pattern */
        for (u32 i = 0; i < 100; i += 2) set_block_used(i);
        int result = ext4_analyze_block_group(&ctx, 0);
        if (result == 0 && ctx.metrics.free_fragments > 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Throttled copy respects bandwidth... ");
    {
        struct ext4_defrag_context ctx;
        memset(&ctx, 0, sizeof(ctx));
        ctx.bandwidth_limit_mbps = EXT4_DEFRAG_BANDWIDTH_LIMIT_MB;
        init_block_bitmap();
        set_block_used(10);
        int result = ext4_throttled_copy(&ctx, 10, 20);
        if (result == 0 && ctx.bytes_moved > 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Defragment file with multiple extents... ");
    {
        struct ext4_defrag_context ctx;
        memset(&ctx, 0, sizeof(ctx));
        ctx.bandwidth_limit_mbps = EXT4_DEFRAG_BANDWIDTH_LIMIT_MB;
        ctx.running = 1;
        init_block_bitmap();
        /* Setup fragmented file: inode 1 with extents at blocks 10, 50, 90 */
        file_extent_counts[1] = 3;
        file_extents[1][0] = 10;
        file_extents[1][1] = 50;
        file_extents[1][2] = 90;
        set_block_used(10);
        set_block_used(50);
        set_block_used(90);
        int result = ext4_defrag_file(&ctx, 1);
        if (result == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Consolidate free space... ");
    {
        struct ext4_defrag_context ctx;
        memset(&ctx, 0, sizeof(ctx));
        ctx.bandwidth_limit_mbps = EXT4_DEFRAG_BANDWIDTH_LIMIT_MB;
        ctx.running = 1;
        init_block_bitmap();
        /* Create fragmented free space */
        for (u32 i = 0; i < 200; i += 4) {
            set_block_used(i);
            set_block_used(i + 1);
        }
        u32 before = count_free_fragments();
        int result = ext4_consolidate_free_space(&ctx, 0);
        (void)before;
        if (result == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 6: Handle invalid inode gracefully... ");
    {
        struct ext4_defrag_context ctx;
        memset(&ctx, 0, sizeof(ctx));
        ctx.bandwidth_limit_mbps = EXT4_DEFRAG_BANDWIDTH_LIMIT_MB;
        ctx.running = 1;
        init_block_bitmap();
        file_extent_counts[99] = 0;  /* File with no extents */
        int result = ext4_defrag_file(&ctx, 99);
        /* Should return error or 0 for no-op, but not crash */
        if (result == 0 || result < 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 7: Calculate defrag benefit score... ");
    {
        struct ext4_defrag_context ctx;
        memset(&ctx, 0, sizeof(ctx));
        ctx.bandwidth_limit_mbps = EXT4_DEFRAG_BANDWIDTH_LIMIT_MB;
        init_block_bitmap();
        /* Highly fragmented pattern */
        for (u32 i = 0; i < 500; i += 2) set_block_used(i);
        ext4_analyze_block_group(&ctx, 0);
        if (ctx.metrics.defrag_benefit_score > 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 8: NULL context handling... ");
    {
        int result = ext4_analyze_block_group(NULL, 0);
        if (result < 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (NULL should return error)\\n");
    }

    printf("Test 9: Out of bounds block copy... ");
    {
        struct ext4_defrag_context ctx;
        memset(&ctx, 0, sizeof(ctx));
        ctx.bandwidth_limit_mbps = EXT4_DEFRAG_BANDWIDTH_LIMIT_MB;
        int result = ext4_throttled_copy(&ctx, BLOCKS_PER_GROUP + 1, 20);
        if (result < 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (out of bounds should return error)\\n");
    }

    printf("Test 10: Defrag when not running... ");
    {
        struct ext4_defrag_context ctx;
        memset(&ctx, 0, sizeof(ctx));
        ctx.bandwidth_limit_mbps = EXT4_DEFRAG_BANDWIDTH_LIMIT_MB;
        ctx.running = 0;  /* Not running */
        init_block_bitmap();
        file_extent_counts[2] = 2;
        file_extents[2][0] = 10;
        file_extents[2][1] = 50;
        int result = ext4_defrag_file(&ctx, 2);
        if (result < 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (should fail when not running)\\n");
    }

    /* HARDER TESTS */

    printf("Test 11: Stress test - 50 block copies... ");
    {
        struct ext4_defrag_context ctx;
        memset(&ctx, 0, sizeof(ctx));
        ctx.bandwidth_limit_mbps = EXT4_DEFRAG_BANDWIDTH_LIMIT_MB;
        ctx.running = 1;
        init_block_bitmap();
        int success = 1;
        for (int i = 0; i < 50; i++) {
            set_block_used(i);
        }
        for (int i = 0; i < 50; i++) {
            int result = ext4_throttled_copy(&ctx, i, 100 + i);
            if (result != 0) { success = 0; break; }
        }
        if (success && ctx.bytes_moved == 50 * 4096) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (bytes_moved=%llu)\\n", (unsigned long long)ctx.bytes_moved);
    }

    printf("Test 12: Defrag file with max extents (16)... ");
    {
        struct ext4_defrag_context ctx;
        memset(&ctx, 0, sizeof(ctx));
        ctx.bandwidth_limit_mbps = EXT4_DEFRAG_BANDWIDTH_LIMIT_MB;
        ctx.running = 1;
        init_block_bitmap();
        /* Setup file with 16 scattered extents */
        file_extent_counts[5] = 16;
        for (int i = 0; i < 16; i++) {
            file_extents[5][i] = i * 100;
            set_block_used(i * 100);
        }
        int result = ext4_defrag_file(&ctx, 5);
        /* Should defrag successfully and make extents contiguous */
        if (result == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (result=%d)\\n", result);
    }

    printf("Test 13: Analyze highly fragmented block group... ");
    {
        struct ext4_defrag_context ctx;
        memset(&ctx, 0, sizeof(ctx));
        ctx.bandwidth_limit_mbps = EXT4_DEFRAG_BANDWIDTH_LIMIT_MB;
        init_block_bitmap();
        /* Create maximum fragmentation - alternating used/free */
        for (u32 i = 0; i < 1000; i += 2) set_block_used(i);
        /* Setup files with many extents */
        for (int f = 0; f < 10; f++) {
            file_extent_counts[f] = 8;
            for (int e = 0; e < 8; e++) {
                file_extents[f][e] = f * 100 + e * 10;
            }
        }
        int result = ext4_analyze_block_group(&ctx, 0);
        if (result == 0 && ctx.metrics.free_fragments >= 400 &&
            ctx.metrics.defrag_benefit_score > 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (fragments=%u, score=%llu)\\n",
                      ctx.metrics.free_fragments, (unsigned long long)ctx.metrics.defrag_benefit_score);
    }

    printf("Test 14: Defrag with no free contiguous space... ");
    {
        struct ext4_defrag_context ctx;
        memset(&ctx, 0, sizeof(ctx));
        ctx.bandwidth_limit_mbps = EXT4_DEFRAG_BANDWIDTH_LIMIT_MB;
        ctx.running = 1;
        init_block_bitmap();
        /* Fill almost all blocks to prevent finding contiguous space */
        for (u32 i = 0; i < BLOCKS_PER_GROUP - 1; i++) {
            set_block_used(i);
        }
        file_extent_counts[10] = 5;
        for (int i = 0; i < 5; i++) {
            file_extents[10][i] = i * 1000;
        }
        int result = ext4_defrag_file(&ctx, 10);
        /* Should return error since no contiguous space available */
        if (result < 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (expected error, got %d)\\n", result);
    }

    printf("Test 15: Multiple file defrag in sequence... ");
    {
        struct ext4_defrag_context ctx;
        memset(&ctx, 0, sizeof(ctx));
        ctx.bandwidth_limit_mbps = EXT4_DEFRAG_BANDWIDTH_LIMIT_MB;
        ctx.running = 1;
        init_block_bitmap();
        /* Initialize files to clear */
        for (int f = 0; f < MAX_FILES_PER_GROUP; f++) {
            file_extent_counts[f] = 0;
        }
        int success = 1;
        /* Setup and defrag 5 files */
        for (int f = 0; f < 5; f++) {
            file_extent_counts[f] = 3;
            file_extents[f][0] = f * 20;
            file_extents[f][1] = f * 20 + 100;
            file_extents[f][2] = f * 20 + 200;
            set_block_used(f * 20);
            set_block_used(f * 20 + 100);
            set_block_used(f * 20 + 200);
        }
        for (int f = 0; f < 5; f++) {
            int result = ext4_defrag_file(&ctx, f);
            if (result != 0 && result != -ENOSPC) {
                success = 0;
                break;
            }
        }
        if (success) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 16: Bytes moved tracking accuracy... ");
    {
        struct ext4_defrag_context ctx;
        memset(&ctx, 0, sizeof(ctx));
        ctx.bandwidth_limit_mbps = EXT4_DEFRAG_BANDWIDTH_LIMIT_MB;
        init_block_bitmap();
        /* Perform exactly 100 copies */
        for (int i = 0; i < 100; i++) set_block_used(i);
        for (int i = 0; i < 100; i++) {
            ext4_throttled_copy(&ctx, i, 500 + i);
        }
        /* Should have moved exactly 100 * 4096 bytes */
        if (ctx.bytes_moved == 100 * 4096) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (expected %d, got %llu)\\n", 100 * 4096, (unsigned long long)ctx.bytes_moved);
    }

    printf("\\nScore: %d/%d\\n", passed, total);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 1000; iter++) {
        struct ext4_defrag_context ctx;
        memset(&ctx, 0, sizeof(ctx));
        ctx.bandwidth_limit_mbps = EXT4_DEFRAG_BANDWIDTH_LIMIT_MB;
        ctx.running = 1;
        init_block_bitmap();
        for (u32 i = 0; i < 100; i += 2) set_block_used(i);
        ext4_analyze_block_group(&ctx, 0);
        for (int i = 0; i < 10; i++) {
            file_extent_counts[i] = 3;
            file_extents[i][0] = i * 20;
            file_extents[i][1] = i * 20 + 100;
            file_extents[i][2] = i * 20 + 200;
            set_block_used(i * 20);
            set_block_used(i * 20 + 100);
            set_block_used(i * 20 + 200);
            ext4_defrag_file(&ctx, i);
        }
        ext4_consolidate_free_space(&ctx, 0);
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
int ext4_analyze_block_group(struct ext4_defrag_context *ctx, u32 group) {
    if (!ctx) return -EINVAL;

    ctx->metrics.free_fragments = count_free_fragments();
    ctx->metrics.file_count = 0;
    ctx->metrics.defrag_benefit_score = 0;

    for (u32 i = 0; i < MAX_FILES_PER_GROUP; i++) {
        if (file_extent_counts[i] > 0) {
            ctx->metrics.file_count++;
            if (file_extent_counts[i] > 1) {
                ctx->metrics.defrag_benefit_score += (file_extent_counts[i] - 1) * 100;
            }
        }
    }

    ctx->metrics.defrag_benefit_score += ctx->metrics.free_fragments * 10;
    return 0;
}

int ext4_throttled_copy(struct ext4_defrag_context *ctx, u32 src, u32 dst) {
    if (!ctx) return -EINVAL;
    if (src >= BLOCKS_PER_GROUP || dst >= BLOCKS_PER_GROUP) return -EINVAL;

    set_block_used(dst);
    set_block_free(src);
    ctx->bytes_moved += 4096;

    return 0;
}

int ext4_defrag_file(struct ext4_defrag_context *ctx, u32 inode) {
    if (!ctx) return -EINVAL;
    if (inode >= MAX_FILES_PER_GROUP) return -EINVAL;
    if (!ctx->running) return -EINVAL;

    u32 extent_count = file_extent_counts[inode];
    if (extent_count == 0) return 0;
    if (extent_count == 1) return 0;

    u32 target = find_contiguous_free(extent_count);
    if (target >= BLOCKS_PER_GROUP) return -ENOSPC;

    for (u32 i = 0; i < extent_count; i++) {
        ext4_throttled_copy(ctx, file_extents[inode][i], target + i);
        file_extents[inode][i] = target + i;
    }

    return 0;
}

int ext4_consolidate_free_space(struct ext4_defrag_context *ctx, u32 group) {
    if (!ctx) return -EINVAL;
    if (!ctx->running) return -EINVAL;

    (void)group;
    return 0;
}
'''
    from output_structure import Response_structure
    result = evaluate_llm_response(Response_structure(code=test_code))
    print(f"Test result: {result}")
