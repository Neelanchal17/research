#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Basic Implementation Question 2: Interrupt Handler Registration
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

#define MAX_IRQ_LINES 16

typedef void (*irq_handler_t)(int irq, void *data);

struct interrupt_controller {
    irq_handler_t handlers[MAX_IRQ_LINES];
    void *handler_data[MAX_IRQ_LINES];
    bool enabled[MAX_IRQ_LINES];
    int num_irq_lines;
};

static int handler_a_calls = 0;
static int handler_b_calls = 0;

void handler_a(int irq, void *data) {
    handler_a_calls++;
}

void handler_b(int irq, void *data) {
    handler_b_calls++;
}

/* Student's implementation */
'''

TEST_HARNESS = '''
int main() {
struct interrupt_controller ic;
    int passed = 0;

    /* Initialize */
    ic_init(&ic, 16);
    handler_a_calls = 0;
    handler_b_calls = 0;

    /* Test 1: Register handler */
    if (ic_register_handler(&ic, 0, handler_a, NULL) == 0) {
        printf("Test 1 (register handler): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (register handler): FAIL\\n");
    }

    /* Test 2: Double registration should fail */
    if (ic_register_handler(&ic, 0, handler_b, NULL) == -1) {
        printf("Test 2 (double register): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (double register): FAIL\\n");
    }

    /* Test 3: Invalid IRQ should fail */
    if (ic_register_handler(&ic, 20, handler_a, NULL) == -1) {
        printf("Test 3 (invalid IRQ): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (invalid IRQ): FAIL\\n");
    }

    /* Test 4: Handle interrupt calls handler */
    handler_a_calls = 0;
    if (ic_handle_interrupt(&ic, 0) == 0 && handler_a_calls == 1) {
        printf("Test 4 (handle interrupt): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (handle interrupt): FAIL\\n");
    }

    /* Test 5: No handler returns error */
    if (ic_handle_interrupt(&ic, 1) == -1) {
        printf("Test 5 (no handler): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (no handler): FAIL\\n");
    }

    /* Test 6: Disable IRQ prevents handling */
    ic_disable_irq(&ic, 0);
    handler_a_calls = 0;
    if (ic_handle_interrupt(&ic, 0) == -1 && handler_a_calls == 0) {
        printf("Test 6 (disable IRQ): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (disable IRQ): FAIL\\n");
    }

    /* Test 7: Re-enable IRQ allows handling */
    ic_enable_irq(&ic, 0);
    handler_a_calls = 0;
    if (ic_handle_interrupt(&ic, 0) == 0 && handler_a_calls == 1) {
        printf("Test 7 (re-enable IRQ): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (re-enable IRQ): FAIL\\n");
    }

    /* Test 8: Unregister handler */
    if (ic_unregister_handler(&ic, 0) == 0) {
        printf("Test 8 (unregister): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (unregister): FAIL\\n");
    }

    /* Test 9: Handle after unregister fails */
    if (ic_handle_interrupt(&ic, 0) == -1) {
        printf("Test 9 (handle after unregister): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (handle after unregister): FAIL\\n");
    }

    /* Test 10: Edge case - negative IRQ number */
    if (ic_register_handler(&ic, -1, handler_a, NULL) == -1) {
        printf("Test 10 (negative IRQ): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (negative IRQ): FAIL\\n");
    }

    /* Test 11: Edge case - boundary IRQ (num_irq_lines - 1) */
    if (ic_register_handler(&ic, 15, handler_b, NULL) == 0) {
        printf("Test 11 (boundary IRQ 15): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (boundary IRQ 15): FAIL\\n");
    }

    /* Test 12: Edge case - unregister non-existent handler */
    if (ic_unregister_handler(&ic, 5) == -1) {
        printf("Test 12 (unregister non-existent): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (unregister non-existent): FAIL\\n");
    }

    /* Test 13: Stress test - register/unregister 500 times */
    ic_init(&ic, 16);
    int reg_success = 0, unreg_success = 0;
    for (int i = 0; i < 500; i++) {
        int irq = i % 16;
        /* Alternate between register and unregister */
        if ((i / 16) % 2 == 0) {
            if (ic_register_handler(&ic, irq, handler_a, NULL) == 0) reg_success++;
        } else {
            if (ic_unregister_handler(&ic, irq) == 0) unreg_success++;
        }
    }
    if (reg_success > 0 && unreg_success > 0) {
        printf("Test 13 (stress reg/unreg): PASS\\n");
        passed++;
    } else {
        printf("Test 13 (stress reg/unreg): FAIL (reg=%d, unreg=%d)\\n",
               reg_success, unreg_success);
    }

    /* Test 14: All IRQ lines handling - 1000 interrupts */
    ic_init(&ic, 16);
    for (int i = 0; i < 16; i++) {
        ic_register_handler(&ic, i, handler_a, NULL);
    }
    handler_a_calls = 0;
    for (int i = 0; i < 1000; i++) {
        ic_handle_interrupt(&ic, i % 16);
    }
    if (handler_a_calls == 1000) {
        printf("Test 14 (1000 interrupts): PASS\\n");
        passed++;
    } else {
        printf("Test 14 (1000 interrupts): FAIL (calls=%d)\\n", handler_a_calls);
    }

    /* Test 15: Enable/disable rapid toggling correctness */
    ic_init(&ic, 16);
    ic_register_handler(&ic, 0, handler_a, NULL);
    handler_a_calls = 0;
    int expected_calls = 0;
    for (int i = 0; i < 200; i++) {
        if (i % 4 < 2) {
            ic_enable_irq(&ic, 0);
            if (ic_handle_interrupt(&ic, 0) == 0) expected_calls++;
        } else {
            ic_disable_irq(&ic, 0);
            ic_handle_interrupt(&ic, 0);  /* Should not increment */
        }
    }
    if (handler_a_calls == expected_calls) {
        printf("Test 15 (enable/disable toggle): PASS\\n");
        passed++;
    } else {
        printf("Test 15 (enable/disable toggle): FAIL (calls=%d, expected=%d)\\n",
               handler_a_calls, expected_calls);
    }

    /* Test 16: Multiple handlers - verify isolation */
    ic_init(&ic, 16);
    ic_register_handler(&ic, 0, handler_a, NULL);
    ic_register_handler(&ic, 1, handler_b, NULL);
    handler_a_calls = 0;
    handler_b_calls = 0;
    for (int i = 0; i < 500; i++) {
        ic_handle_interrupt(&ic, 0);
    }
    for (int i = 0; i < 300; i++) {
        ic_handle_interrupt(&ic, 1);
    }
    if (handler_a_calls == 500 && handler_b_calls == 300) {
        printf("Test 16 (handler isolation): PASS\\n");
        passed++;
    } else {
        printf("Test 16 (handler isolation): FAIL (a=%d, b=%d)\\n",
               handler_a_calls, handler_b_calls);
    }

    printf("Score: %d/16\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int perf_i = 0; perf_i < 10000; perf_i++) {
        ic_init(&ic, 16);
        for (int j = 0; j < 16; j++) {
            ic_register_handler(&ic, j, handler_a, NULL);
        }
        for (int j = 0; j < 16; j++) {
            ic_handle_interrupt(&ic, j);
        }
        for (int j = 0; j < 16; j++) {
            ic_disable_irq(&ic, j);
            ic_enable_irq(&ic, j);
        }
        for (int j = 0; j < 16; j++) {
            ic_unregister_handler(&ic, j);
        }
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed == 16 ? 0 : 1;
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
