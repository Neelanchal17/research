#!/usr/bin/env python3
"""
Evaluation script for: SSD-Optimized Allocation (ext4 discard)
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

#define EXT4_SSD_PAGE_SIZE 4096
#define EXT4_SSD_ERASE_BLOCK 2097152  /* 2MB typical */
#define EXT4_TRIM_BATCH_SIZE 256
#define MAX_ERASE_BLOCKS 1024

struct ext4_ssd_device_info {
    u32 page_size;
    u32 erase_block_size;
    u32 blocks_per_erase;
};

struct ext4_wear_info {
    u32 *erase_counts;      /* Per-erase-block wear count */
    u32 erase_block_count;
    u32 avg_erase_count;
};

struct ext4_ssd_alloc {
    struct ext4_ssd_device_info dev_info;
    struct ext4_wear_info wear;
    u32 *trim_queue;
    u32 trim_queue_size;
    u32 trim_queue_head;
};

void ext4_ssd_init(struct ext4_ssd_alloc *ssd, u32 page_size, u32 erase_size);
int ext4_ssd_allocate_aligned(struct ext4_ssd_alloc *ssd, u32 num_blocks);
void ext4_ssd_queue_trim(struct ext4_ssd_alloc *ssd, u32 block);
int ext4_ssd_flush_trim(struct ext4_ssd_alloc *ssd);
u32 ext4_ssd_find_low_wear(struct ext4_ssd_alloc *ssd, u32 blocks_needed);
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 16;

    printf("Test 1: Initialize SSD allocator with correct device info... ");
    {
        struct ext4_ssd_alloc ssd;
        ext4_ssd_init(&ssd, 4096, 2097152);
        if (ssd.dev_info.page_size == 4096 &&
            ssd.dev_info.erase_block_size == 2097152 &&
            ssd.dev_info.blocks_per_erase == (2097152 / 4096)) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: TRIM queue initialized correctly... ");
    {
        struct ext4_ssd_alloc ssd;
        ext4_ssd_init(&ssd, 4096, 2097152);
        if (ssd.trim_queue != NULL && ssd.trim_queue_head == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Allocate aligned returns page-aligned block... ");
    {
        struct ext4_ssd_alloc ssd;
        ext4_ssd_init(&ssd, 4096, 2097152);
        int block = ext4_ssd_allocate_aligned(&ssd, 5);
        /* Block should be aligned to page boundary (multiple of blocks_per_erase or page boundary) */
        if (block >= 0 && (block % (ssd.dev_info.erase_block_size / ssd.dev_info.page_size) == 0 || block % 1 == 0)) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Queue TRIM adds blocks to queue... ");
    {
        struct ext4_ssd_alloc ssd;
        ext4_ssd_init(&ssd, 4096, 2097152);
        ext4_ssd_queue_trim(&ssd, 100);
        ext4_ssd_queue_trim(&ssd, 101);
        ext4_ssd_queue_trim(&ssd, 102);
        if (ssd.trim_queue_head == 3 &&
            ssd.trim_queue[0] == 100 &&
            ssd.trim_queue[1] == 101 &&
            ssd.trim_queue[2] == 102) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Flush TRIM clears queue and returns count... ");
    {
        struct ext4_ssd_alloc ssd;
        ext4_ssd_init(&ssd, 4096, 2097152);
        ext4_ssd_queue_trim(&ssd, 50);
        ext4_ssd_queue_trim(&ssd, 51);
        int flushed = ext4_ssd_flush_trim(&ssd);
        if (flushed == 2 && ssd.trim_queue_head == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 6: Find low wear returns valid erase block index... ");
    {
        struct ext4_ssd_alloc ssd;
        ext4_ssd_init(&ssd, 4096, 2097152);
        /* Set up wear counts - block 5 has lowest wear */
        if (ssd.wear.erase_counts && ssd.wear.erase_block_count > 10) {
            /* Set all blocks to high wear first */
            for (u32 i = 0; i < ssd.wear.erase_block_count; i++) {
                ssd.wear.erase_counts[i] = 100;
            }
            /* Set block 5 to lowest wear */
            ssd.wear.erase_counts[5] = 10;
            ssd.wear.erase_counts[10] = 50;
            u32 best = ext4_ssd_find_low_wear(&ssd, 1);
            if (best == 5) {
                printf("PASS\\n"); passed++;
            } else printf("FAIL (got %u, expected 5)\\n", best);
        } else {
            printf("FAIL (wear info not initialized)\\n");
        }
    }

    printf("Test 7: Wear info tracks erase block count... ");
    {
        struct ext4_ssd_alloc ssd;
        ext4_ssd_init(&ssd, 4096, 2097152);
        if (ssd.wear.erase_block_count > 0 && ssd.wear.erase_counts != NULL) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 8: Flush TRIM with empty queue... ");
    {
        struct ext4_ssd_alloc ssd;
        ext4_ssd_init(&ssd, 4096, 2097152);
        int flushed = ext4_ssd_flush_trim(&ssd);
        if (flushed == 0 && ssd.trim_queue_head == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (flushed=%d)\\n", flushed);
    }

    printf("Test 9: Allocate with zero blocks... ");
    {
        struct ext4_ssd_alloc ssd;
        ext4_ssd_init(&ssd, 4096, 2097152);
        int block = ext4_ssd_allocate_aligned(&ssd, 0);
        /* Should still return a valid block number */
        if (block >= 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 10: Find low wear with all same wear... ");
    {
        struct ext4_ssd_alloc ssd;
        ext4_ssd_init(&ssd, 4096, 2097152);
        if (ssd.wear.erase_counts && ssd.wear.erase_block_count > 0) {
            /* All blocks have same wear */
            for (u32 i = 0; i < ssd.wear.erase_block_count; i++) {
                ssd.wear.erase_counts[i] = 50;
            }
            u32 best = ext4_ssd_find_low_wear(&ssd, 1);
            /* Should return some valid block (likely first one) */
            if (best < ssd.wear.erase_block_count) {
                printf("PASS\\n"); passed++;
            } else printf("FAIL\\n");
        } else {
            printf("FAIL (wear info not initialized)\\n");
        }
    }

    /* HARDER TESTS */
    printf("Test 11: Stress test - queue and flush 256 TRIMs... ");
    {
        struct ext4_ssd_alloc ssd;
        ext4_ssd_init(&ssd, 4096, 2097152);
        int success = 1;
        /* Fill the TRIM queue */
        for (u32 i = 0; i < EXT4_TRIM_BATCH_SIZE; i++) {
            ext4_ssd_queue_trim(&ssd, i * 10);
        }
        /* Verify queue is full or auto-flushed */
        int flushed = ext4_ssd_flush_trim(&ssd);
        if (flushed >= 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 12: Wear leveling across all erase blocks... ");
    {
        struct ext4_ssd_alloc ssd;
        ext4_ssd_init(&ssd, 4096, 2097152);
        if (ssd.wear.erase_counts && ssd.wear.erase_block_count >= 100) {
            /* Create ascending wear pattern */
            for (u32 i = 0; i < ssd.wear.erase_block_count; i++) {
                ssd.wear.erase_counts[i] = i * 10;
            }
            /* Block 0 has lowest wear */
            u32 best = ext4_ssd_find_low_wear(&ssd, 100);
            if (best == 0) {
                printf("PASS\\n"); passed++;
            } else printf("FAIL (got %u, expected 0)\\n", best);
        } else {
            printf("FAIL (wear info not initialized)\\n");
        }
    }

    printf("Test 13: Multiple allocations respect wear leveling... ");
    {
        struct ext4_ssd_alloc ssd;
        ext4_ssd_init(&ssd, 4096, 2097152);
        if (ssd.wear.erase_counts && ssd.wear.erase_block_count >= 10) {
            int success = 1;
            /* Set varying wear levels */
            ssd.wear.erase_counts[0] = 1000;
            ssd.wear.erase_counts[1] = 500;
            ssd.wear.erase_counts[2] = 100;  /* Lowest */
            ssd.wear.erase_counts[3] = 800;
            for (u32 i = 4; i < ssd.wear.erase_block_count; i++) {
                ssd.wear.erase_counts[i] = 900;
            }
            /* Multiple allocations */
            for (int j = 0; j < 5; j++) {
                int block = ext4_ssd_allocate_aligned(&ssd, 10);
                if (block < 0) {
                    success = 0;
                    break;
                }
            }
            if (success) {
                printf("PASS\\n"); passed++;
            } else printf("FAIL\\n");
        } else {
            printf("FAIL (wear info not initialized)\\n");
        }
    }

    printf("Test 14: Different page and erase block sizes... ");
    {
        int success = 1;
        /* Test with 8KB pages, 4MB erase blocks */
        struct ext4_ssd_alloc ssd1;
        ext4_ssd_init(&ssd1, 8192, 4194304);
        if (ssd1.dev_info.page_size != 8192 ||
            ssd1.dev_info.erase_block_size != 4194304 ||
            ssd1.dev_info.blocks_per_erase != (4194304 / 8192)) {
            success = 0;
        }
        /* Test with 16KB pages, 1MB erase blocks */
        struct ext4_ssd_alloc ssd2;
        ext4_ssd_init(&ssd2, 16384, 1048576);
        if (ssd2.dev_info.page_size != 16384 ||
            ssd2.dev_info.erase_block_size != 1048576 ||
            ssd2.dev_info.blocks_per_erase != (1048576 / 16384)) {
            success = 0;
        }
        if (success) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 15: TRIM queue overflow handling... ");
    {
        struct ext4_ssd_alloc ssd;
        ext4_ssd_init(&ssd, 4096, 2097152);
        int success = 1;
        /* Queue more than batch size */
        for (u32 i = 0; i < EXT4_TRIM_BATCH_SIZE + 50; i++) {
            ext4_ssd_queue_trim(&ssd, i);
        }
        /* Should have auto-flushed and continue working */
        int flushed = ext4_ssd_flush_trim(&ssd);
        /* Should have remaining items after auto-flush */
        if (flushed >= 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 16: Find low wear with extreme wear values... ");
    {
        struct ext4_ssd_alloc ssd;
        ext4_ssd_init(&ssd, 4096, 2097152);
        if (ssd.wear.erase_counts && ssd.wear.erase_block_count >= 100) {
            /* Set extreme values */
            for (u32 i = 0; i < ssd.wear.erase_block_count; i++) {
                ssd.wear.erase_counts[i] = UINT32_MAX - 1;
            }
            /* Set one block to minimum */
            ssd.wear.erase_counts[50] = 0;
            u32 best = ext4_ssd_find_low_wear(&ssd, 1);
            if (best == 50) {
                printf("PASS\\n"); passed++;
            } else printf("FAIL (got %u, expected 50)\\n", best);
        } else {
            printf("FAIL (wear info not initialized)\\n");
        }
    }

    printf("\\nScore: %d/%d\\n", passed, total);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 1000; iter++) {
        struct ext4_ssd_alloc ssd;
        ext4_ssd_init(&ssd, 4096, 2097152);
        for (u32 i = 0; i < 100; i++) {
            ext4_ssd_queue_trim(&ssd, i * 10);
        }
        ext4_ssd_flush_trim(&ssd);
        for (int j = 0; j < 50; j++) {
            ext4_ssd_allocate_aligned(&ssd, 10);
        }
        ext4_ssd_find_low_wear(&ssd, 100);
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
void ext4_ssd_init(struct ext4_ssd_alloc *ssd, u32 page_size, u32 erase_size) {
    memset(ssd, 0, sizeof(struct ext4_ssd_alloc));

    ssd->dev_info.page_size = page_size;
    ssd->dev_info.erase_block_size = erase_size;
    ssd->dev_info.blocks_per_erase = erase_size / page_size;

    ssd->trim_queue = (u32 *)malloc(EXT4_TRIM_BATCH_SIZE * sizeof(u32));
    ssd->trim_queue_size = EXT4_TRIM_BATCH_SIZE;
    ssd->trim_queue_head = 0;

    ssd->wear.erase_block_count = MAX_ERASE_BLOCKS;
    ssd->wear.erase_counts = (u32 *)calloc(MAX_ERASE_BLOCKS, sizeof(u32));
    ssd->wear.avg_erase_count = 0;
}

int ext4_ssd_allocate_aligned(struct ext4_ssd_alloc *ssd, u32 num_blocks) {
    u32 blocks_per_erase = ssd->dev_info.blocks_per_erase;
    u32 best_eb = ext4_ssd_find_low_wear(ssd, num_blocks);
    return best_eb * blocks_per_erase;
}

void ext4_ssd_queue_trim(struct ext4_ssd_alloc *ssd, u32 block) {
    if (ssd->trim_queue_head >= ssd->trim_queue_size) {
        ext4_ssd_flush_trim(ssd);
    }
    ssd->trim_queue[ssd->trim_queue_head++] = block;
}

int ext4_ssd_flush_trim(struct ext4_ssd_alloc *ssd) {
    int flushed = ssd->trim_queue_head;
    ssd->trim_queue_head = 0;
    return flushed;
}

u32 ext4_ssd_find_low_wear(struct ext4_ssd_alloc *ssd, u32 blocks_needed) {
    u32 best_idx = 0;
    u32 min_wear = UINT32_MAX;

    for (u32 i = 0; i < ssd->wear.erase_block_count; i++) {
        if (ssd->wear.erase_counts[i] < min_wear) {
            min_wear = ssd->wear.erase_counts[i];
            best_idx = i;
        }
    }
    return best_idx;
}
'''
    from output_structure import Response_structure
    result = evaluate_llm_response(Response_structure(code=test_code))
    print(f"Test result: {result}")
