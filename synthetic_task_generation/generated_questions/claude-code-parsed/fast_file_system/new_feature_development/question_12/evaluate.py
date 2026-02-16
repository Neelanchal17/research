#!/usr/bin/env python3
"""
Evaluation script for: Inline Data for Small Files (ext4)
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
    """Parse performance time from output."""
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
#include <errno.h>
#include <time.h>

/* Kernel-style type definitions */
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;

#define EXT4_INODE_FLAG_INLINE 0x10000000
#define EXT4_MAX_INLINE_DATA_32 60   /* 15 pointers * 4 bytes */
#define EXT4_MAX_INLINE_DATA_64 120  /* 15 pointers * 8 bytes */
#define MAX_INLINE_FILES 64

struct ext4_inline_data {
    u32 inode;
    u8 data[EXT4_MAX_INLINE_DATA_64];
    u16 size;
    u8 is_inline;
};

struct ext4_inline_manager {
    struct ext4_inline_data inline_files[MAX_INLINE_FILES];
    u32 file_count;
    u32 max_inline_size;
};

/* Function declarations */
int ext4_inline_is_candidate(struct ext4_inline_manager *im, u32 inode);
int ext4_inline_create(struct ext4_inline_manager *im, u32 inode,
                       const u8 *data, u32 size);
int ext4_inline_read(struct ext4_inline_manager *im, u32 inode,
                     u32 offset, u8 *buf, u32 size);
int ext4_inline_write(struct ext4_inline_manager *im, u32 inode,
                      u32 offset, const u8 *data, u32 size);
int ext4_inline_promote(struct ext4_inline_manager *im, u32 inode);
'''

TEST_HARNESS = '''
/* Helper to initialize the inline manager */
void init_inline_manager(struct ext4_inline_manager *im) {
    memset(im, 0, sizeof(struct ext4_inline_manager));
    im->max_inline_size = EXT4_MAX_INLINE_DATA_64;
}

int main() {
    int passed = 0, total = 17;

    printf("Test 1: Check candidate for new inode... ");
    {
        struct ext4_inline_manager im;
        init_inline_manager(&im);
        int result = ext4_inline_is_candidate(&im, 100);
        if (result == 1) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (expected 1, got %d)\\n", result);
        }
    }

    printf("Test 2: Create inline file with small data... ");
    {
        struct ext4_inline_manager im;
        init_inline_manager(&im);
        u8 data[] = "Hello, inline!";
        int result = ext4_inline_create(&im, 1, data, strlen((char*)data));
        if (result == 0 && im.file_count == 1) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (result=%d, file_count=%u)\\n", result, im.file_count);
        }
    }

    printf("Test 3: Read from inline file... ");
    {
        struct ext4_inline_manager im;
        init_inline_manager(&im);
        u8 data[] = "Test data";
        ext4_inline_create(&im, 2, data, strlen((char*)data));
        u8 buf[64] = {0};
        int bytes_read = ext4_inline_read(&im, 2, 0, buf, strlen((char*)data));
        if (bytes_read == (int)strlen((char*)data) && memcmp(buf, data, strlen((char*)data)) == 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (bytes_read=%d, buf='%s')\\n", bytes_read, buf);
        }
    }

    printf("Test 4: Read with offset... ");
    {
        struct ext4_inline_manager im;
        init_inline_manager(&im);
        u8 data[] = "0123456789";
        ext4_inline_create(&im, 3, data, 10);
        u8 buf[64] = {0};
        int bytes_read = ext4_inline_read(&im, 3, 5, buf, 3);
        if (bytes_read == 3 && memcmp(buf, "567", 3) == 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (bytes_read=%d, buf='%s')\\n", bytes_read, buf);
        }
    }

    printf("Test 5: Write to inline file (append)... ");
    {
        struct ext4_inline_manager im;
        init_inline_manager(&im);
        u8 data[] = "Hello";
        ext4_inline_create(&im, 4, data, 5);
        u8 append[] = " World";
        int written = ext4_inline_write(&im, 4, 5, append, 6);
        u8 buf[64] = {0};
        ext4_inline_read(&im, 4, 0, buf, 11);
        if (written == 6 && memcmp(buf, "Hello World", 11) == 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (written=%d, buf='%s')\\n", written, buf);
        }
    }

    printf("Test 6: Promote inline file to regular blocks... ");
    {
        struct ext4_inline_manager im;
        init_inline_manager(&im);
        u8 data[] = "Small file";
        ext4_inline_create(&im, 5, data, strlen((char*)data));
        int result = ext4_inline_promote(&im, 5);
        /* After promotion, is_inline should be 0 */
        int found = 0;
        for (u32 i = 0; i < im.file_count; i++) {
            if (im.inline_files[i].inode == 5) {
                found = 1;
                if (result == 0 && im.inline_files[i].is_inline == 0) {
                    printf("PASS\\n"); passed++;
                } else {
                    printf("FAIL (result=%d, is_inline=%d)\\n", result, im.inline_files[i].is_inline);
                }
                break;
            }
        }
        if (!found) {
            printf("FAIL (inode not found)\\n");
        }
    }

    printf("Test 7: Read from non-existent inode returns error... ");
    {
        struct ext4_inline_manager im;
        init_inline_manager(&im);
        u8 buf[64] = {0};
        int result = ext4_inline_read(&im, 999, 0, buf, 10);
        if (result < 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (expected error, got %d)\\n", result);
        }
    }

    printf("Test 8: Write beyond max inline size triggers error or promotion... ");
    {
        struct ext4_inline_manager im;
        init_inline_manager(&im);
        u8 small_data[] = "x";
        ext4_inline_create(&im, 6, small_data, 1);
        u8 large_data[150];
        memset(large_data, 'A', sizeof(large_data));
        int result = ext4_inline_write(&im, 6, 0, large_data, sizeof(large_data));
        /* Either returns error (<0) or promotes (sets is_inline=0) */
        int found = 0;
        for (u32 i = 0; i < im.file_count; i++) {
            if (im.inline_files[i].inode == 6) {
                found = 1;
                if (result < 0 || im.inline_files[i].is_inline == 0) {
                    printf("PASS\\n"); passed++;
                } else {
                    printf("FAIL (result=%d, is_inline=%d)\\n", result, im.inline_files[i].is_inline);
                }
                break;
            }
        }
        if (!found) {
            printf("FAIL (inode not found)\\n");
        }
    }

    printf("Test 9: Read with offset beyond file size... ");
    {
        struct ext4_inline_manager im;
        init_inline_manager(&im);
        u8 data[] = "Small";
        ext4_inline_create(&im, 7, data, 5);
        u8 buf[64] = {0};
        int bytes_read = ext4_inline_read(&im, 7, 100, buf, 10);
        /* Should return 0 or negative for out-of-bounds read */
        if (bytes_read <= 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (expected 0 or error, got %d)\\n", bytes_read);
        }
    }

    printf("Test 10: Create with NULL data and zero size... ");
    {
        struct ext4_inline_manager im;
        init_inline_manager(&im);
        int result = ext4_inline_create(&im, 8, NULL, 0);
        /* Should handle gracefully - either succeed or fail */
        if (result == 0 || result < 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 11: Promote already promoted file... ");
    {
        struct ext4_inline_manager im;
        init_inline_manager(&im);
        u8 data[] = "Test";
        ext4_inline_create(&im, 9, data, 4);
        ext4_inline_promote(&im, 9);  /* First promotion */
        int result = ext4_inline_promote(&im, 9);  /* Second promotion */
        /* Should handle gracefully */
        if (result >= 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    /* HARDER TESTS */
    printf("Test 12: Stress test - create MAX_INLINE_FILES inline files... ");
    {
        struct ext4_inline_manager im;
        init_inline_manager(&im);
        int success = 1;
        u8 data[10] = "testdata!";
        for (u32 i = 0; i < MAX_INLINE_FILES && success; i++) {
            int result = ext4_inline_create(&im, 100 + i, data, 9);
            if (result != 0) success = 0;
        }
        if (success && im.file_count == MAX_INLINE_FILES) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (count=%u)\\n", im.file_count);
    }

    printf("Test 13: Multiple reads and writes to same file... ");
    {
        struct ext4_inline_manager im;
        init_inline_manager(&im);
        u8 data[] = "0123456789ABCDEF";
        ext4_inline_create(&im, 200, data, 16);

        int success = 1;
        /* Multiple writes at different offsets */
        u8 write1[] = "XX";
        u8 write2[] = "YYY";
        ext4_inline_write(&im, 200, 2, write1, 2);
        ext4_inline_write(&im, 200, 8, write2, 3);

        /* Read back and verify */
        u8 buf[32] = {0};
        ext4_inline_read(&im, 200, 0, buf, 16);
        /* Expected: "01XX4567YYYDEF" */
        if (buf[2] != 'X' || buf[3] != 'X') success = 0;
        if (buf[8] != 'Y' || buf[9] != 'Y' || buf[10] != 'Y') success = 0;

        if (success) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (buf='%s')\\n", buf);
    }

    printf("Test 14: Read entire inline file content... ");
    {
        struct ext4_inline_manager im;
        init_inline_manager(&im);
        u8 data[100];
        /* Fill with pattern */
        for (int i = 0; i < 100; i++) {
            data[i] = (u8)(i & 0xFF);
        }
        ext4_inline_create(&im, 201, data, 100);

        u8 buf[120] = {0};
        int bytes_read = ext4_inline_read(&im, 201, 0, buf, 100);

        int success = (bytes_read == 100);
        for (int i = 0; i < 100 && success; i++) {
            if (buf[i] != (u8)(i & 0xFF)) success = 0;
        }
        if (success) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (bytes_read=%d)\\n", bytes_read);
    }

    printf("Test 15: Write at exact max inline size boundary... ");
    {
        struct ext4_inline_manager im;
        init_inline_manager(&im);
        u8 data[] = "start";
        ext4_inline_create(&im, 202, data, 5);

        /* Write to fill up to max_inline_size */
        u8 fill[EXT4_MAX_INLINE_DATA_64];
        memset(fill, 'X', sizeof(fill));
        int result = ext4_inline_write(&im, 202, 0, fill, im.max_inline_size);

        /* Should either succeed with exactly max bytes, or trigger promotion */
        int found = 0;
        for (u32 i = 0; i < im.file_count; i++) {
            if (im.inline_files[i].inode == 202) {
                found = 1;
                if (result == (int)im.max_inline_size ||
                    im.inline_files[i].is_inline == 0 ||
                    result < 0) {
                    printf("PASS\\n"); passed++;
                } else {
                    printf("FAIL (result=%d, is_inline=%d)\\n", result, im.inline_files[i].is_inline);
                }
                break;
            }
        }
        if (!found) printf("FAIL (inode not found)\\n");
    }

    printf("Test 16: Create and read multiple different inodes... ");
    {
        struct ext4_inline_manager im;
        init_inline_manager(&im);
        int success = 1;

        /* Create 10 files with different content */
        for (int i = 0; i < 10; i++) {
            u8 data[20];
            sprintf((char*)data, "File%d content", i);
            ext4_inline_create(&im, 300 + i, data, strlen((char*)data));
        }

        /* Read back and verify each */
        for (int i = 0; i < 10 && success; i++) {
            u8 buf[32] = {0};
            u8 expected[20];
            sprintf((char*)expected, "File%d content", i);
            int bytes = ext4_inline_read(&im, 300 + i, 0, buf, strlen((char*)expected));
            if (bytes != (int)strlen((char*)expected) ||
                memcmp(buf, expected, strlen((char*)expected)) != 0) {
                success = 0;
            }
        }
        if (success) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 17: Partial read from middle of file... ");
    {
        struct ext4_inline_manager im;
        init_inline_manager(&im);
        u8 data[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZ";
        ext4_inline_create(&im, 400, data, 26);

        u8 buf[10] = {0};
        int bytes = ext4_inline_read(&im, 400, 10, buf, 5);
        /* Should read "KLMNO" */
        if (bytes == 5 && memcmp(buf, "KLMNO", 5) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (bytes=%d, buf='%s')\\n", bytes, buf);
    }

    printf("\\nScore: %d/%d\\n", passed, total);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 5000; iter++) {
        struct ext4_inline_manager im;
        init_inline_manager(&im);
        u8 data[50] = "This is test data for inline file performance";
        for (int i = 0; i < 10; i++) {
            ext4_inline_create(&im, 1000 + i, data, 40);
        }
        u8 buf[64];
        for (int i = 0; i < 10; i++) {
            ext4_inline_read(&im, 1000 + i, 0, buf, 40);
            ext4_inline_write(&im, 1000 + i, 20, (u8*)"XX", 2);
        }
        ext4_inline_promote(&im, 1000);
    }
    clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);
    double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
    printf("PERF_TIME: %f\\n", perf_time);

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


def run_code_and_get_results(code: str, tmpdir: str, suffix: str = "") -> dict:
    """Compile and run code, returning results including performance time."""
    src_file = os.path.join(tmpdir, f'solution{suffix}.c')
    exe_file = os.path.join(tmpdir, f'solution{suffix}')

    full_code = HEADER_CODE + '\n' + code + '\n' + TEST_HARNESS

    with open(src_file, 'w') as f:
        f.write(full_code)

    try:
        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm', '-w'],
            capture_output=True, text=True, timeout=30
        )
    except subprocess.TimeoutExpired:
        return {"compiled": False, "error": "Compilation timed out"}

    if compile_result.returncode != 0:
        return {"compiled": False, "error": compile_result.stderr[:500]}

    try:
        run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=60)
        output = run_result.stdout

        score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
        perf_time = parse_perf_time(output)

        if score_match:
            passed_tests = int(score_match.group(1))
            total_tests = int(score_match.group(2))
            correctness_score = passed_tests / total_tests if total_tests > 0 else 0.0
            return {
                "compiled": True,
                "correctness_score": correctness_score,
                "passed": passed_tests,
                "total": total_tests,
                "perf_time": perf_time,
                "output": output
            }
        return {"compiled": True, "error": "Could not parse score", "output": output}
    except subprocess.TimeoutExpired:
        return {"compiled": True, "error": "Execution timed out"}
    except Exception as e:
        return {"compiled": True, "error": str(e)}


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's C code implementation."""
    response_str = response.code
    student_code = extract_c_code(response_str)

    if not student_code.strip():
        return (False, {"score": 0.0, "compiled": False, "error": "No code found"}, 0.0, None)

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_code = get_reference_code()
        ref_results = run_code_and_get_results(ref_code, tmpdir, "_ref")

        # Run student code
        student_results = run_code_and_get_results(student_code, tmpdir, "_student")

        if not student_results.get("compiled", False):
            return (False, {"score": 0.0, "compiled": False, "error": student_results.get("error", "Unknown error")}, 0.0, None)

        if "error" in student_results and "correctness_score" not in student_results:
            return (False, {"score": 0.0, "compiled": True, "error": student_results["error"], "output": student_results.get("output", "")}, 0.0, None)

        correctness_score = student_results.get("correctness_score", 0.0)

        # Calculate performance score
        student_time = student_results.get("perf_time", float('inf'))
        ref_time = ref_results.get("perf_time", float('inf'))

        if ref_time > 0 and student_time != float('inf') and ref_time != float('inf'):
            ratio = student_time / ref_time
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
            ratio = float('inf')

        # Final score: 70% correctness + 30% performance
        final_score = 0.7 * correctness_score + 0.3 * perf_score

        result = {
            "score": final_score,
            "compiled": True,
            "correctness_score": correctness_score,
            "perf_score": perf_score,
            "student_time": student_time,
            "ref_time": ref_time,
            "time_ratio": ratio,
            "passed": student_results.get("passed", 0),
            "total": student_results.get("total", 0),
            "output": student_results.get("output", "")
        }

        return (final_score >= 0.5, result, final_score, None)


if __name__ == "__main__":
    # Test with reference answer
    from ref_answer.ref_answer import get_reference_answer_response_structure
    ref_response = get_reference_answer_response_structure()
    result = evaluate_llm_response(ref_response)
    print(f"Reference answer test result: {result}")
