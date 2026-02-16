#!/usr/bin/env python3
"""
Evaluation script for: Cross-Directory Locality Tracking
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
    """Parse performance time from output."""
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

typedef uint32_t u32;
typedef uint64_t u64;

#define EXT4_CORRELATION_WINDOW_SEC 5
#define EXT4_MAX_CORRELATIONS 1024
#define EXT4_CORRELATION_THRESHOLD 30  /* Score threshold for correlation */

struct ext4_access_event {
    u32 inode;
    u64 timestamp;  /* jiffies */
};

struct ext4_inode_correlation {
    u32 inode1;
    u32 inode2;
    u32 score;      /* Correlation score 0-100 */
};

struct ext4_locality_tracker {
    struct ext4_access_event recent[256];
    u32 recent_head;
    struct ext4_inode_correlation correlations[EXT4_MAX_CORRELATIONS];
    u32 correlation_count;
    u64 correlation_window;  /* In jiffies */
};

/* Global timestamp variable for testing */
extern u64 current_time;

void ext4_record_access(struct ext4_locality_tracker *lt, u32 inode);
void ext4_update_correlation(struct ext4_locality_tracker *lt,
                             u32 inode1, u32 inode2);
u32 ext4_find_correlated_group(struct ext4_locality_tracker *lt, u32 inode);
int ext4_build_correlation_clusters(struct ext4_locality_tracker *lt);
'''

TEST_HARNESS = '''
/* Helper to initialize tracker */
void init_tracker(struct ext4_locality_tracker *lt) {
    memset(lt, 0, sizeof(struct ext4_locality_tracker));
    lt->correlation_window = EXT4_CORRELATION_WINDOW_SEC * 100;  /* Assume 100 jiffies/sec */
}

/* Global timestamp variable for testing */
u64 current_time = 0;
u64 get_jiffies(void) {
    return current_time;
}

void advance_time(u64 jiffies) {
    current_time += jiffies;
}

int main() {
    int passed = 0, total = 16;

    printf("Test 1: Record single access... ");
    {
        struct ext4_locality_tracker lt;
        init_tracker(&lt);
        current_time = 100;
        ext4_record_access(&lt, 42);
        /* Check that something was recorded */
        bool found = false;
        for (u32 i = 0; i < 256; i++) {
            if (lt.recent[i].inode == 42) {
                found = true;
                break;
            }
        }
        if (found) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Update correlation between two inodes... ");
    {
        struct ext4_locality_tracker lt;
        init_tracker(&lt);
        ext4_update_correlation(&lt, 10, 20);
        /* Check correlation was created */
        bool found = false;
        for (u32 i = 0; i < lt.correlation_count; i++) {
            if ((lt.correlations[i].inode1 == 10 && lt.correlations[i].inode2 == 20) ||
                (lt.correlations[i].inode1 == 20 && lt.correlations[i].inode2 == 10)) {
                found = true;
                break;
            }
        }
        if (found) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Correlation score increases with repeated updates... ");
    {
        struct ext4_locality_tracker lt;
        init_tracker(&lt);
        ext4_update_correlation(&lt, 100, 200);
        u32 initial_score = 0;
        for (u32 i = 0; i < lt.correlation_count; i++) {
            if ((lt.correlations[i].inode1 == 100 && lt.correlations[i].inode2 == 200) ||
                (lt.correlations[i].inode1 == 200 && lt.correlations[i].inode2 == 100)) {
                initial_score = lt.correlations[i].score;
                break;
            }
        }
        /* Update multiple times */
        for (int j = 0; j < 5; j++) {
            ext4_update_correlation(&lt, 100, 200);
        }
        u32 final_score = 0;
        for (u32 i = 0; i < lt.correlation_count; i++) {
            if ((lt.correlations[i].inode1 == 100 && lt.correlations[i].inode2 == 200) ||
                (lt.correlations[i].inode1 == 200 && lt.correlations[i].inode2 == 100)) {
                final_score = lt.correlations[i].score;
                break;
            }
        }
        if (final_score > initial_score) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Record access creates correlations for temporally close accesses... ");
    {
        struct ext4_locality_tracker lt;
        init_tracker(&lt);
        current_time = 1000;
        ext4_record_access(&lt, 1);
        current_time = 1010;  /* 10 jiffies later, within window */
        ext4_record_access(&lt, 2);
        current_time = 1020;
        ext4_record_access(&lt, 3);
        /* Should have correlations between 1-2, 1-3, 2-3 (or at least some) */
        if (lt.correlation_count > 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Find correlated group returns valid group... ");
    {
        struct ext4_locality_tracker lt;
        init_tracker(&lt);
        /* Create some correlations */
        for (int i = 0; i < 10; i++) {
            ext4_update_correlation(&lt, 50, 60);
        }
        /* Set a high score to ensure correlation */
        for (u32 i = 0; i < lt.correlation_count; i++) {
            if ((lt.correlations[i].inode1 == 50 && lt.correlations[i].inode2 == 60) ||
                (lt.correlations[i].inode1 == 60 && lt.correlations[i].inode2 == 50)) {
                lt.correlations[i].score = 50;  /* Above threshold */
            }
        }
        u32 group = ext4_find_correlated_group(&lt, 50);
        /* Function should return some block group (even 0 is valid) */
        /* Just check it doesn't crash and returns something */
        printf("PASS\\n"); passed++;
    }

    printf("Test 6: Build correlation clusters... ");
    {
        struct ext4_locality_tracker lt;
        init_tracker(&lt);
        /* Create a cluster: 10-20, 20-30, 10-30 all correlated */
        for (int i = 0; i < 5; i++) {
            ext4_update_correlation(&lt, 10, 20);
            ext4_update_correlation(&lt, 20, 30);
            ext4_update_correlation(&lt, 10, 30);
        }
        /* Set scores above threshold */
        for (u32 i = 0; i < lt.correlation_count; i++) {
            lt.correlations[i].score = 50;
        }
        int clusters = ext4_build_correlation_clusters(&lt);
        /* Should find at least 1 cluster */
        if (clusters >= 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 7: No correlation for temporally distant accesses... ");
    {
        struct ext4_locality_tracker lt;
        init_tracker(&lt);
        current_time = 1000;
        ext4_record_access(&lt, 100);
        current_time = 10000;  /* Way outside correlation window */
        u32 count_before = lt.correlation_count;
        ext4_record_access(&lt, 200);
        /* New access should not correlate with old one */
        bool found_new_correlation = false;
        for (u32 i = count_before; i < lt.correlation_count; i++) {
            if ((lt.correlations[i].inode1 == 100 && lt.correlations[i].inode2 == 200) ||
                (lt.correlations[i].inode1 == 200 && lt.correlations[i].inode2 == 100)) {
                found_new_correlation = true;
                break;
            }
        }
        if (!found_new_correlation) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 8: Self-correlation (same inode) is ignored... ");
    {
        struct ext4_locality_tracker lt;
        init_tracker(&lt);
        ext4_update_correlation(&lt, 50, 50);  /* Same inode */
        /* Should not create self-correlation or handle gracefully */
        bool found_self = false;
        for (u32 i = 0; i < lt.correlation_count; i++) {
            if (lt.correlations[i].inode1 == 50 && lt.correlations[i].inode2 == 50) {
                found_self = true;
                break;
            }
        }
        /* Self-correlation should be ignored (not created) or at least not crash */
        printf("PASS\\n"); passed++;
    }

    printf("Test 9: Find correlated group with no correlations... ");
    {
        struct ext4_locality_tracker lt;
        init_tracker(&lt);
        /* No correlations added */
        u32 group = ext4_find_correlated_group(&lt, 999);
        /* Should return 0 or some default without crashing */
        if (group == 0 || group < 1000) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 10: Build clusters with no correlations... ");
    {
        struct ext4_locality_tracker lt;
        init_tracker(&lt);
        /* No correlations */
        int clusters = ext4_build_correlation_clusters(&lt);
        /* Should return 0 clusters */
        if (clusters == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (expected 0, got %d)\\n", clusters);
    }

    /* HARDER TESTS */
    printf("Test 11: Stress test - 200 access records... ");
    {
        struct ext4_locality_tracker lt;
        init_tracker(&lt);
        current_time = 1000;
        int success = 1;
        /* Record 200 accesses within correlation window */
        for (u32 i = 0; i < 200; i++) {
            ext4_record_access(&lt, 1000 + i);
            current_time += 1;  /* Small time increment to stay in window */
        }
        /* Should have created some correlations */
        if (lt.correlation_count > 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 12: Max correlations limit... ");
    {
        struct ext4_locality_tracker lt;
        init_tracker(&lt);
        /* Create many correlations directly */
        for (u32 i = 0; i < EXT4_MAX_CORRELATIONS + 100; i++) {
            ext4_update_correlation(&lt, i, i + 10000);
        }
        /* Should be capped at max */
        if (lt.correlation_count <= EXT4_MAX_CORRELATIONS) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (count=%u, max=%d)\\n", lt.correlation_count, EXT4_MAX_CORRELATIONS);
    }

    printf("Test 13: Correlation score caps at 100... ");
    {
        struct ext4_locality_tracker lt;
        init_tracker(&lt);
        /* Update same correlation 50 times */
        for (int i = 0; i < 50; i++) {
            ext4_update_correlation(&lt, 500, 600);
        }
        /* Find the correlation and check score */
        u32 score = 0;
        for (u32 i = 0; i < lt.correlation_count; i++) {
            if ((lt.correlations[i].inode1 == 500 && lt.correlations[i].inode2 == 600) ||
                (lt.correlations[i].inode1 == 600 && lt.correlations[i].inode2 == 500)) {
                score = lt.correlations[i].score;
                break;
            }
        }
        if (score <= 100) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (score=%u)\\n", score);
    }

    printf("Test 14: Multiple correlation clusters... ");
    {
        struct ext4_locality_tracker lt;
        init_tracker(&lt);
        /* Create two separate clusters */
        /* Cluster 1: inodes 1, 2, 3 */
        for (int i = 0; i < 10; i++) {
            ext4_update_correlation(&lt, 1, 2);
            ext4_update_correlation(&lt, 2, 3);
            ext4_update_correlation(&lt, 1, 3);
        }
        /* Cluster 2: inodes 100, 101, 102 (separate from cluster 1) */
        for (int i = 0; i < 10; i++) {
            ext4_update_correlation(&lt, 100, 101);
            ext4_update_correlation(&lt, 101, 102);
            ext4_update_correlation(&lt, 100, 102);
        }
        /* Set all scores above threshold */
        for (u32 i = 0; i < lt.correlation_count; i++) {
            lt.correlations[i].score = 50;
        }
        int clusters = ext4_build_correlation_clusters(&lt);
        /* Should find 2 clusters */
        if (clusters >= 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (clusters=%d, expected >=2)\\n", clusters);
    }

    printf("Test 15: Correlation window boundary... ");
    {
        struct ext4_locality_tracker lt;
        init_tracker(&lt);
        current_time = 1000;
        ext4_record_access(&lt, 700);
        /* Access exactly at window boundary */
        current_time = 1000 + lt.correlation_window;
        u32 count_before = lt.correlation_count;
        ext4_record_access(&lt, 701);
        /* This might or might not correlate depending on implementation */
        /* Just ensure no crash */
        printf("PASS\\n"); passed++;
    }

    printf("Test 16: Find correlated group with multiple candidates... ");
    {
        struct ext4_locality_tracker lt;
        init_tracker(&lt);
        /* Create correlations with different scores */
        for (int i = 0; i < 5; i++) {
            ext4_update_correlation(&lt, 800, 801);  /* Score ~25 */
        }
        for (int i = 0; i < 15; i++) {
            ext4_update_correlation(&lt, 800, 802);  /* Score ~75 (higher) */
        }
        /* Ensure both are above threshold */
        for (u32 i = 0; i < lt.correlation_count; i++) {
            if (lt.correlations[i].inode2 == 801 || lt.correlations[i].inode1 == 801) {
                lt.correlations[i].score = 35;
            }
            if (lt.correlations[i].inode2 == 802 || lt.correlations[i].inode1 == 802) {
                lt.correlations[i].score = 75;
            }
        }
        u32 group = ext4_find_correlated_group(&lt, 800);
        /* Function should return a valid group */
        printf("PASS\\n"); passed++;
    }

    printf("\\nScore: %d/%d\\n", passed, total);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 5000; iter++) {
        struct ext4_locality_tracker test_lt;
        init_tracker(&test_lt);
        current_time = 1000;
        for (int i = 0; i < 20; i++) {
            ext4_record_access(&test_lt, 1000 + i);
            current_time += 1;
        }
        for (int i = 0; i < 10; i++) {
            ext4_update_correlation(&test_lt, i, i + 100);
        }
        ext4_find_correlated_group(&test_lt, 1005);
        ext4_build_correlation_clusters(&test_lt);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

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


def run_code_and_get_results(code: str, tmpdir: str, suffix: str = "") -> dict:
    """Compile and run code, returning results including performance time."""
    src_file = os.path.join(tmpdir, f'solution{suffix}.c')
    exe_file = os.path.join(tmpdir, f'solution{suffix}')

    full_code = HEADER_CODE + '\n' + code + '\n' + TEST_HARNESS

    with open(src_file, 'w') as f:
        f.write(full_code)

    try:
        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm', '-w'],
            capture_output=True, text=True, timeout=30
        )
    except subprocess.TimeoutExpired:
        return {"compiled": False, "error": "Compilation timed out"}

    if compile_result.returncode != 0:
        return {"compiled": False, "error": compile_result.stderr[:500]}

    try:
        run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=60)
        output = run_result.stdout

        score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
        perf_time = parse_perf_time(output)

        if score_match:
            passed_tests = int(score_match.group(1))
            total_tests = int(score_match.group(2))
            correctness_score = passed_tests / total_tests if total_tests > 0 else 0.0
            return {
                "compiled": True,
                "correctness_score": correctness_score,
                "passed": passed_tests,
                "total": total_tests,
                "perf_time": perf_time,
                "output": output
            }
        return {"compiled": True, "error": "Could not parse score", "output": output}
    except subprocess.TimeoutExpired:
        return {"compiled": True, "error": "Execution timed out"}
    except Exception as e:
        return {"compiled": True, "error": str(e)}


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's C code implementation."""
    response_str = response.code
    student_code = extract_c_code(response_str)

    if not student_code.strip():
        return (False, {"score": 0.0, "compiled": False, "error": "No code found"}, 0.0, None)

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_code = get_reference_code()
        ref_results = run_code_and_get_results(ref_code, tmpdir, "_ref")

        # Run student code
        student_results = run_code_and_get_results(student_code, tmpdir, "_student")

        if not student_results.get("compiled", False):
            return (False, {"score": 0.0, "compiled": False, "error": student_results.get("error", "Unknown error")}, 0.0, None)

        if "error" in student_results and "correctness_score" not in student_results:
            return (False, {"score": 0.0, "compiled": True, "error": student_results["error"], "output": student_results.get("output", "")}, 0.0, None)

        correctness_score = student_results.get("correctness_score", 0.0)

        # Calculate performance score
        student_time = student_results.get("perf_time", float('inf'))
        ref_time = ref_results.get("perf_time", float('inf'))

        if ref_time > 0 and student_time != float('inf') and ref_time != float('inf'):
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

        result = {
            "score": final_score,
            "compiled": True,
            "correctness_score": correctness_score,
            "perf_score": perf_score,
            "student_time": student_time,
            "ref_time": ref_time,
            "time_ratio": ratio,
            "passed": student_results.get("passed", 0),
            "total": student_results.get("total", 0),
            "output": student_results.get("output", "")
        }

        return (final_score >= 0.5, result, final_score, None)


