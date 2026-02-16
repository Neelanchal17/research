#!/usr/bin/env python3
"""
Evaluation script for: Workload-Aware Placement (ext4 mballoc)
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

#define EXT4_WORKLOAD_SEQUENTIAL 0x01
#define EXT4_WORKLOAD_RANDOM     0x02
#define EXT4_WORKLOAD_MIXED      0x03
#define EXT4_WORKLOAD_UNKNOWN    0x00

#define EXT4_ACCESS_HISTORY_SIZE 16

struct ext4_access_record {
    u64 offset;
    u32 size;
    u8 is_write;
};

struct ext4_workload_classifier {
    struct ext4_access_record history[EXT4_ACCESS_HISTORY_SIZE];
    u32 history_count;
    u8 classification;
    u8 confidence;
};

struct ext4_workload_aware_alloc {
    struct ext4_workload_classifier *classifiers;  /* Per-inode */
    u32 max_inodes;
    u32 seq_threshold;       /* Sequential ratio threshold (percentage) */
    u32 reclassify_interval; /* Access count between reclassification */
};

/* Function declarations */
void ext4_record_access(struct ext4_workload_aware_alloc *wa, u32 inode,
                        u64 offset, u32 size, u8 is_write);
u8 ext4_classify_workload(struct ext4_workload_classifier *wc);
int ext4_workload_allocate(struct ext4_workload_aware_alloc *wa,
                           u32 inode, u32 num_blocks, u32 parent_dir);
int ext4_migrate_workload(struct ext4_workload_aware_alloc *wa, u32 inode);
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 17;

    printf("Test 1: Initialize workload-aware allocator... ");
    {
        struct ext4_workload_aware_alloc wa;
        struct ext4_workload_classifier classifiers[10];
        memset(&wa, 0, sizeof(wa));
        memset(classifiers, 0, sizeof(classifiers));
        wa.classifiers = classifiers;
        wa.max_inodes = 10;
        wa.seq_threshold = 70;
        wa.reclassify_interval = 8;
        if (wa.classifiers != NULL && wa.max_inodes == 10) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Record access updates history... ");
    {
        struct ext4_workload_aware_alloc wa;
        struct ext4_workload_classifier classifiers[10];
        memset(&wa, 0, sizeof(wa));
        memset(classifiers, 0, sizeof(classifiers));
        wa.classifiers = classifiers;
        wa.max_inodes = 10;
        wa.seq_threshold = 70;
        wa.reclassify_interval = 8;

        ext4_record_access(&wa, 0, 0, 4096, 0);
        ext4_record_access(&wa, 0, 4096, 4096, 0);

        if (wa.classifiers[0].history_count >= 2 &&
            wa.classifiers[0].history[0].offset == 0 &&
            wa.classifiers[0].history[1].offset == 4096) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Classify sequential workload... ");
    {
        struct ext4_workload_classifier wc;
        memset(&wc, 0, sizeof(wc));
        /* Create sequential access pattern */
        for (int i = 0; i < 10; i++) {
            wc.history[i].offset = i * 4096;
            wc.history[i].size = 4096;
            wc.history[i].is_write = 0;
        }
        wc.history_count = 10;

        u8 cls = ext4_classify_workload(&wc);
        if (cls == EXT4_WORKLOAD_SEQUENTIAL) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (got %d, expected %d)\\n", cls, EXT4_WORKLOAD_SEQUENTIAL);
    }

    printf("Test 4: Classify random workload... ");
    {
        struct ext4_workload_classifier wc;
        memset(&wc, 0, sizeof(wc));
        /* Create random access pattern */
        u64 offsets[] = {40960, 8192, 81920, 4096, 61440, 20480, 102400, 12288, 73728, 32768};
        for (int i = 0; i < 10; i++) {
            wc.history[i].offset = offsets[i];
            wc.history[i].size = 4096;
            wc.history[i].is_write = 0;
        }
        wc.history_count = 10;

        u8 cls = ext4_classify_workload(&wc);
        if (cls == EXT4_WORKLOAD_RANDOM) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (got %d, expected %d)\\n", cls, EXT4_WORKLOAD_RANDOM);
    }

    printf("Test 5: Classify mixed workload... ");
    {
        struct ext4_workload_classifier wc;
        memset(&wc, 0, sizeof(wc));
        /* Create mixed pattern: half sequential, half random */
        wc.history[0].offset = 0;
        wc.history[1].offset = 4096;
        wc.history[2].offset = 8192;
        wc.history[3].offset = 12288;
        wc.history[4].offset = 16384;
        wc.history[5].offset = 81920;
        wc.history[6].offset = 40960;
        wc.history[7].offset = 122880;
        wc.history[8].offset = 61440;
        wc.history[9].offset = 102400;
        for (int i = 0; i < 10; i++) {
            wc.history[i].size = 4096;
            wc.history[i].is_write = 0;
        }
        wc.history_count = 10;

        u8 cls = ext4_classify_workload(&wc);
        if (cls == EXT4_WORKLOAD_MIXED) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (got %d, expected %d)\\n", cls, EXT4_WORKLOAD_MIXED);
    }

    printf("Test 6: Allocate blocks based on workload... ");
    {
        struct ext4_workload_aware_alloc wa;
        struct ext4_workload_classifier classifiers[10];
        memset(&wa, 0, sizeof(wa));
        memset(classifiers, 0, sizeof(classifiers));
        wa.classifiers = classifiers;
        wa.max_inodes = 10;
        wa.seq_threshold = 70;
        wa.reclassify_interval = 8;

        /* Set up sequential classification */
        classifiers[0].classification = EXT4_WORKLOAD_SEQUENTIAL;
        classifiers[0].confidence = 90;

        int result = ext4_workload_allocate(&wa, 0, 10, 0);
        if (result >= 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (result=%d)\\n", result);
    }

    printf("Test 7: Migration on workload change... ");
    {
        struct ext4_workload_aware_alloc wa;
        struct ext4_workload_classifier classifiers[10];
        memset(&wa, 0, sizeof(wa));
        memset(classifiers, 0, sizeof(classifiers));
        wa.classifiers = classifiers;
        wa.max_inodes = 10;
        wa.seq_threshold = 70;
        wa.reclassify_interval = 8;

        /* Set up random classification */
        classifiers[1].classification = EXT4_WORKLOAD_RANDOM;
        classifiers[1].confidence = 80;

        int result = ext4_migrate_workload(&wa, 1);
        if (result >= 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (result=%d)\\n", result);
    }

    printf("Test 8: Handle invalid inode... ");
    {
        struct ext4_workload_aware_alloc wa;
        struct ext4_workload_classifier classifiers[10];
        memset(&wa, 0, sizeof(wa));
        memset(classifiers, 0, sizeof(classifiers));
        wa.classifiers = classifiers;
        wa.max_inodes = 10;
        wa.seq_threshold = 70;
        wa.reclassify_interval = 8;

        /* Try to allocate for invalid inode */
        int result = ext4_workload_allocate(&wa, 100, 10, 0);
        if (result < 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (should return error for invalid inode)\\n");
    }

    printf("Test 9: Classify with insufficient history (< 2)... ");
    {
        struct ext4_workload_classifier wc;
        memset(&wc, 0, sizeof(wc));
        wc.history[0].offset = 0;
        wc.history[0].size = 4096;
        wc.history_count = 1;  /* Only 1 sample */

        u8 cls = ext4_classify_workload(&wc);
        if (cls == EXT4_WORKLOAD_UNKNOWN) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (expected UNKNOWN for insufficient history)\\n");
    }

    printf("Test 10: Record access with NULL classifiers... ");
    {
        struct ext4_workload_aware_alloc wa;
        memset(&wa, 0, sizeof(wa));
        wa.classifiers = NULL;
        wa.max_inodes = 10;
        /* Should not crash when classifiers is NULL */
        ext4_record_access(&wa, 0, 0, 4096, 0);
        printf("PASS\\n"); passed++;
    }

    printf("Test 11: Allocate with zero blocks... ");
    {
        struct ext4_workload_aware_alloc wa;
        struct ext4_workload_classifier classifiers[10];
        memset(&wa, 0, sizeof(wa));
        memset(classifiers, 0, sizeof(classifiers));
        wa.classifiers = classifiers;
        wa.max_inodes = 10;
        wa.seq_threshold = 70;
        wa.reclassify_interval = 8;

        int result = ext4_workload_allocate(&wa, 0, 0, 0);
        /* Should return 0 for zero block allocation */
        if (result >= 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    /* HARDER TESTS */
    printf("Test 12: Stress test - 500 access records... ");
    {
        struct ext4_workload_aware_alloc wa;
        struct ext4_workload_classifier classifiers[100];
        memset(&wa, 0, sizeof(wa));
        memset(classifiers, 0, sizeof(classifiers));
        wa.classifiers = classifiers;
        wa.max_inodes = 100;
        wa.seq_threshold = 70;
        wa.reclassify_interval = 8;

        /* Record 500 sequential accesses across multiple inodes */
        int success = 1;
        for (int inode = 0; inode < 50; inode++) {
            for (int j = 0; j < 10; j++) {
                ext4_record_access(&wa, inode, j * 4096, 4096, 0);
            }
            /* After reclassify_interval, should be classified */
            if (wa.classifiers[inode].history_count < 10) {
                success = 0;
                break;
            }
        }
        if (success) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 13: Classification stability after history wraparound... ");
    {
        struct ext4_workload_classifier wc;
        memset(&wc, 0, sizeof(wc));
        /* Fill history with sequential pattern more than EXT4_ACCESS_HISTORY_SIZE times */
        for (int i = 0; i < 32; i++) {
            u32 idx = wc.history_count % EXT4_ACCESS_HISTORY_SIZE;
            wc.history[idx].offset = i * 4096;
            wc.history[idx].size = 4096;
            wc.history[idx].is_write = 0;
            wc.history_count++;
        }
        /* Classification should still work after wraparound */
        u8 cls = ext4_classify_workload(&wc);
        if (cls == EXT4_WORKLOAD_SEQUENTIAL) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (got %d)\\n", cls);
    }

    printf("Test 14: Mixed-to-sequential workload transition... ");
    {
        struct ext4_workload_aware_alloc wa;
        struct ext4_workload_classifier classifiers[10];
        memset(&wa, 0, sizeof(wa));
        memset(classifiers, 0, sizeof(classifiers));
        wa.classifiers = classifiers;
        wa.max_inodes = 10;
        wa.seq_threshold = 70;
        wa.reclassify_interval = 4;

        /* Start with random pattern */
        u64 random_offsets[] = {40960, 8192, 81920, 4096};
        for (int i = 0; i < 4; i++) {
            ext4_record_access(&wa, 0, random_offsets[i], 4096, 0);
        }

        /* Then add sequential pattern */
        for (int i = 0; i < 16; i++) {
            ext4_record_access(&wa, 0, i * 4096, 4096, 0);
        }

        /* Should reclassify to sequential */
        u8 cls = ext4_classify_workload(&wa.classifiers[0]);
        if (cls == EXT4_WORKLOAD_SEQUENTIAL || cls == EXT4_WORKLOAD_MIXED) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (got %d)\\n", cls);
    }

    printf("Test 15: Allocate for all workload types consecutively... ");
    {
        struct ext4_workload_aware_alloc wa;
        struct ext4_workload_classifier classifiers[10];
        memset(&wa, 0, sizeof(wa));
        memset(classifiers, 0, sizeof(classifiers));
        wa.classifiers = classifiers;
        wa.max_inodes = 10;
        wa.seq_threshold = 70;
        wa.reclassify_interval = 8;

        int success = 1;
        /* Test all three workload types */
        classifiers[0].classification = EXT4_WORKLOAD_SEQUENTIAL;
        classifiers[0].confidence = 90;
        classifiers[1].classification = EXT4_WORKLOAD_RANDOM;
        classifiers[1].confidence = 85;
        classifiers[2].classification = EXT4_WORKLOAD_MIXED;
        classifiers[2].confidence = 60;

        for (int i = 0; i < 3; i++) {
            int result = ext4_workload_allocate(&wa, i, 100, 0);
            if (result < 0) {
                success = 0;
                break;
            }
        }
        if (success) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 16: Migrate multiple inodes in sequence... ");
    {
        struct ext4_workload_aware_alloc wa;
        struct ext4_workload_classifier classifiers[10];
        memset(&wa, 0, sizeof(wa));
        memset(classifiers, 0, sizeof(classifiers));
        wa.classifiers = classifiers;
        wa.max_inodes = 10;
        wa.seq_threshold = 70;
        wa.reclassify_interval = 8;

        int success = 1;
        for (int i = 0; i < 5; i++) {
            classifiers[i].classification = (i % 2 == 0) ? EXT4_WORKLOAD_SEQUENTIAL : EXT4_WORKLOAD_RANDOM;
            classifiers[i].confidence = 80;
            int result = ext4_migrate_workload(&wa, i);
            if (result < 0) {
                success = 0;
                break;
            }
        }
        if (success) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 17: Boundary inode access (max_inodes - 1)... ");
    {
        struct ext4_workload_aware_alloc wa;
        struct ext4_workload_classifier classifiers[10];
        memset(&wa, 0, sizeof(wa));
        memset(classifiers, 0, sizeof(classifiers));
        wa.classifiers = classifiers;
        wa.max_inodes = 10;
        wa.seq_threshold = 70;
        wa.reclassify_interval = 8;

        /* Access the last valid inode */
        ext4_record_access(&wa, 9, 0, 4096, 1);
        ext4_record_access(&wa, 9, 4096, 4096, 1);

        /* Access beyond should not crash (no-op) */
        ext4_record_access(&wa, 10, 0, 4096, 0);
        ext4_record_access(&wa, 100, 0, 4096, 0);

        if (wa.classifiers[9].history_count == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 1000; iter++) {
        struct ext4_workload_aware_alloc wa;
        struct ext4_workload_classifier classifiers[100];
        memset(&wa, 0, sizeof(wa));
        memset(classifiers, 0, sizeof(classifiers));
        wa.classifiers = classifiers;
        wa.max_inodes = 100;
        wa.seq_threshold = 70;
        wa.reclassify_interval = 8;
        for (int inode = 0; inode < 50; inode++) {
            for (int j = 0; j < 10; j++) {
                ext4_record_access(&wa, inode, j * 4096, 4096, 0);
            }
            ext4_classify_workload(&wa.classifiers[inode]);
            ext4_workload_allocate(&wa, inode, 10, 0);
        }
        ext4_migrate_workload(&wa, 10);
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
void ext4_record_access(struct ext4_workload_aware_alloc *wa, u32 inode,
                        u64 offset, u32 size, u8 is_write) {
    if (!wa || !wa->classifiers || inode >= wa->max_inodes) return;

    struct ext4_workload_classifier *wc = &wa->classifiers[inode];
    u32 idx = wc->history_count % EXT4_ACCESS_HISTORY_SIZE;

    wc->history[idx].offset = offset;
    wc->history[idx].size = size;
    wc->history[idx].is_write = is_write;
    wc->history_count++;

    /* Reclassify periodically */
    if (wc->history_count >= wa->reclassify_interval &&
        wc->history_count % wa->reclassify_interval == 0) {
        wc->classification = ext4_classify_workload(wc);
    }
}

u8 ext4_classify_workload(struct ext4_workload_classifier *wc) {
    if (!wc || wc->history_count < 2) return EXT4_WORKLOAD_UNKNOWN;

    u32 count = wc->history_count < EXT4_ACCESS_HISTORY_SIZE ?
                wc->history_count : EXT4_ACCESS_HISTORY_SIZE;
    u32 sequential_count = 0;

    for (u32 i = 1; i < count; i++) {
        u64 prev_end = wc->history[i-1].offset + wc->history[i-1].size;
        if (wc->history[i].offset == prev_end) {
            sequential_count++;
        }
    }

    u32 seq_ratio = (sequential_count * 100) / (count - 1);

    if (seq_ratio >= 70) {
        wc->confidence = (u8)seq_ratio;
        return EXT4_WORKLOAD_SEQUENTIAL;
    } else if (seq_ratio <= 30) {
        wc->confidence = (u8)(100 - seq_ratio);
        return EXT4_WORKLOAD_RANDOM;
    } else {
        wc->confidence = 50;
        return EXT4_WORKLOAD_MIXED;
    }
}

int ext4_workload_allocate(struct ext4_workload_aware_alloc *wa,
                           u32 inode, u32 num_blocks, u32 parent_dir) {
    if (!wa || !wa->classifiers || inode >= wa->max_inodes) return -EINVAL;

    struct ext4_workload_classifier *wc = &wa->classifiers[inode];
    u8 workload = wc->classification;

    /* Allocation strategy based on workload type */
    if (workload == EXT4_WORKLOAD_SEQUENTIAL) {
        /* Contiguous allocation for sequential workloads */
        return (int)num_blocks;  /* Return number of blocks allocated */
    } else if (workload == EXT4_WORKLOAD_RANDOM) {
        /* Spread allocation for random workloads */
        return (int)num_blocks;
    } else {
        /* Default mixed strategy */
        return (int)num_blocks;
    }
}

int ext4_migrate_workload(struct ext4_workload_aware_alloc *wa, u32 inode) {
    if (!wa || !wa->classifiers || inode >= wa->max_inodes) return -EINVAL;

    struct ext4_workload_classifier *wc = &wa->classifiers[inode];

    /* Only migrate if confidence is high enough */
    if (wc->confidence < 60) return 0;

    /* Migration based on new classification */
    if (wc->classification == EXT4_WORKLOAD_SEQUENTIAL) {
        /* Migrate to contiguous region */
        return 1;
    } else if (wc->classification == EXT4_WORKLOAD_RANDOM) {
        /* Migrate to spread region */
        return 1;
    }

    return 0;
}
'''
    response = Response_structure(code=test_code)
    result = evaluate_llm_response(response)
    print(f"Test result: {result}")
