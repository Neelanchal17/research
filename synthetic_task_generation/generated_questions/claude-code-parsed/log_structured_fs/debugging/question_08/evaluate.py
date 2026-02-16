#!/usr/bin/env python3
"""
Evaluation script for: Debugging Question 8: Cleaning Cost Formula Error
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure
import re
import subprocess
import tempfile


HEADER_CODE = '''
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <math.h>

struct segment_info {
    double utilization;
    uint32_t age;
};
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;
    struct segment_info seg;

    /* Test 1: Empty segment (u=0): benefit = 1*age/1 = age */
    seg.utilization = 0.0;
    seg.age = 10;
    double b1 = calc_cleaning_benefit(&seg);
    if (fabs(b1 - 10.0) < 0.01) {
        printf("Test 1 (empty segment): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (empty segment): FAIL (got %.2f)\\n", b1);
    }

    /* Test 2: Half-full (u=0.5): benefit = 0.5*age/1.5 = age/3 */
    seg.utilization = 0.5;
    seg.age = 30;
    double b2 = calc_cleaning_benefit(&seg);
    if (fabs(b2 - 10.0) < 0.1) {
        printf("Test 2 (half full): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (half full): FAIL (got %.2f)\\n", b2);
    }

    /* Test 3: Full segment (u=1.0): benefit = 0 */
    seg.utilization = 1.0;
    seg.age = 100;
    double b3 = calc_cleaning_benefit(&seg);
    if (fabs(b3 - 0.0) < 0.01) {
        printf("Test 3 (full segment): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (full segment): FAIL\\n");
    }

    /* Test 4: Low utilization favored: u=0.2 vs u=0.8 (same age) */
    struct segment_info low = {0.2, 20};
    struct segment_info high = {0.8, 20};
    double b_low = calc_cleaning_benefit(&low);
    double b_high = calc_cleaning_benefit(&high);
    if (b_low > b_high) {
        printf("Test 4 (low util preferred): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (low util preferred): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}
'''

EXPECTED_LINE = "17"


def extract_c_code(response: str) -> str:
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


def check_line_answer(response: str) -> bool:
    """Check if response identifies the correct line."""
    if EXPECTED_LINE and EXPECTED_LINE in response:
        return True
    return False


def check_mcq_answer(response: str) -> float:
    """Check if MCQ answer is correct."""
    response_upper = response.strip().upper()
    if response_upper.startswith('B') or response_upper == 'B':
        return 0.3
    return 0.0

def evaluate_llm_response(response: Response_structure) -> tuple:
    response_str = response.answer + "\\n" + response.code

    results = {"line_correct": False, "code_score": 0.0}

    mcq_score = check_mcq_answer(response.answer)
    results["line_correct"] = mcq_score > 0

    student_code = extract_c_code(response.code)
    if not student_code.strip():
        result_score = mcq_score
        passed = result_score >= 0.5
        return (passed, {"score": result_score}, result_score, None)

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
            result_score = mcq_score
            passed = result_score >= 0.5
            return (passed, {"score": result_score}, result_score, None)

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                code_score = passed / total
                final_score = mcq_score + (0.7 * code_score)
                result_score = final_score
                passed = result_score >= 0.5
                return (passed, {"score": result_score}, result_score, None)
            result_score = mcq_score
            passed = result_score >= 0.5
            return (passed, {"score": result_score}, result_score, None)
        except subprocess.TimeoutExpired:
            result_score = mcq_score
            passed = result_score >= 0.5
            return (passed, {"score": result_score}, result_score, None)
        except Exception as e:
            result_score = mcq_score
            passed = result_score >= 0.5
            return (passed, {"score": result_score}, result_score, None)


if __name__ == "__main__":
    test_response = Response_structure(
        answer="28",
        code='''void lfs_init(struct lfs *fs) {
    memset(fs->imap, -1, sizeof(fs->imap));
    fs->segment_offset = 0;
}

int32_t lfs_write_inode(struct lfs *fs, int inode_num, const uint8_t *data, size_t len) {
    if (inode_num < 0 || inode_num >= MAX_INODES) return -1;
    if (fs->segment_offset + len > SEGMENT_SIZE) return -1;
    int32_t disk_addr = fs->segment_offset;
    memcpy(fs->segment_buffer + fs->segment_offset, data, len);
    fs->segment_offset += len;
    fs->imap[inode_num] = disk_addr;  /* Fixed: Update imap */
    return disk_addr;
}

int32_t lfs_lookup_inode(struct lfs *fs, int inode_num) {
    if (inode_num < 0 || inode_num >= MAX_INODES) return -1;
    return fs->imap[inode_num];
}'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")

