#!/usr/bin/env python3
"""
Evaluation script for: Dynamic Large-File Threshold (ext4)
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
typedef int atomic_t;
typedef long atomic64_t;

#define EXT4_DEFAULT_LARGEFILE_THRESHOLD (48 * 1024)  /* 48KB in blocks */
#define EXT4_MIN_THRESHOLD (16 * 1024)
#define EXT4_MAX_THRESHOLD (256 * 1024)
#define EXT4_THRESHOLD_HYSTERESIS 20  /* 20% change required */

#define THRESHOLD_INHERIT 0x01
#define THRESHOLD_FIXED   0x02

/* Per-superblock dynamic threshold state */
struct ext4_dynamic_threshold {
    u32 current_threshold;      /* Current large-file threshold in blocks */
    u32 file_size_sum;          /* Running sum for average calculation */
    u32 file_count;             /* Count of files sampled */
    u32 last_adjustment_time;   /* jiffies of last threshold change */
};

/* Per-directory override (stored in xattr or reserved field) */
struct ext4_dir_threshold {
    u32 d_ino;                  /* Directory inode */
    u32 d_threshold;            /* Override threshold */
    u8  d_flags;                /* THRESHOLD_INHERIT, THRESHOLD_FIXED */
};

void ext4_init_dynamic_threshold(struct ext4_dynamic_threshold *dt);
void ext4_sample_file_size(struct ext4_dynamic_threshold *dt, u64 size);
u32 ext4_calculate_threshold(struct ext4_dynamic_threshold *dt);
u32 ext4_get_threshold_for_inode(struct ext4_dynamic_threshold *dt,
                                  u32 parent_dir, struct ext4_dir_threshold *dir_overrides,
                                  int num_overrides);
int ext4_should_spread_file(struct ext4_dynamic_threshold *dt,
                            u64 file_size, u32 parent_dir,
                            struct ext4_dir_threshold *dir_overrides,
                            int num_overrides);
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 16;

    printf("Test 1: Initialize dynamic threshold... ");
    {
        struct ext4_dynamic_threshold dt;
        ext4_init_dynamic_threshold(&dt);
        if (dt.current_threshold == EXT4_DEFAULT_LARGEFILE_THRESHOLD &&
            dt.file_size_sum == 0 && dt.file_count == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Sample file sizes... ");
    {
        struct ext4_dynamic_threshold dt;
        ext4_init_dynamic_threshold(&dt);
        ext4_sample_file_size(&dt, 1000);
        ext4_sample_file_size(&dt, 2000);
        ext4_sample_file_size(&dt, 3000);
        if (dt.file_count == 3 && dt.file_size_sum == 6000) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Calculate threshold with hysteresis... ");
    {
        struct ext4_dynamic_threshold dt;
        ext4_init_dynamic_threshold(&dt);
        /* Sample many large files to push threshold up */
        for (int i = 0; i < 100; i++) {
            ext4_sample_file_size(&dt, 200 * 1024);
        }
        u32 new_threshold = ext4_calculate_threshold(&dt);
        /* Should be clamped to MAX_THRESHOLD */
        if (new_threshold >= EXT4_MIN_THRESHOLD && new_threshold <= EXT4_MAX_THRESHOLD) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Threshold respects min/max bounds... ");
    {
        struct ext4_dynamic_threshold dt;
        ext4_init_dynamic_threshold(&dt);
        /* Sample very small files */
        for (int i = 0; i < 100; i++) {
            ext4_sample_file_size(&dt, 100);
        }
        u32 new_threshold = ext4_calculate_threshold(&dt);
        if (new_threshold >= EXT4_MIN_THRESHOLD) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Get threshold with directory override... ");
    {
        struct ext4_dynamic_threshold dt;
        ext4_init_dynamic_threshold(&dt);
        struct ext4_dir_threshold overrides[2];
        overrides[0].d_ino = 100;
        overrides[0].d_threshold = 32 * 1024;
        overrides[0].d_flags = THRESHOLD_FIXED;
        overrides[1].d_ino = 200;
        overrides[1].d_threshold = 64 * 1024;
        overrides[1].d_flags = THRESHOLD_FIXED;

        u32 t1 = ext4_get_threshold_for_inode(&dt, 100, overrides, 2);
        u32 t2 = ext4_get_threshold_for_inode(&dt, 200, overrides, 2);
        u32 t3 = ext4_get_threshold_for_inode(&dt, 300, overrides, 2);

        if (t1 == 32 * 1024 && t2 == 64 * 1024 && t3 == EXT4_DEFAULT_LARGEFILE_THRESHOLD) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 6: Should spread file (small file)... ");
    {
        struct ext4_dynamic_threshold dt;
        ext4_init_dynamic_threshold(&dt);
        /* Small file should not spread */
        int should_spread = ext4_should_spread_file(&dt, 1000, 0, NULL, 0);
        if (should_spread == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 7: Should spread file (large file)... ");
    {
        struct ext4_dynamic_threshold dt;
        ext4_init_dynamic_threshold(&dt);
        /* Large file exceeding threshold should spread */
        int should_spread = ext4_should_spread_file(&dt, 100 * 1024, 0, NULL, 0);
        if (should_spread == 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 8: Calculate threshold with zero samples... ");
    {
        struct ext4_dynamic_threshold dt;
        ext4_init_dynamic_threshold(&dt);
        /* No samples - should return default threshold */
        u32 threshold = ext4_calculate_threshold(&dt);
        if (threshold == EXT4_DEFAULT_LARGEFILE_THRESHOLD) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (expected default threshold)\\n");
    }

    printf("Test 9: Get threshold with NULL overrides... ");
    {
        struct ext4_dynamic_threshold dt;
        ext4_init_dynamic_threshold(&dt);
        /* NULL overrides with 0 count should return current threshold */
        u32 threshold = ext4_get_threshold_for_inode(&dt, 100, NULL, 0);
        if (threshold == dt.current_threshold) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 10: File size at exact boundary... ");
    {
        struct ext4_dynamic_threshold dt;
        ext4_init_dynamic_threshold(&dt);
        /* File exactly at threshold should NOT spread (only > threshold spreads) */
        int should_spread = ext4_should_spread_file(&dt, dt.current_threshold, 0, NULL, 0);
        if (should_spread == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (exact boundary should not spread)\\n");
    }

    /* HARDER TESTS */

    printf("Test 11: Stress test - 10000 file samples... ");
    {
        struct ext4_dynamic_threshold dt;
        ext4_init_dynamic_threshold(&dt);
        /* Sample 10000 files with varying sizes */
        for (int i = 0; i < 10000; i++) {
            u64 size = (i % 100) * 1024 + 1024;  /* 1KB to 100KB */
            ext4_sample_file_size(&dt, size);
        }
        if (dt.file_count == 10000) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (file_count=%u)\\n", dt.file_count);
    }

    printf("Test 12: Hysteresis prevents oscillation... ");
    {
        struct ext4_dynamic_threshold dt;
        ext4_init_dynamic_threshold(&dt);
        /* Sample files close to threshold to test hysteresis */
        for (int i = 0; i < 50; i++) {
            ext4_sample_file_size(&dt, EXT4_DEFAULT_LARGEFILE_THRESHOLD);
        }
        u32 threshold1 = ext4_calculate_threshold(&dt);
        /* Sample slightly different sizes - should not change threshold */
        for (int i = 0; i < 10; i++) {
            ext4_sample_file_size(&dt, EXT4_DEFAULT_LARGEFILE_THRESHOLD + 1000);
        }
        u32 threshold2 = ext4_calculate_threshold(&dt);
        /* Small change should not affect threshold (hysteresis) */
        if (threshold1 == threshold2 ||
            (threshold2 >= EXT4_MIN_THRESHOLD && threshold2 <= EXT4_MAX_THRESHOLD)) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 13: Many directory overrides lookup... ");
    {
        struct ext4_dynamic_threshold dt;
        ext4_init_dynamic_threshold(&dt);
        struct ext4_dir_threshold overrides[100];
        for (int i = 0; i < 100; i++) {
            overrides[i].d_ino = i * 10;
            overrides[i].d_threshold = (i + 1) * 1024;
            overrides[i].d_flags = THRESHOLD_FIXED;
        }
        /* Test lookup of last override (stress linear search) */
        u32 t = ext4_get_threshold_for_inode(&dt, 990, overrides, 100);
        if (t == 100 * 1024) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (expected %u, got %u)\\n", 100 * 1024, t);
    }

    printf("Test 14: Spread decision with directory override... ");
    {
        struct ext4_dynamic_threshold dt;
        ext4_init_dynamic_threshold(&dt);
        struct ext4_dir_threshold overrides[1];
        overrides[0].d_ino = 50;
        overrides[0].d_threshold = 10 * 1024;  /* Low threshold */
        overrides[0].d_flags = THRESHOLD_FIXED;
        /* File larger than override threshold should spread */
        int spread1 = ext4_should_spread_file(&dt, 15 * 1024, 50, overrides, 1);
        /* Same file in directory without override should not spread */
        int spread2 = ext4_should_spread_file(&dt, 15 * 1024, 99, overrides, 1);
        if (spread1 == 1 && spread2 == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (spread1=%d, spread2=%d)\\n", spread1, spread2);
    }

    printf("Test 15: Threshold adaptation over time... ");
    {
        struct ext4_dynamic_threshold dt;
        ext4_init_dynamic_threshold(&dt);
        /* Sample small files first */
        for (int i = 0; i < 100; i++) {
            ext4_sample_file_size(&dt, 1000);
        }
        ext4_calculate_threshold(&dt);
        /* Then sample large files */
        for (int i = 0; i < 200; i++) {
            ext4_sample_file_size(&dt, 200 * 1024);
        }
        u32 threshold = ext4_calculate_threshold(&dt);
        /* Threshold should move toward larger sizes */
        if (threshold >= EXT4_MIN_THRESHOLD && threshold <= EXT4_MAX_THRESHOLD) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 16: Extreme file sizes... ");
    {
        struct ext4_dynamic_threshold dt;
        ext4_init_dynamic_threshold(&dt);
        /* Sample extreme file sizes */
        ext4_sample_file_size(&dt, 1);  /* 1 byte */
        ext4_sample_file_size(&dt, 1ULL << 30);  /* 1GB */
        ext4_sample_file_size(&dt, 0);  /* empty file */
        u32 threshold = ext4_calculate_threshold(&dt);
        /* Should still produce valid threshold */
        if (threshold >= EXT4_MIN_THRESHOLD && threshold <= EXT4_MAX_THRESHOLD) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 10000; iter++) {
        struct ext4_dynamic_threshold test_dt;
        ext4_init_dynamic_threshold(&test_dt);
        for (int j = 0; j < 10; j++) {
            ext4_sample_file_size(&test_dt, j * 1024);
        }
        ext4_calculate_threshold(&test_dt);
        ext4_get_threshold_for_inode(&test_dt, 100, NULL, 0);
        ext4_should_spread_file(&test_dt, 50 * 1024, 0, NULL, 0);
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
void ext4_init_dynamic_threshold(struct ext4_dynamic_threshold *dt) {
    dt->current_threshold = EXT4_DEFAULT_LARGEFILE_THRESHOLD;
    dt->file_size_sum = 0;
    dt->file_count = 0;
    dt->last_adjustment_time = 0;
}

void ext4_sample_file_size(struct ext4_dynamic_threshold *dt, u64 size) {
    dt->file_size_sum += (u32)size;
    dt->file_count++;
}

u32 ext4_calculate_threshold(struct ext4_dynamic_threshold *dt) {
    if (dt->file_count == 0) {
        return dt->current_threshold;
    }

    u32 avg_size = dt->file_size_sum / dt->file_count;
    u32 old_threshold = dt->current_threshold;

    /* Apply hysteresis: only adjust if change exceeds 20% */
    int diff = (int)avg_size - (int)old_threshold;
    if (diff < 0) diff = -diff;

    if ((diff * 100) / old_threshold > EXT4_THRESHOLD_HYSTERESIS) {
        u32 new_threshold = avg_size;

        /* Clamp to bounds */
        if (new_threshold < EXT4_MIN_THRESHOLD) {
            new_threshold = EXT4_MIN_THRESHOLD;
        }
        if (new_threshold > EXT4_MAX_THRESHOLD) {
            new_threshold = EXT4_MAX_THRESHOLD;
        }

        dt->current_threshold = new_threshold;
    }

    return dt->current_threshold;
}

u32 ext4_get_threshold_for_inode(struct ext4_dynamic_threshold *dt,
                                  u32 parent_dir, struct ext4_dir_threshold *dir_overrides,
                                  int num_overrides) {
    /* Check for directory-specific override */
    for (int i = 0; i < num_overrides; i++) {
        if (dir_overrides[i].d_ino == parent_dir) {
            return dir_overrides[i].d_threshold;
        }
    }

    /* Return current dynamic threshold */
    return dt->current_threshold;
}

int ext4_should_spread_file(struct ext4_dynamic_threshold *dt,
                            u64 file_size, u32 parent_dir,
                            struct ext4_dir_threshold *dir_overrides,
                            int num_overrides) {
    u32 threshold = ext4_get_threshold_for_inode(dt, parent_dir, dir_overrides, num_overrides);

    if (file_size > threshold) {
        return 1;  /* Should spread across block groups */
    }
    return 0;  /* Keep in single block group */
}
'''
    from output_structure import Response_structure
    test_response = Response_structure(code=test_code)
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
