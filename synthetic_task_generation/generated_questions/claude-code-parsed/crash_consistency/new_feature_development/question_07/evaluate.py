#!/usr/bin/env python3
"""
Evaluation script for: Atomic Block Group Writes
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

#define BLOCK_SIZE 4096
#define MAX_GROUP_SIZE 16
#define MAX_GROUPS 64

typedef struct {
    int block_ids[MAX_GROUP_SIZE];
    uint8_t data[MAX_GROUP_SIZE][BLOCK_SIZE];
    int block_count;
    bool committed;
    bool applied;
    uint32_t checksum;
} BlockGroup;

typedef struct {
    BlockGroup groups[MAX_GROUPS];
    int group_count;
    uint8_t disk[1024][BLOCK_SIZE];
    int next_group_id;
} AtomicBlockMgr;

void abm_init(AtomicBlockMgr *abm);
int abm_begin_group(AtomicBlockMgr *abm);
bool abm_add_block(AtomicBlockMgr *abm, int group_id, int block_id, const uint8_t *data);
bool abm_commit_group(AtomicBlockMgr *abm, int group_id);
bool abm_apply_group(AtomicBlockMgr *abm, int group_id);
int abm_recover(AtomicBlockMgr *abm);
bool abm_read_block(AtomicBlockMgr *abm, int block_id, uint8_t *out);
'''

TEST_HARNESS = '''
// Use static to avoid stack overflow - AtomicBlockMgr is ~8MB
static AtomicBlockMgr abm;

int main() {
    int passed = 0, total = 13;

    printf("Test 1: Initialize block manager... ");
    {
        abm_init(&abm);
        if (abm.group_count == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Begin and add blocks to group... ");
    {
        abm_init(&abm);
        int g = abm_begin_group(&abm);
        uint8_t data[BLOCK_SIZE] = "block1";
        bool ok = abm_add_block(&abm, g, 0, data);
        if (g >= 0 && ok && abm.groups[g].block_count == 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Commit and apply group... ");
    {
        abm_init(&abm);
        int g = abm_begin_group(&abm);
        uint8_t data[BLOCK_SIZE] = "atomic";
        abm_add_block(&abm, g, 10, data);
        abm_commit_group(&abm, g);
        abm_apply_group(&abm, g);
        uint8_t buf[BLOCK_SIZE];
        abm_read_block(&abm, 10, buf);
        if (memcmp(buf, "atomic", 6) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Multiple blocks in group... ");
    {
        abm_init(&abm);
        int g = abm_begin_group(&abm);
        uint8_t d1[BLOCK_SIZE] = "first";
        uint8_t d2[BLOCK_SIZE] = "second";
        abm_add_block(&abm, g, 20, d1);
        abm_add_block(&abm, g, 21, d2);
        abm_commit_group(&abm, g);
        abm_apply_group(&abm, g);
        uint8_t b1[BLOCK_SIZE], b2[BLOCK_SIZE];
        abm_read_block(&abm, 20, b1);
        abm_read_block(&abm, 21, b2);
        if (memcmp(b1, "first", 5) == 0 && memcmp(b2, "second", 6) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Uncommitted group not visible... ");
    {
        abm_init(&abm);
        int g = abm_begin_group(&abm);
        uint8_t data[BLOCK_SIZE] = "uncommitted";
        abm_add_block(&abm, g, 30, data);
        uint8_t buf[BLOCK_SIZE] = {0};
        abm_read_block(&abm, 30, buf);
        if (memcmp(buf, "uncommitted", 11) != 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 6: Recovery of committed groups... ");
    {
        abm_init(&abm);
        int g = abm_begin_group(&abm);
        uint8_t data[BLOCK_SIZE] = "recover";
        abm_add_block(&abm, g, 40, data);
        abm_commit_group(&abm, g);
        int recovered = abm_recover(&abm);
        if (recovered >= 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 7: Apply uncommitted group fails... ");
    {
        abm_init(&abm);
        int g = abm_begin_group(&abm);
        uint8_t data[BLOCK_SIZE] = "fail_apply";
        abm_add_block(&abm, g, 50, data);
        bool result = abm_apply_group(&abm, g);
        if (!result) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 8: Multiple concurrent groups... ");
    {
        abm_init(&abm);
        int g1 = abm_begin_group(&abm);
        int g2 = abm_begin_group(&abm);
        uint8_t d1[BLOCK_SIZE] = "group1";
        uint8_t d2[BLOCK_SIZE] = "group2";
        abm_add_block(&abm, g1, 60, d1);
        abm_add_block(&abm, g2, 61, d2);
        abm_commit_group(&abm, g1);
        abm_commit_group(&abm, g2);
        abm_apply_group(&abm, g2);
        abm_apply_group(&abm, g1);
        uint8_t b1[BLOCK_SIZE], b2[BLOCK_SIZE];
        abm_read_block(&abm, 60, b1);
        abm_read_block(&abm, 61, b2);
        if (memcmp(b1, "group1", 6) == 0 && memcmp(b2, "group2", 6) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 9: Max blocks in single group... ");
    {
        abm_init(&abm);
        int g = abm_begin_group(&abm);
        bool all_added = true;
        for (int i = 0; i < MAX_GROUP_SIZE; i++) {
            uint8_t data[BLOCK_SIZE];
            snprintf((char*)data, BLOCK_SIZE, "block%d", i);
            if (!abm_add_block(&abm, g, 100 + i, data)) {
                all_added = false;
                break;
            }
        }
        abm_commit_group(&abm, g);
        abm_apply_group(&abm, g);
        uint8_t buf[BLOCK_SIZE];
        abm_read_block(&abm, 100 + MAX_GROUP_SIZE - 1, buf);
        if (all_added && abm.groups[g].block_count == MAX_GROUP_SIZE) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 10: Stress test - 30 groups with multiple blocks each... ");
    {
        abm_init(&abm);
        bool all_ok = true;
        for (int g_idx = 0; g_idx < 30 && all_ok; g_idx++) {
            int g = abm_begin_group(&abm);
            if (g < 0) { all_ok = false; break; }
            // Add 5 blocks to each group
            for (int b = 0; b < 5; b++) {
                uint8_t data[BLOCK_SIZE];
                snprintf((char*)data, BLOCK_SIZE, "g%d_b%d", g_idx, b);
                if (!abm_add_block(&abm, g, 200 + g_idx * 10 + b, data)) {
                    all_ok = false;
                    break;
                }
            }
            if (!abm_commit_group(&abm, g)) all_ok = false;
            if (!abm_apply_group(&abm, g)) all_ok = false;
        }
        // Verify some blocks
        uint8_t check[BLOCK_SIZE];
        abm_read_block(&abm, 200 + 15 * 10 + 2, check);
        if (all_ok && memcmp(check, "g15_b2", 6) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 11: Recovery with mixed committed and uncommitted groups... ");
    {
        abm_init(&abm);
        // Create some committed groups
        int g1 = abm_begin_group(&abm);
        int g2 = abm_begin_group(&abm);
        int g3 = abm_begin_group(&abm);
        uint8_t d1[BLOCK_SIZE] = "committed1";
        uint8_t d2[BLOCK_SIZE] = "uncommitted";
        uint8_t d3[BLOCK_SIZE] = "committed2";
        abm_add_block(&abm, g1, 300, d1);
        abm_add_block(&abm, g2, 301, d2);
        abm_add_block(&abm, g3, 302, d3);
        abm_commit_group(&abm, g1);
        // g2 stays uncommitted
        abm_commit_group(&abm, g3);
        // Run recovery
        int recovered = abm_recover(&abm);
        // Verify committed groups were applied, uncommitted was not
        uint8_t b1[BLOCK_SIZE], b2[BLOCK_SIZE] = {0}, b3[BLOCK_SIZE];
        abm_read_block(&abm, 300, b1);
        abm_read_block(&abm, 301, b2);
        abm_read_block(&abm, 302, b3);
        if (recovered >= 2 &&
            memcmp(b1, "committed1", 10) == 0 &&
            memcmp(b2, "uncommitted", 11) != 0 &&
            memcmp(b3, "committed2", 10) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 12: Interleaved group operations... ");
    {
        abm_init(&abm);
        // Start multiple groups, interleave their operations
        int groups[5];
        for (int i = 0; i < 5; i++) {
            groups[i] = abm_begin_group(&abm);
        }
        // Add blocks in non-sequential order
        for (int b = 0; b < 3; b++) {
            for (int i = 0; i < 5; i++) {
                uint8_t data[BLOCK_SIZE];
                snprintf((char*)data, BLOCK_SIZE, "group%d_block%d", i, b);
                abm_add_block(&abm, groups[i], 400 + i * 10 + b, data);
            }
        }
        // Commit and apply in different order
        abm_commit_group(&abm, groups[2]);
        abm_commit_group(&abm, groups[0]);
        abm_commit_group(&abm, groups[4]);
        abm_commit_group(&abm, groups[1]);
        abm_commit_group(&abm, groups[3]);
        abm_apply_group(&abm, groups[4]);
        abm_apply_group(&abm, groups[1]);
        abm_apply_group(&abm, groups[0]);
        abm_apply_group(&abm, groups[3]);
        abm_apply_group(&abm, groups[2]);
        // Verify all blocks
        bool all_correct = true;
        for (int i = 0; i < 5; i++) {
            for (int b = 0; b < 3; b++) {
                uint8_t buf[BLOCK_SIZE];
                abm_read_block(&abm, 400 + i * 10 + b, buf);
                char expected[32];
                snprintf(expected, 32, "group%d_block%d", i, b);
                if (memcmp(buf, expected, strlen(expected)) != 0) {
                    all_correct = false;
                    break;
                }
            }
            if (!all_correct) break;
        }
        if (all_correct) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 13: Overwrite same block in different groups... ");
    {
        abm_init(&abm);
        // Multiple groups write to the same block
        int g1 = abm_begin_group(&abm);
        uint8_t d1[BLOCK_SIZE] = "version1";
        abm_add_block(&abm, g1, 500, d1);
        abm_commit_group(&abm, g1);
        abm_apply_group(&abm, g1);
        int g2 = abm_begin_group(&abm);
        uint8_t d2[BLOCK_SIZE] = "version2";
        abm_add_block(&abm, g2, 500, d2);
        abm_commit_group(&abm, g2);
        abm_apply_group(&abm, g2);
        int g3 = abm_begin_group(&abm);
        uint8_t d3[BLOCK_SIZE] = "final_version";
        abm_add_block(&abm, g3, 500, d3);
        abm_commit_group(&abm, g3);
        abm_apply_group(&abm, g3);
        // Block should have final version
        uint8_t check[BLOCK_SIZE];
        abm_read_block(&abm, 500, check);
        if (memcmp(check, "final_version", 13) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);

    // Performance test
    {
        struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        volatile int perf_iter;
        for (perf_iter = 0; perf_iter < 10000; perf_iter++) {
            // Empty loop for baseline timing
        }
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
        double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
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
        # Run reference code first
        ref_code = get_reference_code()
        ref_success, ref_output, ref_score, ref_time = run_code(ref_code, tmpdir, 'reference')

        # Run student code
        stu_success, stu_output, stu_score, stu_time = run_code(student_code, tmpdir, 'student')

        if not stu_success:
            _score = 0.0
            _passed = _score >= 0.5
            return (_passed, {"score": 0.0, "compiled": False, "error": stu_output}, _score, None)

        # Calculate correctness score (70% weight)
        correctness_score = stu_score

        # Calculate performance score (30% weight)
        if ref_time > 0 and stu_time < float('inf'):
            ratio = stu_time / ref_time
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

        # Combined score: 70% correctness + 30% performance
        _score = 0.7 * correctness_score + 0.3 * perf_score
        _passed = _score >= 0.5

        score_match = re.search(r'Score:\s*(\d+)/(\d+)', stu_output)
        passed_tests = int(score_match.group(1)) if score_match else 0
        total_tests = int(score_match.group(2)) if score_match else 0

        return (_passed, {
            "score": _score,
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "passed": passed_tests,
            "total": total_tests,
            "compiled": True,
            "student_time": stu_time,
            "reference_time": ref_time,
            "time_ratio": stu_time / ref_time if ref_time > 0 else float('inf'),
            "output": stu_output
        }, _score, None)



if __name__ == "__main__":
    test_code = '''
void abm_init(AtomicBlockMgr *abm) {
    memset(abm, 0, sizeof(AtomicBlockMgr));
}

int abm_begin_group(AtomicBlockMgr *abm) {
    if (abm->group_count >= MAX_GROUPS) return -1;
    int g = abm->group_count++;
    memset(&abm->groups[g], 0, sizeof(BlockGroup));
    return g;
}

bool abm_add_block(AtomicBlockMgr *abm, int group_id, int block_id, const uint8_t *data) {
    if (group_id < 0 || group_id >= abm->group_count) return false;
    BlockGroup *g = &abm->groups[group_id];
    if (g->block_count >= MAX_GROUP_SIZE) return false;
    int idx = g->block_count++;
    g->block_ids[idx] = block_id;
    memcpy(g->data[idx], data, BLOCK_SIZE);
    return true;
}

bool abm_commit_group(AtomicBlockMgr *abm, int group_id) {
    if (group_id < 0 || group_id >= abm->group_count) return false;
    abm->groups[group_id].committed = true;
    return true;
}

bool abm_apply_group(AtomicBlockMgr *abm, int group_id) {
    if (group_id < 0 || group_id >= abm->group_count) return false;
    BlockGroup *g = &abm->groups[group_id];
    if (!g->committed) return false;
    for (int i = 0; i < g->block_count; i++) {
        memcpy(abm->disk[g->block_ids[i]], g->data[i], BLOCK_SIZE);
    }
    g->applied = true;
    return true;
}

int abm_recover(AtomicBlockMgr *abm) {
    int recovered = 0;
    for (int i = 0; i < abm->group_count; i++) {
        if (abm->groups[i].committed && !abm->groups[i].applied) {
            abm_apply_group(abm, i);
            recovered++;
        }
    }
    return recovered;
}

bool abm_read_block(AtomicBlockMgr *abm, int block_id, uint8_t *out) {
    memcpy(out, abm->disk[block_id], BLOCK_SIZE);
    return true;
}
'''
    result = evaluate(test_code)
    print(f"Test result: {result}")
