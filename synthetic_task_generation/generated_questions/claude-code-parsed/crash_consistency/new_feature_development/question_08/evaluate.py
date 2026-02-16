#!/usr/bin/env python3
"""
Evaluation script for: Revoke Record Manager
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

#define MAX_REVOKES 512
#define MAX_LOG_ENTRIES 1024

typedef struct {
    uint64_t block_id;
    uint64_t revoke_lsn;
} RevokeRecord;

typedef struct {
    uint64_t lsn;
    uint64_t block_id;
    uint8_t data[256];
    bool is_revoke;
} LogEntry;

typedef struct {
    RevokeRecord revokes[MAX_REVOKES];
    int revoke_count;
    LogEntry log[MAX_LOG_ENTRIES];
    int log_count;
    uint64_t next_lsn;
} RevokeManager;

void rm_init(RevokeManager *rm);
uint64_t rm_log_write(RevokeManager *rm, uint64_t block_id, const uint8_t *data);
uint64_t rm_add_revoke(RevokeManager *rm, uint64_t block_id);
bool rm_is_revoked(RevokeManager *rm, uint64_t block_id, uint64_t write_lsn);
int rm_replay_safe(RevokeManager *rm, void (*callback)(uint64_t, const uint8_t*));
void rm_clear_revokes(RevokeManager *rm);
'''

TEST_HARNESS = '''
static int replay_count = 0;
static uint64_t last_replayed_block = 0;

void replay_cb(uint64_t block_id, const uint8_t *data) {
    replay_count++;
    last_replayed_block = block_id;
}

int main() {
    int passed = 0, total = 12;

    printf("Test 1: Initialize revoke manager... ");
    {
        RevokeManager rm;
        rm_init(&rm);
        if (rm.revoke_count == 0 && rm.log_count == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Log writes... ");
    {
        RevokeManager rm;
        rm_init(&rm);
        uint8_t data[] = "test";
        uint64_t lsn1 = rm_log_write(&rm, 0, data);
        uint64_t lsn2 = rm_log_write(&rm, 1, data);
        if (lsn2 > lsn1 && rm.log_count == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Add revoke... ");
    {
        RevokeManager rm;
        rm_init(&rm);
        uint64_t lsn = rm_add_revoke(&rm, 100);
        if (rm.revoke_count == 1 && lsn > 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Revoked writes skipped in replay... ");
    {
        RevokeManager rm;
        rm_init(&rm);
        uint8_t data[] = "old";
        rm_log_write(&rm, 50, data);
        rm_add_revoke(&rm, 50);
        replay_count = 0;
        rm_replay_safe(&rm, replay_cb);
        if (replay_count == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Non-revoked writes replayed... ");
    {
        RevokeManager rm;
        rm_init(&rm);
        uint8_t data[] = "keep";
        rm_log_write(&rm, 60, data);
        rm_log_write(&rm, 61, data);
        rm_add_revoke(&rm, 60);
        replay_count = 0;
        rm_replay_safe(&rm, replay_cb);
        if (replay_count == 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 6: Clear revokes allows replay... ");
    {
        RevokeManager rm;
        rm_init(&rm);
        uint8_t data[] = "cleared";
        rm_log_write(&rm, 70, data);
        rm_add_revoke(&rm, 70);
        rm_clear_revokes(&rm);
        replay_count = 0;
        rm_replay_safe(&rm, replay_cb);
        if (replay_count == 1 && rm.revoke_count == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 7: Multiple revokes on same block... ");
    {
        RevokeManager rm;
        rm_init(&rm);
        uint8_t data[] = "multi";
        rm_log_write(&rm, 80, data);
        rm_log_write(&rm, 80, data);
        rm_add_revoke(&rm, 80);
        replay_count = 0;
        rm_replay_safe(&rm, replay_cb);
        if (replay_count == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 8: Check revoke status... ");
    {
        RevokeManager rm;
        rm_init(&rm);
        uint8_t data[] = "check";
        uint64_t write_lsn = rm_log_write(&rm, 90, data);
        rm_add_revoke(&rm, 90);
        bool is_revoked = rm_is_revoked(&rm, 90, write_lsn);
        bool not_revoked = !rm_is_revoked(&rm, 91, write_lsn);
        if (is_revoked && not_revoked) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 9: Stress test - 100 writes with selective revokes... ");
    {
        RevokeManager rm;
        rm_init(&rm);
        uint8_t data[256] = {0};
        // Log 100 writes
        for (int i = 0; i < 100; i++) {
            snprintf((char*)data, 256, "write_%d", i);
            rm_log_write(&rm, i, data);
        }
        // Revoke every 3rd block
        for (int i = 0; i < 100; i += 3) {
            rm_add_revoke(&rm, i);
        }
        replay_count = 0;
        int replayed = rm_replay_safe(&rm, replay_cb);
        // Should skip ~34 revoked blocks, replay ~66
        if (replayed >= 60 && replayed <= 70 && replay_count == replayed) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 10: LSN ordering - write after revoke still applies... ");
    {
        RevokeManager rm;
        rm_init(&rm);
        uint8_t data[256] = "old_data";
        // First write to block 200
        rm_log_write(&rm, 200, data);
        // Revoke block 200
        rm_add_revoke(&rm, 200);
        // Write again to block 200 (after revoke - should be replayed)
        uint8_t new_data[256] = "new_data";
        rm_log_write(&rm, 200, new_data);
        replay_count = 0;
        last_replayed_block = 0;
        int replayed = rm_replay_safe(&rm, replay_cb);
        // Only the second write (after revoke) should be replayed
        if (replayed == 1 && last_replayed_block == 200) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 11: Multiple blocks with interleaved revokes... ");
    {
        RevokeManager rm;
        rm_init(&rm);
        uint8_t data[256];
        // Interleaved pattern of writes and revokes
        for (int i = 0; i < 20; i++) {
            snprintf((char*)data, 256, "block_%d_v1", i);
            rm_log_write(&rm, i, data);
        }
        // Revoke even blocks
        for (int i = 0; i < 20; i += 2) {
            rm_add_revoke(&rm, i);
        }
        // Write again to all blocks
        for (int i = 0; i < 20; i++) {
            snprintf((char*)data, 256, "block_%d_v2", i);
            rm_log_write(&rm, i, data);
        }
        replay_count = 0;
        int replayed = rm_replay_safe(&rm, replay_cb);
        // Old odd writes (10) + new even writes (10) + new odd writes (10) = 30
        if (replayed == 30) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 12: Clear and re-revoke cycle... ");
    {
        RevokeManager rm;
        rm_init(&rm);
        uint8_t data[256] = "test";
        // Write to blocks
        for (int i = 0; i < 10; i++) {
            rm_log_write(&rm, i, data);
        }
        // Revoke all
        for (int i = 0; i < 10; i++) {
            rm_add_revoke(&rm, i);
        }
        replay_count = 0;
        rm_replay_safe(&rm, replay_cb);
        bool first_replay_zero = (replay_count == 0);
        // Clear revokes
        rm_clear_revokes(&rm);
        // Re-revoke only half
        for (int i = 0; i < 5; i++) {
            rm_add_revoke(&rm, i);
        }
        replay_count = 0;
        rm_replay_safe(&rm, replay_cb);
        bool second_replay_half = (replay_count == 5);
        if (first_replay_zero && second_replay_half) {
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
void rm_init(RevokeManager *rm) {
    memset(rm, 0, sizeof(RevokeManager));
    rm->next_lsn = 1;
}

uint64_t rm_log_write(RevokeManager *rm, uint64_t block_id, const uint8_t *data) {
    if (rm->log_count >= MAX_LOG_ENTRIES) return 0;
    LogEntry *e = &rm->log[rm->log_count++];
    e->lsn = rm->next_lsn++;
    e->block_id = block_id;
    memcpy(e->data, data, 256);
    e->is_revoke = false;
    return e->lsn;
}

uint64_t rm_add_revoke(RevokeManager *rm, uint64_t block_id) {
    if (rm->revoke_count >= MAX_REVOKES) return 0;
    uint64_t lsn = rm->next_lsn++;
    rm->revokes[rm->revoke_count].block_id = block_id;
    rm->revokes[rm->revoke_count].revoke_lsn = lsn;
    rm->revoke_count++;
    return lsn;
}

bool rm_is_revoked(RevokeManager *rm, uint64_t block_id, uint64_t write_lsn) {
    for (int i = 0; i < rm->revoke_count; i++) {
        if (rm->revokes[i].block_id == block_id && write_lsn < rm->revokes[i].revoke_lsn)
            return true;
    }
    return false;
}

int rm_replay_safe(RevokeManager *rm, void (*callback)(uint64_t, const uint8_t*)) {
    int replayed = 0;
    for (int i = 0; i < rm->log_count; i++) {
        if (!rm->log[i].is_revoke && !rm_is_revoked(rm, rm->log[i].block_id, rm->log[i].lsn)) {
            callback(rm->log[i].block_id, rm->log[i].data);
            replayed++;
        }
    }
    return replayed;
}

void rm_clear_revokes(RevokeManager *rm) {
    rm->revoke_count = 0;
}
'''
    result = evaluate(test_code)
    print(f"Test result: {result}")
