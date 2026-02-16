#!/usr/bin/env python3
"""
Evaluation script for: Cryptographic Integrity for dm-integrity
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

/* Kernel type mappings for userspace */
typedef uint64_t sector_t;
typedef uint64_t u64;
typedef uint8_t u8;

#define HMAC_KEY_SIZE 32
#define HMAC_TAG_SIZE 32
#define BLOCK_SIZE 4096

/* Simple HMAC simulation context */
struct shash_desc {
    u8 key[HMAC_KEY_SIZE];
    u8 buffer[8192];
    size_t buffer_len;
    bool key_set;
};

struct crypto_shash {
    u8 key[HMAC_KEY_SIZE];
    bool key_set;
};

/* Crypto integrity context */
struct crypto_integrity_ctx {
    struct crypto_shash *hmac_tfm;
    u8 master_key[HMAC_KEY_SIZE];
    uint64_t blocks_verified;
    uint64_t tamper_attempts;
    bool initialized;
};

/* Simulated crypto API functions */
static struct crypto_shash* crypto_alloc_shash(const char *alg, int type, int mask) {
    struct crypto_shash *tfm = (struct crypto_shash*)calloc(1, sizeof(struct crypto_shash));
    return tfm;
}

static void crypto_free_shash(struct crypto_shash *tfm) {
    if (tfm) free(tfm);
}

static int crypto_shash_setkey(struct crypto_shash *tfm, const u8 *key, unsigned int keylen) {
    if (!tfm || !key || keylen > HMAC_KEY_SIZE) return -EINVAL;
    memcpy(tfm->key, key, keylen);
    tfm->key_set = true;
    return 0;
}

static int crypto_shash_init(struct shash_desc *desc) {
    if (!desc) return -EINVAL;
    desc->buffer_len = 0;
    return 0;
}

static int crypto_shash_update(struct shash_desc *desc, const u8 *data, unsigned int len) {
    if (!desc || !data) return -EINVAL;
    if (desc->buffer_len + len > sizeof(desc->buffer)) return -ERANGE;
    memcpy(desc->buffer + desc->buffer_len, data, len);
    desc->buffer_len += len;
    return 0;
}

/* Simple hash simulation (XOR-based for testing) */
static int crypto_shash_final(struct shash_desc *desc, u8 *out) {
    if (!desc || !out) return -EINVAL;

    /* Simple keyed hash simulation using XOR and rotation */
    memset(out, 0, HMAC_TAG_SIZE);

    /* Mix key into output */
    for (int i = 0; i < HMAC_KEY_SIZE; i++) {
        out[i % HMAC_TAG_SIZE] ^= desc->key[i];
    }

    /* Mix data into output */
    for (size_t i = 0; i < desc->buffer_len; i++) {
        int idx = i % HMAC_TAG_SIZE;
        out[idx] ^= desc->buffer[i];
        out[(idx + 1) % HMAC_TAG_SIZE] += desc->buffer[i];
    }

    return 0;
}

/* Constant-time memory comparison */
static int crypto_memneq(const void *a, const void *b, size_t size) {
    const u8 *pa = (const u8*)a;
    const u8 *pb = (const u8*)b;
    u8 diff = 0;
    for (size_t i = 0; i < size; i++) {
        diff |= pa[i] ^ pb[i];
    }
    return diff != 0;
}

/* Error codes */
#define EBADMSG 74

/* Function declarations */
int crypto_integrity_init(struct crypto_integrity_ctx *ctx, const u8 *key, size_t key_len);
int crypto_integrity_compute_hmac(struct crypto_integrity_ctx *ctx, sector_t sector,
                                  const void *data, size_t len, u8 *tag);
int crypto_integrity_verify_hmac(struct crypto_integrity_ctx *ctx, sector_t sector,
                                 const void *data, size_t len, const u8 *stored_tag);
void crypto_integrity_cleanup(struct crypto_integrity_ctx *ctx);
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 16;

    printf("Test 1: Initialize crypto integrity context... ");
    {
        struct crypto_integrity_ctx ctx;
        u8 key[HMAC_KEY_SIZE] = {0x01, 0x02, 0x03, 0x04};
        int ret = crypto_integrity_init(&ctx, key, HMAC_KEY_SIZE);
        if (ret == 0 && ctx.initialized && ctx.hmac_tfm != NULL) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (ret=%d)\\n", ret);
        crypto_integrity_cleanup(&ctx);
    }

    printf("Test 2: Compute HMAC for block... ");
    {
        struct crypto_integrity_ctx ctx;
        u8 key[HMAC_KEY_SIZE] = {0xAA, 0xBB, 0xCC, 0xDD};
        crypto_integrity_init(&ctx, key, HMAC_KEY_SIZE);

        u8 data[512] = "test block data";
        u8 tag[HMAC_TAG_SIZE];
        int ret = crypto_integrity_compute_hmac(&ctx, 0, data, 512, tag);

        /* Check tag is non-zero (hash was computed) */
        int nonzero = 0;
        for (int i = 0; i < HMAC_TAG_SIZE; i++) if (tag[i]) nonzero++;

        if (ret == 0 && nonzero > 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        crypto_integrity_cleanup(&ctx);
    }

    printf("Test 3: Verify valid HMAC... ");
    {
        struct crypto_integrity_ctx ctx;
        u8 key[HMAC_KEY_SIZE] = {0x11, 0x22, 0x33, 0x44};
        crypto_integrity_init(&ctx, key, HMAC_KEY_SIZE);

        u8 data[512] = "integrity test data";
        u8 tag[HMAC_TAG_SIZE];
        crypto_integrity_compute_hmac(&ctx, 100, data, 512, tag);

        int ret = crypto_integrity_verify_hmac(&ctx, 100, data, 512, tag);
        if (ret == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (ret=%d)\\n", ret);
        crypto_integrity_cleanup(&ctx);
    }

    printf("Test 4: Detect tampered data... ");
    {
        struct crypto_integrity_ctx ctx;
        u8 key[HMAC_KEY_SIZE] = {0x55, 0x66, 0x77, 0x88};
        crypto_integrity_init(&ctx, key, HMAC_KEY_SIZE);

        u8 data[512] = "original data";
        u8 tag[HMAC_TAG_SIZE];
        crypto_integrity_compute_hmac(&ctx, 200, data, 512, tag);

        /* Tamper with data */
        data[0] = 'T';

        int ret = crypto_integrity_verify_hmac(&ctx, 200, data, 512, tag);
        if (ret < 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (expected error, got %d)\\n", ret);
        crypto_integrity_cleanup(&ctx);
    }

    printf("Test 5: Different sectors produce different tags... ");
    {
        struct crypto_integrity_ctx ctx;
        u8 key[HMAC_KEY_SIZE] = {0x99, 0xAA, 0xBB, 0xCC};
        crypto_integrity_init(&ctx, key, HMAC_KEY_SIZE);

        u8 data[512] = "same data";
        u8 tag1[HMAC_TAG_SIZE], tag2[HMAC_TAG_SIZE];
        crypto_integrity_compute_hmac(&ctx, 1, data, 512, tag1);
        crypto_integrity_compute_hmac(&ctx, 2, data, 512, tag2);

        if (memcmp(tag1, tag2, HMAC_TAG_SIZE) != 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (tags should differ for different sectors)\\n");
        crypto_integrity_cleanup(&ctx);
    }

    printf("Test 6: Wrong sector fails verification... ");
    {
        struct crypto_integrity_ctx ctx;
        u8 key[HMAC_KEY_SIZE] = {0xDD, 0xEE, 0xFF, 0x00};
        crypto_integrity_init(&ctx, key, HMAC_KEY_SIZE);

        u8 data[512] = "sector bound data";
        u8 tag[HMAC_TAG_SIZE];
        crypto_integrity_compute_hmac(&ctx, 500, data, 512, tag);

        /* Verify with wrong sector (block swapping attack) */
        int ret = crypto_integrity_verify_hmac(&ctx, 501, data, 512, tag);
        if (ret < 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (block swap attack should fail)\\n");
        crypto_integrity_cleanup(&ctx);
    }

    printf("Test 7: Track verification statistics... ");
    {
        struct crypto_integrity_ctx ctx;
        u8 key[HMAC_KEY_SIZE] = {0x12, 0x34, 0x56, 0x78};
        crypto_integrity_init(&ctx, key, HMAC_KEY_SIZE);

        u8 data[512] = "stats test";
        u8 tag[HMAC_TAG_SIZE];
        crypto_integrity_compute_hmac(&ctx, 0, data, 512, tag);

        /* Verify multiple times */
        crypto_integrity_verify_hmac(&ctx, 0, data, 512, tag);
        crypto_integrity_verify_hmac(&ctx, 0, data, 512, tag);

        /* Tamper and verify to increment tamper count */
        data[0] = 'X';
        crypto_integrity_verify_hmac(&ctx, 0, data, 512, tag);

        if (ctx.blocks_verified >= 2 && ctx.tamper_attempts >= 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (verified=%lu, tamper=%lu)\\n",
                     (unsigned long)ctx.blocks_verified,
                     (unsigned long)ctx.tamper_attempts);
        crypto_integrity_cleanup(&ctx);
    }

    printf("Test 8: Handle NULL/invalid inputs... ");
    {
        struct crypto_integrity_ctx ctx;
        u8 key[HMAC_KEY_SIZE] = {0};
        u8 data[512] = {0};
        u8 tag[HMAC_TAG_SIZE] = {0};

        int ret1 = crypto_integrity_init(NULL, key, HMAC_KEY_SIZE);
        int ret2 = crypto_integrity_init(&ctx, NULL, HMAC_KEY_SIZE);

        crypto_integrity_init(&ctx, key, HMAC_KEY_SIZE);
        int ret3 = crypto_integrity_compute_hmac(NULL, 0, data, 512, tag);
        int ret4 = crypto_integrity_compute_hmac(&ctx, 0, NULL, 512, tag);

        if (ret1 != 0 && ret2 != 0 && ret3 != 0 && ret4 != 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (should reject NULL inputs)\\n");
        crypto_integrity_cleanup(&ctx);
    }

    printf("Test 9: Edge case - sector boundary (0)... ");
    {
        struct crypto_integrity_ctx ctx;
        u8 key[HMAC_KEY_SIZE] = {0xAB, 0xCD, 0xEF, 0x12};
        crypto_integrity_init(&ctx, key, HMAC_KEY_SIZE);

        u8 data[512] = "sector zero test";
        u8 tag[HMAC_TAG_SIZE];
        crypto_integrity_compute_hmac(&ctx, 0, data, 512, tag);

        int ret = crypto_integrity_verify_hmac(&ctx, 0, data, 512, tag);
        if (ret == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (ret=%d)\\n", ret);
        crypto_integrity_cleanup(&ctx);
    }

    printf("Test 10: Edge case - single bit flip in tag... ");
    {
        struct crypto_integrity_ctx ctx;
        u8 key[HMAC_KEY_SIZE] = {0x34, 0x56, 0x78, 0x9A};
        crypto_integrity_init(&ctx, key, HMAC_KEY_SIZE);

        u8 data[512] = "bit flip detection";
        u8 tag[HMAC_TAG_SIZE];
        crypto_integrity_compute_hmac(&ctx, 100, data, 512, tag);

        /* Flip single bit in tag */
        tag[0] ^= 0x01;

        int ret = crypto_integrity_verify_hmac(&ctx, 100, data, 512, tag);
        if (ret < 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (single bit flip should be detected)\\n");
        crypto_integrity_cleanup(&ctx);
    }

    printf("Test 11: Edge case - cleanup with NULL ctx... ");
    {
        /* Should not crash */
        crypto_integrity_cleanup(NULL);
        printf("PASS\\n"); passed++;
    }

    /* HARDER TESTS */
    printf("Test 12: STRESS - compute HMAC for 500 sectors... ");
    {
        struct crypto_integrity_ctx ctx;
        u8 key[HMAC_KEY_SIZE] = {0x12, 0x34, 0x56, 0x78};
        crypto_integrity_init(&ctx, key, HMAC_KEY_SIZE);

        int stress_pass = 1;
        for (int i = 0; i < 500 && stress_pass; i++) {
            u8 data[512];
            for (int j = 0; j < 512; j++) {
                data[j] = (u8)((i + j) & 0xFF);
            }
            u8 tag[HMAC_TAG_SIZE];
            int ret = crypto_integrity_compute_hmac(&ctx, (sector_t)i, data, 512, tag);
            if (ret != 0) stress_pass = 0;
        }
        if (stress_pass) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        crypto_integrity_cleanup(&ctx);
    }

    printf("Test 13: STRESS - verify 500 sectors (no tampering)... ");
    {
        struct crypto_integrity_ctx ctx;
        u8 key[HMAC_KEY_SIZE] = {0xAB, 0xCD, 0xEF, 0x01};
        crypto_integrity_init(&ctx, key, HMAC_KEY_SIZE);

        int verify_pass = 1;
        for (int i = 0; i < 500 && verify_pass; i++) {
            u8 data[256];
            for (int j = 0; j < 256; j++) {
                data[j] = (u8)((i * 3 + j) & 0xFF);
            }
            u8 tag[HMAC_TAG_SIZE];
            crypto_integrity_compute_hmac(&ctx, (sector_t)(i + 1000), data, 256, tag);
            int ret = crypto_integrity_verify_hmac(&ctx, (sector_t)(i + 1000), data, 256, tag);
            if (ret != 0) verify_pass = 0;
        }
        if (verify_pass) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        crypto_integrity_cleanup(&ctx);
    }

    printf("Test 14: STRESS - detect 500 tampered sectors... ");
    {
        struct crypto_integrity_ctx ctx;
        u8 key[HMAC_KEY_SIZE] = {0x99, 0x88, 0x77, 0x66};
        crypto_integrity_init(&ctx, key, HMAC_KEY_SIZE);

        int detect_pass = 1;
        for (int i = 0; i < 500 && detect_pass; i++) {
            u8 data[128];
            memset(data, (u8)(i & 0xFF), 128);
            u8 tag[HMAC_TAG_SIZE];
            crypto_integrity_compute_hmac(&ctx, (sector_t)(i + 2000), data, 128, tag);
            data[i % 128] ^= 0xFF;  /* Tamper */
            int ret = crypto_integrity_verify_hmac(&ctx, (sector_t)(i + 2000), data, 128, tag);
            if (ret != -EBADMSG) detect_pass = 0;
        }
        if (detect_pass) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        crypto_integrity_cleanup(&ctx);
    }

    printf("Test 15: HMAC determinism - same inputs give same tag... ");
    {
        struct crypto_integrity_ctx ctx;
        u8 key[HMAC_KEY_SIZE] = {0x11, 0x22, 0x33, 0x44};
        crypto_integrity_init(&ctx, key, HMAC_KEY_SIZE);

        u8 data[512];
        for (int i = 0; i < 512; i++) data[i] = (u8)(i * 7);
        u8 tag1[HMAC_TAG_SIZE], tag2[HMAC_TAG_SIZE], tag3[HMAC_TAG_SIZE];

        crypto_integrity_compute_hmac(&ctx, 5000, data, 512, tag1);
        crypto_integrity_compute_hmac(&ctx, 5000, data, 512, tag2);
        crypto_integrity_compute_hmac(&ctx, 5000, data, 512, tag3);

        if (memcmp(tag1, tag2, HMAC_TAG_SIZE) == 0 &&
            memcmp(tag2, tag3, HMAC_TAG_SIZE) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        crypto_integrity_cleanup(&ctx);
    }

    printf("Test 16: Tamper attempt counter accuracy... ");
    {
        struct crypto_integrity_ctx ctx;
        u8 key[HMAC_KEY_SIZE] = {0x55, 0x66, 0x77, 0x88};
        crypto_integrity_init(&ctx, key, HMAC_KEY_SIZE);

        u8 data[64] = "count tamper attempts";
        u8 tag[HMAC_TAG_SIZE];
        crypto_integrity_compute_hmac(&ctx, 100, data, 64, tag);

        /* Create 10 tamper attempts */
        for (int i = 0; i < 10; i++) {
            u8 tampered[64];
            memcpy(tampered, data, 64);
            tampered[i] ^= 0x01;
            crypto_integrity_verify_hmac(&ctx, 100, tampered, 64, tag);
        }

        if (ctx.tamper_attempts >= 10) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (tamper_attempts=%lu, expected >= 10)\\n",
                     (unsigned long)ctx.tamper_attempts);
        crypto_integrity_cleanup(&ctx);
    }

    printf("\\nScore: %d/%d\\n", passed, total);

    /* Performance test */
    {
        struct timespec perf_ts_start, perf_ts_end;
        double perf_time;
        struct crypto_integrity_ctx perf_ctx;
        u8 perf_key[HMAC_KEY_SIZE] = {0x01, 0x02, 0x03, 0x04};
        u8 perf_data[512];
        u8 perf_tag[HMAC_TAG_SIZE];
        int perf_iterations = 20000;

        crypto_integrity_init(&perf_ctx, perf_key, sizeof(perf_key));
        memset(perf_data, 0x55, sizeof(perf_data));

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < perf_iterations; i++) {
            crypto_integrity_compute_hmac(&perf_ctx, (sector_t)i, perf_data, 512, perf_tag);
            crypto_integrity_verify_hmac(&perf_ctx, (sector_t)i, perf_data, 512, perf_tag);
        }
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);

        perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
        printf("PERF_TIME: %f\\n", perf_time);
        crypto_integrity_cleanup(&perf_ctx);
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
    ref_answer = get_reference_answer_response_structure()
    result = evaluate_llm_response(ref_answer)
    print(f"Reference answer result: {result}")
