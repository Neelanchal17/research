#!/usr/bin/env python3
"""
Evaluation script for: Disk Benchmark Suite
Compiles and runs the student's C code with the test harness.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re
import subprocess
import tempfile

TEST_HARNESS = '''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <time.h>

#define SECTOR_SIZE 512
#define MAX_RESULTS 16

typedef struct {
    float throughput_mbps;
    float iops;
    float latency_avg_ms;
    float latency_p99_ms;
} BenchmarkResult;

typedef struct {
    char name[64];
    BenchmarkResult result;
} BenchmarkEntry;

/* Mock disk interface */
typedef struct {
    uint8_t *data;
    int num_sectors;
} MockDisk;

typedef struct {
    MockDisk *disk;
    BenchmarkEntry results[MAX_RESULTS];
    int result_count;
} DiskBenchmarkSuite;

/* Mock disk functions */
static void mock_disk_read(MockDisk *disk, int sector, int num_sectors, uint8_t *buffer) {
    (void)disk; (void)sector; (void)num_sectors; (void)buffer;
    /* Simulate read - just return zeros */
}

static int mock_disk_get_num_sectors(MockDisk *disk) {
    return disk->num_sectors;
}

__STUDENT_CODE__

int main() {
    int passed = 0;
    char report_buffer[4096];

    /* Create mock disk */
    MockDisk disk;
    disk.data = NULL;
    disk.num_sectors = 1000000;

    DiskBenchmarkSuite bench;
    bench_init(&bench, &disk);

    /* Test 1: Sequential read */
    BenchmarkResult result = bench_run_sequential_read(&bench, 10, 64);
    if (result.throughput_mbps >= 0.0f) {
        printf("Test 1 (seq read): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (seq read): FAIL\\n");
    }

    /* Test 2: Random read */
    result = bench_run_random_read(&bench, 100, 4);
    if (result.iops >= 0.0f && result.latency_avg_ms >= 0.0f) {
        printf("Test 2 (rand read): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (rand read): FAIL\\n");
    }

    /* Test 3: Full suite */
    int count = bench_run_full_suite(&bench);
    if (count >= 2) {
        printf("Test 3 (full suite): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (full suite): FAIL (count=%d)\\n", count);
    }

    /* Test 4: Report generation */
    int len = bench_generate_report(&bench, report_buffer, sizeof(report_buffer));
    if (len > 100) {
        printf("Test 4 (report): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (report): FAIL (len=%d)\\n", len);
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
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

def evaluate_llm_response(response: Response_structure) -> tuple:
    response_str = response.code

    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response_str)

    full_code = TEST_HARNESS.replace('__STUDENT_CODE__', student_code)

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        try:
            compile_result = subprocess.run(
                ['gcc', '-o', exe_file, src_file, '-lm'],
                capture_output=True,
                text=True,
                timeout=30
            )
        except subprocess.TimeoutExpired:
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": "Compilation timed out"
            }
            _score = _result.get("score", 0.0)
            _passed = _score >= 0.5
            return (_passed, {"score": _score}, _score, None)
        if compile_result.returncode != 0:
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": compile_result.stderr
            }
            _score = _result.get("score", 0.0)
            _passed = _score >= 0.5
            return (_passed, {"score": _score}, _score, None)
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
                _result = {
                    "score": passed / total,
                    "passed": passed,
                    "total": total,
                    "compiled": True,
                    "output": output
                }
                _score = _result.get("score", 0.0)
                _passed = _score >= 0.5
                return (_passed, {"score": _score}, _score, None)
            else:
                _result = {
                    "score": 0.0,
                    "compiled": True,
                    "error": "Could not parse score from output",
                    "output": output
                }
                _score = _result.get("score", 0.0)
                _passed = _score >= 0.5
                return (_passed, {"score": _score}, _score, None)
        except subprocess.TimeoutExpired:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": "Execution timed out"
            }
            _score = _result.get("score", 0.0)
            _passed = _score >= 0.5
            return (_passed, {"score": _score}, _score, None)
        except Exception as e:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": str(e)
            }
            _score = _result.get("score", 0.0)
            _passed = _score >= 0.5
            return (_passed, {"score": _score}, _score, None)


if __name__ == "__main__":
    # Simple test
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
