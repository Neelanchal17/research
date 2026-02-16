#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Performance Optimization Question 9: NUMA-Aware I/O Buffer Allocation
Compiles and runs the student's C code with the test harness.
"""

import subprocess
import tempfile
import re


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
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <string.h>
#include <time.h>

#define MAX_NUMA_NODES 8
#define MAX_ALLOCATIONS 4096

struct allocation_info {
    uint64_t address;
    size_t size;
    int node;
};

struct numa_allocator {
    int num_nodes;
    size_t memory_per_node;

    uint8_t *node_pools[MAX_NUMA_NODES];
    size_t node_offsets[MAX_NUMA_NODES];
    size_t node_allocated[MAX_NUMA_NODES];

    struct allocation_info allocations[MAX_ALLOCATIONS];
    int allocation_count;

    int local_allocations;
    int cross_node_allocations;
};

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;

/* Create memory pools for 4 NUMA nodes */
    uint8_t *pools[4];
    for (int i = 0; i < 4; i++) {
        pools[i] = (uint8_t *)malloc(1024 * 1024);  /* 1MB per node */
    }

    struct numa_allocator a;
    numa_init(&a, 4, 1024 * 1024, pools);

    /* Test 1: Local allocation - allocate on preferred node */
    int local_success = 0;
    for (int i = 0; i < 100; i++) {
        int preferred = i % 4;
        int actual;
        uint64_t addr = numa_allocate(&a, 1024, preferred, &actual);
        if (addr != 0 && actual == preferred) {
            local_success++;
        }
    }
    double local_rate = local_success / 100.0;
    if (local_rate >= 0.95) {
        printf("Test 1 (local allocation rate %.2f): PASS\\n", local_rate);
        passed++;
    } else {
        printf("Test 1 (local allocation rate %.2f): FAIL (target: >=0.95)\\n", local_rate);
    }

    /* Test 2: Cross-node allocation count */
    int cross = numa_get_cross_node_allocations(&a);
    if (cross < 5) {
        printf("Test 2 (cross-node allocations %d): PASS\\n", cross);
        passed++;
    } else {
        printf("Test 2 (cross-node allocations %d): FAIL (target: <5)\\n", cross);
    }

    /* Test 3: Fallback when node is full */
    numa_init(&a, 4, 1024 * 1024, pools);
    /* Fill node 0 */
    for (int i = 0; i < 2000; i++) {
        int actual;
        numa_allocate(&a, 512, 0, &actual);
    }
    /* Should fallback to other node */
    int actual_node;
    uint64_t addr = numa_allocate(&a, 512, 0, &actual_node);
    if (addr != 0 && actual_node != 0) {
        printf("Test 3 (fallback to node %d): PASS\\n", actual_node);
        passed++;
    } else {
        printf("Test 3 (fallback): FAIL (addr=%lu, node=%d)\\n", addr, actual_node);
    }

    /* Test 4: Utilization balance */
    numa_init(&a, 4, 1024 * 1024, pools);
    for (int i = 0; i < 400; i++) {
        int actual;
        numa_allocate(&a, 1024, i % 4, &actual);
    }
    double utils[4];
    double max_util = 0, min_util = 1.0;
    for (int i = 0; i < 4; i++) {
        utils[i] = numa_get_node_utilization(&a, i);
        if (utils[i] > max_util) max_util = utils[i];
        if (utils[i] < min_util) min_util = utils[i];
    }
    double variance = max_util - min_util;
    if (variance < 0.3) {
        printf("Test 4 (utilization variance %.2f): PASS\\n", variance);
        passed++;
    } else {
        printf("Test 4 (utilization variance %.2f): FAIL (target: <0.3)\\n", variance);
    }

    /* Test 5: Get node for address */
    numa_init(&a, 4, 1024 * 1024, pools);
    int actual;
    addr = numa_allocate(&a, 4096, 2, &actual);
    int reported_node = numa_get_node_for_address(&a, addr);
    if (reported_node == actual) {
        printf("Test 5 (node lookup): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (node lookup): FAIL (expected %d, got %d)\\n", actual, reported_node);
    }

    /* Cleanup */
    for (int i = 0; i < 4; i++) {
        free(pools[i]);
    }

    printf("Score: %d/5\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 1000; perf_i++) {
        numa_init(&a, 4, 1024 * 1024, pools);
        for (int j = 0; j < 100; j++) {
            int actual;
            numa_allocate(&a, 1024, j % 4, &actual);
        }
        for (int j = 0; j < 4; j++) {
            numa_get_node_utilization(&a, j);
        }
        numa_get_cross_node_allocations(&a);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed >= 4 ? 0 : 1;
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


def compile_and_run_code(code: str, tmpdir: str) -> tuple:
    """Compile and run C code, return (success, output, error)."""
    src_file = os.path.join(tmpdir, 'solution.c')
    exe_file = os.path.join(tmpdir, 'solution')

    with open(src_file, 'w') as f:
        f.write(code)

    compile_result = subprocess.run(
        ['gcc', '-o', exe_file, src_file, '-lm'],
        capture_output=True,
        text=True,
        timeout=30
    )

    if compile_result.returncode != 0:
        return (False, None, compile_result.stderr)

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
    """Evaluate the student's C code implementation."""
    # Extract the response field
    response_text = response.code

    student_code = extract_c_code(response_text)

    full_student_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

    # Get reference code
    ref_code = get_reference_code()
    full_ref_code = HEADER_CODE + '\n' + ref_code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_success, ref_output, ref_error = compile_and_run_code(full_ref_code, tmpdir)
        ref_time = parse_perf_time(ref_output) if ref_success and ref_output else float('inf')

        # Run student code
        success, output, error = compile_and_run_code(full_student_code, tmpdir)

        if not success:
            _score = 0.0
            _passed = _score >= 0.5
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": error
            }
            return (_passed, _result, _score, None)

        # Parse correctness score
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
        if score_match:
            passed = int(score_match.group(1))
            total = int(score_match.group(2))
            correctness_score = passed / total
        else:
            correctness_score = 0.0

        # Parse performance time
        student_time = parse_perf_time(output)

        # Calculate performance score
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
            ratio = float('inf')

        # Final score: 70% correctness + 30% performance
        _score = 0.7 * correctness_score + 0.3 * perf_score
        _passed = _score >= 0.5
        _result = {
            "score": _score,
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "student_time": student_time,
            "reference_time": ref_time,
            "time_ratio": ratio,
            "compiled": True,
            "output": output
        }
        return (_passed, _result, _score, None)


if __name__ == "__main__":
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
