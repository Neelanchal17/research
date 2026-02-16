#!/usr/bin/env python3
"""
Evaluation script for: Performance Optimizations Question 3: Checksum Caching
Evaluates C implementation of checksum cache with TTL and LRU eviction.
Uses 70% correctness + 30% performance scoring.
"""

import sys
import os
import subprocess
import tempfile
import re

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


HEADER_CODE = """
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <time.h>

#define MAX_CACHE_ENTRIES 1024

/* Cache entry structure */
typedef struct {
    uint64_t sector;
    uint32_t checksum;
    int insert_time;
    int access_time;
    bool valid;
} CacheEntry;

/* Cache statistics */
typedef struct {
    int hits;
    int misses;
    int evictions;
} CacheStats;

/* Cache lookup result */
typedef struct {
    bool hit;
    uint32_t checksum;
} CacheResult;

/* Checksum cache structure */
typedef struct {
    CacheEntry entries[MAX_CACHE_ENTRIES];
    int max_entries;
    int ttl_seconds;
    int current_count;
    CacheStats stats;
} ChecksumCache;

/* Function prototypes - student must implement these */
void cache_init(ChecksumCache *cache, int max_entries, int ttl_seconds);
void cache_insert(ChecksumCache *cache, uint64_t sector, uint32_t checksum, int current_time);
CacheResult cache_lookup(ChecksumCache *cache, uint64_t sector, int current_time);
void cache_invalidate(ChecksumCache *cache, uint64_t sector);
void cache_invalidate_range(ChecksumCache *cache, uint64_t start_sector, uint64_t end_sector);
CacheStats cache_get_stats(ChecksumCache *cache);

"""

