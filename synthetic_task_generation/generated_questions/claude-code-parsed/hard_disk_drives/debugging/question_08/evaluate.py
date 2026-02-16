#!/usr/bin/env python3
"""
Evaluation script for: Unknown
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import subprocess
import tempfile
import re

from output_structure import Response_structure


HEADER_CODE = '''
#include <stdio.h>
#include <pthread.h>
#define MAX_REQ 256
struct request {
int track; double timeout_ms; double submit_time; int completed; };
struct timeout_mgr {
struct request requests[MAX_REQ]; int count; pthread_mutex_t lock; };
void init_mgr(struct timeout_mgr *m) { m->count = 0; pthread_mutex_init(&m->lock, NULL); }
void add_req(struct timeout_mgr *m, int t, double timeout, double submit) {
    if (m->count < MAX_REQ) {
        m->requests[m->count].track = t;
        m->requests[m->count].timeout_ms = timeout;
        m->requests[m->count].submit_time = submit;
        m->requests[m->count].completed = 0;
        m->count++;
    }
}
'''

TEST_HARNESS = '''
int main() {
    struct timeout_mgr m; init_mgr(&m); int passed = 0; int timed_out[MAX_REQ];
    add_req(&m, 100, 10.0, 0.0);
    add_req(&m, 200, 20.0, 5.0);
    int n = check_timeouts(&m, 15.0, timed_out);
    if (n == 1 && timed_out[0] == 0) { printf("Test 1 PASS\\n"); passed++; } else { printf("Test 1 FAIL n=%d\\n", n); }
    complete_request(&m, 0);
    if (m.count == 1) { printf("Test 2 PASS\\n"); passed++; } else { printf("Test 2 FAIL count=%d\\n", m.count); }
    n = check_timeouts(&m, 30.0, timed_out);
    if (n == 1) { printf("Test 3 PASS\\n"); passed++; } else { printf("Test 3 FAIL n=%d\\n", n); }
    printf("Score: %d/3\\n", passed);
    return passed == 3 ? 0 : 1;
}

'''


def extract_c_code(response: str) -> str:
    """Extract C code from response, handling markdown code blocks."""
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



def check_mcq_answer(response: str) -> float:
    """Check if MCQ answer is correct."""
    response_upper = response.strip().upper()
    if response_upper.startswith('B') or response_upper == 'B':
        return 0.3
    return 0.0

def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the LLM response and return (passed, details, score, None)."""
    results = {"mcq_correct": False, "code_score": 0.0}
    
    # Check MCQ answer
    results["mcq_correct"] = check_mcq_answer(response.answer)
    
    # Extract code from code field
    student_code = extract_c_code(response.code)
    if not student_code.strip():
        score = 0.3 if results["mcq_correct"] else 0.0
        return (score >= 0.5, {"score": score, "mcq_correct": results["mcq_correct"], "compiled": False, "error": "No code found"}, score, None)

    full_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm'],
            capture_output=True, text=True, timeout=30
        )

        if compile_result.returncode != 0:
            score = 0.3 if results["mcq_correct"] else 0.0
            return (score >= 0.5, {"score": score, "mcq_correct": results["mcq_correct"], "compiled": False, "error": compile_result.stderr}, score, None)

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed_tests = int(score_match.group(1))
                total_tests = int(score_match.group(2))
                code_score = passed_tests / total_tests
                # MCQ: 30%, Compilation: 20%, Tests: 50%
                final_score = (0.3 if results["mcq_correct"] else 0.0) + 0.2 + (0.5 * code_score)
                return (final_score >= 0.5, {"score": final_score, "mcq_correct": results["mcq_correct"], "code_passed": passed_tests, "code_total": total_tests, "compiled": True, "output": output}, final_score, None)
            score = 0.5 if results["mcq_correct"] else 0.2
            return (score >= 0.5, {"score": score, "mcq_correct": results["mcq_correct"], "compiled": True, "error": "Could not parse score", "output": output}, score, None)
        except subprocess.TimeoutExpired:
            score = 0.3 if results["mcq_correct"] else 0.0
            return (score >= 0.5, {"score": score, "mcq_correct": results["mcq_correct"], "compiled": True, "error": "Execution timed out"}, score, None)
        except Exception as e:
            score = 0.3 if results["mcq_correct"] else 0.0
            return (score >= 0.5, {"score": score, "mcq_correct": results["mcq_correct"], "compiled": True, "error": str(e)}, score, None)


if __name__ == "__main__":
    test_response = Response_structure(
        answer="B",
        code='''
void complete_request(struct timeout_mgr *m, int idx) {
    pthread_mutex_lock(&m->lock);
    if (idx >= 0 && idx < m->count) {
        m->requests[idx].completed = 1;
        for (int i = idx; i < m->count - 1; i++)
            m->requests[i] = m->requests[i + 1];
        m->count--;
    }
    pthread_mutex_unlock(&m->lock);
}

int check_timeouts(struct timeout_mgr *m, double current_time, int *timed_out) {
    pthread_mutex_lock(&m->lock);
    int num_timed_out = 0;
    for (int i = 0; i < m->count; i++) {
        if (!m->requests[i].completed) {
            double elapsed = current_time - m->requests[i].submit_time;
            if (elapsed > m->requests[i].timeout_ms) {
                timed_out[num_timed_out++] = i;
            }
        }
    }
    pthread_mutex_unlock(&m->lock);
    return num_timed_out;
}
'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
