#!/usr/bin/env python3
"""
Evaluation script for debugging question.
Compiles and runs student code with test harness.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import subprocess
import tempfile
import re

MCQ_ANSWER = "B"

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
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;

#define ATTR_CACHE_TIMEOUT 30  // seconds

typedef struct {
    uint64_t mtime;
    uint64_t size;
    time_t cache_time;
} cached_attrs_t;

typedef struct {
    char *data;
    size_t size;
    uint64_t data_mtime;  // mtime when data was cached
} cached_data_t;

typedef struct {
    cached_attrs_t attrs;
    cached_data_t data;
    bool attrs_valid;
    bool data_valid;
} nfs_cache_entry_t;

static uint64_t simulated_server_mtime = 100;

uint64_t get_server_mtime(int fh) {
    (void)fh;
    return simulated_server_mtime;
}

void set_server_mtime(uint64_t mtime) {
    simulated_server_mtime = mtime;
}

bool is_attr_cache_valid(nfs_cache_entry_t *entry) {
    if (!entry->attrs_valid) return false;
    time_t now = time(NULL);
    return (now - entry->attrs.cache_time) < ATTR_CACHE_TIMEOUT;
}

"""

TEST_HARNESS = """

int main() {
    int passed = 0;
    char buf[256];
    char cached_content[] = "old content";
    char new_content[] = "new content";

    /* Test 1: Read when data is valid and attrs cache valid */
    nfs_cache_entry_t entry1;
    entry1.data.data = cached_content;
    entry1.data.size = strlen(cached_content);
    entry1.data.data_mtime = 100;
    entry1.attrs.mtime = 100;
    entry1.attrs.cache_time = time(NULL);  // fresh attrs
    entry1.attrs_valid = true;
    entry1.data_valid = true;
    set_server_mtime(100);

    int ret = read_cached_data(&entry1, buf, sizeof(buf), 1);
    if (ret > 0 && memcmp(buf, cached_content, ret) == 0) {
        printf("Test 1 (cached data fresh): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (cached data fresh): FAIL\\n");
    }

    /* Test 2: Read when data invalid returns -1 */
    nfs_cache_entry_t entry2;
    entry2.data_valid = false;
    entry2.attrs_valid = true;
    entry2.attrs.cache_time = time(NULL);

    ret = read_cached_data(&entry2, buf, sizeof(buf), 1);
    if (ret < 0) {
        printf("Test 2 (data invalid): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (data invalid): FAIL\\n");
    }

    /* Test 3: Stale data detection - server mtime changed */
    nfs_cache_entry_t entry3;
    entry3.data.data = cached_content;
    entry3.data.size = strlen(cached_content);
    entry3.data.data_mtime = 100;  // data cached at mtime 100
    entry3.attrs.mtime = 100;
    entry3.attrs.cache_time = time(NULL) - ATTR_CACHE_TIMEOUT - 1;  // expired attrs
    entry3.attrs_valid = true;
    entry3.data_valid = true;
    set_server_mtime(200);  // server has newer mtime

    ret = read_cached_data(&entry3, buf, sizeof(buf), 1);
    if (ret < 0 && entry3.data_valid == false) {
        printf("Test 3 (stale detected): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (stale detected): FAIL (ret=%d, valid=%d)\\n", ret, entry3.data_valid);
    }

    /* Test 4: Data still valid when mtime unchanged */
    nfs_cache_entry_t entry4;
    entry4.data.data = cached_content;
    entry4.data.size = strlen(cached_content);
    entry4.data.data_mtime = 100;
    entry4.attrs.mtime = 100;
    entry4.attrs.cache_time = time(NULL) - ATTR_CACHE_TIMEOUT - 1;  // expired attrs
    entry4.attrs_valid = true;
    entry4.data_valid = true;
    set_server_mtime(100);  // server mtime unchanged

    ret = read_cached_data(&entry4, buf, sizeof(buf), 1);
    if (ret > 0) {
        printf("Test 4 (mtime same): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (mtime same): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);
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



def check_mcq_answer(response: str) -> float:
    """Check if MCQ answer is correct."""
    response_upper = response.strip().upper()
    if response_upper.startswith('B') or response_upper == 'B':
        return 0.3
    return 0.0


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the debugging response."""
    results = {"mcq_correct": False, "code_compiled": False}

    # Check MCQ answer (30%)
    mcq_score = check_mcq_answer(response.answer)
    results["mcq_correct"] = mcq_score > 0

    # Check code fix (70%)
    student_code = extract_c_code(response.code)
    if not student_code.strip():
        final_score = mcq_score
        return (final_score >= 0.5, {"score": final_score, **results}, final_score, None)

    full_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        try:
            compile_result = subprocess.run(
                ['gcc', '-o', exe_file, src_file, '-lm', '-w'],
                capture_output=True, text=True, timeout=30
            )
        except subprocess.TimeoutExpired:
            final_score = mcq_score
            return (final_score >= 0.5, {"score": final_score, "error": "Compilation timed out", **results}, final_score, None)

        if compile_result.returncode != 0:
            final_score = mcq_score
            return (final_score >= 0.5, {"score": final_score, "error": compile_result.stderr[:500], **results}, final_score, None)

        results["code_compiled"] = True

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout

            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                code_score = (passed / total) * 0.7 if total > 0 else 0.0
                final_score = mcq_score + code_score
                results["tests_passed"] = passed
                results["tests_total"] = total
                results["output"] = output
                return (final_score >= 0.5, {"score": final_score, **results}, final_score, None)

            final_score = mcq_score
            return (final_score >= 0.5, {"score": final_score, "error": "Could not parse score", "output": output, **results}, final_score, None)
        except subprocess.TimeoutExpired:
            final_score = mcq_score
            return (final_score >= 0.5, {"score": final_score, "error": "Execution timed out", **results}, final_score, None)
        except Exception as e:
            final_score = mcq_score
            return (final_score >= 0.5, {"score": final_score, "error": str(e), **results}, final_score, None)


if __name__ == "__main__":
    test_response = Response_structure(answer="B", code="// test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
