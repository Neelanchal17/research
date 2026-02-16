#!/usr/bin/env python3
"""
Evaluation script for: Flash SSD New Feature - Question 06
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
#include <string.h>
#include <time.h>

typedef struct {
    int nsid;
    int size_blocks;
    char name[64];
    char **data;
    bool active;
} Namespace;

typedef struct {
    Namespace *namespaces;
    int max_ns;
    int total_blocks;
    int pages_per_block;
    int allocated_blocks;
} NamespaceManager;
'''

TEST_HARNESS = '''
int main() {
    NamespaceManager nm;
    int passed = 0;
    nsm_init(&nm, 1000, 256);

    int nsid = nsm_create(&nm, 100, "test");
    int count;
    int *list = nsm_list(&nm, &count);

    if (nsid >= 1 && count == 1) {
        printf("Test 1 (create namespace): PASS\\n"); passed++;
    } else {
        printf("Test 1 (create namespace): FAIL\\n");
    }
    free(list);

    int ns1 = nsm_create(&nm, 100, "ns1");
    int ns2 = nsm_create(&nm, 100, "ns2");
    nsm_write(&nm, ns1, 0, "data1");
    nsm_write(&nm, ns2, 0, "data2");

    char *d1 = nsm_read(&nm, ns1, 0);
    char *d2 = nsm_read(&nm, ns2, 0);

    if (d1 && d2 && strcmp(d1, "data1") == 0 && strcmp(d2, "data2") == 0) {
        printf("Test 2 (I/O isolation): PASS\\n"); passed++;
    } else {
        printf("Test 2 (I/O isolation): FAIL\\n");
    }

    nsm_init(&nm, 1000, 256);
    int ns = nsm_create(&nm, 800, "big");
    nsm_delete(&nm, ns);
    int ns_new = nsm_create(&nm, 800, "big2");

    if (ns_new >= 1) {
        printf("Test 3 (delete and reuse): PASS\\n"); passed++;
    } else {
        printf("Test 3 (delete and reuse): FAIL\\n");
    }

    // Test 4: Boundary condition - create namespace at capacity limit
    nsm_destroy(&nm);
    nsm_init(&nm, 1000, 256);
    int ns_big = nsm_create(&nm, 1000, "full");
    int ns_extra = nsm_create(&nm, 1, "overflow");
    if (ns_big >= 1 && ns_extra == -1) {
        printf("Test 4 (capacity limit): PASS\\n"); passed++;
    } else {
        printf("Test 4 (capacity limit): FAIL\\n");
    }

    // Test 5: Error handling - invalid namespace operations
    nsm_destroy(&nm);
    nsm_init(&nm, 1000, 256);
    bool write_invalid = nsm_write(&nm, -1, 0, "data");
    bool write_invalid2 = nsm_write(&nm, 100, 0, "data");
    char *read_invalid = nsm_read(&nm, -1, 0);
    char *read_invalid2 = nsm_read(&nm, 100, 0);
    bool delete_invalid = nsm_delete(&nm, -1);
    if (!write_invalid && !write_invalid2 && !read_invalid && !read_invalid2 && !delete_invalid) {
        printf("Test 5 (invalid operations): PASS\\n"); passed++;
    } else {
        printf("Test 5 (invalid operations): FAIL\\n");
    }

    // Test 6: Stress test - multiple namespaces with different sizes
    nsm_destroy(&nm);
    nsm_init(&nm, 1000, 256);
    bool stress_ok = true;
    for (int i = 0; i < 10; i++) {
        char name[32];
        sprintf(name, "ns_%d", i);
        int id = nsm_create(&nm, 50, name);
        if (id < 1) {
            stress_ok = false;
            break;
        }
        char data[32];
        sprintf(data, "data_for_ns_%d", i);
        if (!nsm_write(&nm, id, 0, data)) {
            stress_ok = false;
            break;
        }
    }
    list = nsm_list(&nm, &count);
    if (stress_ok && count == 10) {
        printf("Test 6 (stress multiple ns): PASS\\n"); passed++;
    } else {
        printf("Test 6 (stress multiple ns): FAIL\\n");
    }
    free(list);

    nsm_destroy(&nm);

    // Test 7: High load - create and use 16 namespaces to max capacity
    nsm_init(&nm, 10000, 256);
    bool high_load_ok = true;
    for (int i = 0; i < 16; i++) {
        char name[32];
        sprintf(name, "high_load_ns_%d", i);
        int id = nsm_create(&nm, 500, name);
        if (id < 1) {
            high_load_ok = false;
            break;
        }
        // Write to each namespace
        for (int j = 0; j < 100; j++) {
            char data[64];
            sprintf(data, "ns%d_block%d_data", i, j);
            if (!nsm_write(&nm, id, j, data)) {
                high_load_ok = false;
                break;
            }
        }
    }
    list = nsm_list(&nm, &count);
    if (high_load_ok && count == 16) {
        printf("Test 7 (16 namespace high load): PASS\\n"); passed++;
    } else {
        printf("Test 7 (16 namespace high load): FAIL\\n");
    }
    free(list);
    nsm_destroy(&nm);

    // Test 8: Namespace fragmentation - create, delete, recreate pattern
    nsm_init(&nm, 1000, 256);
    int ids[10];
    // Create 10 namespaces
    for (int i = 0; i < 10; i++) {
        char name[32];
        sprintf(name, "frag_ns_%d", i);
        ids[i] = nsm_create(&nm, 80, name);
    }
    // Delete even numbered ones
    for (int i = 0; i < 10; i += 2) {
        nsm_delete(&nm, ids[i]);
    }
    // Recreate with different sizes
    bool frag_ok = true;
    for (int i = 0; i < 5; i++) {
        char name[32];
        sprintf(name, "new_frag_ns_%d", i);
        int new_id = nsm_create(&nm, 60, name);
        if (new_id < 1) frag_ok = false;
    }
    list = nsm_list(&nm, &count);
    // Should have 5 original + 5 new = 10 namespaces
    if (frag_ok && count == 10) {
        printf("Test 8 (namespace fragmentation): PASS\\n"); passed++;
    } else {
        printf("Test 8 (namespace fragmentation): FAIL (count=%d)\\n", count);
    }
    free(list);
    nsm_destroy(&nm);

    // Test 9: Large namespace I/O - 1000 blocks in single namespace
    nsm_init(&nm, 2000, 256);
    int big_ns = nsm_create(&nm, 1000, "big_io_ns");
    bool big_io_ok = true;
    // Write 1000 blocks
    for (int i = 0; i < 1000; i++) {
        char data[64];
        sprintf(data, "big_io_block_%d_content", i);
        if (!nsm_write(&nm, big_ns, i, data)) {
            big_io_ok = false;
            break;
        }
    }
    // Verify all reads
    for (int i = 0; i < 1000 && big_io_ok; i++) {
        char *d = nsm_read(&nm, big_ns, i);
        char expected[64];
        sprintf(expected, "big_io_block_%d_content", i);
        if (!d || strcmp(d, expected) != 0) {
            big_io_ok = false;
        }
    }
    if (big_io_ok) {
        printf("Test 9 (1000 block namespace I/O): PASS\\n"); passed++;
    } else {
        printf("Test 9 (1000 block namespace I/O): FAIL\\n");
    }
    nsm_destroy(&nm);

    printf("Score: %d/9\\n", passed);

    // Performance test
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 5000; iter++) {
        NamespaceManager perf_nm;
        nsm_init(&perf_nm, 500, 256);
        int ns1 = nsm_create(&perf_nm, 50, "test1");
        int ns2 = nsm_create(&perf_nm, 50, "test2");
        for (int i = 0; i < 20; i++) {
            nsm_write(&perf_nm, ns1, i, "data");
            nsm_read(&perf_nm, ns1, i);
        }
        int count;
        int *list = nsm_list(&perf_nm, &count);
        free(list);
        nsm_delete(&perf_nm, ns2);
        nsm_destroy(&perf_nm);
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
