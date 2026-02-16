#!/usr/bin/env python3
"""
Evaluation script for: Disk Workload Analyzer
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

#define PATTERN_SEQUENTIAL 0
#define PATTERN_RANDOM 1
#define PATTERN_STRIDED 2
#define PATTERN_MIXED 3
#define MAX_HISTORY 1024
#define MAX_TRACKS 10000

typedef struct {
    int track;
    bool is_read;
    int size_bytes;
} IORecord;

typedef struct {
    int track;
    int access_count;
} HotTrack;

typedef struct {
    IORecord history[MAX_HISTORY];
    int history_count;
    int track_counts[MAX_TRACKS];
    int read_count;
    int write_count;
    int last_track;
    int sequential_count;
    int total_seeks;
    int window_size;
} DiskWorkloadAnalyzer;

/* Simple PRNG for deterministic random pattern */
static unsigned int test_seed = 42;
static int test_rand(int max) {
    test_seed = test_seed * 1103515245 + 12345;
    return (test_seed / 65536) % max;
}

__STUDENT_CODE__

int main() {
    DiskWorkloadAnalyzer analyzer;
    int passed = 0;

    /* Test 1: Detect sequential */
    analyzer_init(&analyzer, 1000);
    for (int i = 0; i < 100; i++) {
        analyzer_record_io(&analyzer, i, true, 4096);
    }
    if (analyzer_get_pattern(&analyzer) == PATTERN_SEQUENTIAL) {
        printf("Test 1 (detect sequential): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (detect sequential): FAIL (got %d)\\n", analyzer_get_pattern(&analyzer));
    }

    /* Test 2: Detect random */
    analyzer_init(&analyzer, 1000);
    test_seed = 42;
    for (int i = 0; i < 100; i++) {
        analyzer_record_io(&analyzer, test_rand(10000), true, 4096);
    }
    if (analyzer_get_pattern(&analyzer) == PATTERN_RANDOM) {
        printf("Test 2 (detect random): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (detect random): FAIL (got %d)\\n", analyzer_get_pattern(&analyzer));
    }

    /* Test 3: Read/write ratio */
    analyzer_init(&analyzer, 1000);
    for (int i = 0; i < 80; i++) {
        analyzer_record_io(&analyzer, i, true, 4096);  /* 80 reads */
    }
    for (int i = 0; i < 20; i++) {
        analyzer_record_io(&analyzer, i, false, 4096);  /* 20 writes */
    }
    float ratio = analyzer_get_read_write_ratio(&analyzer);
    if (fabs(ratio - 0.8f) < 0.1f) {
        printf("Test 3 (read/write ratio): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (read/write ratio): FAIL (got %.2f)\\n", ratio);
    }

    /* Test 4: Hot tracks */
    analyzer_init(&analyzer, 1000);
    for (int j = 0; j < 50; j++) {
        analyzer_record_io(&analyzer, 100, true, 4096);  /* Hot track */
    }
    for (int i = 0; i < 50; i++) {
        analyzer_record_io(&analyzer, i, true, 4096);  /* Spread */
    }
    HotTrack hot[1];
    analyzer_get_hot_tracks(&analyzer, hot, 1);
    if (hot[0].track == 100) {
        printf("Test 4 (hot tracks): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (hot tracks): FAIL (got track %d)\\n", hot[0].track);
    }

    /* Test 5: Edge case - empty analyzer */
    analyzer_init(&analyzer, 1000);
    float empty_ratio = analyzer_get_read_write_ratio(&analyzer);
    int pattern = analyzer_get_pattern(&analyzer);
    if (pattern == PATTERN_MIXED && empty_ratio >= 0.0f) {
        printf("Test 5 (empty analyzer): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (empty analyzer): FAIL (pattern=%d, ratio=%.2f)\\n", pattern, empty_ratio);
    }

    /* Test 6: All writes (ratio = 0.0) */
    analyzer_init(&analyzer, 1000);
    for (int i = 0; i < 50; i++) {
        analyzer_record_io(&analyzer, i, false, 4096);  /* All writes */
    }
    ratio = analyzer_get_read_write_ratio(&analyzer);
    if (fabs(ratio) < 0.01f) {  /* Should be 0.0 */
        printf("Test 6 (all writes ratio): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (all writes ratio): FAIL (got %.2f)\\n", ratio);
    }

    /* Test 7: Large workload multiple hot tracks */
    analyzer_init(&analyzer, 1000);
    for (int j = 0; j < 100; j++) analyzer_record_io(&analyzer, 500, true, 4096);  /* Hottest */
    for (int j = 0; j < 60; j++) analyzer_record_io(&analyzer, 200, true, 4096);   /* Second */
    for (int j = 0; j < 30; j++) analyzer_record_io(&analyzer, 800, true, 4096);   /* Third */
    for (int i = 0; i < 50; i++) analyzer_record_io(&analyzer, i % MAX_TRACKS, true, 4096);  /* Spread */
    HotTrack hot3[3];
    int found = analyzer_get_hot_tracks(&analyzer, hot3, 3);
    if (found >= 3 && hot3[0].track == 500 && hot3[0].access_count == 100) {
        printf("Test 7 (multiple hot tracks): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (multiple hot tracks): FAIL (found=%d, track0=%d, count0=%d)\\n",
               found, hot3[0].track, hot3[0].access_count);
    }

    /* Test 8: Stress test - 1000 I/O operations */
    analyzer_init(&analyzer, 1000);
    for (int i = 0; i < 1000; i++) {
        analyzer_record_io(&analyzer, i % MAX_TRACKS, i % 2 == 0, (i % 16 + 1) * 512);
    }
    ratio = analyzer_get_read_write_ratio(&analyzer);
    /* 500 reads, 500 writes = 0.5 ratio */
    if (fabs(ratio - 0.5f) < 0.05f) {
        printf("Test 8 (1000 I/Os stress): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (1000 I/Os stress): FAIL (ratio=%.2f)\\n", ratio);
    }

    /* Test 9: Hot track detection with 500 unique tracks */
    analyzer_init(&analyzer, 1000);
    /* Create a clear hotspot */
    for (int i = 0; i < 500; i++) {
        analyzer_record_io(&analyzer, i % 100 * 10, true, 4096);  /* 100 tracks, 5 accesses each */
    }
    /* Track 0 should have most accesses */
    analyzer_record_io(&analyzer, 0, true, 4096);  /* Extra access to track 0 */
    HotTrack top[5];
    found = analyzer_get_hot_tracks(&analyzer, top, 5);
    if (found >= 5 && top[0].track == 0 && top[0].access_count >= 5) {
        printf("Test 9 (500 I/Os hot tracks): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (500 I/Os hot tracks): FAIL (found=%d, track=%d, count=%d)\\n",
               found, top[0].track, top[0].access_count);
    }

    /* Test 10: Sequential pattern detection with 200 consecutive tracks */
    analyzer_init(&analyzer, 1000);
    for (int i = 0; i < 200; i++) {
        analyzer_record_io(&analyzer, i, true, 4096);  /* Strictly sequential */
    }
    if (analyzer_get_pattern(&analyzer) == PATTERN_SEQUENTIAL) {
        printf("Test 10 (200 sequential): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (200 sequential): FAIL (pattern=%d)\\n", analyzer_get_pattern(&analyzer));
    }

    /* Test 11: Mixed pattern recognition */
    analyzer_init(&analyzer, 500);
    /* Mix of sequential and random */
    for (int i = 0; i < 100; i++) {
        analyzer_record_io(&analyzer, i, true, 4096);  /* Sequential */
    }
    for (int i = 0; i < 100; i++) {
        analyzer_record_io(&analyzer, test_rand(MAX_TRACKS), true, 4096);  /* Random */
    }
    pattern = analyzer_get_pattern(&analyzer);
    /* Should detect mixed, random, or strided pattern (sequential part may influence strided detection) */
    if (pattern == PATTERN_MIXED || pattern == PATTERN_RANDOM || pattern == PATTERN_STRIDED) {
        printf("Test 11 (mixed workload pattern): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (mixed workload pattern): FAIL (pattern=%d)\\n", pattern);
    }

    printf("Score: %d/11\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 10000; iter++) {
        DiskWorkloadAnalyzer perf_analyzer;
        HotTrack perf_hot[5];
        analyzer_init(&perf_analyzer, 500);
        for (int i = 0; i < 100; i++) {
            analyzer_record_io(&perf_analyzer, i % MAX_TRACKS, i % 2 == 0, 4096);
        }
        analyzer_get_pattern(&perf_analyzer);
        analyzer_get_read_write_ratio(&perf_analyzer);
        analyzer_get_hot_tracks(&perf_analyzer, perf_hot, 5);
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
