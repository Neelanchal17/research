#!/usr/bin/env python3
"""
Evaluation script for: New Feature Development Question 12: Segment Defragmentation
Compiles and runs the student's C code with the test harness.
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
    match = re.search(r'PERF_TIME:\s*([\d.]+)', output)
    if match:
        return float(match.group(1))
    return float('inf')


HEADER_CODE = '''
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <time.h>

#define MAX_BLOCKS 32
#define MAX_FILES 8

typedef struct {
    int32_t blocks[MAX_BLOCKS];
    int block_count;
} FileLayout;

typedef struct {
    FileLayout files[MAX_FILES];
    int num_files;
    int32_t next_block;
} DefragContext;
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;
    DefragContext dc;

/* Test 1: Contiguous file has 0 fragmentation */
    defrag_init(&dc);
    int32_t blocks1[] = {0, 1, 2, 3, 4};
    defrag_add_file(&dc, 0, blocks1, 5);
    if (defrag_get_fragmentation(&dc, 0) == 0) {
        printf("Test 1 (contiguous): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (contiguous): FAIL\\n");
    }

    /* Test 2: Fragmented file has high score */
    int32_t blocks2[] = {10, 20, 30, 40};  /* Non-contiguous */
    defrag_add_file(&dc, 1, blocks2, 4);
    if (defrag_get_fragmentation(&dc, 1) > 50) {
        printf("Test 2 (fragmented): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (fragmented): FAIL\\n");
    }

    /* Test 3: Is contiguous check */
    if (defrag_is_contiguous(&dc, 0) && !defrag_is_contiguous(&dc, 1)) {
        printf("Test 3 (is contiguous): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (is contiguous): FAIL\\n");
    }

    /* Test 4: Defragment makes file contiguous */
    defrag_file(&dc, 1);
    if (defrag_is_contiguous(&dc, 1)) {
        printf("Test 4 (defrag): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (defrag): FAIL\\n");
    }

    /* Test 5: Average fragmentation */
    defrag_init(&dc);
    int32_t c1[] = {0, 1, 2};
    int32_t f1[] = {10, 20, 30};
    defrag_add_file(&dc, 0, c1, 3);
    defrag_add_file(&dc, 1, f1, 3);
    int avg = defrag_get_avg_fragmentation(&dc);
    if (avg > 0 && avg < 100) {
        printf("Test 5 (avg frag): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (avg frag): FAIL\\n");
    }

    /* Test 6: Stress test - 500 file operations */
    defrag_init(&dc);
    bool stress_pass = true;
    for (int i = 0; i < 500 && i < MAX_FILES; i++) {
        int32_t blocks[MAX_BLOCKS];
        int count = (i % 10) + 1;
        for (int j = 0; j < count; j++) {
            blocks[j] = (i * 100) + (j * ((i % 3) + 1));  /* Varying fragmentation */
        }
        defrag_add_file(&dc, i % MAX_FILES, blocks, count);
    }
    for (int i = 0; i < MAX_FILES; i++) {
        int frag = defrag_get_fragmentation(&dc, i);
        if (frag < 0 || frag > 100) {
            stress_pass = false;
        }
    }
    if (stress_pass) {
        printf("Test 6 (stress 500 ops): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (stress 500 ops): FAIL\\n");
    }

    /* Test 7: Large file defragmentation */
    defrag_init(&dc);
    int32_t large_frag[MAX_BLOCKS];
    for (int i = 0; i < MAX_BLOCKS; i++) {
        large_frag[i] = i * 10;  /* Highly fragmented */
    }
    defrag_add_file(&dc, 0, large_frag, MAX_BLOCKS);
    int frag_before = defrag_get_fragmentation(&dc, 0);
    defrag_file(&dc, 0);
    int frag_after = defrag_get_fragmentation(&dc, 0);
    if (frag_before > frag_after && defrag_is_contiguous(&dc, 0)) {
        printf("Test 7 (large defrag): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (large defrag): FAIL\\n");
    }

    /* Test 8: Single block file */
    defrag_init(&dc);
    int32_t single[] = {999};
    defrag_add_file(&dc, 0, single, 1);
    if (defrag_get_fragmentation(&dc, 0) == 0 && defrag_is_contiguous(&dc, 0)) {
        printf("Test 8 (single block): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (single block): FAIL\\n");
    }

    /* Test 9: Invalid file handling */
    defrag_init(&dc);
    int32_t valid[] = {0, 1, 2};
    defrag_add_file(&dc, 0, valid, 3);
    int frag_invalid = defrag_get_fragmentation(&dc, 100);  /* Out of range */
    bool is_contig_invalid = defrag_is_contiguous(&dc, -1);  /* Invalid */
    if (frag_invalid == 0 && is_contig_invalid) {  /* Should handle gracefully */
        printf("Test 9 (invalid file): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (invalid file): FAIL\\n");
    }

    /* Test 10: Multiple defrag operations */
    defrag_init(&dc);
    for (int f = 0; f < MAX_FILES; f++) {
        int32_t frag_blocks[10];
        for (int i = 0; i < 10; i++) {
            frag_blocks[i] = f * 1000 + i * 5;  /* Fragmented */
        }
        defrag_add_file(&dc, f, frag_blocks, 10);
    }
    /* Defrag all files */
    bool multi_pass = true;
    for (int f = 0; f < MAX_FILES; f++) {
        defrag_file(&dc, f);
        if (!defrag_is_contiguous(&dc, f)) {
            multi_pass = false;
        }
    }
    if (multi_pass && defrag_get_avg_fragmentation(&dc) == 0) {
        printf("Test 10 (multi defrag): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (multi defrag): FAIL\\n");
    }

    printf("Score: %d/10\\n", passed);

    /* Performance measurement */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 5000; perf_i++) {
        DefragContext perf_dc;
        defrag_init(&perf_dc);
        for (int f = 0; f < MAX_FILES; f++) {
            int32_t perf_blocks[MAX_BLOCKS];
            for (int b = 0; b < 10; b++) {
                perf_blocks[b] = f * 1000 + b * 5;  /* Fragmented */
            }
            defrag_add_file(&perf_dc, f, perf_blocks, 10);
        }
        for (int f = 0; f < MAX_FILES; f++) {
            defrag_get_fragmentation(&perf_dc, f);
            defrag_is_contiguous(&perf_dc, f);
        }
        defrag_get_avg_fragmentation(&perf_dc);
        for (int f = 0; f < MAX_FILES; f++) {
            defrag_file(&perf_dc, f);
        }
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed >= 7 ? 0 : 1;  /* Need 7/10 (70%) to pass */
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



def run_code(code: str, tmpdir: str, suffix: str = "") -> tuple:
    """Compile and run code, return (success, output, error)"""
    full_code = HEADER_CODE + '\n' + code + '\n' + TEST_HARNESS
    src_file = os.path.join(tmpdir, f'solution{suffix}.c')
    exe_file = os.path.join(tmpdir, f'solution{suffix}')

    with open(src_file, 'w') as f:
        f.write(full_code)

    try:
        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm', '-w', '-O2'],
            capture_output=True, text=True, timeout=30
        )
    except subprocess.TimeoutExpired:
        return (False, "", "Compilation timed out")

    if compile_result.returncode != 0:
        return (False, "", compile_result.stderr[:500])

    try:
        run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=60)
        return (True, run_result.stdout, "")
    except subprocess.TimeoutExpired:
        return (False, "", "Execution timed out")
    except Exception as e:
        return (False, "", str(e))


def evaluate_llm_response(response: Response_structure) -> tuple:
    response_str = response.code

    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response_str)

    if not student_code.strip():
        return (False, {"score": 0.0, "compiled": False, "error": "No code found"}, 0.0, None)

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_code = get_reference_code()
        ref_success, ref_output, ref_error = run_code(ref_code, tmpdir, "_ref")
        ref_time = parse_perf_time(ref_output) if ref_success else float('inf')

        # Run student code
        student_success, student_output, student_error = run_code(student_code, tmpdir, "_student")

        if not student_success:
            return (False, {"score": 0.0, "compiled": False, "error": student_error}, 0.0, None)

        # Parse correctness score
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', student_output)
        if not score_match:
            return (False, {"score": 0.0, "compiled": True, "error": "Could not parse score", "output": student_output}, 0.0, None)

        passed_tests = int(score_match.group(1))
        total = int(score_match.group(2))
        correctness_score = passed_tests / total if total > 0 else 0.0

        # Parse performance time
        student_time = parse_perf_time(student_output)

        # Calculate performance score based on ratio to reference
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
        else:
            perf_score = 0.0

        # Final score: 70% correctness + 30% performance
        final_score = 0.7 * correctness_score + 0.3 * perf_score
        passed = final_score >= 0.5

        return (passed, {
            "score": final_score,
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "student_time": student_time,
            "ref_time": ref_time,
            "time_ratio": student_time / ref_time if ref_time > 0 else float('inf'),
            "compiled": True,
            "passed": passed_tests,
            "total": total,
            "output": student_output
        }, final_score, None)


if __name__ == "__main__":
    # Simple test
    test_response = Response_structure(code="test code")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
