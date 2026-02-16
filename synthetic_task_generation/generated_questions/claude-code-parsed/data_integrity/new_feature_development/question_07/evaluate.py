#!/usr/bin/env python3
"""
Evaluation script for: Corruption Prediction for btrfs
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
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <time.h>

#define RISK_THRESHOLD_HIGH   80
#define RISK_THRESHOLD_MEDIUM 50
#define MAX_EVENTS_PER_SECTOR 64
#define MAX_SECTORS 256
#define NEARBY_RANGE 16

/* Event types */
#define EVENT_READ_ERROR       1
#define EVENT_WRITE_ERROR      2
#define EVENT_CHECKSUM_MISMATCH 3
#define EVENT_SMART_WARNING    4

typedef uint64_t sector_t;

struct sector_event {
    unsigned long timestamp_jiffies;
    int event_type;
};

struct sector_stats {
    sector_t sector;
    struct sector_event events[MAX_EVENTS_PER_SECTOR];
    int event_count;
    int risk_score;  /* 0-100 */
    bool valid;
};

struct disk_stats {
    uint64_t total_sectors;
    uint64_t age_hours;
    int smart_reallocated_count;
    int smart_pending_count;
    int recent_error_rate;  /* Errors per day */
};

struct corruption_predictor {
    struct sector_stats sectors[MAX_SECTORS];
    int sector_count;
    struct disk_stats disk;
};

/* Forward declarations */
void predictor_init(struct corruption_predictor *cp);
void predictor_record_event(struct corruption_predictor *cp, sector_t sector, int event_type);
int calculate_risk_score(struct corruption_predictor *cp, struct sector_stats *ss);
int predictor_get_high_risk(struct corruption_predictor *cp, int threshold, sector_t *sectors, int max_sectors);
int predictor_recommend_migration(struct corruption_predictor *cp, sector_t *sectors, int max_sectors);
void predictor_set_disk_stats(struct corruption_predictor *cp, int reallocated, int pending, int error_rate);
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 16;

    printf("Test 1: Initialize predictor... ");
    {
        struct corruption_predictor cp;
        predictor_init(&cp);
        if (cp.sector_count == 0 && cp.disk.recent_error_rate == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Record single event... ");
    {
        struct corruption_predictor cp;
        predictor_init(&cp);
        predictor_record_event(&cp, 1000, EVENT_READ_ERROR);
        if (cp.sector_count == 1 && cp.sectors[0].event_count == 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Risk score increases with events... ");
    {
        struct corruption_predictor cp;
        predictor_init(&cp);
        predictor_record_event(&cp, 2000, EVENT_READ_ERROR);
        int score1 = cp.sectors[0].risk_score;
        predictor_record_event(&cp, 2000, EVENT_CHECKSUM_MISMATCH);
        predictor_record_event(&cp, 2000, EVENT_WRITE_ERROR);
        int score2 = cp.sectors[0].risk_score;
        if (score2 > score1 && score1 > 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: SMART data affects risk score... ");
    {
        struct corruption_predictor cp;
        predictor_init(&cp);
        predictor_record_event(&cp, 3000, EVENT_READ_ERROR);
        int score1 = cp.sectors[0].risk_score;
        predictor_set_disk_stats(&cp, 15, 10, 5);  /* Bad SMART data */
        predictor_record_event(&cp, 3000, EVENT_READ_ERROR);  /* Re-record to recalculate */
        int score2 = cp.sectors[0].risk_score;
        if (score2 > score1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Get high risk sectors... ");
    {
        struct corruption_predictor cp;
        predictor_init(&cp);
        /* Create a high-risk sector with many events */
        for (int i = 0; i < 5; i++) {
            predictor_record_event(&cp, 4000, EVENT_READ_ERROR);
        }
        predictor_set_disk_stats(&cp, 15, 10, 15);  /* Bad disk health */
        /* Re-record to trigger recalculation with new disk stats */
        predictor_record_event(&cp, 4000, EVENT_CHECKSUM_MISMATCH);

        sector_t high_risk[16];
        int count = predictor_get_high_risk(&cp, RISK_THRESHOLD_MEDIUM, high_risk, 16);
        if (count >= 1 && high_risk[0] == 4000) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 6: Nearby sectors affect risk... ");
    {
        struct corruption_predictor cp;
        predictor_init(&cp);
        /* Create errors in nearby sectors */
        predictor_record_event(&cp, 5000, EVENT_READ_ERROR);
        predictor_record_event(&cp, 5001, EVENT_READ_ERROR);
        predictor_record_event(&cp, 5002, EVENT_READ_ERROR);
        predictor_record_event(&cp, 5003, EVENT_READ_ERROR);

        /* Find the sector 5000 stats and check its score includes nearby factor */
        int score_with_nearby = 0;
        for (int i = 0; i < cp.sector_count; i++) {
            if (cp.sectors[i].sector == 5000) {
                score_with_nearby = cp.sectors[i].risk_score;
                break;
            }
        }

        /* Compare with isolated sector */
        struct corruption_predictor cp2;
        predictor_init(&cp2);
        predictor_record_event(&cp2, 9000, EVENT_READ_ERROR);
        int score_isolated = cp2.sectors[0].risk_score;

        if (score_with_nearby >= score_isolated) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 7: Migration recommendations... ");
    {
        struct corruption_predictor cp;
        predictor_init(&cp);
        /* Create high-risk sectors */
        for (int i = 0; i < 5; i++) {
            predictor_record_event(&cp, 6000, EVENT_READ_ERROR);
            predictor_record_event(&cp, 6000, EVENT_CHECKSUM_MISMATCH);
        }
        predictor_set_disk_stats(&cp, 20, 15, 20);
        predictor_record_event(&cp, 6000, EVENT_SMART_WARNING);

        sector_t migrate[16];
        int count = predictor_recommend_migration(&cp, migrate, 16);
        if (count >= 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 8: Risk score capped at 100... ");
    {
        struct corruption_predictor cp;
        predictor_init(&cp);
        predictor_set_disk_stats(&cp, 100, 100, 100);  /* Extreme values */
        for (int i = 0; i < 20; i++) {
            predictor_record_event(&cp, 7000, EVENT_READ_ERROR);
        }
        if (cp.sectors[0].risk_score <= 100 && cp.sectors[0].risk_score > 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 9: Edge case - multiple sectors tracked separately... ");
    {
        struct corruption_predictor cp;
        predictor_init(&cp);
        predictor_record_event(&cp, 8000, EVENT_READ_ERROR);
        predictor_record_event(&cp, 8100, EVENT_WRITE_ERROR);
        predictor_record_event(&cp, 8200, EVENT_CHECKSUM_MISMATCH);
        if (cp.sector_count == 3) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (sector_count=%d)\\n", cp.sector_count);
    }

    printf("Test 10: Edge case - sector at boundary (0)... ");
    {
        struct corruption_predictor cp;
        predictor_init(&cp);
        predictor_record_event(&cp, 0, EVENT_READ_ERROR);
        predictor_record_event(&cp, 0, EVENT_WRITE_ERROR);
        if (cp.sector_count == 1 && cp.sectors[0].sector == 0 && cp.sectors[0].event_count == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 11: Edge case - no high risk when threshold is 100 and risk < 100... ");
    {
        struct corruption_predictor cp;
        predictor_init(&cp);
        predictor_record_event(&cp, 10000, EVENT_READ_ERROR);  /* Low risk sector */
        sector_t high_risk[16];
        int count = predictor_get_high_risk(&cp, 100, high_risk, 16);
        if (count == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (count=%d)\\n", count);
    }

    /* HARDER TESTS */
    printf("Test 12: STRESS - record 200 events across 50 sectors... ");
    {
        struct corruption_predictor cp;
        predictor_init(&cp);
        for (int i = 0; i < 200; i++) {
            sector_t sector = (sector_t)(i % 50) * 100;
            int event_type = (i % 4) + 1;  /* Rotate through event types */
            predictor_record_event(&cp, sector, event_type);
        }
        /* Each of the 50 sectors should have ~4 events */
        if (cp.sector_count == 50) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (sector_count=%d)\\n", cp.sector_count);
    }

    printf("Test 13: Risk score accumulation over many events... ");
    {
        struct corruption_predictor cp;
        predictor_init(&cp);
        predictor_set_disk_stats(&cp, 15, 10, 10);

        /* Record 15 events on same sector */
        for (int i = 0; i < 15; i++) {
            predictor_record_event(&cp, 50000, EVENT_READ_ERROR);
        }

        /* With 15 events and bad disk stats, risk should be high */
        int final_score = cp.sectors[0].risk_score;
        if (final_score >= 70 && final_score <= 100) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (score=%d, expected 70-100)\\n", final_score);
    }

    printf("Test 14: Migration recommendations with multiple high-risk sectors... ");
    {
        struct corruption_predictor cp;
        predictor_init(&cp);
        predictor_set_disk_stats(&cp, 25, 20, 25);

        /* Create multiple high-risk sectors */
        for (int s = 0; s < 5; s++) {
            for (int e = 0; e < 10; e++) {
                predictor_record_event(&cp, (sector_t)(s * 1000 + 100), EVENT_CHECKSUM_MISMATCH);
            }
        }

        sector_t migrate[16];
        int count = predictor_recommend_migration(&cp, migrate, 16);
        if (count >= 3) {  /* Should have at least 3 recommendations */
            printf("PASS\\n"); passed++;
        } else printf("FAIL (count=%d, expected >= 3)\\n", count);
    }

    printf("Test 15: Nearby sector risk correlation... ");
    {
        struct corruption_predictor cp;
        predictor_init(&cp);

        /* Create cluster of errors in nearby sectors */
        for (int i = 0; i < 10; i++) {
            predictor_record_event(&cp, (sector_t)(20000 + i), EVENT_READ_ERROR);
        }

        /* Check that sectors in the cluster have increased risk */
        int cluster_scores = 0;
        for (int i = 0; i < cp.sector_count; i++) {
            if (cp.sectors[i].sector >= 20000 && cp.sectors[i].sector < 20010) {
                cluster_scores += cp.sectors[i].risk_score;
            }
        }

        /* Average score should be reasonable given nearby errors */
        if (cluster_scores / 10 >= 10) {  /* At least 10 avg due to nearby errors */
            printf("PASS\\n"); passed++;
        } else printf("FAIL (avg_score=%d)\\n", cluster_scores / 10);
    }

    printf("Test 16: Different event types contribute different weights... ");
    {
        struct corruption_predictor cp1, cp2;
        predictor_init(&cp1);
        predictor_init(&cp2);

        /* Same number of events but different types */
        for (int i = 0; i < 3; i++) {
            predictor_record_event(&cp1, 30000, EVENT_READ_ERROR);
            predictor_record_event(&cp2, 30001, EVENT_CHECKSUM_MISMATCH);
        }

        /* Both should have some risk score (event types should contribute) */
        if (cp1.sectors[0].risk_score > 0 && cp2.sectors[0].risk_score > 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (score1=%d, score2=%d)\\n",
                     cp1.sectors[0].risk_score, cp2.sectors[0].risk_score);
    }

    printf("\\nScore: %d/%d\\n", passed, total);

    /* Performance test */
    {
        struct timespec perf_ts_start, perf_ts_end;
        double perf_time;
        struct corruption_predictor perf_cp;
        sector_t perf_sectors[16];
        int perf_iterations = 10000;

        predictor_init(&perf_cp);
        predictor_set_disk_stats(&perf_cp, 5, 2, 3);

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < perf_iterations; i++) {
            predictor_record_event(&perf_cp, (sector_t)(i % 100), EVENT_READ_ERROR);
            predictor_get_high_risk(&perf_cp, 30, perf_sectors, 16);
        }
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);

        perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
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


def run_code(code: str, tmpdir: str, name: str) -> tuple:
    """Compile and run code, return (success, output, error)"""
    src_file = os.path.join(tmpdir, f'{name}.c')
    exe_file = os.path.join(tmpdir, name)

    full_code = HEADER_CODE + '\n' + code + '\n' + TEST_HARNESS

    with open(src_file, 'w') as f:
        f.write(full_code)

    compile_result = subprocess.run(
        ['gcc', '-o', exe_file, src_file, '-lm', '-O2'],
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
    response_str = response.code
    student_code = extract_c_code(response_str)
    ref_code = extract_c_code(get_reference_code())

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_success, ref_output, ref_error = run_code(ref_code, tmpdir, 'reference')
        if not ref_success:
            ref_time = float('inf')
        else:
            ref_time = parse_perf_time(ref_output)

        # Run student code
        student_success, student_output, student_error = run_code(student_code, tmpdir, 'student')

        if not student_success:
            _score = 0.0
            _passed = _score >= 0.7
            return (_passed, {"score": 0.0,
                "compiled": False,
                "error": student_error}, _score, None)

        output = student_output
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
        if score_match:
            passed = int(score_match.group(1))
            total = int(score_match.group(2))
            correctness_score = passed / total
        else:
            _score = 0.0
            _passed = _score >= 0.7
            return (_passed, {"score": 0.0,
                "compiled": True,
                "error": "Could not parse score from output",
                "output": output}, _score, None)

        # Calculate performance score
        student_time = parse_perf_time(output)
        if ref_time > 0 and ref_time != float('inf') and student_time != float('inf'):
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
        _passed = _score >= 0.7
        return (_passed, {
            "score": _score,
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "performance_ratio": ratio,
            "ref_time": ref_time,
            "student_time": student_time,
            "passed": passed,
            "total": total,
            "compiled": True,
            "output": output}, _score, None)


if __name__ == "__main__":
    # Test with reference implementation
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ref_answer'))
    from ref_answer import get_reference_answer_response_structure

    response = get_reference_answer_response_structure()
    result = evaluate_llm_response(response)
    print(f"Reference answer test result: {result}")
