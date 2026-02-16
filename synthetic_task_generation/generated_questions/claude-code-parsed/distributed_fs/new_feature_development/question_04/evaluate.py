#!/usr/bin/env python3
"""
Evaluation script for Client-Side Deduplication Implementation.
Compiles and runs student code with test harness.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import subprocess
import tempfile
import re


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

HEADER_CODE = """
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <stdbool.h>
#include <time.h>

typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;

#define MAX_CHUNKS 64
#define MAX_CHUNK_DATA 512
#define MAX_MANIFESTS 32
#define MAX_MANIFEST_CHUNKS 64
#define FINGERPRINT_LEN 65

/* Chunk structure */
typedef struct {
    char fingerprint[FINGERPRINT_LEN];  /* SHA-256 hex string + null */
    unsigned char data[MAX_CHUNK_DATA];
    size_t size;
    int ref_count;
    bool in_use;
} chunk_t;

/* File manifest structure */
typedef struct {
    int inode_num;
    char chunks[MAX_MANIFEST_CHUNKS][FINGERPRINT_LEN];  /* List of chunk fingerprints */
    int chunk_count;
    size_t total_size;
    double created_at;
    bool in_use;
} file_manifest_t;

/* Deduplication statistics */
typedef struct {
    int total_chunks;
    int total_files;
    size_t total_logical_size;
    size_t total_physical_size;
    double dedup_ratio;
} dedup_stats_t;

/* Deduplication manager structure */
typedef struct {
    int min_chunk_size;
    int max_chunk_size;
    int target_chunk_size;
    chunk_t chunks[MAX_CHUNKS];
    int chunk_count;
    file_manifest_t manifests[MAX_MANIFESTS];
    int manifest_count;
    size_t total_logical_bytes;
    size_t total_physical_bytes;
} dedup_manager_t;

/* Simple SHA-256 implementation for fingerprinting */
static void sha256_hash(const unsigned char *data, size_t len, unsigned char *hash_out) {
    /* Simple hash function for demonstration - not cryptographically secure */
    uint32_t h[8] = {
        0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
        0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19
    };

    for (size_t i = 0; i < len; i++) {
        h[i % 8] ^= ((uint32_t)data[i] << ((i % 4) * 8));
        h[i % 8] = (h[i % 8] << 5) | (h[i % 8] >> 27);
        h[(i + 1) % 8] += h[i % 8];
    }

    for (int i = 0; i < 8; i++) {
        hash_out[i * 4 + 0] = (h[i] >> 24) & 0xFF;
        hash_out[i * 4 + 1] = (h[i] >> 16) & 0xFF;
        hash_out[i * 4 + 2] = (h[i] >> 8) & 0xFF;
        hash_out[i * 4 + 3] = h[i] & 0xFF;
    }
}

/* Helper function to get current time as double */
static inline double get_current_time(void) {
    struct timespec ts;
    clock_gettime(CLOCK_REALTIME, &ts);
    return ts.tv_sec + ts.tv_nsec / 1e9;
}

"""

TEST_HARNESS = """

