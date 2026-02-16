#!/usr/bin/env python3
"""
Evaluation script for: Ordered Journal Writer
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

#define MAX_ENTRIES 256
#define BLOCK_SIZE 4096

typedef struct {
    int entry_id;
    int block_id;
    uint8_t data[BLOCK_SIZE];
    int depends_on;
    bool written;
    int order_group;
} JournalEntry;

typedef struct {
    JournalEntry entries[MAX_ENTRIES];
    int entry_count;
    int current_group;
    int next_entry_id;
    int writes_performed;
    int flushes_performed;
} OrderedJournalWriter;

void ojw_init(OrderedJournalWriter *ojw);
int ojw_add_entry(OrderedJournalWriter *ojw, int block_id, const uint8_t *data, int depends_on);
void ojw_insert_barrier(OrderedJournalWriter *ojw);
int ojw_flush(OrderedJournalWriter *ojw);
bool ojw_is_written(OrderedJournalWriter *ojw, int entry_id);
void ojw_get_stats(OrderedJournalWriter *ojw, int *entries, int *writes, int *flushes);
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 12;

    printf("Test 1: Initialize ordered writer... ");
    {
        OrderedJournalWriter ojw;
        ojw_init(&ojw);
        if (ojw.entry_count == 0 && ojw.current_group == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Add entries... ");
    {
        OrderedJournalWriter ojw;
        ojw_init(&ojw);
        uint8_t data[BLOCK_SIZE] = {0};
        int id1 = ojw_add_entry(&ojw, 0, data, -1);
        int id2 = ojw_add_entry(&ojw, 1, data, id1);
        if (id1 >= 0 && id2 > id1 && ojw.entry_count == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Barrier creates new group... ");
    {
        OrderedJournalWriter ojw;
        ojw_init(&ojw);
        uint8_t data[BLOCK_SIZE] = {0};
        ojw_add_entry(&ojw, 0, data, -1);
        int group1 = ojw.entries[0].order_group;
        ojw_insert_barrier(&ojw);
        ojw_add_entry(&ojw, 1, data, -1);
        int group2 = ojw.entries[1].order_group;
        if (group2 > group1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Flush writes entries... ");
    {
        OrderedJournalWriter ojw;
        ojw_init(&ojw);
        uint8_t data[BLOCK_SIZE] = {0};
        int id = ojw_add_entry(&ojw, 0, data, -1);
        int written = ojw_flush(&ojw);
        if (written == 1 && ojw_is_written(&ojw, id)) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Dependencies respected... ");
    {
        OrderedJournalWriter ojw;
        ojw_init(&ojw);
        uint8_t data[BLOCK_SIZE] = {0};
        int id1 = ojw_add_entry(&ojw, 0, data, -1);
        int id2 = ojw_add_entry(&ojw, 1, data, id1);
        ojw_flush(&ojw);
        if (ojw_is_written(&ojw, id1) && ojw_is_written(&ojw, id2)) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 6: Stats tracking... ");
    {
        OrderedJournalWriter ojw;
        ojw_init(&ojw);
        uint8_t data[BLOCK_SIZE] = {0};
        ojw_add_entry(&ojw, 0, data, -1);
        ojw_add_entry(&ojw, 1, data, -1);
        ojw_add_entry(&ojw, 2, data, -1);
        ojw_flush(&ojw);
        int entries, writes, flushes;
        ojw_get_stats(&ojw, &entries, &writes, &flushes);
        if (entries == 3 && writes == 3 && flushes == 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 7: Multiple barriers create multiple groups... ");
    {
        OrderedJournalWriter ojw;
        ojw_init(&ojw);
        uint8_t data[BLOCK_SIZE] = {0};
        ojw_add_entry(&ojw, 0, data, -1);
        ojw_insert_barrier(&ojw);
        ojw_add_entry(&ojw, 1, data, -1);
        ojw_insert_barrier(&ojw);
        ojw_add_entry(&ojw, 2, data, -1);
        if (ojw.entries[0].order_group == 0 &&
            ojw.entries[1].order_group == 1 &&
            ojw.entries[2].order_group == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 8: Chain dependencies... ");
    {
        OrderedJournalWriter ojw;
        ojw_init(&ojw);
        uint8_t data[BLOCK_SIZE] = {0};
        int id1 = ojw_add_entry(&ojw, 0, data, -1);
        int id2 = ojw_add_entry(&ojw, 1, data, id1);
        int id3 = ojw_add_entry(&ojw, 2, data, id2);
        int id4 = ojw_add_entry(&ojw, 3, data, id3);
        ojw_flush(&ojw);
        if (ojw_is_written(&ojw, id1) && ojw_is_written(&ojw, id2) &&
            ojw_is_written(&ojw, id3) && ojw_is_written(&ojw, id4)) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 9: Stress test - 100 entries with complex dependencies... ");
    {
        OrderedJournalWriter ojw;
        ojw_init(&ojw);
        uint8_t data[BLOCK_SIZE] = {0};
        int ids[100];
        // Create entries with various dependency patterns
        for (int i = 0; i < 100; i++) {
            snprintf((char*)data, BLOCK_SIZE, "entry_%d", i);
            // Entry depends on previous entry if i > 0
            int dep = (i > 0) ? ids[i-1] : -1;
            ids[i] = ojw_add_entry(&ojw, i % 50, data, dep);
        }
        int written = ojw_flush(&ojw);
        // Verify all entries are written
        bool all_written = true;
        for (int i = 0; i < 100; i++) {
            if (!ojw_is_written(&ojw, ids[i])) {
                all_written = false;
                break;
            }
        }
        int entries, writes, flushes;
        ojw_get_stats(&ojw, &entries, &writes, &flushes);
        if (written == 100 && all_written && entries == 100 && writes == 100) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 10: Multiple barriers with interleaved entries... ");
    {
        OrderedJournalWriter ojw;
        ojw_init(&ojw);
        uint8_t data[BLOCK_SIZE] = {0};
        int ids[30];
        int idx = 0;
        // Create 5 groups with 6 entries each, barriers between groups
        for (int g = 0; g < 5; g++) {
            for (int e = 0; e < 6; e++) {
                snprintf((char*)data, BLOCK_SIZE, "group%d_entry%d", g, e);
                // First entry of each group has no dependency
                // Others depend on previous entry within same group
                int dep = (e > 0) ? ids[idx-1] : -1;
                ids[idx++] = ojw_add_entry(&ojw, g * 10 + e, data, dep);
            }
            if (g < 4) ojw_insert_barrier(&ojw);
        }
        int written = ojw_flush(&ojw);
        // Verify all entries written and proper group assignment
        bool groups_correct = true;
        for (int i = 0; i < 30; i++) {
            int expected_group = i / 6;
            if (ojw.entries[i].order_group != expected_group) {
                groups_correct = false;
                break;
            }
        }
        if (written == 30 && groups_correct) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 11: Deep dependency chain (50 levels)... ");
    {
        OrderedJournalWriter ojw;
        ojw_init(&ojw);
        uint8_t data[BLOCK_SIZE] = {0};
        int ids[50];
        // Create a chain of 50 dependencies
        for (int i = 0; i < 50; i++) {
            snprintf((char*)data, BLOCK_SIZE, "chain_%d", i);
            int dep = (i > 0) ? ids[i-1] : -1;
            ids[i] = ojw_add_entry(&ojw, i, data, dep);
        }
        int written = ojw_flush(&ojw);
        // Verify all written in order (dependencies respected)
        bool all_written = true;
        for (int i = 0; i < 50; i++) {
            if (!ojw_is_written(&ojw, ids[i])) {
                all_written = false;
                break;
            }
        }
        if (written == 50 && all_written) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 12: Multiple flushes with incremental entries... ");
    {
        OrderedJournalWriter ojw;
        ojw_init(&ojw);
        uint8_t data[BLOCK_SIZE] = {0};
        int total_written = 0;
        // Add entries and flush multiple times
        for (int batch = 0; batch < 10; batch++) {
            for (int e = 0; e < 5; e++) {
                snprintf((char*)data, BLOCK_SIZE, "batch%d_entry%d", batch, e);
                ojw_add_entry(&ojw, batch * 5 + e, data, -1);
            }
            int written = ojw_flush(&ojw);
            total_written += written;
        }
        int entries, writes, flushes;
        ojw_get_stats(&ojw, &entries, &writes, &flushes);
        // Should have 50 entries total, 50 writes, 10 flushes
        // But writes may count differently depending on already-written entries
        if (entries == 50 && flushes == 10 && writes == 50) {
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
void ojw_init(OrderedJournalWriter *ojw) {
    memset(ojw, 0, sizeof(OrderedJournalWriter));
}

int ojw_add_entry(OrderedJournalWriter *ojw, int block_id, const uint8_t *data, int depends_on) {
    if (ojw->entry_count >= MAX_ENTRIES) return -1;
    JournalEntry *e = &ojw->entries[ojw->entry_count++];
    e->entry_id = ojw->next_entry_id++;
    e->block_id = block_id;
    memcpy(e->data, data, BLOCK_SIZE);
    e->depends_on = depends_on;
    e->written = false;
    e->order_group = ojw->current_group;
    return e->entry_id;
}

void ojw_insert_barrier(OrderedJournalWriter *ojw) {
    ojw->current_group++;
}

int ojw_flush(OrderedJournalWriter *ojw) {
    int written = 0;
    bool progress = true;
    while (progress) {
        progress = false;
        for (int i = 0; i < ojw->entry_count; i++) {
            if (ojw->entries[i].written) continue;
            bool can_write = true;
            if (ojw->entries[i].depends_on >= 0) {
                for (int j = 0; j < ojw->entry_count; j++) {
                    if (ojw->entries[j].entry_id == ojw->entries[i].depends_on) {
                        if (!ojw->entries[j].written) can_write = false;
                        break;
                    }
                }
            }
            if (can_write) {
                ojw->entries[i].written = true;
                ojw->writes_performed++;
                written++;
                progress = true;
            }
        }
    }
    ojw->flushes_performed++;
    return written;
}

bool ojw_is_written(OrderedJournalWriter *ojw, int entry_id) {
    for (int i = 0; i < ojw->entry_count; i++) {
        if (ojw->entries[i].entry_id == entry_id)
            return ojw->entries[i].written;
    }
    return false;
}

void ojw_get_stats(OrderedJournalWriter *ojw, int *entries, int *writes, int *flushes) {
    *entries = ojw->entry_count;
    *writes = ojw->writes_performed;
    *flushes = ojw->flushes_performed;
}
'''
    result = evaluate(test_code)
    print(f"Test result: {result}")
