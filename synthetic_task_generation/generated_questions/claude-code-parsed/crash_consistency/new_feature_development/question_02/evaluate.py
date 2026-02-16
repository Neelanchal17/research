#!/usr/bin/env python3
"""
Evaluation script for: Copy-on-Write Snapshot System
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
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <time.h>

#define BLOCK_SIZE 4096
#define MAX_BLOCKS 512
#define MAX_SNAPSHOTS 16
#define MAX_COW_BLOCKS 256

typedef struct {
    uint8_t data[BLOCK_SIZE];
    int ref_count;
} PhysicalBlock;

typedef struct {
    int physical_block;  // -1 if unmapped
} BlockMapping;

typedef struct {
    int id;
    char name[64];
    time_t timestamp;
    BlockMapping mappings[MAX_BLOCKS];
    bool valid;
} Snapshot;

typedef struct {
    PhysicalBlock physical[MAX_COW_BLOCKS];
    int physical_count;
    BlockMapping current[MAX_BLOCKS];
    Snapshot snapshots[MAX_SNAPSHOTS];
    int snapshot_count;
    int next_snapshot_id;
    int freed_blocks;
} SnapshotFS;

void sfs_init(SnapshotFS *fs);
bool sfs_write_block(SnapshotFS *fs, int block_id, const uint8_t *data);
bool sfs_read_block(SnapshotFS *fs, int block_id, uint8_t *out);
int sfs_create_snapshot(SnapshotFS *fs, const char *name);
bool sfs_read_from_snapshot(SnapshotFS *fs, int snap_id, int block_id, uint8_t *out);
int sfs_delete_snapshot(SnapshotFS *fs, int snap_id);
int sfs_list_snapshots(SnapshotFS *fs, int *out_ids, int max);
void sfs_get_space_usage(SnapshotFS *fs, int *total, int *unique, int *shared);
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 13;

    printf("Test 1: Initialize snapshot filesystem... ");
    {
        SnapshotFS fs;
        sfs_init(&fs);
        if (fs.snapshot_count == 0 && fs.physical_count == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Write and read block... ");
    {
        SnapshotFS fs;
        sfs_init(&fs);
        uint8_t data[BLOCK_SIZE] = "original";
        sfs_write_block(&fs, 0, data);
        uint8_t read_buf[BLOCK_SIZE];
        sfs_read_block(&fs, 0, read_buf);
        if (memcmp(read_buf, "original", 8) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Snapshot preserves data... ");
    {
        SnapshotFS fs;
        sfs_init(&fs);
        uint8_t data[BLOCK_SIZE] = "v1";
        sfs_write_block(&fs, 0, data);
        int snap = sfs_create_snapshot(&fs, "snap1");
        uint8_t new_data[BLOCK_SIZE] = "v2";
        sfs_write_block(&fs, 0, new_data);
        uint8_t snap_buf[BLOCK_SIZE], curr_buf[BLOCK_SIZE];
        sfs_read_from_snapshot(&fs, snap, 0, snap_buf);
        sfs_read_block(&fs, 0, curr_buf);
        if (memcmp(snap_buf, "v1", 2) == 0 && memcmp(curr_buf, "v2", 2) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Multiple snapshots... ");
    {
        SnapshotFS fs;
        sfs_init(&fs);
        uint8_t d1[BLOCK_SIZE] = "version1";
        sfs_write_block(&fs, 0, d1);
        int s1 = sfs_create_snapshot(&fs, "s1");
        uint8_t d2[BLOCK_SIZE] = "version2";
        sfs_write_block(&fs, 0, d2);
        int s2 = sfs_create_snapshot(&fs, "s2");
        uint8_t d3[BLOCK_SIZE] = "version3";
        sfs_write_block(&fs, 0, d3);
        uint8_t b1[BLOCK_SIZE], b2[BLOCK_SIZE], b3[BLOCK_SIZE];
        sfs_read_from_snapshot(&fs, s1, 0, b1);
        sfs_read_from_snapshot(&fs, s2, 0, b2);
        sfs_read_block(&fs, 0, b3);
        if (memcmp(b1, "version1", 8) == 0 &&
            memcmp(b2, "version2", 8) == 0 &&
            memcmp(b3, "version3", 8) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Delete snapshot frees space... ");
    {
        SnapshotFS fs;
        sfs_init(&fs);
        uint8_t data[BLOCK_SIZE] = "data";
        sfs_write_block(&fs, 0, data);
        int snap = sfs_create_snapshot(&fs, "snap");
        uint8_t new_data[BLOCK_SIZE] = "new";
        sfs_write_block(&fs, 0, new_data);
        int freed = sfs_delete_snapshot(&fs, snap);
        if (freed >= 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 6: List snapshots... ");
    {
        SnapshotFS fs;
        sfs_init(&fs);
        sfs_create_snapshot(&fs, "a");
        sfs_create_snapshot(&fs, "b");
        sfs_create_snapshot(&fs, "c");
        int ids[10];
        int count = sfs_list_snapshots(&fs, ids, 10);
        if (count == 3) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 7: Boundary block IDs (first and last)... ");
    {
        SnapshotFS fs;
        sfs_init(&fs);
        uint8_t d0[BLOCK_SIZE] = "block_zero";
        uint8_t d_last[BLOCK_SIZE] = "block_last";
        bool w1 = sfs_write_block(&fs, 0, d0);
        bool w2 = sfs_write_block(&fs, MAX_BLOCKS - 1, d_last);
        uint8_t r0[BLOCK_SIZE], r_last[BLOCK_SIZE];
        sfs_read_block(&fs, 0, r0);
        sfs_read_block(&fs, MAX_BLOCKS - 1, r_last);
        if (w1 && w2 && memcmp(r0, "block_zero", 10) == 0 && memcmp(r_last, "block_last", 10) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 8: Read from unwritten block returns zeros... ");
    {
        SnapshotFS fs;
        sfs_init(&fs);
        uint8_t buf[BLOCK_SIZE];
        bool result = sfs_read_block(&fs, 100, buf);
        bool all_zeros = true;
        for (int i = 0; i < BLOCK_SIZE; i++) {
            if (buf[i] != 0) { all_zeros = false; break; }
        }
        if (result && all_zeros) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 9: Delete snapshot removes from list... ");
    {
        SnapshotFS fs;
        sfs_init(&fs);
        int s1 = sfs_create_snapshot(&fs, "snap1");
        int s2 = sfs_create_snapshot(&fs, "snap2");
        int s3 = sfs_create_snapshot(&fs, "snap3");
        sfs_delete_snapshot(&fs, s2);
        int ids[10];
        int count = sfs_list_snapshots(&fs, ids, 10);
        if (count == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 10: Stress test - 200 writes with periodic snapshots... ");
    {
        SnapshotFS fs;
        sfs_init(&fs);
        int snap_ids[10];
        int snap_count = 0;
        bool all_ok = true;
        for (int i = 0; i < 200 && all_ok; i++) {
            uint8_t data[BLOCK_SIZE];
            snprintf((char*)data, BLOCK_SIZE, "write_%d", i);
            if (!sfs_write_block(&fs, i % 50, data)) { all_ok = false; break; }
            if (i % 40 == 39 && snap_count < 10) {
                snap_ids[snap_count] = sfs_create_snapshot(&fs, "stress");
                if (snap_ids[snap_count] < 0) { all_ok = false; break; }
                snap_count++;
            }
        }
        // Verify current state
        uint8_t check[BLOCK_SIZE];
        sfs_read_block(&fs, 49, check);
        if (all_ok && snap_count == 5 && memcmp(check, "write_199", 9) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 11: CoW sharing - multiple snapshots share unchanged blocks... ");
    {
        SnapshotFS fs;
        sfs_init(&fs);
        // Write to multiple blocks
        for (int i = 0; i < 20; i++) {
            uint8_t data[BLOCK_SIZE];
            snprintf((char*)data, BLOCK_SIZE, "initial_%d", i);
            sfs_write_block(&fs, i, data);
        }
        int snap1 = sfs_create_snapshot(&fs, "snap1");
        // Only modify some blocks
        for (int i = 0; i < 5; i++) {
            uint8_t data[BLOCK_SIZE];
            snprintf((char*)data, BLOCK_SIZE, "modified_%d", i);
            sfs_write_block(&fs, i, data);
        }
        int snap2 = sfs_create_snapshot(&fs, "snap2");
        // Verify unchanged blocks are still accessible from both snapshots
        uint8_t buf1[BLOCK_SIZE], buf2[BLOCK_SIZE];
        sfs_read_from_snapshot(&fs, snap1, 15, buf1);
        sfs_read_from_snapshot(&fs, snap2, 15, buf2);
        // Modified block should differ
        uint8_t mod1[BLOCK_SIZE], mod2[BLOCK_SIZE];
        sfs_read_from_snapshot(&fs, snap1, 2, mod1);
        sfs_read_from_snapshot(&fs, snap2, 2, mod2);
        if (memcmp(buf1, "initial_15", 10) == 0 &&
            memcmp(buf2, "initial_15", 10) == 0 &&
            memcmp(mod1, "initial_2", 9) == 0 &&
            memcmp(mod2, "modified_2", 10) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 12: Snapshot chain with deletions... ");
    {
        SnapshotFS fs;
        sfs_init(&fs);
        uint8_t d[BLOCK_SIZE];
        // Create chain of snapshots
        int snaps[MAX_SNAPSHOTS];
        for (int i = 0; i < MAX_SNAPSHOTS; i++) {
            snprintf((char*)d, BLOCK_SIZE, "data_%d", i);
            sfs_write_block(&fs, 0, d);
            char name[64];
            snprintf(name, 64, "snap_%d", i);
            snaps[i] = sfs_create_snapshot(&fs, name);
        }
        // Delete every other snapshot
        for (int i = 0; i < MAX_SNAPSHOTS; i += 2) {
            sfs_delete_snapshot(&fs, snaps[i]);
        }
        // Verify remaining snapshots still work
        bool remaining_ok = true;
        for (int i = 1; i < MAX_SNAPSHOTS; i += 2) {
            uint8_t buf[BLOCK_SIZE];
            if (!sfs_read_from_snapshot(&fs, snaps[i], 0, buf)) {
                remaining_ok = false;
                break;
            }
            char expected[32];
            snprintf(expected, 32, "data_%d", i);
            if (memcmp(buf, expected, strlen(expected)) != 0) {
                remaining_ok = false;
                break;
            }
        }
        int ids[MAX_SNAPSHOTS];
        int count = sfs_list_snapshots(&fs, ids, MAX_SNAPSHOTS);
        if (remaining_ok && count == MAX_SNAPSHOTS / 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 13: Space usage tracking accuracy... ");
    {
        SnapshotFS fs;
        sfs_init(&fs);
        // Write some unique data
        for (int i = 0; i < 10; i++) {
            uint8_t data[BLOCK_SIZE];
            snprintf((char*)data, BLOCK_SIZE, "unique_%d", i);
            sfs_write_block(&fs, i, data);
        }
        int total1, unique1, shared1;
        sfs_get_space_usage(&fs, &total1, &unique1, &shared1);
        // Create snapshot - blocks become shared
        int snap = sfs_create_snapshot(&fs, "test");
        int total2, unique2, shared2;
        sfs_get_space_usage(&fs, &total2, &unique2, &shared2);
        // Modify half the blocks - creates new unique blocks
        for (int i = 0; i < 5; i++) {
            uint8_t data[BLOCK_SIZE];
            snprintf((char*)data, BLOCK_SIZE, "new_%d", i);
            sfs_write_block(&fs, i, data);
        }
        int total3, unique3, shared3;
        sfs_get_space_usage(&fs, &total3, &unique3, &shared3);
        // After snapshot, shared count should increase
        // After modifications, we should have mix of unique and shared
        if (total1 >= 10 && total3 > total1 && shared2 > shared1) {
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
// Sample implementation for testing
void sfs_init(SnapshotFS *fs) {
    memset(fs, 0, sizeof(SnapshotFS));
    for (int i = 0; i < MAX_BLOCKS; i++) fs->current[i].physical_block = -1;
}

bool sfs_write_block(SnapshotFS *fs, int block_id, const uint8_t *data) {
    if (block_id < 0 || block_id >= MAX_BLOCKS) return false;
    int pb = fs->physical_count++;
    memcpy(fs->physical[pb].data, data, BLOCK_SIZE);
    fs->physical[pb].ref_count = 1;
    if (fs->current[block_id].physical_block >= 0)
        fs->physical[fs->current[block_id].physical_block].ref_count--;
    fs->current[block_id].physical_block = pb;
    return true;
}

bool sfs_read_block(SnapshotFS *fs, int block_id, uint8_t *out) {
    if (block_id < 0 || block_id >= MAX_BLOCKS) return false;
    int pb = fs->current[block_id].physical_block;
    if (pb < 0) { memset(out, 0, BLOCK_SIZE); return true; }
    memcpy(out, fs->physical[pb].data, BLOCK_SIZE);
    return true;
}

int sfs_create_snapshot(SnapshotFS *fs, const char *name) {
    if (fs->snapshot_count >= MAX_SNAPSHOTS) return -1;
    Snapshot *s = &fs->snapshots[fs->snapshot_count];
    s->id = fs->next_snapshot_id++;
    strncpy(s->name, name, 63);
    s->timestamp = time(NULL);
    memcpy(s->mappings, fs->current, sizeof(fs->current));
    s->valid = true;
    for (int i = 0; i < MAX_BLOCKS; i++)
        if (s->mappings[i].physical_block >= 0)
            fs->physical[s->mappings[i].physical_block].ref_count++;
    return fs->snapshot_count++;
}

bool sfs_read_from_snapshot(SnapshotFS *fs, int snap_id, int block_id, uint8_t *out) {
    if (snap_id < 0 || snap_id >= fs->snapshot_count || !fs->snapshots[snap_id].valid) return false;
    int pb = fs->snapshots[snap_id].mappings[block_id].physical_block;
    if (pb < 0) { memset(out, 0, BLOCK_SIZE); return true; }
    memcpy(out, fs->physical[pb].data, BLOCK_SIZE);
    return true;
}

int sfs_delete_snapshot(SnapshotFS *fs, int snap_id) {
    if (snap_id < 0 || snap_id >= fs->snapshot_count) return -1;
    fs->snapshots[snap_id].valid = false;
    return 0;
}

int sfs_list_snapshots(SnapshotFS *fs, int *out_ids, int max) {
    int count = 0;
    for (int i = 0; i < fs->snapshot_count && count < max; i++)
        if (fs->snapshots[i].valid) out_ids[count++] = i;
    return count;
}

void sfs_get_space_usage(SnapshotFS *fs, int *total, int *unique, int *shared) {
    *total = fs->physical_count;
    *unique = *shared = 0;
    for (int i = 0; i < fs->physical_count; i++) {
        if (fs->physical[i].ref_count == 1) (*unique)++;
        else if (fs->physical[i].ref_count > 1) (*shared)++;
    }
}
'''
    result = evaluate(test_code)
    print(f"Test result: {result}")
