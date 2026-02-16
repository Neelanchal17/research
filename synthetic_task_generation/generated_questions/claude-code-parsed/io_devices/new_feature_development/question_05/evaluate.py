#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Basic Implementation Question 3: DMA Controller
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
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <time.h>
#include <errno.h>

#define DMA_DIR_MEM_TO_DEV 0
#define DMA_DIR_DEV_TO_MEM 1

#define DMA_STATE_IDLE     0
#define DMA_STATE_ACTIVE   1
#define DMA_STATE_COMPLETE 2
#define DMA_STATE_ERROR    3

struct dma_channel {
    uint32_t src_addr;
    uint32_t dst_addr;
    uint32_t length;
    uint32_t bytes_transferred;
    int direction;
    int state;
};

struct dma_controller {
    struct dma_channel *channels;
    int num_channels;
    uint8_t *memory;
    size_t memory_size;
};

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
    int passed = 0;
    uint8_t memory[1024];

    /* Test 1: Simple transfer */
    memset(memory, 0, sizeof(memory));
    memset(memory, 'X', 100);  /* Fill first 100 bytes with X */

    struct dma_controller dma;
    dma_init(&dma, 4, memory, sizeof(memory));

    if (dma_setup_transfer(&dma, 0, 0, 512, 100, DMA_DIR_MEM_TO_DEV) == 0) {
        dma_start_transfer(&dma, 0);
        /* Simulate transfer completion */
        while (!dma_is_complete(&dma, 0)) {
            /* In real system, would wait for interrupt */
            break;  /* For testing, assume immediate completion */
        }
        if (dma_get_bytes_transferred(&dma, 0) == 100) {
            printf("Test 1 (simple transfer): PASS\\n");
            passed++;
        } else {
            printf("Test 1 (simple transfer): FAIL\\n");
        }
    } else {
        printf("Test 1 (simple transfer): FAIL (setup failed)\\n");
    }

    /* Test 2: Invalid channel */
    if (dma_setup_transfer(&dma, 10, 0, 512, 100, DMA_DIR_MEM_TO_DEV) < 0) {
        printf("Test 2 (invalid channel): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (invalid channel): FAIL\\n");
    }

    /* Test 3: Invalid address (beyond memory) */
    if (dma_setup_transfer(&dma, 0, 2000, 512, 100, DMA_DIR_MEM_TO_DEV) < 0) {
        printf("Test 3 (invalid address): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (invalid address): FAIL\\n");
    }

    /* Test 4: Multiple channels */
    dma_setup_transfer(&dma, 0, 0, 100, 50, DMA_DIR_MEM_TO_DEV);
    dma_setup_transfer(&dma, 1, 200, 300, 75, DMA_DIR_MEM_TO_DEV);
    dma_start_transfer(&dma, 0);
    dma_start_transfer(&dma, 1);
    if (dma_get_bytes_transferred(&dma, 0) >= 0 &&
        dma_get_bytes_transferred(&dma, 1) >= 0) {
        printf("Test 4 (multiple channels): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (multiple channels): FAIL\\n");
    }

    /* Test 5: Abort transfer */
    dma_setup_transfer(&dma, 2, 0, 512, 100, DMA_DIR_MEM_TO_DEV);
    dma_start_transfer(&dma, 2);
    if (dma_abort_transfer(&dma, 2) == 0) {
        printf("Test 5 (abort transfer): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (abort transfer): FAIL\\n");
    }

    /* Test 6: Edge case - negative channel number */
    if (dma_setup_transfer(&dma, -1, 0, 512, 100, DMA_DIR_MEM_TO_DEV) < 0) {
        printf("Test 6 (negative channel): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (negative channel): FAIL\\n");
    }

    /* Test 7: Edge case - boundary channel (num_channels - 1) */
    if (dma_setup_transfer(&dma, 3, 0, 512, 100, DMA_DIR_MEM_TO_DEV) == 0) {
        printf("Test 7 (boundary channel): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (boundary channel): FAIL\\n");
    }

    /* Test 8: Edge case - zero-length transfer */
    if (dma_setup_transfer(&dma, 0, 0, 512, 0, DMA_DIR_MEM_TO_DEV) == 0) {
        dma_start_transfer(&dma, 0);
        if (dma_get_bytes_transferred(&dma, 0) == 0) {
            printf("Test 8 (zero-length transfer): PASS\\n");
            passed++;
        } else {
            printf("Test 8 (zero-length transfer): FAIL\\n");
        }
    } else {
        printf("Test 8 (zero-length transfer): PASS\\n");  /* Also OK if rejected */
        passed++;
    }

    /* Test 9: Stress test - 500 transfers across all channels */
    dma_destroy(&dma);
    dma_init(&dma, 4, memory, sizeof(memory));
    int transfer_success = 0;
    for (int i = 0; i < 500; i++) {
        int ch = i % 4;
        memset(memory, 0, sizeof(memory));
        memset(memory, 'A' + (i % 26), 64);
        if (dma_setup_transfer(&dma, ch, 0, 128, 64, DMA_DIR_MEM_TO_DEV) == 0) {
            dma_start_transfer(&dma, ch);
            if (dma_get_bytes_transferred(&dma, ch) == 64) {
                transfer_success++;
            }
        }
    }
    if (transfer_success == 500) {
        printf("Test 9 (500 transfers): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (500 transfers): FAIL (success=%d)\\n", transfer_success);
    }

    /* Test 10: Concurrent multi-channel - all 4 channels active */
    dma_destroy(&dma);
    dma_init(&dma, 4, memory, sizeof(memory));
    memset(memory, 0, sizeof(memory));
    /* Setup all channels with different data */
    for (int ch = 0; ch < 4; ch++) {
        memset(memory + ch * 100, 'A' + ch, 50);
        dma_setup_transfer(&dma, ch, ch * 100, 512 + ch * 100, 50, DMA_DIR_MEM_TO_DEV);
    }
    /* Start all transfers */
    for (int ch = 0; ch < 4; ch++) {
        dma_start_transfer(&dma, ch);
    }
    /* Verify all completed */
    int all_complete = 1;
    for (int ch = 0; ch < 4; ch++) {
        if (dma_get_bytes_transferred(&dma, ch) != 50) all_complete = 0;
    }
    if (all_complete) {
        printf("Test 10 (4 concurrent channels): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (4 concurrent channels): FAIL\\n");
    }

    /* Test 11: Abort during transfer stress - 1000 abort cycles */
    dma_destroy(&dma);
    dma_init(&dma, 4, memory, sizeof(memory));
    int abort_success = 0;
    for (int i = 0; i < 1000; i++) {
        int ch = i % 4;
        dma_setup_transfer(&dma, ch, 0, 512, 100, DMA_DIR_MEM_TO_DEV);
        dma_start_transfer(&dma, ch);
        if (dma_abort_transfer(&dma, ch) == 0) {
            abort_success++;
        }
    }
    if (abort_success == 1000) {
        printf("Test 11 (1000 aborts): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (1000 aborts): FAIL (success=%d)\\n", abort_success);
    }

    /* Test 12: Data integrity - verify actual memory copy */
    dma_destroy(&dma);
    dma_init(&dma, 4, memory, sizeof(memory));
    memset(memory, 0, sizeof(memory));
    char pattern[] = "DMA_INTEGRITY_TEST_PATTERN";
    memcpy(memory, pattern, strlen(pattern));
    dma_setup_transfer(&dma, 0, 0, 512, strlen(pattern), DMA_DIR_MEM_TO_DEV);
    dma_start_transfer(&dma, 0);
    if (memcmp(memory + 512, pattern, strlen(pattern)) == 0) {
        printf("Test 12 (data integrity): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (data integrity): FAIL\\n");
    }

    dma_destroy(&dma);

    printf("Score: %d/12\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 10000; perf_i++) {
        dma_init(&dma, 4, memory, sizeof(memory));
        for (int ch = 0; ch < 4; ch++) {
            memset(memory + ch * 100, 'A' + ch, 50);
            dma_setup_transfer(&dma, ch, ch * 100, 512 + ch * 100, 50, DMA_DIR_MEM_TO_DEV);
            dma_start_transfer(&dma, ch);
            dma_is_complete(&dma, ch);
            dma_get_bytes_transferred(&dma, ch);
        }
        dma_abort_transfer(&dma, 0);
        dma_destroy(&dma);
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
