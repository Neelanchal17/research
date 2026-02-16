#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Debugging Question 3: DMA Buffer Alignment Bug
Debugging question with MCQ and code fix.
"""

import subprocess
import tempfile
import re

HEADER_CODE = '''
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <errno.h>
#include <stdlib.h>


/* Kernel-style types */
typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;
typedef int8_t s8;
typedef int16_t s16;
typedef int32_t s32;
typedef int64_t s64;
#define DMA_MAX_TRANSFER 65536
#define DMA_START        0x01
#define DMA_ALIGNMENT    64

struct dma_controller {
    uintptr_t src_addr;
    size_t length;
    uint32_t control;
};

/* Student's fixed implementation */
'''

MCQ_ANSWER = "B"

TEST_HARNESS = '''
int main() {
    struct dma_controller dma;
    int passed = 0;

    /* Test 1: Aligned buffer should succeed */
    void *aligned = aligned_alloc(DMA_ALIGNMENT, 4096);
    if (aligned) {
        dma.control = 0;
        int ret = setup_dma_transfer(&dma, aligned, 4096);
        if (ret == 0 && dma.control == DMA_START) {
            printf("Test 1 (aligned buffer): PASS\\n");
            passed++;
        } else {
            printf("Test 1 (aligned buffer): FAIL (ret=%d)\\n", ret);
        }
        free(aligned);
    }

    /* Test 2: Unaligned buffer should fail */
    char unaligned_buf[128];
    void *unaligned = (void*)((uintptr_t)(unaligned_buf + 1) | 1);  /* Ensure misaligned */
    dma.control = 0;
    int ret = setup_dma_transfer(&dma, unaligned, 64);
    if (ret != 0 && dma.control != DMA_START) {
        printf("Test 2 (unaligned buffer): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (unaligned buffer): FAIL (ret=%d, control=%d)\\n", ret, dma.control);
    }

    /* Test 3: Size too large should fail */
    aligned = aligned_alloc(DMA_ALIGNMENT, 4096);
    if (aligned) {
        dma.control = 0;
        ret = setup_dma_transfer(&dma, aligned, DMA_MAX_TRANSFER + 1);
        if (ret != 0) {
            printf("Test 3 (size too large): PASS\\n");
            passed++;
        } else {
            printf("Test 3 (size too large): FAIL\\n");
        }
        free(aligned);
    }

    /* Test 4: Zero size should fail */
    aligned = aligned_alloc(DMA_ALIGNMENT, 4096);
    if (aligned) {
        dma.control = 0;
        ret = setup_dma_transfer(&dma, aligned, 0);
        if (ret != 0) {
            printf("Test 4 (zero size): PASS\\n");
            passed++;
        } else {
            printf("Test 4 (zero size): FAIL\\n");
        }
        free(aligned);
    }

    /* Test 5: Valid small transfer */
    aligned = aligned_alloc(DMA_ALIGNMENT, 64);
    if (aligned) {
        dma.control = 0;
        ret = setup_dma_transfer(&dma, aligned, 64);
        if (ret == 0 && dma.src_addr == (uintptr_t)aligned && dma.length == 64) {
            printf("Test 5 (small transfer): PASS\\n");
            passed++;
        } else {
            printf("Test 5 (small transfer): FAIL\\n");
        }
        free(aligned);
    }

    printf("Score: %d/5\\n", passed);
    return passed == 5 ? 0 : 1;
}
'''

CORRECT_LINES = ['16', '17']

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


def check_mcq_answer(response: str) -> float:
    """Check if MCQ answer is correct."""
    response_upper = response.strip().upper()
    if response_upper.startswith('B') or response_upper == 'B':
        return 0.3
    return 0.0



def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate debugging answer: line identification + code fix."""
    # Extract the response field
    response_text = response.answer

    results = {"line_correct": False, "code_score": 0.0}

    # Check line identification (50% weight)
    results["line_correct"] = check_mcq_answer(response_text)

    # Check code fix (50% weight)
    student_code = extract_c_code(response.code)
    if not student_code.strip():
        line_score = 0.5 if results["line_correct"] else 0.0
        _score = line_score
        _passed = _score >= 0.5
        _result = {"score": line_score, "line_correct": results["line_correct"], "compiled": False, "error": "No code found"}
        return (_passed, _result, _score, None)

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
            line_score = 0.5 if results["line_correct"] else 0.0
            _score = line_score
            _passed = _score >= 0.5
            _result = {"score": line_score, "line_correct": results["line_correct"], "compiled": False, "error": compile_result.stderr}
            return (_passed, _result, _score, None)

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                code_score = passed / total
                line_score = 0.5 if results["line_correct"] else 0.0
                final_score = line_score + (0.5 * code_score)
                _score = final_score
                _passed = _score >= 0.5
                _result = {"score": final_score, "line_correct": results["line_correct"], "code_passed": passed, "code_total": total, "compiled": True, "output": output}
                return (_passed, _result, _score, None)
            line_score = 0.5 if results["line_correct"] else 0.0
            _score = line_score
            _passed = _score >= 0.5
            _result = {"score": line_score, "line_correct": results["line_correct"], "compiled": True, "error": "Could not parse score", "output": output}
            return (_passed, _result, _score, None)
        except subprocess.TimeoutExpired:
            line_score = 0.5 if results["line_correct"] else 0.0
            _score = line_score
            _passed = _score >= 0.5
            _result = {"score": line_score, "line_correct": results["line_correct"], "compiled": True, "error": "Execution timed out"}
            return (_passed, _result, _score, None)
        except Exception as e:
            line_score = 0.5 if results["line_correct"] else 0.0
            _score = line_score
            _passed = _score >= 0.5
            _result = {"score": line_score, "line_correct": results["line_correct"], "compiled": True, "error": str(e)}
            return (_passed, _result, _score, None)


if __name__ == "__main__":
    test_response = Response_structure(
        answer="16",
        code='''
int setup_dma_transfer(struct dma_controller *dma, void *buffer, size_t size) {
/* Check alignment first */
if ((uintptr_t)buffer % DMA_ALIGNMENT != 0) {
return -EINVAL;
}
21      /* Validate size before using */
if (size == 0 || size > DMA_MAX_TRANSFER) {
return -1;
}
26      dma->src_addr = (uintptr_t)buffer;
dma->length = size;
dma->control = DMA_START;
return 0;
}
'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
