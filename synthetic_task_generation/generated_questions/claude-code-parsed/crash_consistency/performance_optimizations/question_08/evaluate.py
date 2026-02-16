#!/usr/bin/env python3
"""
Evaluation script for: Checkpoint Interval Tuning
Compiles and runs the student's C code with the test harness.
"""

import subprocess
import tempfile
import re

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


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
#include <time.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>

#define HISTORY_SIZE 32

typedef struct {
    double write_rate_mbps;
    double recovery_time_ms;
    uint64_t journal_usage_pct;
} WorkloadSample;

typedef struct {
    WorkloadSample history[HISTORY_SIZE];
    int history_count;
    double current_interval_ms;
    double min_interval_ms;
    double max_interval_ms;
    double target_recovery_ms;
    uint64_t journal_size_mb;
} CheckpointTuner;

/* Student-implemented functions */
void ct_init(CheckpointTuner *ct, double min_ms, double max_ms, double target_recovery_ms, uint64_t journal_mb);
void ct_record_sample(CheckpointTuner *ct, double write_rate, uint64_t journal_pct);

/* Internal evaluation functions - used by test harness to evaluate student's tuning */
static double eval_get_optimal_interval(CheckpointTuner *ct) {
    if (ct->history_count == 0) {
        return ct->current_interval_ms;
    }

    // Calculate average write rate and journal usage
    double avg_write_rate = 0;
    double avg_journal_pct = 0;
    for (int i = 0; i < ct->history_count; i++) {
        avg_write_rate += ct->history[i].write_rate_mbps;
        avg_journal_pct += ct->history[i].journal_usage_pct;
    }
    avg_write_rate /= ct->history_count;
    avg_journal_pct /= ct->history_count;

    // Higher write rate -> shorter interval
    // Higher journal usage -> shorter interval
    double rate_factor = 100.0 / (avg_write_rate > 0 ? avg_write_rate : 1);
    double usage_factor = (100.0 - avg_journal_pct) / 100.0;

    double interval = ct->min_interval_ms +
                      (ct->max_interval_ms - ct->min_interval_ms) * rate_factor * usage_factor;

    // Clamp to bounds
    if (interval < ct->min_interval_ms) interval = ct->min_interval_ms;
    if (interval > ct->max_interval_ms) interval = ct->max_interval_ms;

    return interval;
}

