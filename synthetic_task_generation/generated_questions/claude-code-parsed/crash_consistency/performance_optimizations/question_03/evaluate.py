#!/usr/bin/env python3
"""
Evaluation script for: Journal Placement Optimizer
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
#include <math.h>

#define MAX_ZONES 16

typedef enum { ZONE_OUTER, ZONE_MIDDLE, ZONE_INNER } ZoneType;

typedef struct {
    uint64_t start_lba;
    uint64_t end_lba;
    ZoneType type;
    double bandwidth_mbps;
} DiskZone;

typedef struct {
    DiskZone zones[MAX_ZONES];
    int zone_count;
    uint64_t journal_size_blocks;
    uint64_t journal_start;
    uint64_t journal_end;
} JournalPlacement;

/* Student-implemented functions */
void jp_init(JournalPlacement *jp, uint64_t journal_size_mb);
void jp_add_zone(JournalPlacement *jp, uint64_t start, uint64_t end, ZoneType type);
void jp_select_location(JournalPlacement *jp);

/* Internal evaluation functions (not implemented by students) */
static double eval_estimate_bandwidth(JournalPlacement *jp) {
    for (int i = 0; i < jp->zone_count; i++) {
        if (jp->journal_start >= jp->zones[i].start_lba &&
            jp->journal_start < jp->zones[i].end_lba) {
            return jp->zones[i].bandwidth_mbps;
        }
    }
    return 100.0;  /* Default inner zone bandwidth */
}

static double eval_estimate_seek_distance(JournalPlacement *jp, uint64_t data_start, uint64_t data_end) {
    uint64_t journal_mid = (jp->journal_start + jp->journal_end) / 2;
    uint64_t data_mid = (data_start + data_end) / 2;
    uint64_t distance = journal_mid > data_mid ? journal_mid - data_mid : data_mid - journal_mid;
    /* Normalize to percentage of disk and convert to ms */
    double max_lba = 0;
    for (int i = 0; i < jp->zone_count; i++) {
        if (jp->zones[i].end_lba > max_lba) max_lba = jp->zones[i].end_lba;
    }
    return max_lba > 0 ? (double)distance / max_lba * 10.0 : 0.0;
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 5;

    printf("Test 1: Initialize journal placement... ");
    {
        JournalPlacement jp;
        jp_init(&jp, 128);
        if (jp.zone_count == 0 && jp.journal_size_blocks > 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Add disk zones... ");
    {
        JournalPlacement jp;
        jp_init(&jp, 128);
        jp_add_zone(&jp, 0, 100000, ZONE_OUTER);
        jp_add_zone(&jp, 100000, 200000, ZONE_MIDDLE);
        jp_add_zone(&jp, 200000, 300000, ZONE_INNER);
        if (jp.zone_count == 3) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Select optimal location (outer zone)... ");
    {
        JournalPlacement jp;
        jp_init(&jp, 128);
        jp_add_zone(&jp, 0, 100000, ZONE_OUTER);
        jp_add_zone(&jp, 100000, 200000, ZONE_MIDDLE);
        jp_add_zone(&jp, 200000, 300000, ZONE_INNER);
        jp_select_location(&jp);
        if (jp.journal_start < 100000) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Bandwidth target met (>= 150 MiB/s)... ");
    {
        JournalPlacement jp;
        jp_init(&jp, 128);
        jp_add_zone(&jp, 0, 100000, ZONE_OUTER);
        jp_add_zone(&jp, 100000, 200000, ZONE_MIDDLE);
        jp_add_zone(&jp, 200000, 300000, ZONE_INNER);
        jp_select_location(&jp);
        double bw = eval_estimate_bandwidth(&jp);
        if (bw >= 150.0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (bandwidth=%.1f)\\n", bw);
    }

    printf("Test 5: Seek distance target met (<= 4ms)... ");
    {
        JournalPlacement jp;
        jp_init(&jp, 128);
        jp_add_zone(&jp, 0, 100000, ZONE_OUTER);
        jp_add_zone(&jp, 100000, 200000, ZONE_MIDDLE);
        jp_add_zone(&jp, 200000, 300000, ZONE_INNER);
        jp_select_location(&jp);
        /* Data region overlapping outer and middle zones for better seek */
        double seek = eval_estimate_seek_distance(&jp, 50000, 150000);
        if (seek >= 0 && seek <= 4.0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (seek=%.2fms)\\n", seek);
    }

    printf("\\nScore: %d/%d\\n", passed, total);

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
        # Run student code
        stu_success, stu_output, stu_score, _ = run_code(student_code, tmpdir, 'student')

        if not stu_success:
            _score = 0.0
            _passed = _score >= 0.5
            return (_passed, {"score": 0.0, "compiled": False, "error": stu_output}, _score, None)

        # Score is 100% correctness (no performance component - optimization target is simulated metrics)
        correctness_score = stu_score
        _score = correctness_score
        _passed = _score >= 0.5

        score_match = re.search(r'Score:\s*(\d+)/(\d+)', stu_output)
        passed_tests = int(score_match.group(1)) if score_match else 0
        total_tests = int(score_match.group(2)) if score_match else 0

        return (_passed, {
            "score": _score,
            "correctness_score": correctness_score,
            "passed": passed_tests,
            "total": total_tests,
            "compiled": True,
            "output": stu_output
        }, _score, None)


if __name__ == "__main__":
    test_response = ""
    result = evaluate(test_response)
    print(f"Test result: {result}")