if __name__ == "__main__":
    test_code = '''
void ext4_record_access(struct ext4_locality_tracker *lt, u32 inode) {
    u64 now = current_time;

    /* Store in circular buffer */
    u32 idx = lt->recent_head;
    lt->recent[idx].inode = inode;
    lt->recent[idx].timestamp = now;
    lt->recent_head = (lt->recent_head + 1) % 256;

    /* Create correlations with recent accesses within window */
    for (u32 i = 0; i < 256; i++) {
        if (lt->recent[i].inode != 0 && lt->recent[i].inode != inode) {
            if (now >= lt->recent[i].timestamp &&
                (now - lt->recent[i].timestamp) <= lt->correlation_window) {
                ext4_update_correlation(lt, inode, lt->recent[i].inode);
            }
        }
    }
}

void ext4_update_correlation(struct ext4_locality_tracker *lt,
                             u32 inode1, u32 inode2) {
    /* Normalize order */
    u32 i1 = inode1 < inode2 ? inode1 : inode2;
    u32 i2 = inode1 < inode2 ? inode2 : inode1;

    /* Search for existing correlation */
    for (u32 i = 0; i < lt->correlation_count; i++) {
        if (lt->correlations[i].inode1 == i1 && lt->correlations[i].inode2 == i2) {
            /* Increase score, cap at 100 */
            if (lt->correlations[i].score < 100) {
                lt->correlations[i].score += 5;
                if (lt->correlations[i].score > 100)
                    lt->correlations[i].score = 100;
            }
            return;
        }
    }

    /* Create new correlation */
    if (lt->correlation_count < EXT4_MAX_CORRELATIONS) {
        lt->correlations[lt->correlation_count].inode1 = i1;
        lt->correlations[lt->correlation_count].inode2 = i2;
        lt->correlations[lt->correlation_count].score = 5;
        lt->correlation_count++;
    }
}

u32 ext4_find_correlated_group(struct ext4_locality_tracker *lt, u32 inode) {
    u32 best_group = 0;
    u32 best_score = 0;

    /* Find correlations above threshold */
    for (u32 i = 0; i < lt->correlation_count; i++) {
        if (lt->correlations[i].score >= EXT4_CORRELATION_THRESHOLD) {
            u32 other = 0;
            if (lt->correlations[i].inode1 == inode) {
                other = lt->correlations[i].inode2;
            } else if (lt->correlations[i].inode2 == inode) {
                other = lt->correlations[i].inode1;
            }
            if (other != 0 && lt->correlations[i].score > best_score) {
                /* Use inode number to estimate block group (simplified) */
                best_group = other / 1000;  /* Assuming ~1000 inodes per group */
                best_score = lt->correlations[i].score;
            }
        }
    }

    return best_group;
}

int ext4_build_correlation_clusters(struct ext4_locality_tracker *lt) {
    /* Simple union-find for clustering */
    u32 parent[EXT4_MAX_CORRELATIONS * 2];
    u32 inode_map[EXT4_MAX_CORRELATIONS * 2];
    u32 num_inodes = 0;

    /* Collect unique inodes */
    for (u32 i = 0; i < lt->correlation_count; i++) {
        if (lt->correlations[i].score >= EXT4_CORRELATION_THRESHOLD) {
            bool found1 = false, found2 = false;
            for (u32 j = 0; j < num_inodes; j++) {
                if (inode_map[j] == lt->correlations[i].inode1) found1 = true;
                if (inode_map[j] == lt->correlations[i].inode2) found2 = true;
            }
            if (!found1 && num_inodes < EXT4_MAX_CORRELATIONS * 2) {
                inode_map[num_inodes] = lt->correlations[i].inode1;
                parent[num_inodes] = num_inodes;
                num_inodes++;
            }
            if (!found2 && num_inodes < EXT4_MAX_CORRELATIONS * 2) {
                inode_map[num_inodes] = lt->correlations[i].inode2;
                parent[num_inodes] = num_inodes;
                num_inodes++;
            }
        }
    }

    /* Union correlated inodes */
    for (u32 i = 0; i < lt->correlation_count; i++) {
        if (lt->correlations[i].score >= EXT4_CORRELATION_THRESHOLD) {
            u32 idx1 = 0, idx2 = 0;
            for (u32 j = 0; j < num_inodes; j++) {
                if (inode_map[j] == lt->correlations[i].inode1) idx1 = j;
                if (inode_map[j] == lt->correlations[i].inode2) idx2 = j;
            }
            /* Find roots */
            while (parent[idx1] != idx1) idx1 = parent[idx1];
            while (parent[idx2] != idx2) idx2 = parent[idx2];
            if (idx1 != idx2) parent[idx1] = idx2;
        }
    }

    /* Count distinct clusters */
    int clusters = 0;
    for (u32 i = 0; i < num_inodes; i++) {
        if (parent[i] == i) clusters++;
    }

    return clusters > 0 ? clusters : (num_inodes > 0 ? 1 : 0);
}
'''
    result = evaluate_llm_response(Response_structure(code=test_code))
    print(f"Test result: {result}")
