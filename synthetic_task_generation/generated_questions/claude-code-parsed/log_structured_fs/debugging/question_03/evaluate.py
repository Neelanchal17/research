#!/usr/bin/env python3
"""
Evaluation script for: Debugging Question 3: struct checkpoint Region Not Persisted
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
#include <stdbool.h>
#include <string.h>

#define CR_ADDR_1 0
#define CR_ADDR_2 512
#define DISK_SIZE 4096

struct checkpoint_region {
    uint32_t timestamp;
    int32_t imap_addr;
    uint32_t log_end;
    bool valid;
};

struct lfs {
    struct checkpoint_region cr;
    int active_cr;
    uint8_t *disk;
};

static uint8_t disk_storage[DISK_SIZE];
static int write_count = 0;

void write_to_disk(uint8_t *disk, int addr, void *data, size_t len) {
    memcpy(disk + addr, data, len);
    write_count++;
}
'''

TEST_HARNESS = '''
int main(){
    int passed = 0;
    struct lfs fs;
    memset(disk_storage, 0, sizeof(disk_storage));
    fs.disk = disk_storage;
    fs.active_cr = 0;
    memset(&fs.cr, 0, sizeof(fs.cr));

/* Test 1: Update checkpoint triggers disk write */
    write_count = 0;
    lfs_update_checkpoint(&fs, 100, 200);
    if (write_count > 0) {
        printf("Test 1 (disk write): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (disk write): FAIL\\n");
    }

    /* Test 2: CR data persisted correctly */
    struct checkpoint_region *cr_on_disk = (struct checkpoint_region *)(disk_storage + CR_ADDR_2);
    if (cr_on_disk->imap_addr == 100 && cr_on_disk->log_end == 200) {
        printf("Test 2 (data persisted): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (data persisted): FAIL\\n");
    }

    /* Test 3: Second update uses alternate location */
    lfs_update_checkpoint(&fs, 300, 400);
    struct checkpoint_region *cr1 = (struct checkpoint_region *)(disk_storage + CR_ADDR_1);
    if (cr1->imap_addr == 300 && cr1->log_end == 400) {
        printf("Test 3 (alternate CR): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (alternate CR): FAIL\\n");
    }

    /* Test 4: Timestamp increments */
    if (fs.cr.timestamp == 2) {
        printf("Test 4 (timestamp): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (timestamp): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}
'''

EXPECTED_LINE = "32"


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

