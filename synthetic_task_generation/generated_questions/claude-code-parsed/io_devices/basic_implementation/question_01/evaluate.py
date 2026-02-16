#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: New Feature Development Question 2: Add I/O Statistics Collection
Compiles and runs the student's C code with the test harness.
"""

import subprocess
import tempfile
import re

HEADER_CODE = '''
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <math.h>

#define OP_READ  0
#define OP_WRITE 1

#define MAX_LATENCY_SAMPLES 10000

struct io_stats {
    uint64_t read_ops;
    uint64_t write_ops;
    uint64_t read_bytes;
    uint64_t write_bytes;
    uint64_t read_errors;
    uint64_t write_errors;
    uint32_t *latencies;
    int latency_count;
    int max_samples;
    uint64_t start_time_us;
    uint64_t last_op_time_us;
};

struct latency_stats {
    uint32_t min_us;
    uint32_t max_us;
    double avg_us;
    uint32_t p50_us;
    uint32_t p99_us;
};

static uint64_t sim_time_us = 0;
uint64_t get_time_us(void) {
    return sim_time_us;
}

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
struct io_stats s;

    /* Test 1: Basic counting */
    stats_init(&s);
    sim_time_us = 0;
    for (int i = 0; i < 100; i++) {
        sim_time_us += 1000;  /* 1ms per op */
        stats_record_io(&s, OP_READ, 4096, 100, true);
    }
    if (stats_get_total_ops(&s) == 100) {
        printf("Test 1 (basic counting): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (basic counting): FAIL (ops=%lu)\\n", stats_get_total_ops(&s));
    }
    stats_destroy(&s);

    /* Test 2: Throughput calculation */
    stats_init(&s);
    sim_time_us = 0;
    for (int i = 0; i < 1000; i++) {
        sim_time_us += 1000;
        stats_record_io(&s, OP_WRITE, 4096, 50, true);
    }
    double throughput = stats_get_throughput(&s, OP_WRITE);
    if (throughput > 0) {
        printf("Test 2 (throughput %.2f bytes/s): PASS\\n", throughput);
        passed++;
    } else {
        printf("Test 2 (throughput): FAIL\\n");
    }
    stats_destroy(&s);

    /* Test 3: Latency stats - min and max */
    stats_init(&s);
    sim_time_us = 0;
    for (int i = 1; i <= 100; i++) {
        sim_time_us += 1000;
        stats_record_io(&s, OP_READ, 4096, i, true);
    }
    struct latency_stats lat = stats_get_latency(&s, OP_READ);
    if (lat.min_us == 1 && lat.max_us == 100) {
        printf("Test 3 (latency min/max): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (latency min/max): FAIL (min=%d, max=%d)\\n", lat.min_us, lat.max_us);
    }
    stats_destroy(&s);

    /* Test 4: Error rate tracking */
    stats_init(&s);
    sim_time_us = 0;
    for (int i = 0; i < 100; i++) {
        sim_time_us += 1000;
        stats_record_io(&s, OP_READ, 4096, 100, (i % 10) != 0);
    }
    double error_rate = stats_get_error_rate(&s, OP_READ);
    if (fabs(error_rate - 0.1) < 0.02) {
        printf("Test 4 (error rate %.2f): PASS\\n", error_rate);
        passed++;
    } else {
        printf("Test 4 (error rate %.2f): FAIL (expected ~0.1)\\n", error_rate);
    }
    stats_destroy(&s);

    /* Test 5: Separate read/write tracking */
    stats_init(&s);
    sim_time_us = 0;
    for (int i = 0; i < 50; i++) {
        sim_time_us += 1000;
        stats_record_io(&s, OP_READ, 4096, 100, true);
    }
    for (int i = 0; i < 30; i++) {
        sim_time_us += 1000;
        stats_record_io(&s, OP_WRITE, 8192, 200, true);
    }
    if (s.read_ops == 50 && s.write_ops == 30) {
        printf("Test 5 (separate tracking): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (separate tracking): FAIL (read=%lu, write=%lu)\\n",
               s.read_ops, s.write_ops);
    }
    stats_destroy(&s);

    /* Test 6: Reset functionality */
    stats_init(&s);
    sim_time_us = 0;
    stats_record_io(&s, OP_READ, 4096, 100, true);
    stats_reset(&s);
    if (stats_get_total_ops(&s) == 0) {
        printf("Test 6 (reset): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (reset): FAIL\\n");
    }
    stats_destroy(&s);

    printf("Score: %d/6\\n", passed);
    return passed == 6 ? 0 : 1;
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


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's C code implementation."""
    # Extract the response field
    response_text = response.code

    student_code = extract_c_code(response_text)

    full_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm'],
            capture_output=True,
            text=True,
            timeout=30
        )

        if compile_result.returncode != 0:
            _score = 0.0
            _passed = _score >= 0.5
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": compile_result.stderr
            }
            return (_passed, _result, _score, None)

        try:
            run_result = subprocess.run(
                [exe_file],
                capture_output=True,
                text=True,
                timeout=30
            )
            output = run_result.stdout

            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                _score = passed / total
                _passed = _score >= 0.5
                _result = {
                    "score": passed / total,
                    "passed": passed,
                    "total": total,
                    "compiled": True,
                    "output": output
                }
                return (_passed, _result, _score, None)
            else:
                _score = 0.0
                _passed = _score >= 0.5
                _result = {
                    "score": 0.0,
                    "compiled": True,
                    "error": "Could not parse score from output",
                    "output": output
                }
                return (_passed, _result, _score, None)
        except subprocess.TimeoutExpired:
            _score = 0.0
            _passed = _score >= 0.5
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": "Execution timed out"
            }
            return (_passed, _result, _score, None)
        except Exception as e:
            _score = 0.0
            _passed = _score >= 0.5
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": str(e)
            }
            return (_passed, _result, _score, None)


if __name__ == "__main__":
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