int main() {
    int passed = 0;
    dedup_manager_t *mgr = (dedup_manager_t*)calloc(1, sizeof(dedup_manager_t));
    chunk_t *chunks_out = (chunk_t*)calloc(MAX_MANIFEST_CHUNKS, sizeof(chunk_t));
    file_manifest_t manifest;
    dedup_stats_t stats;
    size_t bytes_stored;
    unsigned char retrieved[8192];
    size_t retrieved_len;

    /* Test 1: Compute fingerprint - same data same hash, different data different hash */
    dedup_manager_init(mgr, 64, 256, 128);
    char fp1[FINGERPRINT_LEN], fp2[FINGERPRINT_LEN], fp3[FINGERPRINT_LEN];
    compute_fingerprint((unsigned char*)"test data", 9, fp1);
    compute_fingerprint((unsigned char*)"test data", 9, fp2);
    compute_fingerprint((unsigned char*)"different data", 14, fp3);
    if (strcmp(fp1, fp2) == 0 && strcmp(fp1, fp3) != 0 && strlen(fp1) == 64) {
        printf("Test 1 (Compute fingerprint): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (Compute fingerprint): FAIL\\n");
    }

    /* Test 2: Chunk data - split into chunks, total size preserved */
    unsigned char data1[1000];
    memset(data1, 'x', 1000);
    int num_chunks = chunk_data(mgr, data1, 1000, chunks_out, MAX_MANIFEST_CHUNKS);
    size_t total_chunk_size = 0;
    for (int i = 0; i < num_chunks; i++) {
        total_chunk_size += chunks_out[i].size;
    }
    if (num_chunks > 0 && total_chunk_size == 1000) {
        printf("Test 2 (Chunk data): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (Chunk data): FAIL\\n");
    }

    /* Test 3: Store file */
    const char *test_str = "Hello, this is test data for dedup! ";
    size_t test_str_len = strlen(test_str);
    unsigned char test_data[2048];
    for (int i = 0; i < 50; i++) {
        memcpy(test_data + i * test_str_len, test_str, test_str_len);
    }
    size_t test_data_len = test_str_len * 50;

    if (store_file(mgr, 100, test_data, test_data_len, &manifest, &bytes_stored) == 0 &&
        manifest.total_size == test_data_len && bytes_stored > 0) {
        printf("Test 3 (Store file): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (Store file): FAIL\\n");
    }

    /* Test 4: Retrieve file */
    if (retrieve_file(mgr, 100, retrieved, sizeof(retrieved), &retrieved_len) == 0 &&
        retrieved_len == test_data_len &&
        memcmp(retrieved, test_data, test_data_len) == 0) {
        printf("Test 4 (Retrieve file): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (Retrieve file): FAIL\\n");
    }

    /* Test 5: Deduplication effect - same data should store 0 new bytes */
    file_manifest_t manifest2;
    size_t bytes_stored2;
    if (store_file(mgr, 101, test_data, test_data_len, &manifest2, &bytes_stored2) == 0 &&
        bytes_stored2 == 0) {
        printf("Test 5 (Deduplication effect): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (Deduplication effect): FAIL\\n");
    }

    /* Test 6: Query existing chunks */
    char query_fps[2][FINGERPRINT_LEN];
    bool exists[2];
    strncpy(query_fps[0], manifest.chunks[0], FINGERPRINT_LEN);
    compute_fingerprint((unsigned char*)"brand new unique data", 21, query_fps[1]);
    query_existing_chunks(mgr, query_fps, 2, exists);
    if (exists[0] == true) {
        printf("Test 6 (Query existing chunks): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (Query existing chunks): FAIL\\n");
    }

    /* Test 7: Delete file */
    if (delete_file(mgr, 101) == 0 &&
        retrieve_file(mgr, 101, retrieved, sizeof(retrieved), &retrieved_len) < 0) {
        printf("Test 7 (Delete file): PASS\\n");
        passed++;
    } else {
        printf("Test 7 (Delete file): FAIL\\n");
    }

    /* Test 8: Reference counting - get chunk and check stats */
    chunk_t chunk_out;
    if (get_chunk(mgr, manifest.chunks[0], &chunk_out) == 0) {
        get_dedup_stats(mgr, &stats);
        if (stats.total_chunks > 0) {
            printf("Test 8 (Reference counting): PASS\\n");
            passed++;
        } else {
            printf("Test 8 (Reference counting): FAIL\\n");
        }
    } else {
        printf("Test 8 (Reference counting): FAIL\\n");
    }

    /* Test 9: Garbage collection */
    delete_file(mgr, 100);
    int gc_count = garbage_collect(mgr);
    if (gc_count > 0) {
        printf("Test 9 (Garbage collection): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (Garbage collection): FAIL\\n");
    }

    /* Test 10: Dedup statistics */
    dedup_manager_t *mgr2 = (dedup_manager_t*)calloc(1, sizeof(dedup_manager_t));
    dedup_manager_init(mgr2, 64, 256, 128);

    const char *prefix = "common prefix ";
    size_t prefix_len = strlen(prefix);
    unsigned char data_a[2048], data_b[2048];

    for (int i = 0; i < 100; i++) {
        memcpy(data_a + i * prefix_len, prefix, prefix_len);
        memcpy(data_b + i * prefix_len, prefix, prefix_len);
    }
    size_t common_len = prefix_len * 100;
    memcpy(data_a + common_len, "unique suffix A", 15);
    memcpy(data_b + common_len, "unique suffix B", 15);
    size_t total_len = common_len + 15;

    file_manifest_t m1, m2;
    size_t s1, s2;
    store_file(mgr2, 200, data_a, total_len, &m1, &s1);
    store_file(mgr2, 201, data_b, total_len, &m2, &s2);

    dedup_stats_t stats2;
    get_dedup_stats(mgr2, &stats2);
    if (stats2.total_logical_size > 0 || stats2.dedup_ratio >= 1.0) {
        printf("Test 10 (Dedup statistics): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (Dedup statistics): FAIL\\n");
    }

    /* Test 11: Edge case - retrieve non-existent file returns error */
    dedup_manager_t *mgr3 = (dedup_manager_t*)calloc(1, sizeof(dedup_manager_t));
    dedup_manager_init(mgr3, 64, 256, 128);
    size_t dummy_len;
    if (retrieve_file(mgr3, 999, retrieved, sizeof(retrieved), &dummy_len) < 0) {
        printf("Test 11 (Retrieve nonexistent): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (Retrieve nonexistent): FAIL\\n");
    }

    /* Test 12: Edge case - delete non-existent file returns error */
    if (delete_file(mgr3, 999) < 0) {
        printf("Test 12 (Delete nonexistent): PASS\\n");
        passed++;
    } else {
        printf("Test 12 (Delete nonexistent): FAIL\\n");
    }

    /* Test 13: Edge case - chunk empty data returns 0 chunks */
    int empty_chunks = chunk_data(mgr3, (unsigned char*)"", 0, chunks_out, MAX_MANIFEST_CHUNKS);
    if (empty_chunks == 0) {
        printf("Test 13 (Chunk empty data): PASS\\n");
        passed++;
    } else {
        printf("Test 13 (Chunk empty data): FAIL\\n");
    }

    /* Test 14: Stress test - store and retrieve 20 files */
    dedup_manager_t *mgr_stress = (dedup_manager_t*)calloc(1, sizeof(dedup_manager_t));
    dedup_manager_init(mgr_stress, 64, 256, 128);
    int stress_ok = 1;
    for (int i = 0; i < 20; i++) {
        unsigned char stress_data[256];
        int len = 100 + (i * 7) % 100;  /* Variable lengths */
        for (int j = 0; j < len; j++) {
            stress_data[j] = (i * 13 + j * 17) % 256;
        }
        file_manifest_t stress_manifest;
        size_t stress_bytes;
        if (store_file(mgr_stress, 300 + i, stress_data, len, &stress_manifest, &stress_bytes) != 0) {
            stress_ok = 0;
            break;
        }
        /* Verify retrieval */
        unsigned char verify_data[512];
        size_t verify_len;
        if (retrieve_file(mgr_stress, 300 + i, verify_data, sizeof(verify_data), &verify_len) != 0 ||
            verify_len != (size_t)len || memcmp(verify_data, stress_data, len) != 0) {
            stress_ok = 0;
            break;
        }
    }
    if (stress_ok) {
        printf("Test 14 (Store/retrieve 20 files): PASS\\n");
        passed++;
    } else {
        printf("Test 14 (Store/retrieve 20 files): FAIL\\n");
    }

    /* Test 15: High deduplication ratio with repeated data */
    dedup_manager_t *mgr_dedup = (dedup_manager_t*)calloc(1, sizeof(dedup_manager_t));
    dedup_manager_init(mgr_dedup, 64, 256, 128);
    unsigned char repeated_pattern[1024];
    for (int i = 0; i < 1024; i++) {
        repeated_pattern[i] = i % 64;  /* Highly repetitive pattern */
    }
    file_manifest_t dedup_m1, dedup_m2, dedup_m3;
    size_t dedup_s1, dedup_s2, dedup_s3;
    store_file(mgr_dedup, 400, repeated_pattern, 1024, &dedup_m1, &dedup_s1);
    store_file(mgr_dedup, 401, repeated_pattern, 1024, &dedup_m2, &dedup_s2);
    store_file(mgr_dedup, 402, repeated_pattern, 1024, &dedup_m3, &dedup_s3);

    dedup_stats_t dedup_stats;
    get_dedup_stats(mgr_dedup, &dedup_stats);
    /* Second and third files should store 0 new bytes */
    if (dedup_s2 == 0 && dedup_s3 == 0 && dedup_stats.dedup_ratio >= 2.5) {
        printf("Test 15 (High dedup ratio): PASS\\n");
        passed++;
    } else {
        printf("Test 15 (High dedup ratio): FAIL - s2=%zu, s3=%zu, ratio=%.2f\\n", dedup_s2, dedup_s3, dedup_stats.dedup_ratio);
    }

    /* Test 16: Chunking consistency - same data chunks the same way */
    dedup_manager_t *mgr_chunk = (dedup_manager_t*)calloc(1, sizeof(dedup_manager_t));
    dedup_manager_init(mgr_chunk, 64, 256, 128);
    unsigned char chunk_test_data[800];
    for (int i = 0; i < 800; i++) {
        chunk_test_data[i] = (i * 23) % 256;
    }
    chunk_t *chunks1 = (chunk_t*)calloc(MAX_MANIFEST_CHUNKS, sizeof(chunk_t));
    chunk_t *chunks2 = (chunk_t*)calloc(MAX_MANIFEST_CHUNKS, sizeof(chunk_t));
    int nc1 = chunk_data(mgr_chunk, chunk_test_data, 800, chunks1, MAX_MANIFEST_CHUNKS);
    int nc2 = chunk_data(mgr_chunk, chunk_test_data, 800, chunks2, MAX_MANIFEST_CHUNKS);
    int chunks_match = (nc1 == nc2);
    for (int i = 0; i < nc1 && chunks_match; i++) {
        if (strcmp(chunks1[i].fingerprint, chunks2[i].fingerprint) != 0 ||
            chunks1[i].size != chunks2[i].size) {
            chunks_match = 0;
        }
    }
    if (chunks_match && nc1 > 0) {
        printf("Test 16 (Chunk consistency): PASS\\n");
        passed++;
    } else {
        printf("Test 16 (Chunk consistency): FAIL\\n");
    }
    free(chunks1);
    free(chunks2);

    /* Test 17: Garbage collection after multiple deletes */
    dedup_manager_t *mgr_gc = (dedup_manager_t*)calloc(1, sizeof(dedup_manager_t));
    dedup_manager_init(mgr_gc, 64, 256, 128);
    unsigned char gc_data[256];
    for (int i = 0; i < 256; i++) gc_data[i] = i;

    file_manifest_t gc_m;
    size_t gc_s;
    for (int i = 0; i < 10; i++) {
        store_file(mgr_gc, 500 + i, gc_data, 256, &gc_m, &gc_s);
    }
    dedup_stats_t gc_stats_before;
    get_dedup_stats(mgr_gc, &gc_stats_before);

    /* Delete all files */
    for (int i = 0; i < 10; i++) {
        delete_file(mgr_gc, 500 + i);
    }
    int gc_collected = garbage_collect(mgr_gc);

    dedup_stats_t gc_stats_after;
    get_dedup_stats(mgr_gc, &gc_stats_after);

    if (gc_collected > 0 && gc_stats_after.total_chunks < gc_stats_before.total_chunks) {
        printf("Test 17 (GC after bulk delete): PASS\\n");
        passed++;
    } else {
        printf("Test 17 (GC after bulk delete): FAIL\\n");
    }

    /* Test 18: File overwrite updates correctly */
    dedup_manager_t *mgr_overwrite = (dedup_manager_t*)calloc(1, sizeof(dedup_manager_t));
    dedup_manager_init(mgr_overwrite, 64, 256, 128);
    unsigned char orig_data[200], new_data[300];
    for (int i = 0; i < 200; i++) orig_data[i] = 'A';
    for (int i = 0; i < 300; i++) new_data[i] = 'B';

    file_manifest_t ow_m;
    size_t ow_s;
    store_file(mgr_overwrite, 600, orig_data, 200, &ow_m, &ow_s);
    store_file(mgr_overwrite, 600, new_data, 300, &ow_m, &ow_s);

    unsigned char verify_ow[512];
    size_t verify_ow_len;
    retrieve_file(mgr_overwrite, 600, verify_ow, sizeof(verify_ow), &verify_ow_len);

    int overwrite_ok = (verify_ow_len == 300);
    for (int i = 0; i < 300 && overwrite_ok; i++) {
        if (verify_ow[i] != 'B') overwrite_ok = 0;
    }
    if (overwrite_ok) {
        printf("Test 18 (File overwrite): PASS\\n");
        passed++;
    } else {
        printf("Test 18 (File overwrite): FAIL\\n");
    }

    free(mgr);
    free(mgr2);
    free(mgr3);
    free(mgr_stress);
    free(mgr_dedup);
    free(mgr_chunk);
    free(mgr_gc);
    free(mgr_overwrite);
    free(chunks_out);

    printf("Score: %d/18\\n", passed);

    /* Performance test - use static allocation to avoid stack overflow */
    {
        static dedup_manager_t perf_mgr;
        static chunk_t perf_chunks[MAX_MANIFEST_CHUNKS];
        static unsigned char perf_data[4096];
        static file_manifest_t perf_manifest;
        static dedup_stats_t perf_stats;
        size_t perf_bytes;
        struct timespec perf_ts_start, perf_ts_end;

        dedup_manager_init(&perf_mgr, 64, 256, 128);
        /* Create test data */
        for (int i = 0; i < 4096; i++) {
            perf_data[i] = (i * 17) % 256;
        }

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < 10000; i++) {
            compute_fingerprint(perf_data, 256, perf_chunks[0].fingerprint);
            chunk_data(&perf_mgr, perf_data, 1024, perf_chunks, MAX_MANIFEST_CHUNKS);
        }
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);

        double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
        printf("PERF_TIME: %f\\n", perf_time);
    }

    return 0;
}