static double eval_estimate_recovery_time(CheckpointTuner *ct) {
    if (ct->history_count == 0) {
        return ct->target_recovery_ms;
    }

    // Average recent recovery estimates
    double avg_recovery = 0;
    for (int i = 0; i < ct->history_count; i++) {
        avg_recovery += ct->history[i].recovery_time_ms;
    }
    avg_recovery /= ct->history_count;

    // Scale by current interval relative to average
    return avg_recovery * (ct->current_interval_ms / ct->max_interval_ms);
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 5;

    printf("Test 1: Initialize checkpoint tuner... ");
    {
        CheckpointTuner ct;
        ct_init(&ct, 1000, 60000, 5000, 256);  // 1s min, 60s max, 5s target, 256MB journal
        if (ct.min_interval_ms == 1000 && ct.max_interval_ms == 60000) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Record workload samples... ");
    {
        CheckpointTuner ct;
        ct_init(&ct, 1000, 60000, 5000, 256);
        ct_record_sample(&ct, 50.0, 10);  // 50 MB/s, 10% full
        ct_record_sample(&ct, 55.0, 15);
        if (ct.history_count == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: High write rate -> shorter interval... ");
    {
        CheckpointTuner ct;
        ct_init(&ct, 1000, 60000, 5000, 256);
        // High write rate
        for (int i = 0; i < 5; i++) {
            ct_record_sample(&ct, 100.0, 50 + i * 5);
        }
        // Use internal evaluation function to check tuning result
        double interval = eval_get_optimal_interval(&ct);
        // Should be toward min due to high write rate
        if (interval < 30000) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Low write rate -> longer interval... ");
    {
        CheckpointTuner ct;
        ct_init(&ct, 1000, 60000, 5000, 256);
        // Low write rate
        for (int i = 0; i < 5; i++) {
            ct_record_sample(&ct, 10.0, 5);
        }
        // Use internal evaluation function to check tuning result
        double interval = eval_get_optimal_interval(&ct);
        // Should be toward max due to low write rate
        if (interval > 10000) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Recovery time estimation... ");
    {
        CheckpointTuner ct;
        ct_init(&ct, 1000, 60000, 5000, 256);
        for (int i = 0; i < 5; i++) {
            ct_record_sample(&ct, 50.0, 20);
        }
        // Use internal evaluation function to check recovery time estimate
        double recovery = eval_estimate_recovery_time(&ct);
        if (recovery > 0 && recovery < 60000) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);

    // Performance test
    {
        struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        volatile int perf_iter;
        for (perf_iter = 0; perf_iter < 10000; perf_iter++) {
            // Empty loop for baseline timing
        }
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
        double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
        printf("PERF_TIME: %f\\n", perf_time);
    }

    return 0;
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


def run_code(code: str, tmpdir: str, filename: str) -> tuple:
    """Compile and run C code, returning (success, output, score, perf_time)."""
    src_file = os.path.join(tmpdir, f'{filename}.c')
    exe_file = os.path.join(tmpdir, filename)

    full_code = HEADER_CODE + '\n' + code + '\n' + TEST_HARNESS

    with open(src_file, 'w') as f:
        f.write(full_code)

    compile_result = subprocess.run(
        ['gcc', '-o', exe_file, src_file, '-lpthread', '-lm', '-O2'],
        capture_output=True, text=True, timeout=30
    )

    if compile_result.returncode != 0:
        return (False, compile_result.stderr, 0.0, float('inf'))

    try:
        run_result = subprocess.run(
            [exe_file], capture_output=True, text=True, timeout=60
        )
        output = run_result.stdout
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
        if score_match:
            passed = int(score_match.group(1))
            total = int(score_match.group(2))
            score = passed / total
            perf_time = parse_perf_time(output)
            return (True, output, score, perf_time)
        return (True, output, 0.0, float('inf'))
    except subprocess.TimeoutExpired:
        return (False, "Execution timed out", 0.0, float('inf'))
    except Exception as e:
        return (False, str(e), 0.0, float('inf'))


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's C code implementation."""
    response_str = response.code
    student_code = extract_c_code(response_str)

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_code = get_reference_code()
        ref_success, ref_output, ref_score, ref_time = run_code(ref_code, tmpdir, 'reference')

        # Run student code
        stu_success, stu_output, stu_score, stu_time = run_code(student_code, tmpdir, 'student')

        if not stu_success:
            _score = 0.0
            _passed = _score >= 0.5
            return (_passed, {"score": 0.0, "compiled": False, "error": stu_output}, _score, None)

        # Calculate correctness score (70% weight)
        correctness_score = stu_score

        # Calculate performance score (30% weight)
        if ref_time > 0 and stu_time < float('inf'):
            ratio = stu_time / ref_time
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

        # Combined score: 70% correctness + 30% performance
        _score = 0.7 * correctness_score + 0.3 * perf_score
        _passed = _score >= 0.5

        score_match = re.search(r'Score:\s*(\d+)/(\d+)', stu_output)
        passed_tests = int(score_match.group(1)) if score_match else 0
        total_tests = int(score_match.group(2)) if score_match else 0

        return (_passed, {
            "score": _score,
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "passed": passed_tests,
            "total": total_tests,
            "compiled": True,
            "student_time": stu_time,
            "reference_time": ref_time,
            "time_ratio": stu_time / ref_time if ref_time > 0 else float('inf'),
            "output": stu_output
        }, _score, None)



if __name__ == "__main__":
    test_response = ""
    result = evaluate(test_response)
    print(f"Test result: {result}")
