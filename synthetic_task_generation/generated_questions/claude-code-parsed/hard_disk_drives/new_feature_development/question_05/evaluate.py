#!/usr/bin/env python3
"""
Evaluation script for: Add Bad Sector Management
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

#define MAX_BAD_SECTORS 10000
#define BAD_THRESHOLD 3

typedef struct {
    int sector;
    int error_count;
    int spare_sector;
} BadSectorEntry;

typedef struct {
    int total_sectors;
    int spare_sectors;
    int spare_start;
    int next_spare;
    BadSectorEntry bad_list[MAX_BAD_SECTORS];
    int bad_count;
    int remap_table[MAX_BAD_SECTORS];
    int remap_count;
} BadSectorManager;

typedef struct {
    int bad_sectors;
    int remapped_sectors;
    int spare_remaining;
    int pending_sectors;
    float health_score;
} HealthStats;

/* Student implementation */
__STUDENT_CODE__

int main() {
    BadSectorManager mgr;
    int passed = 0;

    /* Test 1: Error reporting and bad marking */
    badsector_init(&mgr, 1000000, 1000);
    for (int i = 0; i < 3; i++) {
        badsector_report_error(&mgr, 100, "read_error");
    }
    if (badsector_is_bad(&mgr, 100)) {
        printf("Test 1 (bad marking): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (bad marking): FAIL\\n");
    }

    /* Test 2: Remapping */
    int spare = badsector_remap_sector(&mgr, 100);
    if (spare > 0 && spare != 100) {
        printf("Test 2 (remapping): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (remapping): FAIL (spare=%d)\\n", spare);
    }

    /* Test 3: Translation */
    int physical = badsector_translate_sector(&mgr, 100);
    if (physical == spare) {
        printf("Test 3 (translation): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (translation): FAIL (physical=%d, spare=%d)\\n", physical, spare);
    }

    /* Test 4: Spare tracking */
    HealthStats stats = badsector_get_health_stats(&mgr);
    if (stats.remapped_sectors == 1 && stats.spare_remaining == 999) {
        printf("Test 4 (spare tracking): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (spare tracking): FAIL (remapped=%d, spare_remaining=%d)\\n",
               stats.remapped_sectors, stats.spare_remaining);
    }

    /* Test 5: Bad sector count */
    int bad_count = badsector_get_bad_sector_count(&mgr);
    if (bad_count >= 1) {
        printf("Test 5 (bad sector count): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (bad sector count): FAIL\\n");
    }

    /* Test 6: Edge case - non-bad sector is not flagged */
    badsector_init(&mgr, 1000000, 1000);
    badsector_report_error(&mgr, 200, "read_error");  /* Only 1 error, below threshold */
    if (!badsector_is_bad(&mgr, 200)) {
        printf("Test 6 (below threshold not bad): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (below threshold not bad): FAIL\\n");
    }

    /* Test 7: Edge case - translation of non-remapped sector returns original */
    badsector_init(&mgr, 1000000, 1000);
    int phys = badsector_translate_sector(&mgr, 500);  /* Never reported */
    if (phys == 500) {
        printf("Test 7 (translate non-remapped): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (translate non-remapped): FAIL (got %d)\\n", phys);
    }

    /* Test 8: Large workload - multiple bad sectors and remaps */
    badsector_init(&mgr, 1000000, 100);
    for (int i = 0; i < 50; i++) {
        for (int j = 0; j < BAD_THRESHOLD; j++) {
            badsector_report_error(&mgr, i * 1000, "read_error");
        }
        badsector_remap_sector(&mgr, i * 1000);
    }
    stats = badsector_get_health_stats(&mgr);
    int bad_total = badsector_get_bad_sector_count(&mgr);
    if (bad_total == 50 && stats.remapped_sectors == 50 && stats.spare_remaining == 50) {
        printf("Test 8 (large workload): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (large workload): FAIL (bad=%d, remapped=%d, spare=%d)\\n",
               bad_total, stats.remapped_sectors, stats.spare_remaining);
    }

    /* Test 9: Stress test - 500 bad sectors with rapid error reporting */
    badsector_init(&mgr, 10000000, 1000);
    for (int i = 0; i < 500; i++) {
        for (int j = 0; j < BAD_THRESHOLD; j++) {
            badsector_report_error(&mgr, i * 1000 + 500, "write_error");
        }
    }
    bad_total = badsector_get_bad_sector_count(&mgr);
    if (bad_total == 500) {
        printf("Test 9 (500 bad sectors): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (500 bad sectors): FAIL (bad_total=%d)\\n", bad_total);
    }

    /* Test 10: Translation correctness for many remapped sectors */
    badsector_init(&mgr, 1000000, 200);
    int remapped_sectors[100];
    for (int i = 0; i < 100; i++) {
        int sector = i * 100;
        for (int j = 0; j < BAD_THRESHOLD; j++) {
            badsector_report_error(&mgr, sector, "read_error");
        }
        remapped_sectors[i] = badsector_remap_sector(&mgr, sector);
    }
    /* Verify all translations are correct */
    bool translation_correct = true;
    for (int i = 0; i < 100; i++) {
        int sector = i * 100;
        int translated = badsector_translate_sector(&mgr, sector);
        if (translated != remapped_sectors[i]) {
            translation_correct = false;
            break;
        }
    }
    if (translation_correct) {
        printf("Test 10 (100 sector translations): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (100 sector translations): FAIL\\n");
    }

    /* Test 11: Spare exhaustion handling */
    badsector_init(&mgr, 1000000, 10);  /* Only 10 spares */
    for (int i = 0; i < 15; i++) {  /* Try to remap 15 sectors */
        for (int j = 0; j < BAD_THRESHOLD; j++) {
            badsector_report_error(&mgr, i * 500, "read_error");
        }
        badsector_remap_sector(&mgr, i * 500);
    }
    stats = badsector_get_health_stats(&mgr);
    /* Should have 10 remapped (exhausted spares) and 5 pending */
    if (stats.remapped_sectors == 10 && stats.spare_remaining == 0 && stats.pending_sectors >= 5) {
        printf("Test 11 (spare exhaustion): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (spare exhaustion): FAIL (remapped=%d, spare=%d, pending=%d)\\n",
               stats.remapped_sectors, stats.spare_remaining, stats.pending_sectors);
    }

    /* Test 12: ECC-corrected errors should not mark sector bad */
    badsector_init(&mgr, 1000000, 100);
    for (int i = 0; i < 100; i++) {
        badsector_report_error(&mgr, 12345, "ecc_corrected");  /* Many ECC errors */
    }
    if (!badsector_is_bad(&mgr, 12345)) {
        printf("Test 12 (ECC errors ignored): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (ECC errors ignored): FAIL\\n");
    }

    printf("Score: %d/12\\n", passed);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 10000; iter++) {
        BadSectorManager perf_mgr;
        badsector_init(&perf_mgr, 1000000, 100);
        for (int i = 0; i < 20; i++) {
            for (int j = 0; j < BAD_THRESHOLD; j++) {
                badsector_report_error(&perf_mgr, i * 1000, "read_error");
            }
            badsector_remap_sector(&perf_mgr, i * 1000);
            badsector_translate_sector(&perf_mgr, i * 1000);
        }
        badsector_get_health_stats(&perf_mgr);
        badsector_get_bad_sector_count(&perf_mgr);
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