TEST_HARNESS = """
__STUDENT_CODE__

int main() {
    int passed = 0;
    int total = 7;

    /* Test 1: Initialization */
    ChecksumCache c1;
    cache_init(&c1, 100, 60);
    CacheStats stats1 = cache_get_stats(&c1);
    if (c1.max_entries == 100 && c1.ttl_seconds == 60 &&
        stats1.hits == 0 && stats1.misses == 0 && stats1.evictions == 0) {
        printf("Test 1 PASSED: Initialization correct\\n");
        passed++;
    } else {
        printf("Test 1 FAILED: Initialization incorrect\\n");
    }

    /* Test 2: Insert and lookup */
    cache_insert(&c1, 1000, 0xABCD1234, 100);
    CacheResult r2 = cache_lookup(&c1, 1000, 105);
    if (r2.hit && r2.checksum == 0xABCD1234) {
        printf("Test 2 PASSED: Insert and lookup works\\n");
        passed++;
    } else {
        printf("Test 2 FAILED: Expected hit with checksum 0xABCD1234\\n");
    }

    /* Test 3: TTL expiration */
    CacheResult r3 = cache_lookup(&c1, 1000, 200);  /* 100 seconds after insert, TTL=60 */
    if (!r3.hit) {
        printf("Test 3 PASSED: Entry expired after TTL\\n");
        passed++;
    } else {
        printf("Test 3 FAILED: Entry should have expired\\n");
    }

    /* Test 4: Cache miss */
    ChecksumCache c2;
    cache_init(&c2, 10, 60);
    CacheResult r4 = cache_lookup(&c2, 9999, 0);
    if (!r4.hit) {
        printf("Test 4 PASSED: Cache miss for non-existent entry\\n");
        passed++;
    } else {
        printf("Test 4 FAILED: Should be cache miss\\n");
    }

    /* Test 5: Invalidation */
    cache_insert(&c2, 500, 0x12345678, 0);
    cache_invalidate(&c2, 500);
    CacheResult r5 = cache_lookup(&c2, 500, 1);
    if (!r5.hit) {
        printf("Test 5 PASSED: Entry invalidated correctly\\n");
        passed++;
    } else {
        printf("Test 5 FAILED: Entry should be invalidated\\n");
    }

    /* Test 6: Range invalidation */
    ChecksumCache c3;
    cache_init(&c3, 20, 60);
    for (uint64_t i = 100; i < 110; i++) {
        cache_insert(&c3, i, (uint32_t)i, 0);
    }
    cache_invalidate_range(&c3, 103, 107);
    bool range_ok = true;
    /* Sectors 100-102 should still exist */
    for (uint64_t i = 100; i <= 102; i++) {
        CacheResult r = cache_lookup(&c3, i, 1);
        if (!r.hit) range_ok = false;
    }
    /* Sectors 103-107 should be invalidated */
    for (uint64_t i = 103; i <= 107; i++) {
        CacheResult r = cache_lookup(&c3, i, 1);
        if (r.hit) range_ok = false;
    }
    /* Sectors 108-109 should still exist */
    for (uint64_t i = 108; i <= 109; i++) {
        CacheResult r = cache_lookup(&c3, i, 1);
        if (!r.hit) range_ok = false;
    }
    if (range_ok) {
        printf("Test 6 PASSED: Range invalidation correct\\n");
        passed++;
    } else {
        printf("Test 6 FAILED: Range invalidation incorrect\\n");
    }

    /* Test 7: LRU eviction */
    ChecksumCache c4;
    cache_init(&c4, 5, 60);
    for (int i = 0; i < 5; i++) {
        cache_insert(&c4, (uint64_t)i, (uint32_t)i, i);
    }
    /* Access sector 0 to make it recently used */
    cache_lookup(&c4, 0, 10);
    /* Insert a new entry, should evict sector 1 (oldest not accessed) */
    cache_insert(&c4, 100, 0x100, 11);
    CacheResult r7a = cache_lookup(&c4, 0, 12);    /* Should still exist */
    CacheResult r7b = cache_lookup(&c4, 1, 12);    /* Should be evicted */
    CacheResult r7c = cache_lookup(&c4, 100, 12);  /* Should exist */
    CacheStats stats4 = cache_get_stats(&c4);
    if (r7a.hit && !r7b.hit && r7c.hit && stats4.evictions >= 1) {
        printf("Test 7 PASSED: LRU eviction works\\n");
        passed++;
    } else {
        printf("Test 7 FAILED: LRU eviction incorrect (0:%d, 1:%d, 100:%d, evictions:%d)\\n",
               r7a.hit, r7b.hit, r7c.hit, stats4.evictions);
    }

    printf("Score: %d/%d\\n", passed, total);

    /* Performance test */
    ChecksumCache perf_cache;
    cache_init(&perf_cache, 1000, 3600);

    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    volatile uint32_t dummy = 0;
    for (int iter = 0; iter < 100000; iter++) {
        uint64_t sector = (uint64_t)(iter % 2000);
        cache_insert(&perf_cache, sector, (uint32_t)iter, iter / 100);
        CacheResult r = cache_lookup(&perf_cache, sector, iter / 100);
        if (r.hit) dummy += r.checksum;
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);

    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

    return 0;
}
"""


def get_reference_code():
    """Return the reference implementation for performance comparison."""
    ref_answer_dir = os.path.join(os.path.dirname(__file__), 'ref_answer')
    sys.path.insert(0, ref_answer_dir)
    import importlib.util
    spec = importlib.util.spec_from_file_location("ref_answer", os.path.join(ref_answer_dir, "ref_answer.py"))
    ref_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ref_module)
    return ref_module.get_reference_answer()


