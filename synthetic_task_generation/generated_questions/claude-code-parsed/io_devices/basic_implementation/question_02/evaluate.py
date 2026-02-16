#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: New Feature Development Question 3: Add Hot-Plug Device Support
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

#define MAX_DEVICES 32
#define MAX_CALLBACKS 8
#define MAX_ID_LEN 32
#define MAX_TYPE_LEN 32

#define DEV_TYPE_BLOCK   0
#define DEV_TYPE_CHAR    1
#define DEV_TYPE_NETWORK 2
#define DEV_TYPE_UNKNOWN 255

#define EVENT_ADDED   0
#define EVENT_REMOVED 1

struct device_info {
    char id[MAX_ID_LEN];
    int type;
    bool ready;
};

typedef void (*hotplug_callback_t)(const char *device_id, int event);

struct hotplug_manager {
    struct device_info devices[MAX_DEVICES];
    int device_count;
    hotplug_callback_t added_callbacks[MAX_CALLBACKS];
    int added_callback_count;
    hotplug_callback_t removed_callbacks[MAX_CALLBACKS];
    int removed_callback_count;
};

/* Test helper variables */
static int callback_called_count = 0;
static char last_callback_device[MAX_ID_LEN] = {0};
static int last_callback_event = -1;

void test_callback(const char *device_id, int event) {
    callback_called_count++;
    strncpy(last_callback_device, device_id, MAX_ID_LEN - 1);
    last_callback_device[MAX_ID_LEN - 1] = '\\0';
    last_callback_event = event;
}

/* Helper to check if device is in active list */
bool device_in_list(struct hotplug_manager *mgr, const char *device_id) {
    char ids[MAX_DEVICES][MAX_ID_LEN];
    int count = hotplug_get_active_devices(mgr, ids, MAX_DEVICES);
    for (int i = 0; i < count; i++) {
        if (strcmp(ids[i], device_id) == 0) {
            return true;
        }
    }
    return false;
}

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
struct hotplug_manager mgr;

    /* Test 1: Device addition */
    hotplug_init(&mgr);
    bool result = hotplug_on_device_added(&mgr, "dev1", DEV_TYPE_BLOCK);
    if (result && device_in_list(&mgr, "dev1")) {
        printf("Test 1 (device addition): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (device addition): FAIL\\n");
    }

    /* Test 2: Device removal */
    hotplug_init(&mgr);
    hotplug_on_device_added(&mgr, "dev1", DEV_TYPE_BLOCK);
    result = hotplug_on_device_removed(&mgr, "dev1");
    if (result && !device_in_list(&mgr, "dev1")) {
        printf("Test 2 (device removal): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (device removal): FAIL\\n");
    }

    /* Test 3: Callback notification */
    hotplug_init(&mgr);
    callback_called_count = 0;
    hotplug_register_callback(&mgr, EVENT_ADDED, test_callback);
    hotplug_on_device_added(&mgr, "dev1", DEV_TYPE_BLOCK);
    if (callback_called_count > 0 && strcmp(last_callback_device, "dev1") == 0) {
        printf("Test 3 (callback notification): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (callback notification): FAIL (count=%d)\\n", callback_called_count);
    }

    /* Test 4: Device ready state */
    hotplug_init(&mgr);
    hotplug_on_device_added(&mgr, "dev3", DEV_TYPE_BLOCK);
    if (hotplug_is_device_ready(&mgr, "dev3")) {
        printf("Test 4 (device ready): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (device ready): FAIL\\n");
    }

    /* Test 5: Unknown device type rejected */
    hotplug_init(&mgr);
    result = hotplug_on_device_added(&mgr, "dev4", DEV_TYPE_UNKNOWN);
    if (!result && !device_in_list(&mgr, "dev4")) {
        printf("Test 5 (unknown type rejected): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (unknown type rejected): FAIL\\n");
    }

    /* Test 6: Multiple devices */
    hotplug_init(&mgr);
    hotplug_on_device_added(&mgr, "dev1", DEV_TYPE_BLOCK);
    hotplug_on_device_added(&mgr, "dev2", DEV_TYPE_CHAR);
    hotplug_on_device_added(&mgr, "dev3", DEV_TYPE_NETWORK);
    char ids[MAX_DEVICES][MAX_ID_LEN];
    int count = hotplug_get_active_devices(&mgr, ids, MAX_DEVICES);
    if (count == 3) {
        printf("Test 6 (multiple devices): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (multiple devices): FAIL (count=%d)\\n", count);
    }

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
