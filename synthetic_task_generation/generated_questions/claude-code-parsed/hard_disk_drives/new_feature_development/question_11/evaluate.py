#!/usr/bin/env python3
"""
Evaluation script for: Disk Queue Visualization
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
#include <time.h>

#define MAX_PENDING 128
#define MAX_HISTORY 256
#define VIZ_WIDTH 80

typedef struct {
    int request_id;
    int track;
    bool active;
} PendingRequest;

typedef struct {
    int num_tracks;
    int head_position;
    int seek_direction;
    PendingRequest pending[MAX_PENDING];
    int track_access_counts[10000];
    int queue_depth_history[MAX_HISTORY];
    int history_count;
} DiskQueueVisualizer;

__STUDENT_CODE__

int main() {
    DiskQueueVisualizer viz;
    int passed = 0;
    char buffer[4096];

    /* Test 1: Text render */
    viz_init(&viz, 10000);
    viz_update_head_position(&viz, 500);
    viz_add_pending_request(&viz, 0, 200);
    viz_add_pending_request(&viz, 1, 800);
    int len = viz_render_text(&viz, buffer, sizeof(buffer));
    if (len > 0) {
        printf("Test 1 (text render): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (text render): FAIL\\n");
    }

    /* Test 2: Shows head position */
    if (strstr(buffer, "500") != NULL || strchr(buffer, '|') != NULL) {
        printf("Test 2 (head position): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (head position): FAIL\\n");
    }

    /* Test 3: Heatmap */
    len = viz_render_heatmap(&viz, buffer, sizeof(buffer), 10);
    if (len > 0) {
        printf("Test 3 (heatmap): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (heatmap): FAIL\\n");
    }

    /* Test 4: Queue depth history */
    int history[MAX_HISTORY];
    int count = viz_get_queue_depth_history(&viz, history, MAX_HISTORY);
    if (count >= 0) {
        printf("Test 4 (history): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (history): FAIL\\n");
    }

    /* Test 5: Edge case - empty queue visualization */
    viz_init(&viz, 10000);
    viz_update_head_position(&viz, 0);
    len = viz_render_text(&viz, buffer, sizeof(buffer));
    if (len > 0 && strstr(buffer, "Pending") != NULL) {
        printf("Test 5 (empty queue viz): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (empty queue viz): FAIL\\n");
    }

    /* Test 6: Remove pending request */
    viz_init(&viz, 10000);
    viz_add_pending_request(&viz, 0, 100);
    viz_add_pending_request(&viz, 1, 200);
    viz_remove_pending_request(&viz, 0);
    count = viz_get_queue_depth_history(&viz, history, MAX_HISTORY);
    /* Should have recorded depth when adding/removing */
    if (count >= 2) {
        printf("Test 6 (remove request): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (remove request): FAIL (count=%d)\\n", count);
    }

    /* Test 7: Large workload - many pending requests */
    viz_init(&viz, 10000);
    for (int i = 0; i < 50; i++) {
        viz_add_pending_request(&viz, i, i * 100);
    }
    viz_update_head_position(&viz, 2500);
    len = viz_render_text(&viz, buffer, sizeof(buffer));
    if (len > 0 && strstr(buffer, "*") != NULL) {
        printf("Test 7 (many requests): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (many requests): FAIL\\n");
    }

    /* Test 8: Stress test - 100 add/remove cycles */
    viz_init(&viz, 10000);
    for (int i = 0; i < 100; i++) {
        viz_add_pending_request(&viz, i, i * 50);
        viz_update_head_position(&viz, i * 50);
    }
    for (int i = 0; i < 50; i++) {
        viz_remove_pending_request(&viz, i);
    }
    count = viz_get_queue_depth_history(&viz, history, MAX_HISTORY);
    /* Should have tracked many depth changes */
    if (count >= 100) {
        printf("Test 8 (100 add/remove cycles): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (100 add/remove cycles): FAIL (history_count=%d)\\n", count);
    }

    /* Test 9: Heatmap with 500 track accesses */
    viz_init(&viz, 10000);
    for (int i = 0; i < 500; i++) {
        int track = (i * 17) % 10000;  /* Spread access pattern */
        viz_add_pending_request(&viz, i % MAX_PENDING, track);
        if (i % 2 == 0) {
            viz_remove_pending_request(&viz, i % MAX_PENDING);
        }
    }
    char heatmap_buffer[4096];
    len = viz_render_heatmap(&viz, heatmap_buffer, sizeof(heatmap_buffer), 20);
    /* Heatmap should have content */
    if (len > 200 && strstr(heatmap_buffer, "Heatmap") != NULL) {
        printf("Test 9 (500 accesses heatmap): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (500 accesses heatmap): FAIL (len=%d)\\n", len);
    }

    /* Test 10: Text render with boundary positions */
    viz_init(&viz, 10000);
    viz_add_pending_request(&viz, 0, 0);       /* Track 0 */
    viz_add_pending_request(&viz, 1, 9999);    /* Track 9999 */
    viz_add_pending_request(&viz, 2, 5000);    /* Middle */
    viz_update_head_position(&viz, 5000);
    len = viz_render_text(&viz, buffer, sizeof(buffer));
    if (len > 0 && strstr(buffer, "5000") != NULL) {
        printf("Test 10 (boundary positions): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (boundary positions): FAIL\\n");
    }

    /* Test 11: Queue depth history accuracy */
    viz_init(&viz, 10000);
    /* Add 10 requests */
    for (int i = 0; i < 10; i++) {
        viz_add_pending_request(&viz, i, i * 100);
    }
    count = viz_get_queue_depth_history(&viz, history, MAX_HISTORY);
    /* History should show depth increasing from 1 to 10 */
    bool depth_increasing = true;
    for (int i = 1; i < count && i < 10; i++) {
        if (history[i] < history[i-1]) {
            depth_increasing = false;
            break;
        }
    }
    if (count >= 10 && depth_increasing && history[count-1] == 10) {
        printf("Test 11 (depth history accuracy): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (depth history accuracy): FAIL (count=%d, last=%d)\\n",
               count, count > 0 ? history[count-1] : -1);
    }

    printf("Score: %d/11\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 10000; iter++) {
        DiskQueueVisualizer perf_viz;
        char perf_buffer[2048];
        int perf_history[MAX_HISTORY];
        viz_init(&perf_viz, 10000);
        for (int i = 0; i < 50; i++) {
            viz_add_pending_request(&perf_viz, i % MAX_PENDING, i * 100);
            viz_update_head_position(&perf_viz, i * 50);
        }
        for (int i = 0; i < 25; i++) {
            viz_remove_pending_request(&perf_viz, i);
        }
        viz_render_text(&perf_viz, perf_buffer, sizeof(perf_buffer));
        viz_get_queue_depth_history(&perf_viz, perf_history, MAX_HISTORY);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return passed == 11 ? 0 : 1;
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
