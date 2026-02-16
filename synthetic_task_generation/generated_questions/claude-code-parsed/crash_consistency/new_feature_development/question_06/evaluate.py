#!/usr/bin/env python3
"""
Evaluation script for: Soft Updates Dependency Tracker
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

#define MAX_DEPS 256
#define MAX_BLOCKS 128

typedef struct {
    int block_id;
    int depends_on[8];  // Block IDs this block depends on
    int dep_count;
    bool written;
    bool safe_to_write;
} DependencyNode;

typedef struct {
    DependencyNode nodes[MAX_BLOCKS];
    int node_count;
    int writes_ordered;
    int writes_reordered;
    bool has_cycle;
} SoftUpdates;

void su_init(SoftUpdates *su);
int su_add_block(SoftUpdates *su, int block_id);
bool su_add_dependency(SoftUpdates *su, int block_id, int depends_on);
bool su_check_cycle(SoftUpdates *su);
int su_get_ready_blocks(SoftUpdates *su, int *out_blocks, int max);
bool su_mark_written(SoftUpdates *su, int block_id);
void su_get_stats(SoftUpdates *su, int *ordered, int *reordered);
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 13;

    printf("Test 1: Initialize soft updates... ");
    {
        SoftUpdates su;
        su_init(&su);
        if (su.node_count == 0 && !su.has_cycle) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Add blocks and dependencies... ");
    {
        SoftUpdates su;
        su_init(&su);
        su_add_block(&su, 1);
        su_add_block(&su, 2);
        su_add_dependency(&su, 2, 1);
        if (su.node_count == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Detect cycle... ");
    {
        SoftUpdates su;
        su_init(&su);
        su_add_block(&su, 1);
        su_add_block(&su, 2);
        su_add_block(&su, 3);
        su_add_dependency(&su, 2, 1);
        su_add_dependency(&su, 3, 2);
        su_add_dependency(&su, 1, 3);
        bool cycle = su_check_cycle(&su);
        if (cycle) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Get ready blocks... ");
    {
        SoftUpdates su;
        su_init(&su);
        su_add_block(&su, 1);
        su_add_block(&su, 2);
        su_add_block(&su, 3);
        su_add_dependency(&su, 2, 1);
        su_add_dependency(&su, 3, 2);
        int ready[10];
        int count = su_get_ready_blocks(&su, ready, 10);
        if (count == 1 && ready[0] == 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Mark written unlocks dependents... ");
    {
        SoftUpdates su;
        su_init(&su);
        su_add_block(&su, 1);
        su_add_block(&su, 2);
        su_add_dependency(&su, 2, 1);
        su_mark_written(&su, 1);
        int ready[10];
        int count = su_get_ready_blocks(&su, ready, 10);
        if (count == 1 && ready[0] == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 6: Stats tracking... ");
    {
        SoftUpdates su;
        su_init(&su);
        su_add_block(&su, 1);
        su_add_block(&su, 2);
        su_add_block(&su, 3);
        su_add_dependency(&su, 2, 1);
        su_mark_written(&su, 1);
        su_mark_written(&su, 2);
        su_mark_written(&su, 3);
        int ordered, reordered;
        su_get_stats(&su, &ordered, &reordered);
        if (ordered >= 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 7: No cycle in acyclic graph... ");
    {
        SoftUpdates su;
        su_init(&su);
        for (int i = 1; i <= 5; i++) su_add_block(&su, i);
        su_add_dependency(&su, 2, 1);
        su_add_dependency(&su, 3, 1);
        su_add_dependency(&su, 4, 2);
        su_add_dependency(&su, 5, 3);
        bool cycle = su_check_cycle(&su);
        if (!cycle) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 8: Multiple ready blocks... ");
    {
        SoftUpdates su;
        su_init(&su);
        su_add_block(&su, 10);
        su_add_block(&su, 20);
        su_add_block(&su, 30);
        su_add_block(&su, 40);
        su_add_dependency(&su, 40, 10);
        su_add_dependency(&su, 40, 20);
        int ready[10];
        int count = su_get_ready_blocks(&su, ready, 10);
        if (count >= 3) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 9: Chain dependency resolution... ");
    {
        SoftUpdates su;
        su_init(&su);
        for (int i = 1; i <= 4; i++) su_add_block(&su, i);
        su_add_dependency(&su, 2, 1);
        su_add_dependency(&su, 3, 2);
        su_add_dependency(&su, 4, 3);
        su_mark_written(&su, 1);
        su_mark_written(&su, 2);
        int ready[10];
        int count = su_get_ready_blocks(&su, ready, 10);
        if (count == 1 && ready[0] == 3) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 10: Large dependency graph - 50 blocks... ");
    {
        SoftUpdates su;
        su_init(&su);
        // Create a large dependency tree
        for (int i = 1; i <= 50; i++) su_add_block(&su, i);
        // Create dependencies: each block depends on block i-1
        for (int i = 2; i <= 50; i++) {
            su_add_dependency(&su, i, i-1);
        }
        // Write blocks in order
        for (int i = 1; i <= 50; i++) {
            su_mark_written(&su, i);
        }
        int ordered, reordered;
        su_get_stats(&su, &ordered, &reordered);
        if (ordered == 50) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 11: Complex DAG with multiple paths... ");
    {
        SoftUpdates su;
        su_init(&su);
        // Create diamond-shaped dependencies
        //     1
        //    / \\
        //   2   3
        //    \\ /
        //     4
        for (int i = 1; i <= 4; i++) su_add_block(&su, i);
        su_add_dependency(&su, 2, 1);
        su_add_dependency(&su, 3, 1);
        su_add_dependency(&su, 4, 2);
        su_add_dependency(&su, 4, 3);
        // Initially only block 1 should be ready
        int ready[10];
        int count = su_get_ready_blocks(&su, ready, 10);
        if (count == 1 && ready[0] == 1) {
            // Write block 1
            su_mark_written(&su, 1);
            count = su_get_ready_blocks(&su, ready, 10);
            // Now blocks 2 and 3 should be ready
            if (count == 2) {
                su_mark_written(&su, 2);
                su_mark_written(&su, 3);
                count = su_get_ready_blocks(&su, ready, 10);
                // Now block 4 should be ready
                if (count == 1 && ready[0] == 4) {
                    printf("PASS\\n"); passed++;
                } else printf("FAIL\\n");
            } else printf("FAIL\\n");
        } else printf("FAIL\\n");
    }

    printf("Test 12: Cycle detection in complex graph... ");
    {
        SoftUpdates su;
        su_init(&su);
        // Create a more complex cycle
        for (int i = 1; i <= 6; i++) su_add_block(&su, i);
        su_add_dependency(&su, 2, 1);
        su_add_dependency(&su, 3, 2);
        su_add_dependency(&su, 4, 3);
        su_add_dependency(&su, 5, 4);
        su_add_dependency(&su, 6, 5);
        su_add_dependency(&su, 3, 6);  // Creates cycle 3->4->5->6->3
        bool cycle = su_check_cycle(&su);
        if (cycle && su.has_cycle) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 13: Wide dependency tree... ");
    {
        SoftUpdates su;
        su_init(&su);
        // Create a tree where block 1 is the root
        // and blocks 2-20 all depend on block 1
        su_add_block(&su, 1);
        for (int i = 2; i <= 20; i++) {
            su_add_block(&su, i);
            su_add_dependency(&su, i, 1);
        }
        // Initially only block 1 should be ready
        int ready[30];
        int count = su_get_ready_blocks(&su, ready, 30);
        if (count == 1 && ready[0] == 1) {
            su_mark_written(&su, 1);
            // Now all other 19 blocks should be ready
            count = su_get_ready_blocks(&su, ready, 30);
            if (count == 19) {
                printf("PASS\\n"); passed++;
            } else printf("FAIL\\n");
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
static int find_node(SoftUpdates *su, int block_id) {
    for (int i = 0; i < su->node_count; i++)
        if (su->nodes[i].block_id == block_id) return i;
    return -1;
}

void su_init(SoftUpdates *su) {
    memset(su, 0, sizeof(SoftUpdates));
}

int su_add_block(SoftUpdates *su, int block_id) {
    if (su->node_count >= MAX_BLOCKS) return -1;
    int idx = su->node_count++;
    su->nodes[idx].block_id = block_id;
    su->nodes[idx].dep_count = 0;
    su->nodes[idx].written = false;
    su->nodes[idx].safe_to_write = true;
    return idx;
}

bool su_add_dependency(SoftUpdates *su, int block_id, int depends_on) {
    int idx = find_node(su, block_id);
    if (idx < 0) return false;
    if (su->nodes[idx].dep_count >= 8) return false;
    su->nodes[idx].depends_on[su->nodes[idx].dep_count++] = depends_on;
    su->nodes[idx].safe_to_write = false;
    return true;
}

static bool dfs_cycle(SoftUpdates *su, int node, bool *visited, bool *rec_stack) {
    visited[node] = true;
    rec_stack[node] = true;
    for (int i = 0; i < su->nodes[node].dep_count; i++) {
        int dep_idx = find_node(su, su->nodes[node].depends_on[i]);
        if (dep_idx >= 0) {
            if (!visited[dep_idx] && dfs_cycle(su, dep_idx, visited, rec_stack)) return true;
            else if (rec_stack[dep_idx]) return true;
        }
    }
    rec_stack[node] = false;
    return false;
}

bool su_check_cycle(SoftUpdates *su) {
    bool visited[MAX_BLOCKS] = {false};
    bool rec_stack[MAX_BLOCKS] = {false};
    for (int i = 0; i < su->node_count; i++) {
        if (!visited[i] && dfs_cycle(su, i, visited, rec_stack)) {
            su->has_cycle = true;
            return true;
        }
    }
    return false;
}

int su_get_ready_blocks(SoftUpdates *su, int *out_blocks, int max) {
    int count = 0;
    for (int i = 0; i < su->node_count && count < max; i++) {
        if (su->nodes[i].written) continue;
        bool ready = true;
        for (int j = 0; j < su->nodes[i].dep_count; j++) {
            int dep_idx = find_node(su, su->nodes[i].depends_on[j]);
            if (dep_idx >= 0 && !su->nodes[dep_idx].written) {
                ready = false;
                break;
            }
        }
        if (ready) out_blocks[count++] = su->nodes[i].block_id;
    }
    return count;
}

bool su_mark_written(SoftUpdates *su, int block_id) {
    int idx = find_node(su, block_id);
    if (idx < 0) return false;
    su->nodes[idx].written = true;
    su->writes_ordered++;
    return true;
}

void su_get_stats(SoftUpdates *su, int *ordered, int *reordered) {
    *ordered = su->writes_ordered;
    *reordered = su->writes_reordered;
}
'''
    result = evaluate(test_code)
    print(f"Test result: {result}")
