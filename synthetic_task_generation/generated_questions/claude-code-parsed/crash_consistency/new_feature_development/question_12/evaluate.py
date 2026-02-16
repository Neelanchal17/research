#!/usr/bin/env python3
"""
Evaluation script for: Dual-Copy Superblock Manager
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

#define SUPERBLOCK_SIZE 512

typedef struct {
    uint32_t magic;
    uint32_t version;
    uint64_t block_count;
    uint64_t free_blocks;
    uint64_t root_inode;
    uint32_t checksum;
    uint32_t sequence;
} Superblock;

typedef struct {
    Superblock copy_a;
    Superblock copy_b;
    int active_copy;
    bool copy_a_valid;
    bool copy_b_valid;
    uint32_t updates;
} DualSuperblock;

void dsb_init(DualSuperblock *dsb, uint64_t block_count);
bool dsb_read(DualSuperblock *dsb, Superblock *out);
bool dsb_update(DualSuperblock *dsb, const Superblock *new_sb);
bool dsb_recover(DualSuperblock *dsb);
uint32_t dsb_compute_checksum(const Superblock *sb);
bool dsb_validate(const Superblock *sb);
void dsb_get_status(DualSuperblock *dsb, int *active, bool *a_valid, bool *b_valid);
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 12;

    printf("Test 1: Initialize dual superblock... ");
    {
        DualSuperblock dsb;
        dsb_init(&dsb, 1000);
        if (dsb.copy_a.block_count == 1000 && dsb.copy_b.block_count == 1000) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Read superblock... ");
    {
        DualSuperblock dsb;
        dsb_init(&dsb, 2000);
        Superblock sb;
        bool ok = dsb_read(&dsb, &sb);
        if (ok && sb.block_count == 2000) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Update superblock... ");
    {
        DualSuperblock dsb;
        dsb_init(&dsb, 1000);
        Superblock new_sb;
        dsb_read(&dsb, &new_sb);
        new_sb.free_blocks = 500;
        dsb_update(&dsb, &new_sb);
        Superblock check;
        dsb_read(&dsb, &check);
        if (check.free_blocks == 500) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Checksum validation... ");
    {
        DualSuperblock dsb;
        dsb_init(&dsb, 1000);
        Superblock sb;
        dsb_read(&dsb, &sb);
        uint32_t checksum = dsb_compute_checksum(&sb);
        sb.checksum = checksum;
        if (dsb_validate(&sb)) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Recovery from corruption... ");
    {
        DualSuperblock dsb;
        dsb_init(&dsb, 1000);
        dsb.copy_a.magic = 0xDEADBEEF;
        dsb.copy_a_valid = false;
        bool ok = dsb_recover(&dsb);
        Superblock sb;
        dsb_read(&dsb, &sb);
        if (ok && sb.block_count == 1000) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 6: Status tracking... ");
    {
        DualSuperblock dsb;
        dsb_init(&dsb, 1000);
        int active;
        bool a_valid, b_valid;
        dsb_get_status(&dsb, &active, &a_valid, &b_valid);
        if (a_valid && b_valid && (active == 0 || active == 1)) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 7: Alternating updates toggle active copy... ");
    {
        DualSuperblock dsb;
        dsb_init(&dsb, 1000);
        Superblock sb;
        dsb_read(&dsb, &sb);
        int initial_active = dsb.active_copy;
        sb.free_blocks = 900;
        dsb_update(&dsb, &sb);
        int after_first = dsb.active_copy;
        dsb_read(&dsb, &sb);
        sb.free_blocks = 800;
        dsb_update(&dsb, &sb);
        int after_second = dsb.active_copy;
        if (initial_active != after_first && after_first != after_second) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 8: Recover picks higher sequence... ");
    {
        DualSuperblock dsb;
        dsb_init(&dsb, 1000);
        Superblock sb;
        dsb_read(&dsb, &sb);
        sb.free_blocks = 500;
        dsb_update(&dsb, &sb);
        dsb_read(&dsb, &sb);
        sb.free_blocks = 300;
        dsb_update(&dsb, &sb);
        dsb.copy_a_valid = true;
        dsb.copy_b_valid = true;
        dsb_recover(&dsb);
        Superblock recovered;
        dsb_read(&dsb, &recovered);
        if (recovered.sequence >= 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 9: Stress test - 100 consecutive updates... ");
    {
        DualSuperblock dsb;
        dsb_init(&dsb, 10000);
        Superblock sb;
        bool all_ok = true;
        // Perform 100 updates, checking consistency each time
        for (int i = 0; i < 100; i++) {
            dsb_read(&dsb, &sb);
            sb.free_blocks = 10000 - (i * 100);
            if (!dsb_update(&dsb, &sb)) {
                all_ok = false;
                break;
            }
            // Verify the update persisted
            Superblock check;
            dsb_read(&dsb, &check);
            if (check.free_blocks != sb.free_blocks) {
                all_ok = false;
                break;
            }
        }
        // Final read should reflect last update
        dsb_read(&dsb, &sb);
        if (all_ok && sb.free_blocks == 100 && sb.sequence >= 100) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 10: Recovery from both copies valid after many updates... ");
    {
        DualSuperblock dsb;
        dsb_init(&dsb, 5000);
        Superblock sb;
        // Do 50 updates
        for (int i = 0; i < 50; i++) {
            dsb_read(&dsb, &sb);
            sb.free_blocks = 5000 - i * 10;
            dsb_update(&dsb, &sb);
        }
        // Both copies should be valid (alternating updates)
        dsb.copy_a_valid = true;
        dsb.copy_b_valid = true;
        // Recovery should pick the one with higher sequence
        bool ok = dsb_recover(&dsb);
        Superblock recovered;
        dsb_read(&dsb, &recovered);
        // After 50 updates, sequence should be at least 50
        if (ok && recovered.sequence >= 50) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 11: Checksum integrity across multiple updates... ");
    {
        DualSuperblock dsb;
        dsb_init(&dsb, 2000);
        Superblock sb;
        bool all_valid = true;
        // Perform updates and verify checksum validity
        for (int i = 0; i < 30; i++) {
            dsb_read(&dsb, &sb);
            sb.free_blocks = 2000 - i * 50;
            sb.root_inode = i + 1;
            dsb_update(&dsb, &sb);
            // Check that active copy has valid checksum
            Superblock *active = (dsb.active_copy == 0) ? &dsb.copy_a : &dsb.copy_b;
            if (!dsb_validate(active)) {
                all_valid = false;
                break;
            }
        }
        if (all_valid) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 12: Corrupt both copies, recovery fails... ");
    {
        DualSuperblock dsb;
        dsb_init(&dsb, 3000);
        Superblock sb;
        dsb_read(&dsb, &sb);
        sb.free_blocks = 2000;
        dsb_update(&dsb, &sb);
        // Corrupt both copies
        dsb.copy_a_valid = false;
        dsb.copy_b_valid = false;
        // Recovery should fail
        bool recovered = dsb_recover(&dsb);
        if (!recovered) {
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
#define SB_MAGIC 0x53425F4D

uint32_t dsb_compute_checksum(const Superblock *sb) {
    uint32_t sum = 0;
    const uint8_t *p = (const uint8_t*)sb;
    // Compute checksum over all fields except the checksum field itself
    // Fields before checksum: magic(4) + version(4) + block_count(8) + free_blocks(8) + root_inode(8) = 32 bytes
    // Then skip checksum (4 bytes), then include sequence (4 bytes)
    for (size_t i = 0; i < 32; i++)  // magic through root_inode
        sum += p[i];
    for (size_t i = 36; i < sizeof(Superblock); i++)  // sequence
        sum += p[i];
    return sum;
}

bool dsb_validate(const Superblock *sb) {
    return sb->checksum == dsb_compute_checksum(sb);
}

void dsb_init(DualSuperblock *dsb, uint64_t block_count) {
    memset(dsb, 0, sizeof(DualSuperblock));
    dsb->copy_a.magic = SB_MAGIC;
    dsb->copy_a.version = 1;
    dsb->copy_a.block_count = block_count;
    dsb->copy_a.free_blocks = block_count;
    dsb->copy_a.sequence = 1;
    dsb->copy_a.checksum = dsb_compute_checksum(&dsb->copy_a);
    memcpy(&dsb->copy_b, &dsb->copy_a, sizeof(Superblock));
    dsb->copy_a_valid = true;
    dsb->copy_b_valid = true;
    dsb->active_copy = 0;
}

bool dsb_read(DualSuperblock *dsb, Superblock *out) {
    if (dsb->active_copy == 0 && dsb->copy_a_valid) {
        memcpy(out, &dsb->copy_a, sizeof(Superblock));
        return true;
    } else if (dsb->copy_b_valid) {
        memcpy(out, &dsb->copy_b, sizeof(Superblock));
        return true;
    }
    return false;
}

bool dsb_update(DualSuperblock *dsb, const Superblock *new_sb) {
    Superblock updated = *new_sb;
    updated.sequence++;
    updated.checksum = dsb_compute_checksum(&updated);
    if (dsb->active_copy == 0) {
        memcpy(&dsb->copy_b, &updated, sizeof(Superblock));
        dsb->copy_b_valid = true;
        dsb->active_copy = 1;
    } else {
        memcpy(&dsb->copy_a, &updated, sizeof(Superblock));
        dsb->copy_a_valid = true;
        dsb->active_copy = 0;
    }
    dsb->updates++;
    return true;
}

bool dsb_recover(DualSuperblock *dsb) {
    if (dsb->copy_a_valid && dsb->copy_b_valid) {
        dsb->active_copy = (dsb->copy_a.sequence >= dsb->copy_b.sequence) ? 0 : 1;
    } else if (dsb->copy_a_valid) {
        dsb->active_copy = 0;
    } else if (dsb->copy_b_valid) {
        dsb->active_copy = 1;
    } else {
        return false;
    }
    return true;
}

void dsb_get_status(DualSuperblock *dsb, int *active, bool *a_valid, bool *b_valid) {
    *active = dsb->active_copy;
    *a_valid = dsb->copy_a_valid;
    *b_valid = dsb->copy_b_valid;
}
'''
    result = evaluate(test_code)
    print(f"Test result: {result}")
