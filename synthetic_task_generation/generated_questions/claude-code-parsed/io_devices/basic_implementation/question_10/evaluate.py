#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Basic Implementation Question 10: Device Driver Framework
Compiles and runs the student's C code with the test harness.
"""

import subprocess
import tempfile
import re

HEADER_CODE = '''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <errno.h>

#define MAX_DRIVERS 32
#define MAX_NAME_LEN 64

struct device {
    char type[MAX_NAME_LEN];
    void *private_data;
    struct device_driver *driver;
};

struct device_driver {
    char name[MAX_NAME_LEN];
    char device_type[MAX_NAME_LEN];
    bool (*probe)(struct device *dev);
    bool (*init)(struct device *dev);
    bool (*shutdown)(struct device *dev);
};

struct driver_manager {
    struct device_driver *drivers[MAX_DRIVERS];
    int driver_count;
};

/* Mock driver functions */
static bool block_probe(struct device *dev) {
    return strcmp(dev->type, "block") == 0;
}
static bool block_init(struct device *dev) { return true; }
static bool block_shutdown(struct device *dev) { return true; }

static bool net_probe(struct device *dev) {
    return strcmp(dev->type, "network") == 0;
}
static bool net_init(struct device *dev) { return true; }
static bool net_shutdown(struct device *dev) { return true; }

static struct device_driver block_driver = {
    .name = "block_driver",
    .device_type = "block",
    .probe = block_probe,
    .init = block_init,
    .shutdown = block_shutdown
};

static struct device_driver net_driver = {
    .name = "net_driver",
    .device_type = "network",
    .probe = net_probe,
    .init = net_init,
    .shutdown = net_shutdown
};

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
struct driver_manager dm;
    const char *names[MAX_DRIVERS];
    int passed = 0;

    dm_init(&dm);

    /* Test 1: Register block driver */
    if (dm_register_driver(&dm, &block_driver) == 0) {
        printf("Test 1 (register block driver): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (register block driver): FAIL\\n");
    }

    /* Test 2: Register network driver */
    if (dm_register_driver(&dm, &net_driver) == 0) {
        printf("Test 2 (register net driver): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (register net driver): FAIL\\n");
    }

    /* Test 3: Duplicate registration should fail */
    if (dm_register_driver(&dm, &block_driver) < 0) {
        printf("Test 3 (duplicate register): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (duplicate register): FAIL\\n");
    }

    /* Test 4: Find driver */
    struct device_driver *found = dm_find_driver(&dm, "block");
    if (found && strcmp(found->name, "block_driver") == 0) {
        printf("Test 4 (find driver): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (find driver): FAIL\\n");
    }

    /* Test 5: Get all drivers */
    int count = dm_get_all_drivers(&dm, names, MAX_DRIVERS);
    if (count == 2) {
        printf("Test 5 (get all drivers): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (get all drivers): FAIL (count=%d)\\n", count);
    }

    /* Test 6: Unregister driver */
    if (dm_unregister_driver(&dm, "block_driver") == 0) {
        printf("Test 6 (unregister driver): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (unregister driver): FAIL\\n");
    }

    /* Test 7: Count after unregister */
    count = dm_get_all_drivers(&dm, names, MAX_DRIVERS);
    if (count == 1) {
        printf("Test 7 (count after unregister): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (count after unregister): FAIL (count=%d)\\n", count);
    }

    printf("Score: %d/7\\n", passed);
    return passed == 7 ? 0 : 1;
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