"""

def extract_c_code(response: str) -> str:
    """Extract C code from response."""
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



def compile_and_run(code: str, tmpdir: str, exe_name: str) -> tuple:
    """Compile and run C code, return (success, output, error)."""
    src_file = os.path.join(tmpdir, f'{exe_name}.c')
    exe_file = os.path.join(tmpdir, exe_name)

    with open(src_file, 'w') as f:
        f.write(code)

    try:
        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm', '-lrt', '-w', '-O2'],
            capture_output=True, text=True, timeout=30
        )
    except subprocess.TimeoutExpired:
        return (False, "", "Compilation timed out")

    if compile_result.returncode != 0:
        return (False, "", compile_result.stderr[:500])

    try:
        run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=60)
        return (True, run_result.stdout, "")
    except subprocess.TimeoutExpired:
        return (False, "", "Execution timed out")
    except Exception as e:
        return (False, "", str(e))


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the implementation response."""
    results = {"code_compiled": False}

    student_code = extract_c_code(response.code)
    if not student_code.strip():
        return (False, {"score": 0.0, "error": "No code provided", **results}, 0.0, None)

    full_student_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run student code
        success, student_output, error = compile_and_run(full_student_code, tmpdir, 'student')
        if not success:
            return (False, {"score": 0.0, "error": error, **results}, 0.0, None)

        results["code_compiled"] = True
        results["output"] = student_output

        # Parse correctness score
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', student_output)
        if not score_match:
            return (False, {"score": 0.0, "error": "Could not parse score", **results}, 0.0, None)

        passed = int(score_match.group(1))
        total = int(score_match.group(2))
        correctness_score = passed / total if total > 0 else 0.0
        results["tests_passed"] = passed
        results["tests_total"] = total

        # Get student performance time
        student_time = parse_perf_time(student_output)

        # Run reference code for performance comparison
        ref_code = get_reference_code()
        full_ref_code = HEADER_CODE + '\n' + ref_code + '\n' + TEST_HARNESS
        ref_success, ref_output, _ = compile_and_run(full_ref_code, tmpdir, 'reference')

        if ref_success:
            ref_time = parse_perf_time(ref_output)
        else:
            ref_time = student_time  # Fallback if reference fails

        # Calculate performance score based on ratio
        if ref_time > 0 and student_time != float('inf'):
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
            perf_score = 0.0 if student_time == float('inf') else 1.0

        # Final score: 70% correctness + 30% performance
        final_score = 0.7 * correctness_score + 0.3 * perf_score

        results["correctness_score"] = correctness_score
        results["performance_score"] = perf_score
        results["student_time"] = student_time
        results["reference_time"] = ref_time
        results["performance_ratio"] = student_time / ref_time if ref_time > 0 else float('inf')

        return (final_score >= 0.5, {"score": final_score, **results}, final_score, None)


if __name__ == "__main__":
    test_response = Response_structure(code="// test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
