#!/usr/bin/env python3
"""
Evaluation script for: Flash SSD New Feature - Question 07
Compiles and runs the student's C code with the test harness.
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import subprocess
import tempfile
import os
import re

HEADER_CODE = '''
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <time.h>

typedef struct {
    int class_id;
    int bw_limit;
    int iops_limit;
    int priority;
    int bw_used;
    int iops_used;
    int throttled_ios;
} QoSClass;

typedef struct {
    QoSClass *classes;
    int num_classes;
    int max_bw;
    int max_iops;
    int *lba_class_map;
    int lba_range_size;
} QoSEnforcer;
'''

TEST_HARNESS = '''
int main() {
    QoSEnforcer qos;
    int passed = 0;
    qos_init(&qos, 500, 1000);

    int cls = qos_create_class(&qos, 100, 100, 1);
    qos_assign_range(&qos, 0, 1000, cls);

    int accepted = 0;
    for (int i = 0; i < 200; i++) {
        int delay;
        if (qos_submit_io(&qos, i, 4, true, &delay)) accepted++;
    }

    if (accepted <= 110) {
        printf("Test 1 (IOPS limiting): PASS\\n"); passed++;
    } else {
        printf("Test 1 (IOPS limiting): FAIL (accepted=%d)\\n", accepted);
    }

    qos_init(&qos, 500, 1000);
    cls = qos_create_class(&qos, 100, 100, 1);
    qos_assign_range(&qos, 0, 100, cls);

    for (int i = 0; i < 50; i++) {
        int delay;
        qos_submit_io(&qos, i, 4, true, &delay);
    }

    if (qos.classes[cls].iops_used > 0) {
        printf("Test 2 (stats tracking): PASS\\n"); passed++;
    } else {
        printf("Test 2 (stats tracking): FAIL\\n");
    }

    qos_init(&qos, 500, 1000);
    cls = qos_create_class(&qos, 1000, 1000, 1);
    qos_assign_range(&qos, 0, 100, cls);

    for (int i = 0; i < 10; i++) {
        int delay;
        qos_submit_io(&qos, i, 4, true, &delay);
    }

    if (qos_is_within_limits(&qos, cls)) {
        printf("Test 3 (within limits): PASS\\n"); passed++;
    } else {
        printf("Test 3 (within limits): FAIL\\n");
    }

    // Test 4: Boundary condition - exact limit reached
    qos_destroy(&qos);
    qos_init(&qos, 500, 1000);
    int cls2 = qos_create_class(&qos, 40, 10, 1);
    qos_assign_range(&qos, 0, 100, cls2);
    int accepted2 = 0;
    for (int i = 0; i < 15; i++) {
        int delay;
        if (qos_submit_io(&qos, i, 4, true, &delay)) accepted2++;
    }
    // BW limit is 40, size is 4 per IO, so max 10 IOs by BW; IOPS limit is 10
    if (accepted2 == 10) {
        printf("Test 4 (exact limit boundary): PASS\\n"); passed++;
    } else {
        printf("Test 4 (exact limit boundary): FAIL (accepted=%d)\\n", accepted2);
    }

    // Test 5: Error handling - invalid LBA and class
    qos_destroy(&qos);
    qos_init(&qos, 500, 1000);
    int delay;
    bool invalid1 = qos_submit_io(&qos, -1, 4, true, &delay);
    bool invalid2 = qos_submit_io(&qos, 0, 4, true, &delay);  // No class assigned yet
    bool within_invalid = qos_is_within_limits(&qos, -1);
    bool within_invalid2 = qos_is_within_limits(&qos, 100);
    if (!invalid1 && !invalid2 && !within_invalid && !within_invalid2) {
        printf("Test 5 (invalid operations): PASS\\n"); passed++;
    } else {
        printf("Test 5 (invalid operations): FAIL\\n");
    }

    // Test 6: Stress test - multiple classes with different limits
    qos_destroy(&qos);
    qos_init(&qos, 1000, 2000);
    int high_prio = qos_create_class(&qos, 500, 500, 10);
    int low_prio = qos_create_class(&qos, 100, 100, 1);
    qos_assign_range(&qos, 0, 500, high_prio);
    qos_assign_range(&qos, 501, 1000, low_prio);

    int high_accepted = 0, low_accepted = 0;
    for (int i = 0; i < 200; i++) {
        int delay;
        if (qos_submit_io(&qos, i, 1, true, &delay)) high_accepted++;
    }
    for (int i = 501; i < 700; i++) {
        int delay;
        if (qos_submit_io(&qos, i, 1, true, &delay)) low_accepted++;
    }
    // High should accept up to 500 (limited by either BW or IOPS)
    // Low should accept up to 100
    if (high_accepted <= 500 && low_accepted <= 100 && qos.classes[high_prio].throttled_ios >= 0) {
        printf("Test 6 (multiple classes): PASS\\n"); passed++;
    } else {
        printf("Test 6 (multiple classes): FAIL\\n");
    }

    qos_destroy(&qos);

    // Test 7: High load - 5000 I/Os across multiple classes
    qos_init(&qos, 10000, 50000);
    int cls_a = qos_create_class(&qos, 5000, 2000, 10);  // High priority
    int cls_b = qos_create_class(&qos, 2000, 1000, 5);   // Medium priority
    int cls_c = qos_create_class(&qos, 500, 500, 1);     // Low priority
    qos_assign_range(&qos, 0, 3000, cls_a);
    qos_assign_range(&qos, 3001, 6000, cls_b);
    qos_assign_range(&qos, 6001, 9000, cls_c);

    int class_a_accepted = 0, class_b_accepted = 0, class_c_accepted = 0;
    for (int i = 0; i < 5000; i++) {
        int delay;
        // Round-robin across classes
        if (i % 3 == 0 && qos_submit_io(&qos, i % 3000, 2, true, &delay)) class_a_accepted++;
        if (i % 3 == 1 && qos_submit_io(&qos, 3001 + (i % 2999), 2, true, &delay)) class_b_accepted++;
        if (i % 3 == 2 && qos_submit_io(&qos, 6001 + (i % 2999), 1, true, &delay)) class_c_accepted++;
    }
    // Each class should have accepted some but hit limits
    if (class_a_accepted > 0 && class_b_accepted > 0 && class_c_accepted > 0) {
        printf("Test 7 (5000 I/O high load): PASS\\n"); passed++;
    } else {
        printf("Test 7 (5000 I/O high load): FAIL (a=%d, b=%d, c=%d)\\n",
               class_a_accepted, class_b_accepted, class_c_accepted);
    }
    qos_destroy(&qos);

    // Test 8: Bandwidth vs IOPS limiting - test both limits hit independently
    qos_init(&qos, 1000, 2000);
    // Class with low BW limit but high IOPS
    int bw_limited = qos_create_class(&qos, 50, 1000, 1);  // 50KB BW, 1000 IOPS
    // Class with high BW but low IOPS
    int iops_limited = qos_create_class(&qos, 10000, 20, 1);  // 10MB BW, 20 IOPS
    qos_assign_range(&qos, 0, 500, bw_limited);
    qos_assign_range(&qos, 501, 1000, iops_limited);

    int bw_accepted = 0, iops_accepted = 0;
    for (int i = 0; i < 100; i++) {
        int delay;
        if (qos_submit_io(&qos, i, 5, true, &delay)) bw_accepted++;  // 5KB per IO, should hit BW limit at 10
        if (qos_submit_io(&qos, 501 + i, 1, true, &delay)) iops_accepted++;  // 1KB per IO, should hit IOPS at 20
    }
    // bw_limited: 50KB / 5KB = 10 IOs max
    // iops_limited: 20 IOPS max
    bool bw_test_ok = (bw_accepted <= 11);  // Allow small margin
    bool iops_test_ok = (iops_accepted <= 21);
    if (bw_test_ok && iops_test_ok) {
        printf("Test 8 (BW vs IOPS limits): PASS\\n"); passed++;
    } else {
        printf("Test 8 (BW vs IOPS limits): FAIL (bw_accepted=%d, iops_accepted=%d)\\n",
               bw_accepted, iops_accepted);
    }
    qos_destroy(&qos);

    // Test 9: QoS class isolation verification
    qos_init(&qos, 5000, 10000);
    int isolated_a = qos_create_class(&qos, 100, 100, 1);
    int isolated_b = qos_create_class(&qos, 100, 100, 1);
    qos_assign_range(&qos, 0, 100, isolated_a);
    qos_assign_range(&qos, 101, 200, isolated_b);

    // Exhaust class A's limits
    for (int i = 0; i < 150; i++) {
        int delay;
        qos_submit_io(&qos, i % 100, 1, true, &delay);
    }
    // Class B should still be usable
    int b_after_a_exhausted = 0;
    for (int i = 0; i < 50; i++) {
        int delay;
        if (qos_submit_io(&qos, 101 + i, 1, true, &delay)) b_after_a_exhausted++;
    }
    // Class A exhausted (100 IOPS), class B should accept all 50
    if (b_after_a_exhausted == 50 && qos.classes[isolated_a].throttled_ios > 0) {
        printf("Test 9 (QoS class isolation): PASS\\n"); passed++;
    } else {
        printf("Test 9 (QoS class isolation): FAIL (b_accepted=%d, a_throttled=%d)\\n",
               b_after_a_exhausted, qos.classes[isolated_a].throttled_ios);
    }
    qos_destroy(&qos);

    printf("Score: %d/9\\n", passed);

    // Performance test
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 5000; iter++) {
        QoSEnforcer perf_qos;
        qos_init(&perf_qos, 500, 1000);
        int cls = qos_create_class(&perf_qos, 100, 100, 1);
        qos_assign_range(&perf_qos, 0, 100, cls);
        for (int i = 0; i < 50; i++) {
            int delay;
            qos_submit_io(&perf_qos, i, 4, true, &delay);
        }
        qos_is_within_limits(&perf_qos, cls);
        qos_destroy(&perf_qos);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return 0;
}
'''

def extract_c_code(response: str) -> str:
    """Extract C code from markdown code blocks or raw text."""
    # Try to find code in ```c ... ``` blocks
    pattern = r'```c\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)

    # Try to find code in ``` ... ``` blocks
    pattern = r'```\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)

    # Return raw response if no code blocks found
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


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response.code)

    # Combine all code
    full_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        # Write source file
        with open(src_file, 'w') as f:
            f.write(full_code)

        # Compile
        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm'],
            capture_output=True,
            text=True,
            timeout=30
        )

        if compile_result.returncode != 0:
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": compile_result.stderr
            }
            _score = _result.get("score", 0.0)
            _passed = _score >= 0.7
            return (_passed, _result, _score, None)

        # Run
        try:
            run_result = subprocess.run(
                [exe_file],
                capture_output=True,
                text=True,
                timeout=30
            )
            output = run_result.stdout

            # Parse score from output
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                _result = {
                    "score": passed / total,
                    "passed": passed,
                    "total": total,
                    "compiled": True,
                    "output": output
                }
                _score = _result.get("score", 0.0)
                _passed = _score >= 0.7
                return (_passed, _result, _score, None)
            else:
                _result = {
                    "score": 0.0,
                    "compiled": True,
                    "error": "Could not parse score from output",
                    "output": output
                }
                _score = _result.get("score", 0.0)
                _passed = _score >= 0.7
                return (_passed, _result, _score, None)
        except subprocess.TimeoutExpired:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": "Execution timed out"
            }
            _score = _result.get("score", 0.0)
            _passed = _score >= 0.7
            return (_passed, _result, _score, None)
        except Exception as e:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": str(e)
            }
            _score = _result.get("score", 0.0)
            _passed = _score >= 0.7
            return (_passed, _result, _score, None)


if __name__ == "__main__":
    # Test with a sample implementation
    test_code = '''
    // Sample implementation placeholder
    '''
    result = evaluate(test_code)
    print(f"Test result: {result}")
