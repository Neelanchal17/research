#!/usr/bin/env python3
"""
Evaluation script for: Corruption Forensics for dm-integrity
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

/* Kernel type mappings */
typedef uint64_t sector_t;
typedef uint8_t u8;
typedef uint32_t u32;
typedef uint64_t u64;

#define MAX_EVENTS 64
#define SAMPLE_SIZE 64

enum corruption_pattern {
    PATTERN_UNKNOWN,
    PATTERN_SINGLE_BIT_FLIP,
    PATTERN_MULTI_BIT_FLIP,
    PATTERN_ZEROED_BLOCK,
    PATTERN_MISDIRECTED_WRITE,
    PATTERN_TORN_WRITE,
    PATTERN_RANDOM,
};

enum likely_cause {
    CAUSE_UNKNOWN,
    CAUSE_COSMIC_RAY,
    CAUSE_MEMORY_ERROR,
    CAUSE_LOST_WRITE,
    CAUSE_CONTROLLER_BUG,
    CAUSE_POWER_FAILURE,
    CAUSE_FIRMWARE_BUG,
};

struct corruption_event {
    sector_t sector;
    unsigned long timestamp;
    enum corruption_pattern pattern;
    enum likely_cause cause;
    u32 bit_diff_count;
    u8 expected_sample[SAMPLE_SIZE];
    u8 actual_sample[SAMPLE_SIZE];
};

struct corruption_forensics {
    struct corruption_event events[MAX_EVENTS];
    int event_count;
    int by_pattern[8];
    char device_name[32];
    u64 device_wwid;
};

/* Function declarations */
void forensics_init(struct corruption_forensics *cf, const char *device_name);
struct corruption_event *forensics_analyze(
    struct corruption_forensics *cf,
    sector_t sector,
    const u8 *expected, const u8 *actual, size_t len);
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 16;

    printf("Test 1: Initialize forensics structure... ");
    {
        struct corruption_forensics cf;
        forensics_init(&cf, "sda");
        if (cf.event_count == 0 && strcmp(cf.device_name, "sda") == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Detect single bit flip (1-3 bit differences)... ");
    {
        struct corruption_forensics cf;
        forensics_init(&cf, "sdb");
        u8 expected[64] = {0x00, 0x00, 0x00, 0x00};
        u8 actual[64] = {0x01, 0x00, 0x00, 0x00};  /* 1 bit different */
        struct corruption_event *ev = forensics_analyze(&cf, 100, expected, actual, 64);
        if (ev && ev->pattern == PATTERN_SINGLE_BIT_FLIP && ev->cause == CAUSE_COSMIC_RAY) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Detect zeroed block... ");
    {
        struct corruption_forensics cf;
        forensics_init(&cf, "sdc");
        u8 expected[64];
        memset(expected, 0xAA, 64);
        u8 actual[64] = {0};
        struct corruption_event *ev = forensics_analyze(&cf, 200, expected, actual, 64);
        if (ev && ev->pattern == PATTERN_ZEROED_BLOCK && ev->cause == CAUSE_LOST_WRITE) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Detect torn write (partial write)... ");
    {
        struct corruption_forensics cf;
        forensics_init(&cf, "sdd");
        u8 expected[64];
        u8 actual[64];
        memset(expected, 0xBB, 64);
        memset(actual, 0xBB, 32);  /* First half matches */
        memset(actual + 32, 0x00, 32);  /* Second half zeroed */
        struct corruption_event *ev = forensics_analyze(&cf, 300, expected, actual, 64);
        if (ev && ev->pattern == PATTERN_TORN_WRITE && ev->cause == CAUSE_POWER_FAILURE) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Count bit differences correctly... ");
    {
        struct corruption_forensics cf;
        forensics_init(&cf, "sde");
        u8 expected[64] = {0xFF, 0x00, 0x00, 0x00};  /* 8 bits set */
        u8 actual[64] = {0x00, 0x00, 0x00, 0x00};   /* 0 bits set */
        struct corruption_event *ev = forensics_analyze(&cf, 400, expected, actual, 64);
        if (ev && ev->bit_diff_count == 8) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 6: Track event count... ");
    {
        struct corruption_forensics cf;
        forensics_init(&cf, "sdf");
        u8 expected[64] = {0x01};
        u8 actual[64] = {0x02};
        forensics_analyze(&cf, 500, expected, actual, 64);
        forensics_analyze(&cf, 501, expected, actual, 64);
        forensics_analyze(&cf, 502, expected, actual, 64);
        if (cf.event_count == 3) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 7: Track pattern counts... ");
    {
        struct corruption_forensics cf;
        forensics_init(&cf, "sdg");
        u8 expected[64] = {0x00};
        u8 actual1[64] = {0x01};  /* Single bit flip */
        u8 actual2[64] = {0};     /* Zeroed (need non-zero expected) */
        u8 expected2[64];
        memset(expected2, 0xFF, 64);
        forensics_analyze(&cf, 600, expected, actual1, 64);
        forensics_analyze(&cf, 601, expected2, actual2, 64);
        if (cf.by_pattern[PATTERN_SINGLE_BIT_FLIP] >= 1 &&
            cf.by_pattern[PATTERN_ZEROED_BLOCK] >= 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 8: Store sample data correctly... ");
    {
        struct corruption_forensics cf;
        forensics_init(&cf, "sdh");
        u8 expected[64];
        u8 actual[64];
        memset(expected, 0xAB, 64);
        memset(actual, 0xCD, 64);
        struct corruption_event *ev = forensics_analyze(&cf, 700, expected, actual, 64);
        if (ev && ev->expected_sample[0] == 0xAB && ev->actual_sample[0] == 0xCD) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 9: Edge case - multi bit flip detection (4-8 bits)... ");
    {
        struct corruption_forensics cf;
        forensics_init(&cf, "sdi");
        u8 expected[64] = {0x00, 0x00, 0x00, 0x00};
        u8 actual[64] = {0x0F, 0x00, 0x00, 0x00};  /* 4 bits different */
        struct corruption_event *ev = forensics_analyze(&cf, 800, expected, actual, 64);
        if (ev && ev->pattern == PATTERN_MULTI_BIT_FLIP && ev->bit_diff_count == 4) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 10: Edge case - exactly 3 bit flip (boundary of single bit flip)... ");
    {
        struct corruption_forensics cf;
        forensics_init(&cf, "sdj");
        u8 expected[64] = {0x00, 0x00, 0x00, 0x00};
        u8 actual[64] = {0x07, 0x00, 0x00, 0x00};  /* 3 bits different */
        struct corruption_event *ev = forensics_analyze(&cf, 900, expected, actual, 64);
        if (ev && ev->pattern == PATTERN_SINGLE_BIT_FLIP && ev->bit_diff_count == 3) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 11: Edge case - MAX_EVENTS limit handling... ");
    {
        struct corruption_forensics cf;
        forensics_init(&cf, "sdk");
        u8 expected[64] = {0x00};
        u8 actual[64] = {0x01};
        struct corruption_event *ev = NULL;
        /* Fill up to MAX_EVENTS */
        for (int i = 0; i < MAX_EVENTS; i++) {
            ev = forensics_analyze(&cf, i, expected, actual, 64);
        }
        /* This should return NULL (over capacity) */
        struct corruption_event *overflow_ev = forensics_analyze(&cf, MAX_EVENTS, expected, actual, 64);
        if (cf.event_count == MAX_EVENTS && overflow_ev == NULL) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (event_count=%d, overflow_ev=%p)\\n", cf.event_count, (void*)overflow_ev);
    }

    /* HARDER TESTS */
    printf("Test 12: STRESS - analyze 60 corruption events... ");
    {
        struct corruption_forensics cf;
        forensics_init(&cf, "stress_dev");
        int all_analyzed = 1;
        for (int i = 0; i < 60 && all_analyzed; i++) {
            u8 expected[64], actual[64];
            memset(expected, (uint8_t)(i + 0x10), 64);
            memset(actual, (uint8_t)(i + 0x11), 64);
            struct corruption_event *ev = forensics_analyze(&cf, (sector_t)(i * 100), expected, actual, 64);
            if (ev == NULL) all_analyzed = 0;
        }
        if (all_analyzed && cf.event_count == 60) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (event_count=%d)\\n", cf.event_count);
    }

    printf("Test 13: Accurate bit count for complex patterns... ");
    {
        struct corruption_forensics cf;
        forensics_init(&cf, "bitcount_dev");
        u8 expected[64], actual[64];
        memset(expected, 0xFF, 64);  /* All bits set */
        memset(actual, 0x00, 64);    /* All bits zero */
        /* Should have 64 * 8 = 512 bit differences */
        struct corruption_event *ev = forensics_analyze(&cf, 1000, expected, actual, 64);
        if (ev && ev->bit_diff_count == 512) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (bit_diff_count=%u, expected 512)\\n", ev ? ev->bit_diff_count : 0);
    }

    printf("Test 14: Pattern distribution tracking... ");
    {
        struct corruption_forensics cf;
        forensics_init(&cf, "pattern_dev");

        /* Create 5 single-bit flips */
        for (int i = 0; i < 5; i++) {
            u8 expected[64] = {0};
            u8 actual[64] = {0};
            actual[i] = 0x01;  /* Single bit */
            forensics_analyze(&cf, (sector_t)(i + 100), expected, actual, 64);
        }

        /* Create 3 zeroed blocks */
        for (int i = 0; i < 3; i++) {
            u8 expected[64];
            memset(expected, 0xCC, 64);
            u8 actual[64] = {0};
            forensics_analyze(&cf, (sector_t)(i + 200), expected, actual, 64);
        }

        if (cf.by_pattern[PATTERN_SINGLE_BIT_FLIP] == 5 &&
            cf.by_pattern[PATTERN_ZEROED_BLOCK] == 3) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (single=%d, zeroed=%d)\\n",
                     cf.by_pattern[PATTERN_SINGLE_BIT_FLIP],
                     cf.by_pattern[PATTERN_ZEROED_BLOCK]);
    }

    printf("Test 15: Torn write pattern with varying split points... ");
    {
        struct corruption_forensics cf;
        forensics_init(&cf, "torn_dev");
        int torn_count = 0;

        /* Test torn writes at different split points */
        int splits[] = {16, 24, 32, 48};
        for (int s = 0; s < 4; s++) {
            u8 expected[64], actual[64];
            memset(expected, 0xDD, 64);
            memset(actual, 0xDD, splits[s]);  /* First part matches */
            memset(actual + splits[s], 0x00, 64 - splits[s]);  /* Rest zeroed */
            struct corruption_event *ev = forensics_analyze(&cf, (sector_t)(s + 500), expected, actual, 64);
            if (ev && ev->pattern == PATTERN_TORN_WRITE) torn_count++;
        }

        if (torn_count >= 3) {  /* At least 3 of 4 should be detected as torn writes */
            printf("PASS\\n"); passed++;
        } else printf("FAIL (torn_count=%d, expected >= 3)\\n", torn_count);
    }

    printf("Test 16: Sample data preservation correctness... ");
    {
        struct corruption_forensics cf;
        forensics_init(&cf, "sample_dev");
        u8 expected[64], actual[64];
        for (int i = 0; i < 64; i++) {
            expected[i] = (uint8_t)(i + 0x41);  /* A, B, C, ... */
            actual[i] = (uint8_t)(i + 0x61);    /* a, b, c, ... */
        }
        struct corruption_event *ev = forensics_analyze(&cf, 999, expected, actual, 64);
        int samples_ok = 1;
        if (ev) {
            for (int i = 0; i < SAMPLE_SIZE && samples_ok; i++) {
                if (ev->expected_sample[i] != expected[i] ||
                    ev->actual_sample[i] != actual[i]) {
                    samples_ok = 0;
                }
            }
        }
        if (samples_ok && ev) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);

    /* Performance test */
    {
        struct timespec perf_ts_start, perf_ts_end;
        double perf_time;
        struct corruption_forensics perf_cf;
        u8 perf_expected[64], perf_actual[64];
        int perf_iterations = 20000;

        forensics_init(&perf_cf, "perf_test");
        memset(perf_expected, 0x55, 64);

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < perf_iterations; i++) {
            memset(perf_actual, 0x55, 64);
            perf_actual[i % 64] ^= 0x01;
            forensics_analyze(&perf_cf, (sector_t)i, perf_expected, perf_actual, 64);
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
    from ref_answer.ref_answer import get_reference_answer_response_structure
    ref_response = get_reference_answer_response_structure()
    result = evaluate_llm_response(ref_response)
    print(f"Reference answer result: {result}")