def parse_perf_time(output):
    """Extract PERF_TIME value from program output."""
    match = re.search(r'PERF_TIME:\s*([0-9.]+)', output)
    if match:
        return float(match.group(1))
    return None


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the C code implementation."""

    student_code = response.code

    # Check for common issues
    if not student_code or len(student_code.strip()) < 50:
        return (False, {"error": "Code too short or empty"}, 0.0, None)

    # Remove markdown code blocks if present
    student_code = re.sub(r'```c\s*', '', student_code)
    student_code = re.sub(r'```\s*', '', student_code)

    # Remove any #include statements from student code (we provide them)
    student_code = re.sub(r'#include\s*<[^>]+>\s*\n?', '', student_code)
    student_code = re.sub(r'#include\s*"[^"]+"\s*\n?', '', student_code)

    # Build complete program
    full_program = HEADER_CODE + TEST_HARNESS.replace("__STUDENT_CODE__", student_code)

    results = {
        "compilation": False,
        "correctness_score": 0.0,
        "performance_score": 0.0,
        "tests_passed": 0,
        "tests_total": 7,
        "perf_time": None,
        "ref_perf_time": None,
        "error": None
    }

    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            src_file = os.path.join(tmpdir, "test.c")
            exe_file = os.path.join(tmpdir, "test")

            with open(src_file, 'w') as f:
                f.write(full_program)

            # Compile
            compile_result = subprocess.run(
                ["gcc", "-O2", "-o", exe_file, src_file, "-lm"],
                capture_output=True,
                text=True,
                timeout=30
            )

            if compile_result.returncode != 0:
                results["error"] = f"Compilation failed: {compile_result.stderr[:500]}"
                return (False, results, 0.0, None)

            results["compilation"] = True

            # Run student code
            run_result = subprocess.run(
                [exe_file],
                capture_output=True,
                text=True,
                timeout=60
            )

            output = run_result.stdout
            results["output"] = output[:2000]

            # Parse test results
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                results["tests_passed"] = passed
                results["tests_total"] = total
                results["correctness_score"] = passed / total if total > 0 else 0.0

            # Parse performance
            results["perf_time"] = parse_perf_time(output)

            # Get reference performance
            ref_code = get_reference_code()
            ref_code = re.sub(r'```c\s*', '', ref_code)
            ref_code = re.sub(r'```\s*', '', ref_code)
            ref_code = re.sub(r'#include\s*<[^>]+>\s*\n?', '', ref_code)
            ref_code = re.sub(r'#include\s*"[^"]+"\s*\n?', '', ref_code)

            ref_program = HEADER_CODE + TEST_HARNESS.replace("__STUDENT_CODE__", ref_code)
            ref_src = os.path.join(tmpdir, "ref.c")
            ref_exe = os.path.join(tmpdir, "ref")

            with open(ref_src, 'w') as f:
                f.write(ref_program)

            ref_compile = subprocess.run(
                ["gcc", "-O2", "-o", ref_exe, ref_src, "-lm"],
                capture_output=True,
                text=True,
                timeout=30
            )

            if ref_compile.returncode == 0:
                ref_run = subprocess.run(
                    [ref_exe],
                    capture_output=True,
                    text=True,
                    timeout=60
                )
                results["ref_perf_time"] = parse_perf_time(ref_run.stdout)

            # Calculate performance score
            if results["perf_time"] and results["ref_perf_time"]:
                ratio = results["ref_perf_time"] / results["perf_time"]
                results["performance_score"] = min(1.0, ratio)
            elif results["perf_time"]:
                results["performance_score"] = 0.5

            # Final score: 70% correctness + 30% performance
            final_score = 0.7 * results["correctness_score"] + 0.3 * results["performance_score"]

            _passed = final_score >= 0.5
            return (_passed, results, final_score, None)

    except subprocess.TimeoutExpired:
        results["error"] = "Execution timed out"
        return (False, results, 0.0, None)
    except Exception as e:
        results["error"] = str(e)
        return (False, results, 0.0, None)


if __name__ == "__main__":
    # Test with reference answer
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'ref_answer'))
    from ref_answer import get_reference_answer_response_structure

    ref_response = get_reference_answer_response_structure()
    passed, details, score, _ = evaluate_llm_response(ref_response)

    print(f"Reference answer test:")
    print(f"  Passed: {passed}")
    print(f"  Score: {score:.2f}")
    print(f"  Details: {details}")
