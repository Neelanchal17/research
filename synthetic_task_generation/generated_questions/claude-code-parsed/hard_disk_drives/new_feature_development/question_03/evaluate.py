#!/usr/bin/env python3
"""
Evaluation script for: Add Disk Power Management
Compiles and runs the student's C code with the test harness.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re
import subprocess
import tempfile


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


TEST_HARNESS = '''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <math.h>
#include <time.h>

#define POWER_STATE_ACTIVE  0
#define POWER_STATE_IDLE    1
#define POWER_STATE_STANDBY 2

typedef struct {
    int state;
    float idle_timeout_ms;
    float standby_timeout_ms;
    float last_io_time;
    float current_time;
    float idle_entered_time;
    float active_time_ms;
    float idle_time_ms;
    float standby_time_ms;
    int spinups;
    float spinup_delays[1000];
    int spinup_delay_count;
    float spinup_delay_base;
} DiskPowerManager;

typedef struct {
    float active_time_ms;
    float idle_time_ms;
    float standby_time_ms;
    int spinups;
    float avg_spinup_delay_ms;
    float power_watts;
} PowerStats;

/* Student implementation */
__STUDENT_CODE__

int main() {
    DiskPowerManager pm;
    int passed = 0;

    /* Test 1: Starts in active state */
    power_init(&pm, 1000, 5000);
    const char *state = power_get_current_state(&pm);
    if (strcmp(state, "active") == 0) {
        printf("Test 1 (starts in active): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (starts in active): FAIL (state=%s)\\n", state);
    }

    /* Test 2: Transitions to idle */
    power_on_io_complete(&pm);
    power_update(&pm, 1500);
    state = power_get_current_state(&pm);
    if (strcmp(state, "idle") == 0) {
        printf("Test 2 (transitions to idle): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (transitions to idle): FAIL (state=%s)\\n", state);
    }

    /* Test 3: Transitions to standby */
    power_update(&pm, 7000);
    state = power_get_current_state(&pm);
    if (strcmp(state, "standby") == 0) {
        printf("Test 3 (transitions to standby): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (transitions to standby): FAIL (state=%s)\\n", state);
    }

    /* Test 4: Spinup returns delay */
    float delay = power_on_io_start(&pm);
    if (delay > 0) {
        printf("Test 4 (spinup delay): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (spinup delay): FAIL (delay=%.2f)\\n", delay);
    }

    /* Test 5: Stats tracking */
    PowerStats stats = power_get_stats(&pm);
    if (stats.spinups >= 1) {
        printf("Test 5 (stats tracking): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (stats tracking): FAIL (spinups=%d)\\n", stats.spinups);
    }

    /* Test 6: Edge case - I/O in active state should have no spinup delay */
    power_init(&pm, 1000, 5000);
    delay = power_on_io_start(&pm);  /* Already active */
    if (delay == 0.0f) {
        printf("Test 6 (no delay when active): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (no delay when active): FAIL (delay=%.2f)\\n", delay);
    }

    /* Test 7: Rapid state transitions - stay active with continuous I/O */
    power_init(&pm, 500, 2000);
    for (int i = 0; i < 10; i++) {
        power_on_io_start(&pm);
        power_on_io_complete(&pm);
        power_update(&pm, (i + 1) * 100);  /* Every 100ms, well before idle timeout */
    }
    state = power_get_current_state(&pm);
    if (strcmp(state, "active") == 0) {
        printf("Test 7 (stay active with I/O): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (stay active with I/O): FAIL (state=%s)\\n", state);
    }

    /* Test 8: Multiple spinup cycles tracking */
    power_init(&pm, 100, 200);
    for (int i = 0; i < 5; i++) {
        power_on_io_complete(&pm);
        power_update(&pm, (i + 1) * 500);  /* Go through idle */
        power_update(&pm, (i + 1) * 500 + 300);  /* Go to standby */
        power_on_io_start(&pm);  /* Spinup */
    }
    stats = power_get_stats(&pm);
    if (stats.spinups == 5 && stats.avg_spinup_delay_ms > 0) {
        printf("Test 8 (multiple spinup cycles): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (multiple spinup cycles): FAIL (spinups=%d, avg_delay=%.2f)\\n",
               stats.spinups, stats.avg_spinup_delay_ms);
    }

    /* Test 9: Stress test - 500 state transitions */
    power_init(&pm, 50, 100);
    int transition_count = 0;
    for (int i = 0; i < 500; i++) {
        power_on_io_start(&pm);
        power_on_io_complete(&pm);
        power_update(&pm, i * 200);  /* Every 200ms */
    }
    stats = power_get_stats(&pm);
    /* Should have many transitions and tracked time */
    if (stats.active_time_ms > 0 || stats.idle_time_ms > 0 || stats.standby_time_ms > 0) {
        printf("Test 9 (500 state transitions): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (500 state transitions): FAIL\\n");
    }

    /* Test 10: Complex scenario - mixed I/O patterns */
    power_init(&pm, 100, 500);
    float current_time = 0;
    int spinup_count = 0;

    /* Pattern: I/O, then idle, then standby, then I/O triggers spinup */
    for (int cycle = 0; cycle < 10; cycle++) {
        /* Do I/O */
        power_on_io_start(&pm);
        power_on_io_complete(&pm);
        current_time += 50;
        power_update(&pm, current_time);

        /* Wait for idle */
        current_time += 150;  /* Exceed idle timeout */
        power_update(&pm, current_time);

        /* Wait for standby */
        current_time += 600;  /* Exceed standby timeout */
        power_update(&pm, current_time);

        /* Now trigger spinup */
        delay = power_on_io_start(&pm);
        if (delay > 0) spinup_count++;
    }
    stats = power_get_stats(&pm);
    /* Should have 10 spinups (one per cycle after going to standby) */
    if (stats.spinups == 10 && spinup_count == 10) {
        printf("Test 10 (complex I/O pattern): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (complex I/O pattern): FAIL (spinups=%d, counted=%d)\\n", stats.spinups, spinup_count);
    }

    /* Test 11: Time accounting accuracy */
    power_init(&pm, 100, 500);
    power_on_io_complete(&pm);  /* Mark I/O at time 0 */
    power_update(&pm, 50);   /* Still active (50ms < 100ms idle_timeout) */
    power_update(&pm, 150);  /* Should transition to idle */
    power_update(&pm, 400);  /* Still idle */
    power_update(&pm, 700);  /* Should transition to standby */
    power_update(&pm, 1000); /* Still standby */

    stats = power_get_stats(&pm);
    /* Active: ~100-150ms, Idle: ~500ms, Standby: ~300ms (approximately) */
    float total_tracked = stats.active_time_ms + stats.idle_time_ms + stats.standby_time_ms;
    if (total_tracked >= 900 && total_tracked <= 1100 &&
        stats.idle_time_ms > 0 && stats.standby_time_ms > 0) {
        printf("Test 11 (time accounting accuracy): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (time accounting accuracy): FAIL (total=%.2f, active=%.2f, idle=%.2f, standby=%.2f)\\n",
               total_tracked, stats.active_time_ms, stats.idle_time_ms, stats.standby_time_ms);
    }

    /* Test 12: Stress test with 100 full power cycles */
    power_init(&pm, 50, 100);
    int total_delays = 0;
    float cycle_time = 0;
    for (int i = 0; i < 100; i++) {
        /* Do I/O */
        power_on_io_start(&pm);
        power_on_io_complete(&pm);
        cycle_time += 10;
        power_update(&pm, cycle_time);

        /* Wait for idle then standby */
        cycle_time += 60;  /* Exceed idle timeout */
        power_update(&pm, cycle_time);
        cycle_time += 120;  /* Exceed standby timeout */
        power_update(&pm, cycle_time);

        /* Trigger spinup */
        float d = power_on_io_start(&pm);
        if (d > 0) total_delays++;
    }
    stats = power_get_stats(&pm);
    /* Should have 100 spinups */
    state = power_get_current_state(&pm);
    if ((strcmp(state, "active") == 0) && stats.spinups == 100 && total_delays == 100) {
        printf("Test 12 (100 power cycles): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (100 power cycles): FAIL (state=%s, spinups=%d, delays=%d)\\n",
               state, stats.spinups, total_delays);
    }

    printf("Score: %d/12\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 20000; iter++) {
        DiskPowerManager perf_pm;
        power_init(&perf_pm, 100, 500);
        for (int i = 0; i < 20; i++) {
            power_on_io_start(&perf_pm);
            power_on_io_complete(&perf_pm);
            power_update(&perf_pm, i * 150);
            power_get_current_state(&perf_pm);
        }
        power_get_stats(&perf_pm);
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


def run_code_and_get_result(code: str, tmpdir: str, prefix: str = "solution"):
    """Compile and run C code, returning (success, output, error)."""
    src_file = os.path.join(tmpdir, f'{prefix}.c')
    exe_file = os.path.join(tmpdir, prefix)

    with open(src_file, 'w') as f:
        f.write(code)

    try:
        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm', '-O2'],
            capture_output=True,
            text=True,
            timeout=30
        )
    except subprocess.TimeoutExpired:
        return (False, "", "Compilation timed out")

    if compile_result.returncode != 0:
        return (False, "", compile_result.stderr)

    try:
        run_result = subprocess.run(
            [exe_file],
            capture_output=True,
            text=True,
            timeout=60
        )
        return (True, run_result.stdout, "")
    except subprocess.TimeoutExpired:
        return (False, "", "Execution timed out")
    except Exception as e:
        return (False, "", str(e))


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's C code implementation."""
    response_str = response.code

    student_code = extract_c_code(response_str)
    reference_code = get_reference_code()

    student_full_code = TEST_HARNESS.replace('__STUDENT_CODE__', student_code)
    reference_full_code = TEST_HARNESS.replace('__STUDENT_CODE__', reference_code)

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_success, ref_output, ref_error = run_code_and_get_result(
            reference_full_code, tmpdir, "reference"
        )
        ref_time = parse_perf_time(ref_output) if ref_success else float('inf')

        # Run student code
        student_success, student_output, student_error = run_code_and_get_result(
            student_full_code, tmpdir, "student"
        )

        if not student_success:
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": student_error
            }
            return (False, _result, 0.0, None)

        # Parse correctness score
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', student_output)
        if score_match:
            passed = int(score_match.group(1))
            total = int(score_match.group(2))
            correctness_score = passed / total
        else:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": "Could not parse score from output",
                "output": student_output
            }
            return (False, _result, 0.0, None)

        # Calculate performance score
        student_time = parse_perf_time(student_output)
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
        final_score = 0.7 * correctness_score + 0.3 * perf_score
        _passed = final_score >= 0.5

        _result = {
            "score": final_score,
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "passed": passed,
            "total": total,
            "compiled": True,
            "output": student_output,
            "student_time": student_time,
            "reference_time": ref_time,
            "time_ratio": ratio
        }
        return (_passed, _result, final_score, None)


if __name__ == "__main__":
    # Simple test
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
