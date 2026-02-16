#!/usr/bin/env python3
"""
Evaluation script for: RAID Chunk Size Handler
Compiles and runs the student's C code with the test harness.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import re
import subprocess
import tempfile

TEST_HARNESS = '''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>

#define MAX_DISKS 8
#define MAX_IO_SPLITS 16

typedef struct {
    int num_disks;
    int chunk_size;
    int blocks_per_disk;
} ChunkedRAID;

typedef struct {
    int disk;
    int start_block;
    int num_blocks;
} IOFragment;

typedef struct {
    IOFragment fragments[MAX_IO_SPLITS];
    int num_fragments;
} SplitIO;

/* Student implementation */
__STUDENT_CODE__

int main() {
    ChunkedRAID raid;
    int disk, offset;
    SplitIO split;
    int passed = 0;

    /* Test 1: Block mapping with chunk size 4, 4 disks */
    /* Chunk 0 (blocks 0-3) on disk 0, chunk 1 (blocks 4-7) on disk 1, etc */
    chunked_raid_init(&raid, 4, 4, 100);

    chunked_raid_map_block(&raid, 0, &disk, &offset);
    bool map_ok = (disk == 0 && offset == 0);
    chunked_raid_map_block(&raid, 3, &disk, &offset);
    map_ok = map_ok && (disk == 0 && offset == 3);
    chunked_raid_map_block(&raid, 4, &disk, &offset);
    map_ok = map_ok && (disk == 1 && offset == 0);
    chunked_raid_map_block(&raid, 16, &disk, &offset);  /* Second stripe */
    map_ok = map_ok && (disk == 0 && offset == 4);

    if (map_ok) {
        printf("Test 1 (chunked mapping): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (chunked mapping): FAIL\\n");
    }

    /* Test 2: IO split within single chunk */
    chunked_raid_split_io(&raid, 0, 2, &split);
    if (split.num_fragments == 1 &&
        split.fragments[0].disk == 0 &&
        split.fragments[0].start_block == 0 &&
        split.fragments[0].num_blocks == 2) {
        printf("Test 2 (single chunk IO): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (single chunk IO): FAIL\\n");
    }

    /* Test 3: IO split across two disks */
    chunked_raid_split_io(&raid, 2, 4, &split);  /* blocks 2-5 */
    if (split.num_fragments == 2) {
        printf("Test 3 (two disk split): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (two disk split): FAIL (got %d fragments)\\n",
               split.num_fragments);
    }

    /* Test 4: IO split across all 4 disks */
    chunked_raid_split_io(&raid, 0, 16, &split);  /* blocks 0-15 = one stripe */
    if (split.num_fragments == 4) {
        printf("Test 4 (full stripe split): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (full stripe split): FAIL (got %d fragments)\\n",
               split.num_fragments);
    }

    /* Test 5: Capacity calculation */
    chunked_raid_init(&raid, 4, 8, 200);
    if (chunked_raid_capacity(&raid) == 800) {
        printf("Test 5 (capacity): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (capacity): FAIL (got %d)\\n", chunked_raid_capacity(&raid));
    }

    /* Test 6: Disks touched count */
    chunked_raid_init(&raid, 4, 4, 100);
    if (chunked_raid_count_disks_touched(&raid, 0, 4) == 1 &&
        chunked_raid_count_disks_touched(&raid, 0, 8) == 2 &&
        chunked_raid_count_disks_touched(&raid, 2, 6) == 2 &&
        chunked_raid_count_disks_touched(&raid, 0, 16) == 4) {
        printf("Test 6 (disks touched): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (disks touched): FAIL\\n");
    }

    printf("Score: %d/6\\n", passed);
    return passed == 6 ? 0 : 1;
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


def evaluate_llm_response(response: Response_structure) -> tuple:
    response_str = response.code

    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response_str)

    full_code = TEST_HARNESS.replace('__STUDENT_CODE__', student_code)

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        try:
            compile_result = subprocess.run(
                ['gcc', '-o', exe_file, src_file, '-lm'],
                capture_output=True,
                text=True,
                timeout=30
            )
        except subprocess.TimeoutExpired:
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": "Compilation timed out"
            }

            _score = _result["score"]

            _passed = _score >= 0.5

            return (_passed, _result, _score, None)
        if compile_result.returncode != 0:
            _result = {
                "score": 0.0,
                "compiled": False,
                "error": compile_result.stderr
            }

            _score = _result["score"]

            _passed = _score >= 0.5

            return (_passed, _result, _score, None)
        try:
            run_result = subprocess.run(
                [exe_file],
                capture_output=True,
                text=True,
                timeout=30
            )
            output = run_result.stdout

            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                _result = {
                    "score": passed / total,
                    "passed": passed,
                    "total": total,
                    "compiled": True,
                    "output": output
                }

                _score = _result["score"]

                _passed = _score >= 0.5

                return (_passed, _result, _score, None)
            else:
                _result = {
                    "score": 0.0,
                    "compiled": True,
                    "error": "Could not parse score from output",
                    "output": output
                }

                _score = _result["score"]

                _passed = _score >= 0.5

                return (_passed, _result, _score, None)
        except subprocess.TimeoutExpired:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": "Execution timed out"
            }

            _score = _result["score"]

            _passed = _score >= 0.5

            return (_passed, _result, _score, None)
        except Exception as e:
            _result = {
                "score": 0.0,
                "compiled": True,
                "error": str(e)
            }

            _score = _result["score"]

            _passed = _score >= 0.5

            return (_passed, _result, _score, None)


if __name__ == "__main__":
    # Simple test
    test_response = Response_structure(code="test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
