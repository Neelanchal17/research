#!/usr/bin/env python3
"""
Evaluation script for: Intent Log for Multi-Step Operations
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

#define MAX_STEPS 16
#define MAX_INTENTS 64

typedef enum {
    OP_CREATE_FILE,
    OP_DELETE_FILE,
    OP_RENAME_FILE,
    OP_EXTEND_FILE
} OperationType;

typedef enum {
    STEP_PENDING,
    STEP_COMPLETED,
    STEP_FAILED
} StepStatus;

typedef struct {
    int step_id;
    char description[64];
    StepStatus status;
    int block_id;
} OperationStep;

typedef struct {
    int intent_id;
    OperationType op_type;
    OperationStep steps[MAX_STEPS];
    int step_count;
    int current_step;
    bool completed;
    bool rolled_back;
} Intent;

typedef struct {
    Intent intents[MAX_INTENTS];
    int intent_count;
    int next_intent_id;
} IntentLog;

void il_init(IntentLog *il);
int il_begin_intent(IntentLog *il, OperationType op);
bool il_add_step(IntentLog *il, int intent_id, const char *desc, int block_id);
bool il_complete_step(IntentLog *il, int intent_id, int step_id);
bool il_complete_intent(IntentLog *il, int intent_id);
int il_recover(IntentLog *il);
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 12;

    printf("Test 1: Initialize intent log... ");
    {
        IntentLog il;
        il_init(&il);
        if (il.intent_count == 0 && il.next_intent_id == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Begin intent... ");
    {
        IntentLog il;
        il_init(&il);
        int id = il_begin_intent(&il, OP_CREATE_FILE);
        if (id >= 0 && il.intent_count == 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Add steps to intent... ");
    {
        IntentLog il;
        il_init(&il);
        int id = il_begin_intent(&il, OP_RENAME_FILE);
        il_add_step(&il, id, "Allocate inode", 10);
        il_add_step(&il, id, "Update directory", 20);
        if (il.intents[0].step_count == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Complete steps and intent... ");
    {
        IntentLog il;
        il_init(&il);
        int id = il_begin_intent(&il, OP_DELETE_FILE);
        il_add_step(&il, id, "Remove dir entry", 5);
        il_add_step(&il, id, "Free inode", 6);
        il_complete_step(&il, id, 0);
        il_complete_step(&il, id, 1);
        bool ok = il_complete_intent(&il, id);
        if (ok && il.intents[0].completed) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Recovery handles incomplete intents... ");
    {
        IntentLog il;
        il_init(&il);
        int id = il_begin_intent(&il, OP_EXTEND_FILE);
        il_add_step(&il, id, "Allocate block", 100);
        il_add_step(&il, id, "Update inode", 101);
        il_complete_step(&il, id, 0);
        int recovered = il_recover(&il);
        if (recovered >= 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 6: Multiple concurrent intents... ");
    {
        IntentLog il;
        il_init(&il);
        int id1 = il_begin_intent(&il, OP_CREATE_FILE);
        int id2 = il_begin_intent(&il, OP_DELETE_FILE);
        il_add_step(&il, id1, "Step1", 10);
        il_add_step(&il, id2, "Step2", 20);
        il_complete_step(&il, id1, 0);
        il_complete_intent(&il, id1);
        if (il.intents[0].completed && !il.intents[1].completed && il.intent_count == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 7: Step status tracking... ");
    {
        IntentLog il;
        il_init(&il);
        int id = il_begin_intent(&il, OP_RENAME_FILE);
        il_add_step(&il, id, "First step", 1);
        il_add_step(&il, id, "Second step", 2);
        il_add_step(&il, id, "Third step", 3);
        il_complete_step(&il, id, 0);
        il_complete_step(&il, id, 1);
        bool step0_done = il.intents[0].steps[0].status == STEP_COMPLETED;
        bool step1_done = il.intents[0].steps[1].status == STEP_COMPLETED;
        bool step2_pending = il.intents[0].steps[2].status == STEP_PENDING;
        if (step0_done && step1_done && step2_pending) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 8: Max steps per intent... ");
    {
        IntentLog il;
        il_init(&il);
        int id = il_begin_intent(&il, OP_EXTEND_FILE);
        bool all_added = true;
        for (int i = 0; i < MAX_STEPS; i++) {
            char desc[64];
            snprintf(desc, 64, "Step %d", i);
            if (!il_add_step(&il, id, desc, i)) {
                all_added = false;
                break;
            }
        }
        if (all_added && il.intents[0].step_count == MAX_STEPS) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 9: Stress test - 30 intents with multiple steps... ");
    {
        IntentLog il;
        il_init(&il);
        bool all_ok = true;
        for (int i = 0; i < 30 && all_ok; i++) {
            int id = il_begin_intent(&il, (OperationType)(i % 4));
            if (id < 0) { all_ok = false; break; }
            // Add 5 steps to each intent
            for (int s = 0; s < 5; s++) {
                char desc[64];
                snprintf(desc, 64, "Intent_%d_Step_%d", i, s);
                if (!il_add_step(&il, id, desc, i * 10 + s)) {
                    all_ok = false;
                    break;
                }
            }
            // Complete some intents
            if (i % 2 == 0) {
                for (int s = 0; s < 5; s++) {
                    il_complete_step(&il, id, s);
                }
                il_complete_intent(&il, id);
            }
        }
        // Count completed and incomplete
        int completed = 0, incomplete = 0;
        for (int i = 0; i < il.intent_count; i++) {
            if (il.intents[i].completed) completed++;
            else incomplete++;
        }
        if (all_ok && completed == 15 && incomplete == 15) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 10: Recovery with mixed states... ");
    {
        IntentLog il;
        il_init(&il);
        // Create intents with different completion states
        int id1 = il_begin_intent(&il, OP_CREATE_FILE);
        int id2 = il_begin_intent(&il, OP_DELETE_FILE);
        int id3 = il_begin_intent(&il, OP_RENAME_FILE);
        int id4 = il_begin_intent(&il, OP_EXTEND_FILE);
        // id1: fully complete
        il_add_step(&il, id1, "Step", 1);
        il_complete_step(&il, id1, 0);
        il_complete_intent(&il, id1);
        // id2: partially complete
        il_add_step(&il, id2, "Step1", 2);
        il_add_step(&il, id2, "Step2", 3);
        il_complete_step(&il, id2, 0);
        // id3: no steps completed
        il_add_step(&il, id3, "Step", 4);
        // id4: fully complete
        il_add_step(&il, id4, "Step", 5);
        il_complete_step(&il, id4, 0);
        il_complete_intent(&il, id4);
        // Recovery should handle id2 and id3
        int recovered = il_recover(&il);
        bool id2_rolled = il.intents[1].rolled_back;
        bool id3_rolled = il.intents[2].rolled_back;
        if (recovered == 2 && id2_rolled && id3_rolled) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 11: Interleaved step completion across intents... ");
    {
        IntentLog il;
        il_init(&il);
        int ids[5];
        // Create 5 intents, each with 3 steps
        for (int i = 0; i < 5; i++) {
            ids[i] = il_begin_intent(&il, OP_CREATE_FILE);
            for (int s = 0; s < 3; s++) {
                char desc[64];
                snprintf(desc, 64, "I%d_S%d", i, s);
                il_add_step(&il, ids[i], desc, i * 100 + s);
            }
        }
        // Complete steps in interleaved order
        for (int s = 0; s < 3; s++) {
            for (int i = 0; i < 5; i++) {
                il_complete_step(&il, ids[i], s);
            }
        }
        // Complete all intents
        for (int i = 0; i < 5; i++) {
            il_complete_intent(&il, ids[i]);
        }
        // Verify all completed
        bool all_complete = true;
        for (int i = 0; i < 5; i++) {
            if (!il.intents[i].completed) all_complete = false;
            for (int s = 0; s < 3; s++) {
                if (il.intents[i].steps[s].status != STEP_COMPLETED) {
                    all_complete = false;
                }
            }
        }
        if (all_complete) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 12: Intent with all step types... ");
    {
        IntentLog il;
        il_init(&il);
        // Test all operation types
        int ids[4];
        ids[0] = il_begin_intent(&il, OP_CREATE_FILE);
        ids[1] = il_begin_intent(&il, OP_DELETE_FILE);
        ids[2] = il_begin_intent(&il, OP_RENAME_FILE);
        ids[3] = il_begin_intent(&il, OP_EXTEND_FILE);
        bool types_ok = (il.intents[0].op_type == OP_CREATE_FILE &&
                         il.intents[1].op_type == OP_DELETE_FILE &&
                         il.intents[2].op_type == OP_RENAME_FILE &&
                         il.intents[3].op_type == OP_EXTEND_FILE);
        // Add max steps to each and complete
        for (int i = 0; i < 4; i++) {
            for (int s = 0; s < MAX_STEPS; s++) {
                char desc[64];
                snprintf(desc, 64, "Op_%d_Step_%d", i, s);
                il_add_step(&il, ids[i], desc, i * 100 + s);
            }
        }
        bool max_steps_ok = true;
        for (int i = 0; i < 4; i++) {
            if (il.intents[i].step_count != MAX_STEPS) max_steps_ok = false;
        }
        if (types_ok && max_steps_ok && il.intent_count == 4) {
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
void il_init(IntentLog *il) {
    memset(il, 0, sizeof(IntentLog));
}

int il_begin_intent(IntentLog *il, OperationType op) {
    if (il->intent_count >= MAX_INTENTS) return -1;
    Intent *intent = &il->intents[il->intent_count++];
    intent->intent_id = il->next_intent_id++;
    intent->op_type = op;
    intent->step_count = 0;
    intent->current_step = 0;
    intent->completed = false;
    intent->rolled_back = false;
    return intent->intent_id;
}

bool il_add_step(IntentLog *il, int intent_id, const char *desc, int block_id) {
    for (int i = 0; i < il->intent_count; i++) {
        if (il->intents[i].intent_id == intent_id) {
            Intent *intent = &il->intents[i];
            if (intent->step_count >= MAX_STEPS) return false;
            OperationStep *step = &intent->steps[intent->step_count++];
            step->step_id = intent->step_count - 1;
            strncpy(step->description, desc, 63);
            step->block_id = block_id;
            step->status = STEP_PENDING;
            return true;
        }
    }
    return false;
}

bool il_complete_step(IntentLog *il, int intent_id, int step_id) {
    for (int i = 0; i < il->intent_count; i++) {
        if (il->intents[i].intent_id == intent_id) {
            if (step_id < il->intents[i].step_count) {
                il->intents[i].steps[step_id].status = STEP_COMPLETED;
                il->intents[i].current_step = step_id + 1;
                return true;
            }
        }
    }
    return false;
}

bool il_complete_intent(IntentLog *il, int intent_id) {
    for (int i = 0; i < il->intent_count; i++) {
        if (il->intents[i].intent_id == intent_id) {
            il->intents[i].completed = true;
            return true;
        }
    }
    return false;
}

int il_recover(IntentLog *il) {
    int recovered = 0;
    for (int i = 0; i < il->intent_count; i++) {
        if (!il->intents[i].completed && !il->intents[i].rolled_back) {
            il->intents[i].rolled_back = true;
            recovered++;
        }
    }
    return recovered;
}
'''
    result = evaluate(test_code)
    print(f"Test result: {result}")
