#!/usr/bin/env python3
"""
Evaluation script for: New Feature Development Question 2: Incremental Checkpoint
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
#include <string.h>
#include <time.h>

#define MAX_IMAP_PIECES 16
#define INODES_PER_PIECE 64

typedef struct {
    int32_t addrs[INODES_PER_PIECE];
    bool dirty;
} ImapPiece;

typedef struct {
    ImapPiece pieces[MAX_IMAP_PIECES];
    int32_t piece_disk_addrs[MAX_IMAP_PIECES];
    uint32_t last_checkpoint_time;
    uint32_t current_time;
    int dirty_count;
    int checkpoint_count;
} IncrementalCP;
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;
    IncrementalCP icp;

/* Test 1: Update marks piece dirty */
    icp_init(&icp);
    icp_update_inode(&icp, 0, 100);
    if (icp_get_dirty_count(&icp) == 1) {
        printf("Test 1 (dirty marking): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (dirty marking): FAIL\\n");
    }

    /* Test 2: Multiple updates to same piece */
    icp_update_inode(&icp, 1, 101);  /* Same piece as inode 0 */
    if (icp_get_dirty_count(&icp) == 1) {
        printf("Test 2 (same piece): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (same piece): FAIL\\n");
    }

    /* Test 3: Updates to different pieces */
    icp_update_inode(&icp, 64, 200);  /* Different piece */
    if (icp_get_dirty_count(&icp) == 2) {
        printf("Test 3 (diff pieces): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (diff pieces): FAIL\\n");
    }

    /* Test 4: Checkpoint clears dirty flags */
    int written = icp_checkpoint(&icp, 1000);
    if (written == 2 && icp_get_dirty_count(&icp) == 0) {
        printf("Test 4 (checkpoint clears): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (checkpoint clears): FAIL\\n");
    }

    /* Test 5: Incremental - only dirty pieces written */
    icp_update_inode(&icp, 0, 300);
    written = icp_checkpoint(&icp, 1100);
    if (written == 1) {
        printf("Test 5 (incremental): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (incremental): FAIL (wrote %d)\\n", written);
    }

    /* Test 6: Checkpoint count */
    if (icp_get_checkpoint_count(&icp) == 2) {
        printf("Test 6 (checkpoint count): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (checkpoint count): FAIL\\n");
    }

    /* Test 7: Boundary - inode at piece boundary */
    icp_init(&icp);
    icp_update_inode(&icp, 63, 500);  /* Last inode in piece 0 */
    icp_update_inode(&icp, 64, 501);  /* First inode in piece 1 */
    if (icp_get_dirty_count(&icp) == 2) {
        printf("Test 7 (piece boundary): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (piece boundary): FAIL\\n");
    }

    /* Test 8: Out of range inode handling */
    icp_init(&icp);
    int prev_dirty = icp_get_dirty_count(&icp);
    icp_update_inode(&icp, MAX_IMAP_PIECES * INODES_PER_PIECE, 999);  /* Out of range */
    if (icp_get_dirty_count(&icp) == prev_dirty) {
        printf("Test 8 (out of range inode): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (out of range inode): FAIL\\n");
    }

    /* Test 9: Checkpoint with no dirty pieces */
    icp_init(&icp);
    written = icp_checkpoint(&icp, 2000);
    if (written == 0 && icp_get_checkpoint_count(&icp) == 1) {
        printf("Test 9 (empty checkpoint): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (empty checkpoint): FAIL\\n");
    }

    /* Test 10: Stress test - 1000 inode updates across all pieces */
    icp_init(&icp);
    for (int i = 0; i < 1000; i++) {
        icp_update_inode(&icp, i % (MAX_IMAP_PIECES * INODES_PER_PIECE), i * 100);
    }
    /* All pieces should be dirty */
    if (icp_get_dirty_count(&icp) == MAX_IMAP_PIECES) {
        printf("Test 10 (stress 1000 updates): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (stress 1000 updates): FAIL\\n");
    }

    /* Test 11: Incremental checkpoint efficiency - only dirty pieces written */
    icp_init(&icp);
    /* Dirty specific pieces: 0, 5, 10 */
    icp_update_inode(&icp, 0, 100);
    icp_update_inode(&icp, 5 * INODES_PER_PIECE, 200);
    icp_update_inode(&icp, 10 * INODES_PER_PIECE, 300);
    written = icp_checkpoint(&icp, 5000);
    if (written == 3) {
        printf("Test 11 (selective checkpoint): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (selective checkpoint): FAIL (wrote %d)\\n", written);
    }

    /* Test 12: Rapid checkpoint cycles - verify dirty tracking reset */
    icp_init(&icp);
    bool cycle_pass = true;
    for (int cycle = 0; cycle < 50; cycle++) {
        /* Update varying number of pieces each cycle */
        int num_updates = (cycle % 5) + 1;
        for (int i = 0; i < num_updates; i++) {
            icp_update_inode(&icp, (cycle + i) % (MAX_IMAP_PIECES * INODES_PER_PIECE), cycle * 10 + i);
        }
        int expected_dirty = icp_get_dirty_count(&icp);
        written = icp_checkpoint(&icp, cycle * 100);
        if (icp_get_dirty_count(&icp) != 0) {
            cycle_pass = false;
        }
    }
    if (cycle_pass && icp_get_checkpoint_count(&icp) == 50) {
        printf("Test 12 (50 checkpoint cycles): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (50 checkpoint cycles): FAIL\\n");
    }

    /* Test 13: Disk address assignment correctness */
    icp_init(&icp);
    icp_update_inode(&icp, 0, 111);
    icp_update_inode(&icp, INODES_PER_PIECE, 222);
    icp_checkpoint(&icp, 7000);
    bool addr_pass = (icp.piece_disk_addrs[0] == 7000 &&
                      icp.piece_disk_addrs[1] == 7001);
    if (addr_pass) {
        printf("Test 13 (disk addr assignment): PASS\\n");
        passed++;
    } else {
        printf("Test 13 (disk addr assignment): FAIL\\n");
    }

    /* Test 14: Large-scale inode mapping correctness */
    icp_init(&icp);
    /* Update all inodes in piece 3 with sequential values */
    for (int i = 0; i < INODES_PER_PIECE; i++) {
        icp_update_inode(&icp, 3 * INODES_PER_PIECE + i, i + 1000);
    }
    /* Verify values are stored correctly */
    bool map_pass = true;
    for (int i = 0; i < INODES_PER_PIECE; i++) {
        if (icp.pieces[3].addrs[i] != i + 1000) {
            map_pass = false;
            break;
        }
    }
    if (map_pass && icp_get_dirty_count(&icp) == 1) {
        printf("Test 14 (inode mapping correctness): PASS\\n");
        passed++;
    } else {
        printf("Test 14 (inode mapping correctness): FAIL\\n");
    }

    printf("Score: %d/14\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
    volatile int perf_result = 0;
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 10000; iter++) {
        icp_init(&icp);
        for (int j = 0; j < 8; j++) {
            icp_update_inode(&icp, j * INODES_PER_PIECE, iter + j);
        }
        perf_result += icp_checkpoint(&icp, iter * 100);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);
    (void)perf_result;

    return passed >= 10 ? 0 : 1;  /* Need 10/14 (71%) to pass */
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


def run_code_and_get_results(code: str):
    """Compile and run C code, return output and success status."""
    full_code = HEADER_CODE + '\n' + code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm', '-O2'],
            capture_output=True, text=True, timeout=30
        )

        if compile_result.returncode != 0:
            return None, None, compile_result.stderr

        try:
            run_result = subprocess.run(
                [exe_file], capture_output=True, text=True, timeout=60
            )
            return run_result.stdout, run_result.returncode, None
        except subprocess.TimeoutExpired:
            return None, None, "Timeout"
        except Exception as e:
            return None, None, str(e)


def evaluate_llm_response(response: Response_structure) -> tuple:
    response_str = response.code

    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response_str)

    # Run reference code first to get baseline performance
    ref_code = get_reference_code()
    ref_output, ref_rc, ref_err = run_code_and_get_results(ref_code)
    ref_time = parse_perf_time(ref_output) if ref_output else float('inf')

    # Run student code
    student_output, student_rc, student_err = run_code_and_get_results(student_code)

    if student_output is None:
        result_score = 0.0
        passed = result_score >= 0.5
        return (passed, {"score": result_score, "error": student_err}, result_score, None)

    # Parse correctness score
    score_match = re.search(r'Score:\s*(\d+)/(\d+)', student_output)
    if score_match:
        passed_tests = int(score_match.group(1))
        total_tests = int(score_match.group(2))
        correctness_score = passed_tests / total_tests
    else:
        correctness_score = 0.0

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
    result_score = 0.7 * correctness_score + 0.3 * perf_score
    passed = result_score >= 0.5

    return (passed, {
        "score": result_score,
        "correctness_score": correctness_score,
        "perf_score": perf_score,
        "student_time": student_time,
        "ref_time": ref_time,
        "ratio": student_time / ref_time if ref_time > 0 else float('inf')
    }, result_score, None)


if __name__ == "__main__":
    # Simple test
    test_response = Response_structure(code="test code")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
