#!/usr/bin/env python3
"""
Evaluation script for: Multi-Level Locality Hints (ext4)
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
typedef uint32_t u32;
typedef uint64_t u64;

#define EXT4_HINT_COLOCATE   0x01  /* Place near target inode */
#define EXT4_HINT_SEQUENTIAL 0x02  /* Optimize for sequential access */
#define EXT4_HINT_RANDOM     0x04  /* Optimize for random access */
#define EXT4_HINT_ISOLATE    0x08  /* Separate from other files */

#define MAX_FILE_HINTS 256
#define MAX_DIR_HINTS 64
#define MAX_BLOCK_GROUPS 128

struct ext4_locality_hint {
    u8 hint_type;
    u32 target_inode;       /* For COLOCATE hint */
    u32 preferred_group;    /* Explicit group preference */
};

struct ext4_multi_level_hints {
    struct ext4_locality_hint file_hints[MAX_FILE_HINTS];    /* Per-inode hints */
    u32 file_hint_inodes[MAX_FILE_HINTS];                    /* Inode numbers for file hints */
    struct ext4_locality_hint dir_hints[MAX_DIR_HINTS];      /* Per-directory hints */
    u32 dir_hint_inodes[MAX_DIR_HINTS];                      /* Directory inode numbers */
    struct ext4_locality_hint fs_hint;                       /* Filesystem default */
    u32 file_hint_count;
    u32 dir_hint_count;
};

/* Function declarations */
void ext4_init_multi_level_hints(struct ext4_multi_level_hints *mlh);
void ext4_set_file_hint(struct ext4_multi_level_hints *mlh, u32 inode,
                        struct ext4_locality_hint *hint);
void ext4_set_dir_hint(struct ext4_multi_level_hints *mlh, u32 dir_inode,
                       struct ext4_locality_hint *hint);
struct ext4_locality_hint *ext4_get_effective_hint(
    struct ext4_multi_level_hints *mlh, u32 inode, u32 parent_dir);
u32 ext4_resolve_allocation_target(struct ext4_multi_level_hints *mlh,
                                   u32 inode, u32 parent_dir, u32 blocks_needed);
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 17;

    printf("Test 1: Initialize multi-level hints... ");
    {
        struct ext4_multi_level_hints mlh;
        ext4_init_multi_level_hints(&mlh);
        if (mlh.file_hint_count == 0 && mlh.dir_hint_count == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Set and retrieve file hint... ");
    {
        struct ext4_multi_level_hints mlh;
        ext4_init_multi_level_hints(&mlh);
        struct ext4_locality_hint hint = {EXT4_HINT_SEQUENTIAL, 0, 5};
        ext4_set_file_hint(&mlh, 100, &hint);
        struct ext4_locality_hint *got = ext4_get_effective_hint(&mlh, 100, 1);
        if (got && got->hint_type == EXT4_HINT_SEQUENTIAL && got->preferred_group == 5) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Set and retrieve directory hint... ");
    {
        struct ext4_multi_level_hints mlh;
        ext4_init_multi_level_hints(&mlh);
        struct ext4_locality_hint hint = {EXT4_HINT_COLOCATE, 50, 10};
        ext4_set_dir_hint(&mlh, 2, &hint);
        struct ext4_locality_hint *got = ext4_get_effective_hint(&mlh, 999, 2);
        if (got && got->hint_type == EXT4_HINT_COLOCATE && got->target_inode == 50) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: File hint takes precedence over directory hint... ");
    {
        struct ext4_multi_level_hints mlh;
        ext4_init_multi_level_hints(&mlh);
        struct ext4_locality_hint dir_hint = {EXT4_HINT_RANDOM, 0, 20};
        struct ext4_locality_hint file_hint = {EXT4_HINT_SEQUENTIAL, 0, 30};
        ext4_set_dir_hint(&mlh, 5, &dir_hint);
        ext4_set_file_hint(&mlh, 200, &file_hint);
        struct ext4_locality_hint *got = ext4_get_effective_hint(&mlh, 200, 5);
        if (got && got->hint_type == EXT4_HINT_SEQUENTIAL && got->preferred_group == 30) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Fallback to filesystem hint... ");
    {
        struct ext4_multi_level_hints mlh;
        ext4_init_multi_level_hints(&mlh);
        mlh.fs_hint.hint_type = EXT4_HINT_ISOLATE;
        mlh.fs_hint.preferred_group = 99;
        struct ext4_locality_hint *got = ext4_get_effective_hint(&mlh, 500, 10);
        if (got && got->hint_type == EXT4_HINT_ISOLATE && got->preferred_group == 99) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 6: Resolve allocation target with COLOCATE hint... ");
    {
        struct ext4_multi_level_hints mlh;
        ext4_init_multi_level_hints(&mlh);
        struct ext4_locality_hint hint = {EXT4_HINT_COLOCATE, 100, 15};
        ext4_set_file_hint(&mlh, 200, &hint);
        u32 target = ext4_resolve_allocation_target(&mlh, 200, 1, 10);
        /* Should return preferred_group or a valid group */
        if (target <= MAX_BLOCK_GROUPS) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 7: Resolve allocation target with SEQUENTIAL hint... ");
    {
        struct ext4_multi_level_hints mlh;
        ext4_init_multi_level_hints(&mlh);
        struct ext4_locality_hint hint = {EXT4_HINT_SEQUENTIAL, 0, 25};
        ext4_set_file_hint(&mlh, 300, &hint);
        u32 target = ext4_resolve_allocation_target(&mlh, 300, 1, 50);
        /* Should prefer the specified group for sequential allocation */
        if (target <= MAX_BLOCK_GROUPS) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 8: Multiple file hints stored correctly... ");
    {
        struct ext4_multi_level_hints mlh;
        ext4_init_multi_level_hints(&mlh);
        struct ext4_locality_hint hint1 = {EXT4_HINT_SEQUENTIAL, 0, 1};
        struct ext4_locality_hint hint2 = {EXT4_HINT_RANDOM, 0, 2};
        struct ext4_locality_hint hint3 = {EXT4_HINT_COLOCATE, 50, 3};
        ext4_set_file_hint(&mlh, 10, &hint1);
        ext4_set_file_hint(&mlh, 20, &hint2);
        ext4_set_file_hint(&mlh, 30, &hint3);
        struct ext4_locality_hint *g1 = ext4_get_effective_hint(&mlh, 10, 1);
        struct ext4_locality_hint *g2 = ext4_get_effective_hint(&mlh, 20, 1);
        struct ext4_locality_hint *g3 = ext4_get_effective_hint(&mlh, 30, 1);
        if (g1 && g2 && g3 &&
            g1->preferred_group == 1 && g2->preferred_group == 2 && g3->preferred_group == 3) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 9: Update existing file hint... ");
    {
        struct ext4_multi_level_hints mlh;
        ext4_init_multi_level_hints(&mlh);
        struct ext4_locality_hint hint1 = {EXT4_HINT_SEQUENTIAL, 0, 5};
        struct ext4_locality_hint hint2 = {EXT4_HINT_RANDOM, 0, 10};
        ext4_set_file_hint(&mlh, 100, &hint1);
        ext4_set_file_hint(&mlh, 100, &hint2);  /* Update same inode */
        struct ext4_locality_hint *got = ext4_get_effective_hint(&mlh, 100, 1);
        /* Should have updated to new hint type and group */
        if (got && got->hint_type == EXT4_HINT_RANDOM && got->preferred_group == 10) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 10: Resolve allocation with zero blocks_needed... ");
    {
        struct ext4_multi_level_hints mlh;
        ext4_init_multi_level_hints(&mlh);
        struct ext4_locality_hint hint = {EXT4_HINT_SEQUENTIAL, 0, 15};
        ext4_set_file_hint(&mlh, 400, &hint);
        u32 target = ext4_resolve_allocation_target(&mlh, 400, 1, 0);
        /* Should still return valid group even with 0 blocks */
        if (target <= MAX_BLOCK_GROUPS) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 11: Get hint with inode 0 (root inode edge case)... ");
    {
        struct ext4_multi_level_hints mlh;
        ext4_init_multi_level_hints(&mlh);
        struct ext4_locality_hint hint = {EXT4_HINT_SEQUENTIAL, 0, 7};
        ext4_set_file_hint(&mlh, 0, &hint);
        struct ext4_locality_hint *got = ext4_get_effective_hint(&mlh, 0, 1);
        if (got && got->hint_type == EXT4_HINT_SEQUENTIAL && got->preferred_group == 7) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    /* HARDER TESTS */

    printf("Test 12: Stress test - fill all file hint slots... ");
    {
        struct ext4_multi_level_hints mlh;
        ext4_init_multi_level_hints(&mlh);
        /* Fill all MAX_FILE_HINTS slots */
        for (u32 i = 0; i < MAX_FILE_HINTS; i++) {
            struct ext4_locality_hint hint = {EXT4_HINT_SEQUENTIAL, 0, i % MAX_BLOCK_GROUPS};
            ext4_set_file_hint(&mlh, i * 100, &hint);
        }
        /* Verify count doesn't exceed max */
        if (mlh.file_hint_count <= MAX_FILE_HINTS) {
            /* Verify first and last hints are correct */
            struct ext4_locality_hint *first = ext4_get_effective_hint(&mlh, 0, 1);
            struct ext4_locality_hint *last = ext4_get_effective_hint(&mlh, (MAX_FILE_HINTS-1) * 100, 1);
            if (first && first->preferred_group == 0 &&
                last && last->preferred_group == (MAX_FILE_HINTS - 1) % MAX_BLOCK_GROUPS) {
                printf("PASS\\n"); passed++;
            } else {
                printf("FAIL (hints not stored correctly)\\n");
            }
        } else {
            printf("FAIL (file_hint_count=%u, max=%u)\\n", mlh.file_hint_count, MAX_FILE_HINTS);
        }
    }

    printf("Test 13: Mixed file and dir hints - 200 lookups... ");
    {
        struct ext4_multi_level_hints mlh;
        ext4_init_multi_level_hints(&mlh);
        /* Set up 50 file hints and 30 dir hints */
        for (u32 i = 0; i < 50; i++) {
            struct ext4_locality_hint hint = {EXT4_HINT_SEQUENTIAL, 0, i};
            ext4_set_file_hint(&mlh, i, &hint);
        }
        for (u32 i = 0; i < 30; i++) {
            struct ext4_locality_hint hint = {EXT4_HINT_RANDOM, 0, 100 + i};
            ext4_set_dir_hint(&mlh, 1000 + i, &hint);
        }
        /* Perform 200 lookups */
        int correct = 0;
        for (int i = 0; i < 200; i++) {
            u32 inode = i % 60;  /* Some with file hints, some without */
            u32 parent = 1000 + (i % 40);  /* Some with dir hints, some without */
            struct ext4_locality_hint *hint = ext4_get_effective_hint(&mlh, inode, parent);
            if (hint) correct++;
        }
        if (correct == 200) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (only %d/200 lookups returned hints)\\n", correct);
    }

    printf("Test 14: Hint precedence with all three levels... ");
    {
        struct ext4_multi_level_hints mlh;
        ext4_init_multi_level_hints(&mlh);
        /* Set filesystem hint */
        mlh.fs_hint.hint_type = EXT4_HINT_ISOLATE;
        mlh.fs_hint.preferred_group = 50;
        /* Set directory hint */
        struct ext4_locality_hint dir_hint = {EXT4_HINT_RANDOM, 0, 60};
        ext4_set_dir_hint(&mlh, 1000, &dir_hint);
        /* Set file hint */
        struct ext4_locality_hint file_hint = {EXT4_HINT_SEQUENTIAL, 0, 70};
        ext4_set_file_hint(&mlh, 500, &file_hint);
        /* Check precedence: file > dir > fs */
        struct ext4_locality_hint *h1 = ext4_get_effective_hint(&mlh, 500, 1000);  /* file hint */
        struct ext4_locality_hint *h2 = ext4_get_effective_hint(&mlh, 999, 1000);  /* dir hint */
        struct ext4_locality_hint *h3 = ext4_get_effective_hint(&mlh, 999, 9999);  /* fs hint */
        if (h1 && h1->preferred_group == 70 &&
            h2 && h2->preferred_group == 60 &&
            h3 && h3->preferred_group == 50) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 15: Allocation target resolution - 500 queries... ");
    {
        struct ext4_multi_level_hints mlh;
        ext4_init_multi_level_hints(&mlh);
        /* Set up hints */
        for (u32 i = 0; i < 100; i++) {
            struct ext4_locality_hint hint = {EXT4_HINT_SEQUENTIAL, 0, i % MAX_BLOCK_GROUPS};
            ext4_set_file_hint(&mlh, i, &hint);
        }
        int valid = 0;
        for (int i = 0; i < 500; i++) {
            u32 target = ext4_resolve_allocation_target(&mlh, i % 150, 1, i * 10);
            if (target <= MAX_BLOCK_GROUPS) valid++;
        }
        if (valid == 500) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (only %d/500 valid)\\n", valid);
    }

    printf("Test 16: Update existing dir hints... ");
    {
        struct ext4_multi_level_hints mlh;
        ext4_init_multi_level_hints(&mlh);
        /* Add 10 dir hints */
        for (u32 i = 0; i < 10; i++) {
            struct ext4_locality_hint hint = {EXT4_HINT_COLOCATE, i, i};
            ext4_set_dir_hint(&mlh, i + 1000, &hint);
        }
        u32 count_after_add = mlh.dir_hint_count;
        /* Update all with new values */
        for (u32 i = 0; i < 10; i++) {
            struct ext4_locality_hint hint = {EXT4_HINT_RANDOM, i + 100, i + 50};
            ext4_set_dir_hint(&mlh, i + 1000, &hint);
        }
        /* Count should remain same if updates work correctly */
        struct ext4_locality_hint *h = ext4_get_effective_hint(&mlh, 9999, 1005);
        if (h && h->hint_type == EXT4_HINT_RANDOM &&
            mlh.dir_hint_count == count_after_add) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (count=%u, expected=%u)\\n", mlh.dir_hint_count, count_after_add);
    }

    printf("Test 17: Combined hint types in resolution... ");
    {
        struct ext4_multi_level_hints mlh;
        ext4_init_multi_level_hints(&mlh);
        /* Set different hint types */
        struct ext4_locality_hint h1 = {EXT4_HINT_COLOCATE, 100, 10};
        struct ext4_locality_hint h2 = {EXT4_HINT_SEQUENTIAL, 0, 20};
        struct ext4_locality_hint h3 = {EXT4_HINT_RANDOM, 0, 30};
        struct ext4_locality_hint h4 = {EXT4_HINT_ISOLATE, 0, 40};
        ext4_set_file_hint(&mlh, 1, &h1);
        ext4_set_file_hint(&mlh, 2, &h2);
        ext4_set_file_hint(&mlh, 3, &h3);
        ext4_set_file_hint(&mlh, 4, &h4);
        /* Resolve all */
        u32 t1 = ext4_resolve_allocation_target(&mlh, 1, 0, 100);
        u32 t2 = ext4_resolve_allocation_target(&mlh, 2, 0, 100);
        u32 t3 = ext4_resolve_allocation_target(&mlh, 3, 0, 100);
        u32 t4 = ext4_resolve_allocation_target(&mlh, 4, 0, 100);
        /* All should return valid groups */
        if (t1 <= MAX_BLOCK_GROUPS && t2 <= MAX_BLOCK_GROUPS &&
            t3 <= MAX_BLOCK_GROUPS && t4 <= MAX_BLOCK_GROUPS) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 1000; iter++) {
        struct ext4_multi_level_hints test_mlh;
        ext4_init_multi_level_hints(&test_mlh);
        struct ext4_locality_hint test_hint = {EXT4_HINT_SEQUENTIAL, 0, 5};
        for (int j = 0; j < 50; j++) {
            ext4_set_file_hint(&test_mlh, j, &test_hint);
            ext4_get_effective_hint(&test_mlh, j, 1);
        }
        ext4_resolve_allocation_target(&test_mlh, 10, 1, 100);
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
void ext4_init_multi_level_hints(struct ext4_multi_level_hints *mlh) {
    memset(mlh, 0, sizeof(struct ext4_multi_level_hints));
}

void ext4_set_file_hint(struct ext4_multi_level_hints *mlh, u32 inode,
                        struct ext4_locality_hint *hint) {
    if (mlh->file_hint_count >= MAX_FILE_HINTS) return;
    /* Check if hint for this inode already exists */
    for (u32 i = 0; i < mlh->file_hint_count; i++) {
        if (mlh->file_hint_inodes[i] == inode) {
            mlh->file_hints[i] = *hint;
            return;
        }
    }
    /* Add new hint */
    mlh->file_hint_inodes[mlh->file_hint_count] = inode;
    mlh->file_hints[mlh->file_hint_count] = *hint;
    mlh->file_hint_count++;
}

void ext4_set_dir_hint(struct ext4_multi_level_hints *mlh, u32 dir_inode,
                       struct ext4_locality_hint *hint) {
    if (mlh->dir_hint_count >= MAX_DIR_HINTS) return;
    /* Check if hint for this directory already exists */
    for (u32 i = 0; i < mlh->dir_hint_count; i++) {
        if (mlh->dir_hint_inodes[i] == dir_inode) {
            mlh->dir_hints[i] = *hint;
            return;
        }
    }
    /* Add new hint */
    mlh->dir_hint_inodes[mlh->dir_hint_count] = dir_inode;
    mlh->dir_hints[mlh->dir_hint_count] = *hint;
    mlh->dir_hint_count++;
}

struct ext4_locality_hint *ext4_get_effective_hint(
    struct ext4_multi_level_hints *mlh, u32 inode, u32 parent_dir) {
    /* Precedence: FILE > DIRECTORY > FILESYSTEM */
    for (u32 i = 0; i < mlh->file_hint_count; i++) {
        if (mlh->file_hint_inodes[i] == inode) {
            return &mlh->file_hints[i];
        }
    }
    for (u32 i = 0; i < mlh->dir_hint_count; i++) {
        if (mlh->dir_hint_inodes[i] == parent_dir) {
            return &mlh->dir_hints[i];
        }
    }
    return &mlh->fs_hint;
}

u32 ext4_resolve_allocation_target(struct ext4_multi_level_hints *mlh,
                                   u32 inode, u32 parent_dir, u32 blocks_needed) {
    struct ext4_locality_hint *hint = ext4_get_effective_hint(mlh, inode, parent_dir);
    if (!hint) return 0;

    switch (hint->hint_type) {
        case EXT4_HINT_COLOCATE:
            /* Try to allocate near target inode's group */
            return hint->preferred_group;
        case EXT4_HINT_SEQUENTIAL:
            /* Prefer specified group for contiguous allocation */
            return hint->preferred_group;
        case EXT4_HINT_RANDOM:
            /* Spread allocations - use preferred group as starting point */
            return hint->preferred_group;
        case EXT4_HINT_ISOLATE:
            /* Find isolated group - use preferred or fallback */
            return hint->preferred_group;
        default:
            return 0;
    }
}
'''
    from output_structure import Response_structure
    result = evaluate_llm_response(Response_structure(code=test_code))
    print(f"Test result: {result}")
