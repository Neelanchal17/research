#!/usr/bin/env python3
"""
Evaluation script for: Disk Head Position Tracker
Compiles and runs the student's C code with the test harness.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import subprocess
import tempfile
import re

from output_structure import Response_structure



TEST_HARNESS = '''
#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>
#include <math.h>

#define MAX_SEEKS 1000
#define NUM_BUCKETS 10

typedef struct {
    int current_position;
    int max_track;
    int seek_distances[MAX_SEEKS];
    int seek_count;
    int total_seek_distance;
} DiskHeadTracker;

// === __STUDENT_CODE__ ===

int main(void) {
    int passed = 0;
    int total = 5;

    DiskHeadTracker tracker;
    tracker_init(&tracker, 0, 999);

    // Perform seeks
    tracker_seek_to(&tracker, 100);
    tracker_seek_to(&tracker, 500);
    tracker_seek_to(&tracker, 300);
    tracker_seek_to(&tracker, 800);

    // Test current position
    if (tracker_get_current_position(&tracker) == 800) {
        printf("Test 1 (Current position): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (Current position): FAIL (got=%d, expected=800)\\n", tracker_get_current_position(&tracker));
    }

    // Test total seek distance (100 + 400 + 200 + 500 = 1200)
    if (tracker_get_total_seek_distance(&tracker) == 1200) {
        printf("Test 2 (Total seek distance): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (Total seek distance): FAIL (got=%d, expected=1200)\\n", tracker_get_total_seek_distance(&tracker));
    }

    // Test seek count
    if (tracker_get_seek_count(&tracker) == 4) {
        printf("Test 3 (Seek count): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (Seek count): FAIL (got=%d, expected=4)\\n", tracker_get_seek_count(&tracker));
    }

    // Test average seek (1200 / 4 = 300)
    if (fabs(tracker_get_average_seek_distance(&tracker) - 300) < 1) {
        printf("Test 4 (Average seek distance): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (Average seek distance): FAIL (got=%.1f, expected=300)\\n", tracker_get_average_seek_distance(&tracker));
    }

    // Test histogram exists
    int buckets[NUM_BUCKETS];
    tracker_get_seek_histogram(&tracker, buckets, NUM_BUCKETS);
    int total_in_buckets = 0;
    for (int i = 0; i < NUM_BUCKETS; i++) {
        total_in_buckets += buckets[i];
    }
    if (total_in_buckets > 0) {
        printf("Test 5 (Histogram exists): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (Histogram exists): FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return (passed == total) ? 0 : 1;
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
    """Evaluate the LLM response and return (passed, details, score, None)."""
    # Extract code from response
    response_text = response.code

    # Call the original evaluate logic
    result = _evaluate_impl(response_text)
    score = result.get("score", 0.0)
    passed = score >= 0.5
    return (passed, result, score, None)


def _evaluate_impl(response: str) -> dict:
    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response)
    # Replace the placeholder with student code
    full_code = TEST_HARNESS.replace('// === __STUDENT_CODE__ ===', student_code)

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm'],
            capture_output=True, text=True, timeout=30
        )

        if compile_result.returncode != 0:
            return {"score": 0.0, "compiled": False, "error": compile_result.stderr}

        try:
            run_result = subprocess.run(
                [exe_file], capture_output=True, text=True, timeout=30
            )
            output = run_result.stdout
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                return {"score": passed / total, "passed": passed, "total": total, "compiled": True, "output": output}
            return {"score": 0.0, "compiled": True, "error": "Could not parse score", "output": output}
        except subprocess.TimeoutExpired:
            return {"score": 0.0, "compiled": True, "error": "Execution timed out"}
        except Exception as e:
            return {"score": 0.0, "compiled": True, "error": str(e)}



if __name__ == "__main__":
    # Test with a sample response
    pass
