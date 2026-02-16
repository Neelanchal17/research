#!/usr/bin/env python3
"""
Evaluation script for: RAID Read Load Balancing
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
    """Parse PERF_TIME from output."""
    match = re.search(r'PERF_TIME:\s*([\d.]+)', output)
    if match:
        return float(match.group(1))
    return float('inf')


TEST_HARNESS = '''
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <time.h>

#define NUM_MIRRORS 4
#define BLOCKS_PER_DISK 10
#define BLOCK_SIZE 8

typedef struct {
    int queue_depth;
    int total_reads;
    int total_latency;
    bool online;
} DiskStats;

typedef struct {
    uint8_t mirrors[NUM_MIRRORS][BLOCKS_PER_DISK][BLOCK_SIZE];
    DiskStats stats[NUM_MIRRORS];
    int balance_policy;
    int last_selected;
} LoadBalancedRAID;

__STUDENT_CODE__

int main() {
    LoadBalancedRAID array;
    int passed = 0;

    /* Test 1: Round-robin selection */
    lb_init(&array, 0);

    int first = lb_select_mirror(&array, 0);
    int second = lb_select_mirror(&array, 0);

    if (second != first) {
        printf("Test 1 (round-robin): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (round-robin): FAIL\\n");
    }

    /* Test 2: Least queue depth selection */
    lb_init(&array, 1);
    array.stats[0].queue_depth = 5;
    array.stats[1].queue_depth = 2;
    array.stats[2].queue_depth = 8;
    array.stats[3].queue_depth = 3;

    int selected = lb_select_mirror(&array, 0);
    if (selected == 1) {
        printf("Test 2 (least queue): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (least queue): FAIL (got %d)\\n", selected);
    }

    /* Test 3: Skip failed disk */
    lb_init(&array, 0);
    lb_fail_disk(&array, 0);
    lb_fail_disk(&array, 1);

    selected = lb_select_mirror(&array, 0);
    if (selected >= 2) {
        printf("Test 3 (skip failed): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (skip failed): FAIL\\n");
    }

    /* Test 4: Stats tracking */
    lb_init(&array, 0);
    selected = lb_select_mirror(&array, 0);
    lb_read_start(&array, selected);
    lb_read_complete(&array, selected, 10);

    DiskStats stats = lb_get_stats(&array, selected);
    if (stats.total_reads == 1 && stats.total_latency == 10) {
        printf("Test 4 (stats): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (stats): FAIL\\n");
    }

    /* Test 5: All disks failed returns -1 */
    lb_init(&array, 0);
    for (int i = 0; i < NUM_MIRRORS; i++) {
        lb_fail_disk(&array, i);
    }
    selected = lb_select_mirror(&array, 0);
    if (selected == -1) {
        printf("Test 5 (all failed): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (all failed): FAIL (got %d)\\n", selected);
    }

    /* Test 6: Load distribution across mirrors */
    lb_init(&array, 0);
    int counts[NUM_MIRRORS] = {0};
    for (int i = 0; i < NUM_MIRRORS * 3; i++) {
        selected = lb_select_mirror(&array, 0);
        if (selected >= 0 && selected < NUM_MIRRORS) {
            counts[selected]++;
        }
    }
    bool balanced = true;
    for (int i = 0; i < NUM_MIRRORS; i++) {
        if (counts[i] != 3) balanced = false;
    }
    if (balanced) {
        printf("Test 6 (load distribution): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (load distribution): FAIL\\n");
    }

    /* Test 7: Least latency policy selection */
    lb_init(&array, 2);  /* Least average latency */
    /* Simulate different latencies for ALL disks */
    for (int reads = 0; reads < 5; reads++) {
        lb_read_start(&array, 0);
        lb_read_complete(&array, 0, 100);  /* Disk 0: avg 100 */
        lb_read_start(&array, 1);
        lb_read_complete(&array, 1, 10);   /* Disk 1: avg 10 */
        lb_read_start(&array, 2);
        lb_read_complete(&array, 2, 50);   /* Disk 2: avg 50 */
        lb_read_start(&array, 3);
        lb_read_complete(&array, 3, 25);   /* Disk 3: avg 25 */
    }

    selected = lb_select_mirror(&array, 0);
    if (selected == 1) {  /* Should pick disk 1 with lowest latency */
        printf("Test 7 (least latency): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (least latency): FAIL (got %d)\\n", selected);
    }

    /* Test 8: Heavy load - 100 reads with round robin */
    lb_init(&array, 0);  /* Round robin */
    int disk_counts[NUM_MIRRORS] = {0};
    for (int i = 0; i < 100; i++) {
        selected = lb_select_mirror(&array, i);
        if (selected >= 0 && selected < NUM_MIRRORS) {
            disk_counts[selected]++;
        }
    }

    /* Each disk should get 25 reads in round robin */
    bool rr_balanced = true;
    for (int i = 0; i < NUM_MIRRORS; i++) {
        if (disk_counts[i] != 25) {
            rr_balanced = false;
        }
    }

    if (rr_balanced) {
        printf("Test 8 (100 round robin reads): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (100 round robin reads): FAIL\\n");
    }

    /* Test 9: Queue depth policy with varying depths */
    lb_init(&array, 1);  /* Least queue depth */
    array.stats[0].queue_depth = 10;
    array.stats[1].queue_depth = 5;
    array.stats[2].queue_depth = 15;
    array.stats[3].queue_depth = 3;

    /* Should always select disk 3 with lowest depth */
    bool depth_correct = true;
    for (int i = 0; i < 10; i++) {
        selected = lb_select_mirror(&array, i);
        if (selected != 3) {
            depth_correct = false;
        }
    }

    if (depth_correct) {
        printf("Test 9 (queue depth consistency): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (queue depth consistency): FAIL\\n");
    }

    /* Test 10: Statistics update correctly */
    lb_init(&array, 0);
    for (int i = 0; i < 50; i++) {
        int disk = i % NUM_MIRRORS;
        lb_read_start(&array, disk);
        lb_read_complete(&array, disk, 10 + (i % 5));
    }

    bool stats_ok = true;
    for (int i = 0; i < NUM_MIRRORS; i++) {
        DiskStats s = lb_get_stats(&array, i);
        if (s.total_reads < 10) {  /* Should have at least 12 reads each */
            stats_ok = false;
        }
        if (s.queue_depth != 0) {  /* All reads completed */
            stats_ok = false;
        }
    }

    if (stats_ok) {
        printf("Test 10 (stats tracking): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (stats tracking): FAIL\\n");
    }

    /* Test 11: Disk failure during load balancing */
    lb_init(&array, 0);
    lb_fail_disk(&array, 0);
    lb_fail_disk(&array, 1);

    /* With 2 failed, should only distribute to remaining 2 */
    int remaining_counts[NUM_MIRRORS] = {0};
    for (int i = 0; i < 20; i++) {
        selected = lb_select_mirror(&array, i);
        if (selected >= 0 && selected < NUM_MIRRORS) {
            remaining_counts[selected]++;
        }
    }

    bool failure_ok = (remaining_counts[0] == 0 && remaining_counts[1] == 0 &&
                       remaining_counts[2] == 10 && remaining_counts[3] == 10);

    if (failure_ok) {
        printf("Test 11 (load balance with failures): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (load balance with failures): FAIL\\n");
    }

    /* Test 12: Latency accumulation is correct */
    lb_init(&array, 2);
    for (int i = 0; i < 10; i++) {
        lb_read_start(&array, 0);
        lb_read_complete(&array, 0, 20);
    }

    DiskStats s = lb_get_stats(&array, 0);
    /* 10 reads * 20 latency each = 200 total, avg = 20 */
    if (s.total_reads == 10 && s.total_latency == 200) {
        printf("Test 12 (latency accumulation): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (latency accumulation): FAIL\\n");
    }

    printf("Score: %d/12\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_iter = 0; perf_iter < 10000; perf_iter++) {
        LoadBalancedRAID perf_array;
        lb_init(&perf_array, 0);
        for (int i = 0; i < 50; i++) {
            int disk = lb_select_mirror(&perf_array, i % BLOCKS_PER_DISK);
            lb_read_start(&perf_array, disk);
            lb_read_complete(&perf_array, disk, 10);
        }
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed == 12 ? 0 : 1;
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
    """Compile and run C code, return (success, output, error)."""
    src_file = os.path.join(tmpdir, f'solution{suffix}.c')
    exe_file = os.path.join(tmpdir, f'solution{suffix}')

    full_code = TEST_HARNESS.replace('__STUDENT_CODE__', code)

    with open(src_file, 'w') as f:
        f.write(full_code)

    try:
        compile_result = subprocess.run(
            ['gcc', '-O2', '-o', exe_file, src_file, '-lm'],
            capture_output=True,
            text=True,
            timeout=30
        )
        if compile_result.returncode != 0:
            return (False, None, compile_result.stderr)
    except subprocess.TimeoutExpired:
        return (False, None, "Compilation timed out")

    try:
        run_result = subprocess.run(
            [exe_file],
            capture_output=True,
            text=True,
            timeout=60
        )
        return (True, run_result.stdout, None)
    except subprocess.TimeoutExpired:
        return (False, None, "Execution timed out")
    except Exception as e:
        return (False, None, str(e))


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's C code implementation with performance comparison."""
    response_str = response.code
    student_code = extract_c_code(response_str)

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_code = get_reference_code()
        ref_success, ref_output, ref_error = run_code(ref_code, tmpdir, "_ref")
        ref_time = parse_perf_time(ref_output) if ref_success else float('inf')

        # Run student code
        student_success, student_output, student_error = run_code(student_code, tmpdir, "_student")

        if not student_success:
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": student_error
            }
            return (False, _result, 0.0, None)

        # Parse correctness score
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', student_output)
        if not score_match:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": "Could not parse score from output",
                "output": student_output
            }
            return (False, _result, 0.0, None)

        passed = int(score_match.group(1))
        total = int(score_match.group(2))
        correctness_score = passed / total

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

        _result = {
            "score": final_score,
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "passed": passed,
            "total": total,
            "compiled": True,
            "output": student_output,
            "student_time": student_time,
            "ref_time": ref_time,
            "time_ratio": student_time / ref_time if ref_time > 0 else float('inf')
        }

        _passed = final_score >= 0.5

        return (_passed, _result, final_score, None)



if __name__ == "__main__":
    # Simple test
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
