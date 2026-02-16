#!/usr/bin/env python3
import sys
import os

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from output_structure import Response_structure

"""
Evaluation script for: Debugging Question 12: DMA Using Virtual Address Instead of Physical
Debugging question with MCQ and code fix.
"""

import subprocess
import tempfile
import re

HEADER_CODE = '''
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>

#define DMA_CONTROL  0x00
#define DMA_STATUS   0x04
#define DMA_START    0x01
#define DMA_COMPLETE 0x02
#define DMA_FROM_DEVICE 1

typedef uintptr_t dma_addr_t;

struct device {
    volatile uint32_t *regs;
    void *dma_dev;
    dma_addr_t dma_addr;
    size_t dma_size;
};

static uint32_t fake_regs[4];
static int dma_map_called = 0;
static int dma_unmap_called = 0;
static void *last_mapped_buffer = NULL;
static size_t last_mapped_size = 0;
static dma_addr_t fake_dma_addr = 0x10000000;  /* Fake physical address */
static int mapping_error = 0;

void write_reg(struct device *dev, int offset, uint32_t val) {
    fake_regs[offset / sizeof(uint32_t)] = val;
}

uint32_t read_reg(struct device *dev, int offset) {
    if (offset == DMA_STATUS) {
        return DMA_COMPLETE;  /* Immediate completion for testing */
    }
    return fake_regs[offset / sizeof(uint32_t)];
}

dma_addr_t dma_map_single(void *dma_dev, void *buffer, size_t size, int direction) {
    dma_map_called = 1;
    last_mapped_buffer = buffer;
    last_mapped_size = size;
    if (mapping_error) {
        return 0;  /* Simulate mapping error */
    }
    return fake_dma_addr;
}

int dma_mapping_error(void *dma_dev, dma_addr_t addr) {
    return (addr == 0);
}

void dma_unmap_single(void *dma_dev, dma_addr_t addr, size_t size, int direction) {
    dma_unmap_called = 1;
}

void reset_test(void) {
    memset(fake_regs, 0, sizeof(fake_regs));
    dma_map_called = 0;
    dma_unmap_called = 0;
    last_mapped_buffer = NULL;
    last_mapped_size = 0;
    mapping_error = 0;
}

/* Student's fixed implementation */
'''

MCQ_ANSWER = "B"

TEST_HARNESS = '''
int main() {
struct device dev = {fake_regs, (void*)0x1234, 0, 0};
    char buffer[256];
    int passed = 0;

    /* Test 1: DMA mapping function is called */
    reset_test();
    do_dma_read(&dev, buffer, 256);
    if (dma_map_called) {
        printf("Test 1 (dma_map called): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (dma_map called): FAIL\\n");
    }

    /* Test 2: Correct buffer and size passed to map */
    reset_test();
    do_dma_read(&dev, buffer, 128);
    if (last_mapped_buffer == buffer && last_mapped_size == 128) {
        printf("Test 2 (correct map params): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (correct map params): FAIL\\n");
    }

    /* Test 3: struct device uses mapped DMA address, not virtual */
    reset_test();
    do_dma_read(&dev, buffer, 256);
    if (dev.dma_addr == fake_dma_addr) {
        printf("Test 3 (uses DMA address): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (uses DMA address): FAIL (addr=0x%lX, expected=0x%lX)\\n",
               (unsigned long)dev.dma_addr, (unsigned long)fake_dma_addr);
    }

    /* Test 4: DMA unmap is called after completion */
    reset_test();
    do_dma_read(&dev, buffer, 256);
    if (dma_unmap_called) {
        printf("Test 4 (dma_unmap called): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (dma_unmap called): FAIL\\n");
    }

    /* Test 5: Handle mapping error */
    reset_test();
    mapping_error = 1;
    int ret = do_dma_read(&dev, buffer, 256);
    if (ret != 0) {
        printf("Test 5 (mapping error handled): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (mapping error handled): FAIL (should return error)\\n");
    }

    printf("Score: %d/5\\n", passed);
    return passed == 5 ? 0 : 1;
}
'''

CORRECT_LINES = ['23']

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
        answer="23",
        code='''
int do_dma_read(struct device *dev, void *buffer, size_t size) {
/* Map buffer for DMA - get physical/bus address */
dma_addr_t dma_addr = dma_map_single(dev->dma_dev, buffer, size, DMA_FROM_DEVICE);
if (dma_mapping_error(dev->dma_dev, dma_addr)) {
return -1;
}
28      dev->dma_addr = dma_addr;
dev->dma_size = size;
31      /* Start DMA */
write_reg(dev, DMA_CONTROL, DMA_START);
34      /* Wait for completion */
while (!(read_reg(dev, DMA_STATUS) & DMA_COMPLETE)) {
/* Polling */
}
39      /* Unmap after DMA complete */
dma_unmap_single(dev->dma_dev, dma_addr, size, DMA_FROM_DEVICE);
42      return 0;
}
'''
    )
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
