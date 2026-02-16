#!/usr/bin/env python3
"""
Evaluation script for: End-to-End Data Integrity for dm-integrity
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
#include <errno.h>
#include <time.h>

#define SECTOR_SIZE 512

/* Kernel-compatible type definitions */
typedef uint16_t __be16;
typedef uint32_t __be32;
typedef uint64_t sector_t;
typedef uint16_t u16;
typedef uint32_t u32;

/* Big-endian conversion macros (simplified for x86) */
static inline __be16 cpu_to_be16(u16 val) {
    return ((val >> 8) & 0xFF) | ((val & 0xFF) << 8);
}

static inline u16 be16_to_cpu(__be16 val) {
    return ((val >> 8) & 0xFF) | ((val & 0xFF) << 8);
}

static inline __be32 cpu_to_be32(u32 val) {
    return ((val >> 24) & 0xFF) | ((val >> 8) & 0xFF00) |
           ((val << 8) & 0xFF0000) | ((val << 24) & 0xFF000000);
}

static inline u32 be32_to_cpu(__be32 val) {
    return ((val >> 24) & 0xFF) | ((val >> 8) & 0xFF00) |
           ((val << 8) & 0xFF0000) | ((val << 24) & 0xFF000000);
}

/* CRC-T10-DIF polynomial: x^16 + x^15 + x^11 + x^9 + x^8 + x^7 + x^5 + x^4 + x^2 + x + 1 */
static u16 crc_t10dif(u16 crc, const void *buf, size_t len) {
    const uint8_t *data = (const uint8_t *)buf;
    for (size_t i = 0; i < len; i++) {
        crc ^= (u16)data[i] << 8;
        for (int j = 0; j < 8; j++) {
            if (crc & 0x8000)
                crc = (crc << 1) ^ 0x8BB7;
            else
                crc <<= 1;
        }
    }
    return crc;
}

/*
 * T10 Protection Information format (8 bytes per 512B sector)
 * From include/linux/blk-integrity.h
 */
struct t10_pi_tuple {
    __be16 guard_tag;      /* CRC16 of data */
    __be16 app_tag;        /* Application tag */
    __be32 ref_tag;        /* Reference tag (sector number) */
};

/* T10 PI type definitions */
#define T10_PI_TYPE1 1
#define T10_PI_TYPE2 2
#define T10_PI_TYPE3 3

/*
 * End-to-end integrity context
 */
struct e2e_integrity_ctx {
    bool dif_enabled;
    unsigned int pi_type;  /* TYPE1, TYPE2, or TYPE3 */
    u16 app_tag;           /* Application tag value */
};

/* Function declarations */
int e2e_integrity_init(struct e2e_integrity_ctx *ctx, unsigned int pi_type);
void e2e_generate_pi(struct t10_pi_tuple *pi, const void *data, sector_t sector, u16 app_tag);
int e2e_verify_pi(const struct t10_pi_tuple *pi, const void *data, sector_t sector);
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 16;

    printf("Test 1: Initialize integrity context with PI Type 1... ");
    {
        struct e2e_integrity_ctx ctx;
        int ret = e2e_integrity_init(&ctx, T10_PI_TYPE1);
        if (ret == 0 && ctx.pi_type == T10_PI_TYPE1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Initialize with PI Type 3... ");
    {
        struct e2e_integrity_ctx ctx;
        int ret = e2e_integrity_init(&ctx, T10_PI_TYPE3);
        if (ret == 0 && ctx.pi_type == T10_PI_TYPE3) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Generate PI for sector data... ");
    {
        uint8_t data[SECTOR_SIZE];
        memset(data, 0xAB, SECTOR_SIZE);
        struct t10_pi_tuple pi;
        e2e_generate_pi(&pi, data, 100, 0x1234);
        /* Verify guard tag is non-zero (CRC computed) */
        if (pi.guard_tag != 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Verify correct PI passes... ");
    {
        uint8_t data[SECTOR_SIZE];
        memset(data, 0xCD, SECTOR_SIZE);
        struct t10_pi_tuple pi;
        e2e_generate_pi(&pi, data, 200, 0x5678);
        int ret = e2e_verify_pi(&pi, data, 200);
        if (ret == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Verify corrupted data fails... ");
    {
        uint8_t data[SECTOR_SIZE];
        memset(data, 0xEF, SECTOR_SIZE);
        struct t10_pi_tuple pi;
        e2e_generate_pi(&pi, data, 300, 0xABCD);
        /* Corrupt the data */
        data[100] ^= 0xFF;
        int ret = e2e_verify_pi(&pi, data, 300);
        if (ret < 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (expected error=%d, got %d)\\n", -EIO, ret);
    }

    printf("Test 6: Verify wrong sector (misdirected write) fails... ");
    {
        uint8_t data[SECTOR_SIZE];
        memset(data, 0x11, SECTOR_SIZE);
        struct t10_pi_tuple pi;
        e2e_generate_pi(&pi, data, 400, 0x9999);
        /* Verify with wrong sector number */
        int ret = e2e_verify_pi(&pi, data, 401);
        if (ret < 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (expected error=%d, got %d)\\n", -EIO, ret);
    }

    printf("Test 7: PI contains correct app tag... ");
    {
        uint8_t data[SECTOR_SIZE];
        memset(data, 0x22, SECTOR_SIZE);
        struct t10_pi_tuple pi;
        e2e_generate_pi(&pi, data, 500, 0xBEEF);
        u16 stored_app_tag = be16_to_cpu(pi.app_tag);
        if (stored_app_tag == 0xBEEF) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (expected 0xBEEF, got 0x%04X)\\n", stored_app_tag);
    }

    printf("Test 8: PI contains correct ref tag... ");
    {
        uint8_t data[SECTOR_SIZE];
        memset(data, 0x33, SECTOR_SIZE);
        struct t10_pi_tuple pi;
        sector_t sector = 0x12345678;
        e2e_generate_pi(&pi, data, sector, 0x0000);
        u32 stored_ref_tag = be32_to_cpu(pi.ref_tag);
        if (stored_ref_tag == 0x12345678) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (expected 0x12345678, got 0x%08X)\\n", stored_ref_tag);
    }

    printf("Test 9: Edge case - single bit flip in first byte of data... ");
    {
        uint8_t data[SECTOR_SIZE];
        memset(data, 0x00, SECTOR_SIZE);
        struct t10_pi_tuple pi;
        e2e_generate_pi(&pi, data, 0, 0x0000);
        /* Single bit flip in first byte */
        data[0] = 0x01;
        int ret = e2e_verify_pi(&pi, data, 0);
        if (ret < 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (expected error=%d, got %d)\\n", -EIO, ret);
    }

    printf("Test 10: Edge case - boundary sector number (0xFFFFFFFF)... ");
    {
        uint8_t data[SECTOR_SIZE];
        memset(data, 0x55, SECTOR_SIZE);
        struct t10_pi_tuple pi;
        sector_t sector = 0xFFFFFFFF;
        e2e_generate_pi(&pi, data, sector, 0xFFFF);
        int ret = e2e_verify_pi(&pi, data, sector);
        if (ret == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (expected 0, got %d)\\n", ret);
    }

    printf("Test 11: Edge case - corrupted guard tag directly... ");
    {
        uint8_t data[SECTOR_SIZE];
        memset(data, 0xAA, SECTOR_SIZE);
        struct t10_pi_tuple pi;
        e2e_generate_pi(&pi, data, 1000, 0x1111);
        /* Corrupt the guard tag directly */
        pi.guard_tag ^= 0x0001;
        int ret = e2e_verify_pi(&pi, data, 1000);
        if (ret < 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (expected error=%d, got %d)\\n", -EIO, ret);
    }

    /* HARDER TESTS */
    printf("Test 12: STRESS - verify 1000 sectors with unique data... ");
    {
        int stress_pass = 1;
        for (int i = 0; i < 1000 && stress_pass; i++) {
            uint8_t data[SECTOR_SIZE];
            memset(data, (uint8_t)(i & 0xFF), SECTOR_SIZE);
            data[0] = (uint8_t)((i >> 8) & 0xFF);
            data[1] = (uint8_t)(i & 0xFF);
            struct t10_pi_tuple pi;
            e2e_generate_pi(&pi, data, (sector_t)i, (u16)(i & 0xFFFF));
            if (e2e_verify_pi(&pi, data, (sector_t)i) != 0) {
                stress_pass = 0;
            }
        }
        if (stress_pass) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 13: STRESS - detect corruption in 500 sectors... ");
    {
        int detect_pass = 1;
        for (int i = 0; i < 500 && detect_pass; i++) {
            uint8_t data[SECTOR_SIZE];
            memset(data, (uint8_t)((i * 7) & 0xFF), SECTOR_SIZE);
            struct t10_pi_tuple pi;
            e2e_generate_pi(&pi, data, (sector_t)(i + 5000), (u16)i);
            /* Corrupt single byte at varying positions */
            data[i % SECTOR_SIZE] ^= 0x80;
            if (e2e_verify_pi(&pi, data, (sector_t)(i + 5000)) != -EIO) {
                detect_pass = 0;
            }
        }
        if (detect_pass) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 14: CRC determinism - same data gives same guard tag... ");
    {
        uint8_t data[SECTOR_SIZE];
        for (int i = 0; i < SECTOR_SIZE; i++) {
            data[i] = (uint8_t)((i * 17 + 31) & 0xFF);
        }
        struct t10_pi_tuple pi1, pi2, pi3;
        e2e_generate_pi(&pi1, data, 12345, 0x1111);
        e2e_generate_pi(&pi2, data, 12345, 0x1111);
        e2e_generate_pi(&pi3, data, 12345, 0x1111);
        if (pi1.guard_tag == pi2.guard_tag && pi2.guard_tag == pi3.guard_tag) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 15: Different data patterns produce different CRCs... ");
    {
        uint8_t data1[SECTOR_SIZE], data2[SECTOR_SIZE];
        memset(data1, 0x00, SECTOR_SIZE);
        memset(data2, 0x00, SECTOR_SIZE);
        data2[255] = 0x01;  /* Single bit difference in middle */
        struct t10_pi_tuple pi1, pi2;
        e2e_generate_pi(&pi1, data1, 100, 0x0000);
        e2e_generate_pi(&pi2, data2, 100, 0x0000);
        if (pi1.guard_tag != pi2.guard_tag) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (CRCs should differ)\\n");
    }

    printf("Test 16: Multi-bit corruption detection at sector boundaries... ");
    {
        int boundary_pass = 1;
        uint8_t data[SECTOR_SIZE];
        memset(data, 0xCC, SECTOR_SIZE);
        struct t10_pi_tuple pi;
        e2e_generate_pi(&pi, data, 999, 0xAAAA);
        /* Corrupt first and last bytes */
        data[0] ^= 0x01;
        data[SECTOR_SIZE - 1] ^= 0x01;
        if (e2e_verify_pi(&pi, data, 999) != -EIO) {
            boundary_pass = 0;
        }
        if (boundary_pass) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);

    /* Performance test */
    {
        struct timespec perf_ts_start, perf_ts_end;
        double perf_time;
        uint8_t perf_data[SECTOR_SIZE];
        struct t10_pi_tuple perf_pi;
        struct e2e_integrity_ctx perf_ctx;
        int perf_iterations = 50000;

        memset(perf_data, 0x55, SECTOR_SIZE);
        e2e_integrity_init(&perf_ctx, T10_PI_TYPE1);

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < perf_iterations; i++) {
            e2e_generate_pi(&perf_pi, perf_data, (sector_t)i, (u16)(i & 0xFFFF));
            e2e_verify_pi(&perf_pi, perf_data, (sector_t)i);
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
    ref_code = get_reference_code()

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_success, ref_output, ref_error = run_code(ref_code, tmpdir, 'reference')
        if not ref_success:
            # If reference fails, fall back to correctness-only evaluation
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
    test_code = '''
int e2e_integrity_init(struct e2e_integrity_ctx *ctx, unsigned int pi_type) {
    if (ctx == NULL) return -EINVAL;

    ctx->pi_type = pi_type;
    ctx->dif_enabled = false;
    ctx->app_tag = 0;

    return 0;
}

void e2e_generate_pi(struct t10_pi_tuple *pi, const void *data, sector_t sector, u16 app_tag) {
    /* Guard tag: CRC16 of data */
    pi->guard_tag = cpu_to_be16(crc_t10dif(0, data, SECTOR_SIZE));

    /* Application tag: caller-provided */
    pi->app_tag = cpu_to_be16(app_tag);

    /* Reference tag: lower 32 bits of sector number */
    pi->ref_tag = cpu_to_be32((u32)(sector & 0xFFFFFFFF));
}

int e2e_verify_pi(const struct t10_pi_tuple *pi, const void *data, sector_t sector) {
    u16 computed_crc;
    u32 expected_ref;

    /* Verify guard tag */
    computed_crc = crc_t10dif(0, data, SECTOR_SIZE);
    if (pi->guard_tag != cpu_to_be16(computed_crc))
        return -EIO;  /* Data corruption */

    /* Verify reference tag */
    expected_ref = (u32)(sector & 0xFFFFFFFF);
    if (pi->ref_tag != cpu_to_be32(expected_ref))
        return -EIO;  /* Misdirected write */

    return 0;
}
'''
    from output_structure import Response_structure
    response = Response_structure(code=test_code)
    result = evaluate_llm_response(response)
    print(f"Test result: {result}")
