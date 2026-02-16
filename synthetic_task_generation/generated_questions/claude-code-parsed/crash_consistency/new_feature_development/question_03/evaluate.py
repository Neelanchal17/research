#!/usr/bin/env python3
"""
Evaluation script for: File System Consistency Checker (fsck)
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

#define MAX_INODES 256
#define MAX_BLOCKS 1024
#define BLOCKS_PER_INODE 8
#define MAX_ISSUES 64

typedef enum {
    ISSUE_ORPHAN_INODE,
    ISSUE_SPACE_LEAK,
    ISSUE_DUPLICATE_BLOCK,
    ISSUE_LINK_COUNT_MISMATCH,
    ISSUE_INVALID_BLOCK_PTR,
    ISSUE_DIR_CORRUPTION
} IssueType;

typedef struct {
    IssueType type;
    int inode_id;
    int block_id;
    int expected;
    int actual;
    char description[128];
} Issue;

typedef struct {
    int id;
    int link_count;
    int block_ptrs[BLOCKS_PER_INODE];
    int block_count;
    bool allocated;
    bool is_dir;
} Inode;

typedef struct {
    Inode inodes[MAX_INODES];
    bool block_bitmap[MAX_BLOCKS];
    int root_inode;
} FileSystem;

typedef struct {
    FileSystem *fs;
    Issue issues[MAX_ISSUES];
    int issue_count;
    int errors;
    int warnings;
    bool consistent;
} FSChecker;

void fsc_init(FSChecker *fsc, FileSystem *fs);
int fsc_check_superblock(FSChecker *fsc);
int fsc_check_inodes(FSChecker *fsc);
int fsc_check_block_allocation(FSChecker *fsc);
int fsc_check_directory_structure(FSChecker *fsc);
int fsc_check_reference_counts(FSChecker *fsc);
void fsc_run_full_check(FSChecker *fsc);
int fsc_repair(FSChecker *fsc);
'''

TEST_HARNESS = '''
void create_clean_fs(FileSystem *fs) {
    memset(fs, 0, sizeof(FileSystem));
    fs->root_inode = 0;
    fs->inodes[0].id = 0;
    fs->inodes[0].allocated = true;
    fs->inodes[0].is_dir = true;
    fs->inodes[0].link_count = 2;
}

void inject_orphan(FileSystem *fs, int inode_id) {
    fs->inodes[inode_id].allocated = true;
    fs->inodes[inode_id].link_count = 0;
}

void inject_space_leak(FileSystem *fs, int block_id) {
    fs->block_bitmap[block_id] = true;
}

void inject_duplicate(FileSystem *fs, int block, int i1, int i2) {
    fs->inodes[i1].block_ptrs[0] = block;
    fs->inodes[i1].block_count = 1;
    fs->inodes[i1].allocated = true;
    fs->inodes[i2].block_ptrs[0] = block;
    fs->inodes[i2].block_count = 1;
    fs->inodes[i2].allocated = true;
    fs->block_bitmap[block] = true;
}

int main() {
    int passed = 0, total = 13;

    printf("Test 1: Initialize checker... ");
    {
        FileSystem fs;
        create_clean_fs(&fs);
        FSChecker fsc;
        fsc_init(&fsc, &fs);
        if (fsc.issue_count == 0 && fsc.fs == &fs) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Clean filesystem is consistent... ");
    {
        FileSystem fs;
        create_clean_fs(&fs);
        FSChecker fsc;
        fsc_init(&fsc, &fs);
        fsc_run_full_check(&fsc);
        if (fsc.consistent) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Detect orphan inode... ");
    {
        FileSystem fs;
        create_clean_fs(&fs);
        inject_orphan(&fs, 10);
        FSChecker fsc;
        fsc_init(&fsc, &fs);
        fsc_check_directory_structure(&fsc);
        bool found = false;
        for (int i = 0; i < fsc.issue_count; i++) {
            if (fsc.issues[i].type == ISSUE_ORPHAN_INODE) found = true;
        }
        if (found) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Detect space leak... ");
    {
        FileSystem fs;
        create_clean_fs(&fs);
        inject_space_leak(&fs, 50);
        FSChecker fsc;
        fsc_init(&fsc, &fs);
        fsc_check_block_allocation(&fsc);
        bool found = false;
        for (int i = 0; i < fsc.issue_count; i++) {
            if (fsc.issues[i].type == ISSUE_SPACE_LEAK) found = true;
        }
        if (found) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 5: Detect duplicate block reference... ");
    {
        FileSystem fs;
        create_clean_fs(&fs);
        inject_duplicate(&fs, 100, 1, 2);
        FSChecker fsc;
        fsc_init(&fsc, &fs);
        fsc_check_block_allocation(&fsc);
        bool found = false;
        for (int i = 0; i < fsc.issue_count; i++) {
            if (fsc.issues[i].type == ISSUE_DUPLICATE_BLOCK) found = true;
        }
        if (found) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 6: Repair issues... ");
    {
        FileSystem fs;
        create_clean_fs(&fs);
        inject_orphan(&fs, 10);
        inject_space_leak(&fs, 50);
        FSChecker fsc;
        fsc_init(&fsc, &fs);
        fsc_run_full_check(&fsc);
        int repairs = fsc_repair(&fsc);
        if (repairs >= 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 7: Boundary inode IDs (first and last)... ");
    {
        FileSystem fs;
        create_clean_fs(&fs);
        inject_orphan(&fs, 1);
        inject_orphan(&fs, MAX_INODES - 1);
        FSChecker fsc;
        fsc_init(&fsc, &fs);
        fsc_check_directory_structure(&fsc);
        int orphan_count = 0;
        for (int i = 0; i < fsc.issue_count; i++) {
            if (fsc.issues[i].type == ISSUE_ORPHAN_INODE) orphan_count++;
        }
        if (orphan_count >= 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 8: Multiple issues in same filesystem... ");
    {
        FileSystem fs;
        create_clean_fs(&fs);
        inject_orphan(&fs, 5);
        inject_orphan(&fs, 6);
        inject_space_leak(&fs, 10);
        inject_space_leak(&fs, 20);
        inject_duplicate(&fs, 30, 7, 8);
        FSChecker fsc;
        fsc_init(&fsc, &fs);
        fsc_run_full_check(&fsc);
        if (fsc.issue_count >= 4 && !fsc.consistent) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 9: Repair restores consistency... ");
    {
        FileSystem fs;
        create_clean_fs(&fs);
        inject_orphan(&fs, 15);
        inject_space_leak(&fs, 100);
        FSChecker fsc;
        fsc_init(&fsc, &fs);
        fsc_run_full_check(&fsc);
        fsc_repair(&fsc);
        FSChecker fsc2;
        fsc_init(&fsc2, &fs);
        fsc_run_full_check(&fsc2);
        if (fsc2.consistent || fsc2.issue_count < fsc.issue_count) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 10: Stress test - scan 50 orphan inodes... ");
    {
        FileSystem fs;
        create_clean_fs(&fs);
        // Inject many orphans (staying under MAX_ISSUES limit)
        for (int i = 10; i < 60 && i < MAX_INODES; i++) {
            inject_orphan(&fs, i);
        }
        FSChecker fsc;
        fsc_init(&fsc, &fs);
        fsc_check_directory_structure(&fsc);
        int orphan_count = 0;
        for (int i = 0; i < fsc.issue_count; i++) {
            if (fsc.issues[i].type == ISSUE_ORPHAN_INODE) orphan_count++;
        }
        if (orphan_count >= 40 && !fsc.consistent) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 11: Stress test - scan 50 space leaks... ");
    {
        FileSystem fs;
        create_clean_fs(&fs);
        // Inject many space leaks (staying under MAX_ISSUES limit)
        for (int i = 100; i < 150 && i < MAX_BLOCKS; i++) {
            inject_space_leak(&fs, i);
        }
        FSChecker fsc;
        fsc_init(&fsc, &fs);
        fsc_check_block_allocation(&fsc);
        int leak_count = 0;
        for (int i = 0; i < fsc.issue_count; i++) {
            if (fsc.issues[i].type == ISSUE_SPACE_LEAK) leak_count++;
        }
        if (leak_count >= 40 && !fsc.consistent) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 12: Complex scenario - mixed issues and full repair... ");
    {
        FileSystem fs;
        create_clean_fs(&fs);
        // Create complex corruption scenario
        // Multiple orphans
        for (int i = 20; i < 35; i++) inject_orphan(&fs, i);
        // Multiple space leaks
        for (int i = 200; i < 220; i++) inject_space_leak(&fs, i);
        // A duplicate block scenario
        inject_duplicate(&fs, 500, 50, 51);

        FSChecker fsc;
        fsc_init(&fsc, &fs);
        fsc_run_full_check(&fsc);
        int initial_issues = fsc.issue_count;

        // Repair
        int repairs = fsc_repair(&fsc);

        // Re-check after repair
        FSChecker fsc2;
        fsc_init(&fsc2, &fs);
        fsc_run_full_check(&fsc2);

        // Should have fixed orphans and space leaks
        if (repairs >= 10 && fsc2.issue_count < initial_issues) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 13: Multiple duplicates detection... ");
    {
        FileSystem fs;
        create_clean_fs(&fs);
        // Create multiple duplicate block references
        inject_duplicate(&fs, 300, 60, 61);
        inject_duplicate(&fs, 301, 62, 63);
        inject_duplicate(&fs, 302, 64, 65);

        FSChecker fsc;
        fsc_init(&fsc, &fs);
        fsc_check_block_allocation(&fsc);

        int dup_count = 0;
        for (int i = 0; i < fsc.issue_count; i++) {
            if (fsc.issues[i].type == ISSUE_DUPLICATE_BLOCK) dup_count++;
        }
        if (dup_count >= 3 && !fsc.consistent) {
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
// Sample implementation
void fsc_init(FSChecker *fsc, FileSystem *fs) {
    fsc->fs = fs;
    fsc->issue_count = 0;
    fsc->errors = 0;
    fsc->warnings = 0;
    fsc->consistent = true;
}

int fsc_check_superblock(FSChecker *fsc) { return 0; }
int fsc_check_inodes(FSChecker *fsc) { return 0; }

int fsc_check_block_allocation(FSChecker *fsc) {
    int issues = 0;
    int block_refs[MAX_BLOCKS] = {0};
    for (int i = 0; i < MAX_INODES; i++) {
        if (!fsc->fs->inodes[i].allocated) continue;
        for (int j = 0; j < fsc->fs->inodes[i].block_count; j++) {
            int b = fsc->fs->inodes[i].block_ptrs[j];
            if (b >= 0 && b < MAX_BLOCKS) {
                block_refs[b]++;
                if (block_refs[b] > 1) {
                    fsc->issues[fsc->issue_count].type = ISSUE_DUPLICATE_BLOCK;
                    fsc->issues[fsc->issue_count].block_id = b;
                    fsc->issue_count++;
                    fsc->consistent = false;
                    issues++;
                }
            }
        }
    }
    for (int i = 0; i < MAX_BLOCKS; i++) {
        if (fsc->fs->block_bitmap[i] && block_refs[i] == 0) {
            fsc->issues[fsc->issue_count].type = ISSUE_SPACE_LEAK;
            fsc->issues[fsc->issue_count].block_id = i;
            fsc->issue_count++;
            fsc->consistent = false;
            issues++;
        }
    }
    return issues;
}

int fsc_check_directory_structure(FSChecker *fsc) {
    int issues = 0;
    for (int i = 0; i < MAX_INODES; i++) {
        if (fsc->fs->inodes[i].allocated && fsc->fs->inodes[i].link_count == 0) {
            fsc->issues[fsc->issue_count].type = ISSUE_ORPHAN_INODE;
            fsc->issues[fsc->issue_count].inode_id = i;
            fsc->issue_count++;
            fsc->consistent = false;
            issues++;
        }
    }
    return issues;
}

int fsc_check_reference_counts(FSChecker *fsc) { return 0; }

void fsc_run_full_check(FSChecker *fsc) {
    fsc_check_superblock(fsc);
    fsc_check_inodes(fsc);
    fsc_check_block_allocation(fsc);
    fsc_check_directory_structure(fsc);
    fsc_check_reference_counts(fsc);
}

int fsc_repair(FSChecker *fsc) {
    int repairs = 0;
    for (int i = 0; i < fsc->issue_count; i++) {
        if (fsc->issues[i].type == ISSUE_ORPHAN_INODE) {
            fsc->fs->inodes[fsc->issues[i].inode_id].allocated = false;
            repairs++;
        } else if (fsc->issues[i].type == ISSUE_SPACE_LEAK) {
            fsc->fs->block_bitmap[fsc->issues[i].block_id] = false;
            repairs++;
        }
    }
    return repairs;
}
'''
    result = evaluate(test_code)
    print(f"Test result: {result}")
