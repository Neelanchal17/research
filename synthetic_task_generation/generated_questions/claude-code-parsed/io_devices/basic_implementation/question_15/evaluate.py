#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Basic Implementation Question 15: Simple DMA Controller Simulator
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

#define MAX_TRANSFERS 16
#define MAX_MEMORY_SIZE 4096

#define TRANSFER_IDLE     0
#define TRANSFER_PENDING  1
#define TRANSFER_ACTIVE   2
#define TRANSFER_COMPLETE 3

struct dma_transfer {
    int id;
    int state;
    uint32_t src_addr;
    int dst_device;
    uint32_t length;
    uint32_t bytes_transferred;
    uint8_t *data;
};

struct dma_controller {
    uint8_t *memory;
    uint32_t memory_size;
    struct dma_transfer transfers[MAX_TRANSFERS];
    int next_transfer_id;
    int active_transfer_id;
};

/* Forward declarations */
void dma_init(struct dma_controller *dma, uint8_t *memory, uint32_t memory_size);
void dma_destroy(struct dma_controller *dma);
int dma_setup_transfer(struct dma_controller *dma, uint32_t src_addr, int dst_device, uint32_t length);
bool dma_start_transfer(struct dma_controller *dma, int transfer_id);
bool dma_is_complete(struct dma_controller *dma, int transfer_id);
uint8_t *dma_get_transferred_data(struct dma_controller *dma, int transfer_id, uint32_t *out_length);
void dma_advance_time(struct dma_controller *dma, int cycles);

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
    uint8_t memory[256];
    struct dma_controller dma;

    /* Initialize test memory with pattern */
    for (int i = 0; i < 256; i++) {
        memory[i] = (uint8_t)(i & 0xFF);
    }

    /* Test 1: Setup transfer returns valid ID */
    dma_init(&dma, memory, 256);
    int tid = dma_setup_transfer(&dma, 0, 1, 64);
    if (tid >= 0) {
        printf("Test 1 (setup transfer): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (setup transfer): FAIL (tid=%d)\\n", tid);
    }
    dma_destroy(&dma);

    /* Test 2: Start transfer */
    dma_init(&dma, memory, 256);
    tid = dma_setup_transfer(&dma, 0, 1, 64);
    bool started = dma_start_transfer(&dma, tid);
    if (started && !dma_is_complete(&dma, tid)) {
        printf("Test 2 (start transfer): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (start transfer): FAIL\\n");
    }
    dma_destroy(&dma);

    /* Test 3: Transfer completes after advancing time */
    dma_init(&dma, memory, 256);
    tid = dma_setup_transfer(&dma, 0, 1, 64);
    dma_start_transfer(&dma, tid);
    dma_advance_time(&dma, 64);  /* Transfer all 64 bytes */
    if (dma_is_complete(&dma, tid)) {
        printf("Test 3 (transfer complete): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (transfer complete): FAIL\\n");
    }
    dma_destroy(&dma);

    /* Test 4: Get transferred data */
    dma_init(&dma, memory, 256);
    tid = dma_setup_transfer(&dma, 16, 1, 32);
    dma_start_transfer(&dma, tid);
    dma_advance_time(&dma, 32);
    uint32_t len = 0;
    uint8_t *data = dma_get_transferred_data(&dma, tid, &len);
    if (data && len == 32 && data[0] == 16 && data[15] == 31) {
        printf("Test 4 (transferred data): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (transferred data): FAIL (data=%p, len=%u)\\n", (void*)data, len);
    }
    dma_destroy(&dma);

    /* Test 5: Partial transfer */
    dma_init(&dma, memory, 256);
    tid = dma_setup_transfer(&dma, 0, 1, 100);
    dma_start_transfer(&dma, tid);
    dma_advance_time(&dma, 50);  /* Only half complete */
    if (!dma_is_complete(&dma, tid)) {
        printf("Test 5 (partial transfer): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (partial transfer): FAIL\\n");
    }
    dma_destroy(&dma);

    /* Test 6: Invalid transfer ID returns NULL */
    dma_init(&dma, memory, 256);
    uint8_t *invalid = dma_get_transferred_data(&dma, 999, &len);
    if (invalid == NULL) {
        printf("Test 6 (invalid ID): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (invalid ID): FAIL\\n");
    }
    dma_destroy(&dma);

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
