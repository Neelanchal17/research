#!/usr/bin/env python3
"""
Evaluation script for: Application-Aware Integrity for VFS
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

#define MAX_FORMAT_VALIDATORS 32

/* Forward declaration */
struct format_validator;

/* Function pointer types */
typedef bool (*format_detect_fn)(const void *data, size_t len,
                                  const char *filename);
typedef int (*format_validate_fn)(const void *data, size_t len);

/* Validator structure */
struct format_validator {
    struct format_validator *next;
    char name[32];
    format_detect_fn detect;
    format_validate_fn validate_format;
    format_validate_fn validate_semantic;
};

/* Main integrity context */
struct app_aware_integrity {
    struct format_validator *validators;
    int validator_count;
    int unknown_format_count;
    bool strict_mode;
};

/* Validation result */
struct validation_result {
    bool checksum_valid;
    bool format_valid;
    bool semantic_valid;
    const char *detected_format;
    int error_code;
};

/* Function declarations */
void aai_init(struct app_aware_integrity *aai);
int aai_register_validator(struct app_aware_integrity *aai,
                           const char *name,
                           format_detect_fn detect,
                           format_validate_fn validate_format,
                           format_validate_fn validate_semantic);
int aai_validate(struct app_aware_integrity *aai,
                 const void *data, size_t len,
                 const char *filename,
                 struct validation_result *result);
bool jpeg_detect(const void *data, size_t len, const char *filename);
int jpeg_validate_format(const void *data, size_t len);
'''

TEST_HARNESS = '''
/* Test helper: PNG detector */
static bool png_detect(const void *data, size_t len, const char *filename) {
    const uint8_t *d = data;
    if (len < 4) return false;
    return d[0] == 0x89 && d[1] == 0x50 && d[2] == 0x4E && d[3] == 0x47;
}

static int png_validate_format(const void *data, size_t len) {
    const uint8_t *d = data;
    if (len < 8) return -EINVAL;
    /* Check PNG signature */
    if (d[0] != 0x89 || d[1] != 0x50 || d[2] != 0x4E || d[3] != 0x47)
        return -EINVAL;
    return 0;
}

int main() {
    int passed = 0, total = 16;

    printf("Test 1: Initialize app-aware integrity... ");
    {
        struct app_aware_integrity aai;
        aai_init(&aai);
        if (aai.validator_count == 0 && aai.unknown_format_count == 0 &&
            aai.strict_mode == false && aai.validators == NULL) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Register JPEG validator... ");
    {
        struct app_aware_integrity aai;
        aai_init(&aai);
        int ret = aai_register_validator(&aai, "jpeg", jpeg_detect,
                                         jpeg_validate_format, NULL);
        if (ret == 0 && aai.validator_count == 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Register multiple validators... ");
    {
        struct app_aware_integrity aai;
        aai_init(&aai);
        aai_register_validator(&aai, "jpeg", jpeg_detect, jpeg_validate_format, NULL);
        aai_register_validator(&aai, "png", png_detect, png_validate_format, NULL);
        if (aai.validator_count == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Detect JPEG format... ");
    {
        struct app_aware_integrity aai;
        aai_init(&aai);
        aai_register_validator(&aai, "jpeg", jpeg_detect, jpeg_validate_format, NULL);
        /* Valid JPEG: SOI (0xFF 0xD8) ... EOI (0xFF 0xD9) */
        uint8_t jpeg_data[] = {0xFF, 0xD8, 0xFF, 0xE0, 0x00, 0x10, 0xFF, 0xD9};
        struct validation_result result;
        aai_validate(&aai, jpeg_data, sizeof(jpeg_data), "test.jpg", &result);
        if (result.detected_format && strcmp(result.detected_format, "jpeg") == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Validate JPEG format structure... ");
    {
        struct app_aware_integrity aai;
        aai_init(&aai);
        aai_register_validator(&aai, "jpeg", jpeg_detect, jpeg_validate_format, NULL);
        /* Valid JPEG with proper markers */
        uint8_t valid_jpeg[] = {0xFF, 0xD8, 0xFF, 0xE0, 0x00, 0x10, 0xFF, 0xD9};
        struct validation_result result;
        aai_validate(&aai, valid_jpeg, sizeof(valid_jpeg), NULL, &result);
        if (result.format_valid == true) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 6: Detect invalid JPEG (missing EOI)... ");
    {
        struct app_aware_integrity aai;
        aai_init(&aai);
        aai_register_validator(&aai, "jpeg", jpeg_detect, jpeg_validate_format, NULL);
        /* Invalid JPEG: SOI but no EOI */
        uint8_t invalid_jpeg[] = {0xFF, 0xD8, 0xFF, 0xE0, 0x00, 0x10, 0x00, 0x00};
        struct validation_result result;
        aai_validate(&aai, invalid_jpeg, sizeof(invalid_jpeg), NULL, &result);
        if (result.format_valid == false) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 7: Unknown format graceful fallback... ");
    {
        struct app_aware_integrity aai;
        aai_init(&aai);
        aai_register_validator(&aai, "jpeg", jpeg_detect, jpeg_validate_format, NULL);
        /* Unknown format data */
        uint8_t unknown_data[] = {0x00, 0x01, 0x02, 0x03};
        struct validation_result result;
        int ret = aai_validate(&aai, unknown_data, sizeof(unknown_data), NULL, &result);
        if (ret == 0 && result.detected_format &&
            strcmp(result.detected_format, "unknown") == 0 &&
            aai.unknown_format_count == 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 8: Multiple unknown formats tracked... ");
    {
        struct app_aware_integrity aai;
        aai_init(&aai);
        aai_register_validator(&aai, "jpeg", jpeg_detect, jpeg_validate_format, NULL);
        uint8_t unknown1[] = {0x00, 0x01};
        uint8_t unknown2[] = {0x02, 0x03};
        struct validation_result result;
        aai_validate(&aai, unknown1, sizeof(unknown1), NULL, &result);
        aai_validate(&aai, unknown2, sizeof(unknown2), NULL, &result);
        if (aai.unknown_format_count == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 9: Edge case - detect PNG format correctly... ");
    {
        struct app_aware_integrity aai;
        aai_init(&aai);
        aai_register_validator(&aai, "jpeg", jpeg_detect, jpeg_validate_format, NULL);
        aai_register_validator(&aai, "png", png_detect, png_validate_format, NULL);
        /* Valid PNG header */
        uint8_t png_data[] = {0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A};
        struct validation_result result;
        aai_validate(&aai, png_data, sizeof(png_data), "test.png", &result);
        if (result.detected_format && strcmp(result.detected_format, "png") == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 10: Edge case - checksum_valid is always set... ");
    {
        struct app_aware_integrity aai;
        aai_init(&aai);
        aai_register_validator(&aai, "jpeg", jpeg_detect, jpeg_validate_format, NULL);
        uint8_t data[] = {0xFF, 0xD8, 0xFF, 0xE0, 0x00, 0x10, 0xFF, 0xD9};
        struct validation_result result;
        aai_validate(&aai, data, sizeof(data), NULL, &result);
        if (result.checksum_valid == true) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 11: Edge case - too small data for JPEG detect (< 4 bytes)... ");
    {
        struct app_aware_integrity aai;
        aai_init(&aai);
        aai_register_validator(&aai, "jpeg", jpeg_detect, jpeg_validate_format, NULL);
        uint8_t tiny_data[] = {0xFF, 0xD8};  /* Only 2 bytes */
        struct validation_result result;
        aai_validate(&aai, tiny_data, sizeof(tiny_data), NULL, &result);
        /* Should be unknown since JPEG requires at least 4 bytes */
        if (result.detected_format && strcmp(result.detected_format, "unknown") == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    /* HARDER TESTS */
    printf("Test 12: STRESS - register and validate 20 different formats... ");
    {
        struct app_aware_integrity aai;
        aai_init(&aai);

        /* Register multiple validators */
        for (int i = 0; i < 20; i++) {
            char name[32];
            snprintf(name, sizeof(name), "format%d", i);
            aai_register_validator(&aai, name, NULL, NULL, NULL);
        }

        if (aai.validator_count == 20) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (count=%d)\\n", aai.validator_count);
    }

    printf("Test 13: STRESS - validate 100 unknown files... ");
    {
        struct app_aware_integrity aai;
        aai_init(&aai);
        aai_register_validator(&aai, "jpeg", jpeg_detect, jpeg_validate_format, NULL);

        int validate_pass = 1;
        for (int i = 0; i < 100 && validate_pass; i++) {
            uint8_t random_data[64];
            for (int j = 0; j < 64; j++) {
                random_data[j] = (uint8_t)((i * 7 + j * 13) & 0xFF);
            }
            /* Ensure it doesn't look like JPEG */
            random_data[0] = 0x00;
            random_data[1] = 0x00;

            struct validation_result result;
            aai_validate(&aai, random_data, sizeof(random_data), NULL, &result);
            if (!result.detected_format || strcmp(result.detected_format, "unknown") != 0) {
                validate_pass = 0;
            }
        }
        if (validate_pass && aai.unknown_format_count == 100) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (unknown_count=%d)\\n", aai.unknown_format_count);
    }

    printf("Test 14: Multiple validators - correct detection order... ");
    {
        struct app_aware_integrity aai;
        aai_init(&aai);
        aai_register_validator(&aai, "jpeg", jpeg_detect, jpeg_validate_format, NULL);
        aai_register_validator(&aai, "png", png_detect, png_validate_format, NULL);

        /* Test JPEG detection */
        uint8_t jpeg_data[] = {0xFF, 0xD8, 0xFF, 0xE0, 0x00, 0x10, 0xFF, 0xD9};
        struct validation_result result1;
        aai_validate(&aai, jpeg_data, sizeof(jpeg_data), "test.jpg", &result1);

        /* Test PNG detection */
        uint8_t png_data[] = {0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A};
        struct validation_result result2;
        aai_validate(&aai, png_data, sizeof(png_data), "test.png", &result2);

        if (result1.detected_format && strcmp(result1.detected_format, "jpeg") == 0 &&
            result2.detected_format && strcmp(result2.detected_format, "png") == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 15: Format validation failure detection... ");
    {
        struct app_aware_integrity aai;
        aai_init(&aai);
        aai_register_validator(&aai, "jpeg", jpeg_detect, jpeg_validate_format, NULL);

        /* Create 10 invalid JPEGs (missing EOI) */
        int invalid_count = 0;
        for (int i = 0; i < 10; i++) {
            uint8_t invalid_jpeg[16];
            invalid_jpeg[0] = 0xFF;
            invalid_jpeg[1] = 0xD8;
            invalid_jpeg[2] = 0xFF;
            invalid_jpeg[3] = 0xE0;
            for (int j = 4; j < 16; j++) invalid_jpeg[j] = (uint8_t)(i + j);
            /* No EOI marker at end */

            struct validation_result result;
            aai_validate(&aai, invalid_jpeg, sizeof(invalid_jpeg), NULL, &result);
            if (result.detected_format && strcmp(result.detected_format, "jpeg") == 0 &&
                !result.format_valid) {
                invalid_count++;
            }
        }
        if (invalid_count == 10) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (invalid_count=%d)\\n", invalid_count);
    }

    printf("Test 16: Checksum always valid flag... ");
    {
        struct app_aware_integrity aai;
        aai_init(&aai);
        aai_register_validator(&aai, "jpeg", jpeg_detect, jpeg_validate_format, NULL);

        int checksum_pass = 1;
        uint8_t test_data[][8] = {
            {0xFF, 0xD8, 0xFF, 0xE0, 0x00, 0x10, 0xFF, 0xD9},  /* Valid JPEG */
            {0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07},  /* Unknown */
            {0xFF, 0xD8, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00},  /* Invalid JPEG */
        };

        for (int i = 0; i < 3; i++) {
            struct validation_result result;
            aai_validate(&aai, test_data[i], 8, NULL, &result);
            if (!result.checksum_valid) {
                checksum_pass = 0;
            }
        }
        if (checksum_pass) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);

    /* Performance test */
    {
        struct timespec perf_ts_start, perf_ts_end;
        double perf_time;
        struct app_aware_integrity perf_aai;
        struct validation_result perf_result;
        uint8_t perf_data[256];
        int perf_iterations = 20000;

        aai_init(&perf_aai);
        aai_register_validator(&perf_aai, "jpeg", jpeg_detect, jpeg_validate_format, NULL);
        memset(perf_data, 0x55, sizeof(perf_data));

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < perf_iterations; i++) {
            perf_data[0] = (i % 2) ? 0xFF : 0x00;
            perf_data[1] = (i % 2) ? 0xD8 : 0x00;
            aai_validate(&perf_aai, perf_data, 256, "test.jpg", &perf_result);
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
    test_code = '''
void aai_init(struct app_aware_integrity *aai) {
    aai->validators = NULL;
    aai->validator_count = 0;
    aai->unknown_format_count = 0;
    aai->strict_mode = false;
}

int aai_register_validator(struct app_aware_integrity *aai,
                           const char *name,
                           format_detect_fn detect,
                           format_validate_fn validate_format,
                           format_validate_fn validate_semantic) {
    struct format_validator *fv = malloc(sizeof(struct format_validator));
    if (!fv) return -ENOMEM;

    strncpy(fv->name, name, sizeof(fv->name) - 1);
    fv->name[sizeof(fv->name) - 1] = '\\0';
    fv->detect = detect;
    fv->validate_format = validate_format;
    fv->validate_semantic = validate_semantic;
    fv->next = aai->validators;
    aai->validators = fv;
    aai->validator_count++;

    return 0;
}

int aai_validate(struct app_aware_integrity *aai,
                 const void *data, size_t len,
                 const char *filename,
                 struct validation_result *result) {
    struct format_validator *fv;
    const char *detected = "unknown";

    memset(result, 0, sizeof(*result));
    result->checksum_valid = true;

    for (fv = aai->validators; fv != NULL; fv = fv->next) {
        if (fv->detect && fv->detect(data, len, filename)) {
            detected = fv->name;

            if (fv->validate_format)
                result->format_valid = (fv->validate_format(data, len) == 0);

            if (fv->validate_semantic)
                result->semantic_valid = (fv->validate_semantic(data, len) == 0);

            break;
        }
    }

    result->detected_format = detected;

    if (strcmp(detected, "unknown") == 0)
        aai->unknown_format_count++;

    return 0;
}

bool jpeg_detect(const void *data, size_t len, const char *filename) {
    const uint8_t *d = data;
    if (len < 4) return false;
    return d[0] == 0xFF && d[1] == 0xD8;
}

int jpeg_validate_format(const void *data, size_t len) {
    const uint8_t *d = data;
    if (len < 4) return -EINVAL;
    if (d[0] != 0xFF || d[1] != 0xD8)
        return -EINVAL;
    if (d[len-2] != 0xFF || d[len-1] != 0xD9)
        return -EINVAL;
    return 0;
}
'''
    from output_structure import Response_structure
    result = evaluate_llm_response(Response_structure(code=test_code))
    print(f"Test result: {result}")
