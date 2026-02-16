#!/usr/bin/env python3
"""
Evaluation script for: Hierarchical Checksums (Merkle Tree)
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

#define MERKLE_HASH_SIZE 32
#define MERKLE_BLOCK_SIZE 64
#define MAX_LEAVES 256
#define MAX_PROOF_LEN 16

typedef uint8_t u8;

struct merkle_node {
    u8 hash[MERKLE_HASH_SIZE];
    struct merkle_node *left;
    struct merkle_node *right;
    struct merkle_node *parent;
};

struct merkle_tree {
    struct merkle_node *root;
    struct merkle_node **leaves;
    size_t num_leaves;
    size_t block_size;
};

/* Simple hash function for testing (FNV-1a based, extended to 32 bytes) */
static void simple_hash(const u8 *data, size_t len, u8 *out) {
    uint64_t h1 = 14695981039346656037ULL;
    uint64_t h2 = 14695981039346656037ULL ^ 0x12345678;
    uint64_t h3 = 14695981039346656037ULL ^ 0x87654321;
    uint64_t h4 = 14695981039346656037ULL ^ 0xDEADBEEF;
    for (size_t i = 0; i < len; i++) {
        h1 ^= data[i];
        h1 *= 1099511628211ULL;
        h2 ^= data[i];
        h2 *= 1099511628211ULL;
        h3 ^= data[i];
        h3 *= 1099511628211ULL;
        h4 ^= data[i];
        h4 *= 1099511628211ULL;
    }
    memcpy(out, &h1, 8);
    memcpy(out + 8, &h2, 8);
    memcpy(out + 16, &h3, 8);
    memcpy(out + 24, &h4, 8);
}

struct merkle_tree *merkle_tree_alloc(size_t num_blocks);
int merkle_hash_block(struct merkle_tree *tree, const void *data, u8 *out);
int merkle_hash_pair(struct merkle_tree *tree, const u8 *left, const u8 *right, u8 *out);
int merkle_build_tree(struct merkle_tree *tree, const void *data, size_t len);
int merkle_get_proof(struct merkle_tree *tree, size_t block_index, u8 **proof, size_t *proof_len);
bool merkle_verify_block(struct merkle_tree *tree, const void *block_data, size_t block_index, u8 **proof, size_t proof_len, const u8 *root_hash);
void merkle_tree_free(struct merkle_tree *tree);
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 16;

    printf("Test 1: Allocate Merkle tree... ");
    {
        struct merkle_tree *tree = merkle_tree_alloc(4);
        if (tree != NULL && tree->leaves != NULL && tree->num_leaves == 4) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        if (tree) merkle_tree_free(tree);
    }

    printf("Test 2: Hash block produces non-zero output... ");
    {
        struct merkle_tree *tree = merkle_tree_alloc(1);
        u8 data[MERKLE_BLOCK_SIZE];
        memset(data, 0xAB, MERKLE_BLOCK_SIZE);
        u8 hash[MERKLE_HASH_SIZE] = {0};
        merkle_hash_block(tree, data, hash);
        int nonzero = 0;
        for (int i = 0; i < MERKLE_HASH_SIZE; i++) if (hash[i] != 0) nonzero++;
        if (nonzero > 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        merkle_tree_free(tree);
    }

    printf("Test 3: Hash pair combines two hashes... ");
    {
        struct merkle_tree *tree = merkle_tree_alloc(2);
        u8 left[MERKLE_HASH_SIZE], right[MERKLE_HASH_SIZE], out[MERKLE_HASH_SIZE];
        memset(left, 0x11, MERKLE_HASH_SIZE);
        memset(right, 0x22, MERKLE_HASH_SIZE);
        memset(out, 0, MERKLE_HASH_SIZE);
        merkle_hash_pair(tree, left, right, out);
        int nonzero = 0;
        for (int i = 0; i < MERKLE_HASH_SIZE; i++) if (out[i] != 0) nonzero++;
        if (nonzero > 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        merkle_tree_free(tree);
    }

    printf("Test 4: Build tree with 4 blocks... ");
    {
        struct merkle_tree *tree = merkle_tree_alloc(4);
        u8 data[4 * MERKLE_BLOCK_SIZE];
        for (int i = 0; i < 4; i++) memset(data + i * MERKLE_BLOCK_SIZE, i + 1, MERKLE_BLOCK_SIZE);
        int ret = merkle_build_tree(tree, data, sizeof(data));
        if (ret == 0 && tree->root != NULL) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        merkle_tree_free(tree);
    }

    printf("Test 5: Get proof for block... ");
    {
        struct merkle_tree *tree = merkle_tree_alloc(4);
        u8 data[4 * MERKLE_BLOCK_SIZE];
        for (int i = 0; i < 4; i++) memset(data + i * MERKLE_BLOCK_SIZE, i + 1, MERKLE_BLOCK_SIZE);
        merkle_build_tree(tree, data, sizeof(data));
        u8 *proof[MAX_PROOF_LEN];
        size_t proof_len = 0;
        int ret = merkle_get_proof(tree, 0, proof, &proof_len);
        if (ret == 0 && proof_len == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        merkle_tree_free(tree);
    }

    printf("Test 6: Verify valid block... ");
    {
        struct merkle_tree *tree = merkle_tree_alloc(4);
        u8 data[4 * MERKLE_BLOCK_SIZE];
        for (int i = 0; i < 4; i++) memset(data + i * MERKLE_BLOCK_SIZE, i + 1, MERKLE_BLOCK_SIZE);
        merkle_build_tree(tree, data, sizeof(data));
        u8 *proof[MAX_PROOF_LEN];
        size_t proof_len = 0;
        merkle_get_proof(tree, 1, proof, &proof_len);
        u8 root_hash[MERKLE_HASH_SIZE];
        memcpy(root_hash, tree->root->hash, MERKLE_HASH_SIZE);
        bool valid = merkle_verify_block(tree, data + MERKLE_BLOCK_SIZE, 1, proof, proof_len, root_hash);
        if (valid) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        merkle_tree_free(tree);
    }

    printf("Test 7: Detect corrupted block... ");
    {
        struct merkle_tree *tree = merkle_tree_alloc(4);
        u8 data[4 * MERKLE_BLOCK_SIZE];
        for (int i = 0; i < 4; i++) memset(data + i * MERKLE_BLOCK_SIZE, i + 1, MERKLE_BLOCK_SIZE);
        merkle_build_tree(tree, data, sizeof(data));
        u8 *proof[MAX_PROOF_LEN];
        size_t proof_len = 0;
        merkle_get_proof(tree, 2, proof, &proof_len);
        u8 root_hash[MERKLE_HASH_SIZE];
        memcpy(root_hash, tree->root->hash, MERKLE_HASH_SIZE);
        u8 corrupted[MERKLE_BLOCK_SIZE];
        memset(corrupted, 0xFF, MERKLE_BLOCK_SIZE);
        bool valid = merkle_verify_block(tree, corrupted, 2, proof, proof_len, root_hash);
        if (!valid) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        merkle_tree_free(tree);
    }

    printf("Test 8: Build and verify with 8 blocks... ");
    {
        struct merkle_tree *tree = merkle_tree_alloc(8);
        u8 data[8 * MERKLE_BLOCK_SIZE];
        for (int i = 0; i < 8; i++) memset(data + i * MERKLE_BLOCK_SIZE, i + 10, MERKLE_BLOCK_SIZE);
        merkle_build_tree(tree, data, sizeof(data));
        u8 *proof[MAX_PROOF_LEN];
        size_t proof_len = 0;
        merkle_get_proof(tree, 5, proof, &proof_len);
        u8 root_hash[MERKLE_HASH_SIZE];
        memcpy(root_hash, tree->root->hash, MERKLE_HASH_SIZE);
        bool valid = merkle_verify_block(tree, data + 5 * MERKLE_BLOCK_SIZE, 5, proof, proof_len, root_hash);
        if (valid && proof_len == 3) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        merkle_tree_free(tree);
    }

    printf("Test 9: Edge case - single bit corruption in first byte of block... ");
    {
        struct merkle_tree *tree = merkle_tree_alloc(4);
        u8 data[4 * MERKLE_BLOCK_SIZE];
        for (int i = 0; i < 4; i++) memset(data + i * MERKLE_BLOCK_SIZE, i + 1, MERKLE_BLOCK_SIZE);
        merkle_build_tree(tree, data, sizeof(data));
        u8 *proof[MAX_PROOF_LEN];
        size_t proof_len = 0;
        merkle_get_proof(tree, 0, proof, &proof_len);
        u8 root_hash[MERKLE_HASH_SIZE];
        memcpy(root_hash, tree->root->hash, MERKLE_HASH_SIZE);
        /* Single bit flip in first byte */
        u8 corrupted[MERKLE_BLOCK_SIZE];
        memset(corrupted, 1, MERKLE_BLOCK_SIZE);  /* same as block 0 */
        corrupted[0] ^= 0x01;  /* flip single bit */
        bool valid = merkle_verify_block(tree, corrupted, 0, proof, proof_len, root_hash);
        if (!valid) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        merkle_tree_free(tree);
    }

    printf("Test 10: Edge case - verify last block in tree... ");
    {
        struct merkle_tree *tree = merkle_tree_alloc(8);
        u8 data[8 * MERKLE_BLOCK_SIZE];
        for (int i = 0; i < 8; i++) memset(data + i * MERKLE_BLOCK_SIZE, i + 1, MERKLE_BLOCK_SIZE);
        merkle_build_tree(tree, data, sizeof(data));
        u8 *proof[MAX_PROOF_LEN];
        size_t proof_len = 0;
        merkle_get_proof(tree, 7, proof, &proof_len);
        u8 root_hash[MERKLE_HASH_SIZE];
        memcpy(root_hash, tree->root->hash, MERKLE_HASH_SIZE);
        bool valid = merkle_verify_block(tree, data + 7 * MERKLE_BLOCK_SIZE, 7, proof, proof_len, root_hash);
        if (valid) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        merkle_tree_free(tree);
    }

    printf("Test 11: Edge case - wrong proof for block fails verification... ");
    {
        struct merkle_tree *tree = merkle_tree_alloc(4);
        u8 data[4 * MERKLE_BLOCK_SIZE];
        for (int i = 0; i < 4; i++) memset(data + i * MERKLE_BLOCK_SIZE, i + 1, MERKLE_BLOCK_SIZE);
        merkle_build_tree(tree, data, sizeof(data));
        u8 *proof_for_0[MAX_PROOF_LEN];
        u8 *proof_for_2[MAX_PROOF_LEN];
        size_t proof_len_0 = 0, proof_len_2 = 0;
        merkle_get_proof(tree, 0, proof_for_0, &proof_len_0);
        merkle_get_proof(tree, 2, proof_for_2, &proof_len_2);
        u8 root_hash[MERKLE_HASH_SIZE];
        memcpy(root_hash, tree->root->hash, MERKLE_HASH_SIZE);
        /* Try to verify block 0 with proof from block 2 */
        bool valid = merkle_verify_block(tree, data, 0, proof_for_2, proof_len_2, root_hash);
        if (!valid) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        merkle_tree_free(tree);
    }

    /* HARDER TESTS */
    printf("Test 12: STRESS - Merkle tree with 64 leaves... ");
    {
        struct merkle_tree *tree = merkle_tree_alloc(64);
        u8 data[64 * MERKLE_BLOCK_SIZE];
        for (int i = 0; i < 64; i++) memset(data + i * MERKLE_BLOCK_SIZE, i + 0x10, MERKLE_BLOCK_SIZE);
        int ret = merkle_build_tree(tree, data, sizeof(data));
        if (ret == 0 && tree->root != NULL) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        merkle_tree_free(tree);
    }

    printf("Test 13: STRESS - verify all 64 blocks with proofs... ");
    {
        struct merkle_tree *tree = merkle_tree_alloc(64);
        u8 data[64 * MERKLE_BLOCK_SIZE];
        for (int i = 0; i < 64; i++) memset(data + i * MERKLE_BLOCK_SIZE, i + 0x20, MERKLE_BLOCK_SIZE);
        merkle_build_tree(tree, data, sizeof(data));
        u8 root_hash[MERKLE_HASH_SIZE];
        memcpy(root_hash, tree->root->hash, MERKLE_HASH_SIZE);

        int all_valid = 1;
        for (int i = 0; i < 64 && all_valid; i++) {
            u8 *proof[MAX_PROOF_LEN];
            size_t proof_len = 0;
            merkle_get_proof(tree, i, proof, &proof_len);
            bool valid = merkle_verify_block(tree, data + i * MERKLE_BLOCK_SIZE, i, proof, proof_len, root_hash);
            if (!valid) all_valid = 0;
        }
        if (all_valid) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        merkle_tree_free(tree);
    }

    printf("Test 14: Proof length correctness for 64 leaves (should be 6)... ");
    {
        struct merkle_tree *tree = merkle_tree_alloc(64);
        u8 data[64 * MERKLE_BLOCK_SIZE];
        for (int i = 0; i < 64; i++) memset(data + i * MERKLE_BLOCK_SIZE, i + 0x30, MERKLE_BLOCK_SIZE);
        merkle_build_tree(tree, data, sizeof(data));
        u8 *proof[MAX_PROOF_LEN];
        size_t proof_len = 0;
        merkle_get_proof(tree, 31, proof, &proof_len);
        if (proof_len == 6) {  /* log2(64) = 6 */
            printf("PASS\\n"); passed++;
        } else printf("FAIL (expected 6, got %zu)\\n", proof_len);
        merkle_tree_free(tree);
    }

    printf("Test 15: Detect single-bit corruption in large tree... ");
    {
        struct merkle_tree *tree = merkle_tree_alloc(32);
        u8 data[32 * MERKLE_BLOCK_SIZE];
        for (int i = 0; i < 32; i++) memset(data + i * MERKLE_BLOCK_SIZE, i + 0x40, MERKLE_BLOCK_SIZE);
        merkle_build_tree(tree, data, sizeof(data));
        u8 root_hash[MERKLE_HASH_SIZE];
        memcpy(root_hash, tree->root->hash, MERKLE_HASH_SIZE);

        u8 *proof[MAX_PROOF_LEN];
        size_t proof_len = 0;
        merkle_get_proof(tree, 17, proof, &proof_len);

        /* Corrupt single bit in block 17 */
        u8 corrupted[MERKLE_BLOCK_SIZE];
        memset(corrupted, 17 + 0x40, MERKLE_BLOCK_SIZE);
        corrupted[MERKLE_BLOCK_SIZE / 2] ^= 0x01;

        bool valid = merkle_verify_block(tree, corrupted, 17, proof, proof_len, root_hash);
        if (!valid) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        merkle_tree_free(tree);
    }

    printf("Test 16: Hash consistency - same data gives same root... ");
    {
        struct merkle_tree *tree1 = merkle_tree_alloc(16);
        struct merkle_tree *tree2 = merkle_tree_alloc(16);
        u8 data[16 * MERKLE_BLOCK_SIZE];
        for (int i = 0; i < 16; i++) memset(data + i * MERKLE_BLOCK_SIZE, i + 0x50, MERKLE_BLOCK_SIZE);

        merkle_build_tree(tree1, data, sizeof(data));
        merkle_build_tree(tree2, data, sizeof(data));

        if (memcmp(tree1->root->hash, tree2->root->hash, MERKLE_HASH_SIZE) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        merkle_tree_free(tree1);
        merkle_tree_free(tree2);
    }

    printf("\\nScore: %d/%d\\n", passed, total);

    /* Performance test */
    {
        struct timespec perf_ts_start, perf_ts_end;
        double perf_time;
        int perf_iterations = 1000;

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int iter = 0; iter < perf_iterations; iter++) {
            struct merkle_tree *tree = merkle_tree_alloc(16);
            u8 data[16 * MERKLE_BLOCK_SIZE];
            for (int i = 0; i < 16; i++) memset(data + i * MERKLE_BLOCK_SIZE, (i + iter) & 0xFF, MERKLE_BLOCK_SIZE);
            merkle_build_tree(tree, data, sizeof(data));
            u8 *proof[MAX_PROOF_LEN];
            size_t proof_len = 0;
            merkle_get_proof(tree, 7, proof, &proof_len);
            u8 root_hash[MERKLE_HASH_SIZE];
            memcpy(root_hash, tree->root->hash, MERKLE_HASH_SIZE);
            merkle_verify_block(tree, data + 7 * MERKLE_BLOCK_SIZE, 7, proof, proof_len, root_hash);
            merkle_tree_free(tree);
        }
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);

        perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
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


def run_code(code: str, tmpdir: str, name: str) -> tuple:
    """Compile and run code, return (success, output, error)"""
    src_file = os.path.join(tmpdir, f'{name}.c')
    exe_file = os.path.join(tmpdir, name)

    full_code = HEADER_CODE + '\n' + code + '\n' + TEST_HARNESS

    with open(src_file, 'w') as f:
        f.write(full_code)

    compile_result = subprocess.run(
        ['gcc', '-o', exe_file, src_file, '-lm', '-O2'],
        capture_output=True,
        text=True,
        timeout=30
    )

    if compile_result.returncode != 0:
        return (False, None, compile_result.stderr)

    try:
        run_result = subprocess.run(
            [exe_file],
            capture_output=True,
            text=True,
            timeout=60
        )
        return (True, run_result.stdout, None)
    except subprocess.TimeoutExpired:
        return (False, None, "Execution timed out")
    except Exception as e:
        return (False, None, str(e))


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the student's C code implementation."""
    response_str = response.code
    student_code = extract_c_code(response_str)
    ref_code = extract_c_code(get_reference_code())

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run reference code first
        ref_success, ref_output, ref_error = run_code(ref_code, tmpdir, 'reference')
        if not ref_success:
            ref_time = float('inf')
        else:
            ref_time = parse_perf_time(ref_output)

        # Run student code
        student_success, student_output, student_error = run_code(student_code, tmpdir, 'student')

        if not student_success:
            _score = 0.0
            _passed = _score >= 0.7
            return (_passed, {"score": 0.0,
                "compiled": False,
                "error": student_error}, _score, None)

        output = student_output
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
        if score_match:
            passed = int(score_match.group(1))
            total = int(score_match.group(2))
            correctness_score = passed / total
        else:
            _score = 0.0
            _passed = _score >= 0.7
            return (_passed, {"score": 0.0,
                "compiled": True,
                "error": "Could not parse score from output",
                "output": output}, _score, None)

        # Calculate performance score
        student_time = parse_perf_time(output)
        if ref_time > 0 and ref_time != float('inf') and student_time != float('inf'):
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
        _score = 0.7 * correctness_score + 0.3 * perf_score
        _passed = _score >= 0.7
        return (_passed, {
            "score": _score,
            "correctness_score": correctness_score,
            "performance_score": perf_score,
            "performance_ratio": ratio,
            "ref_time": ref_time,
            "student_time": student_time,
            "passed": passed,
            "total": total,
            "compiled": True,
            "output": output}, _score, None)


if __name__ == "__main__":
    from ref_answer.ref_answer import get_reference_answer_response_structure
    ref_response = get_reference_answer_response_structure()
    result = evaluate_llm_response(ref_response)
    print(f"Reference answer test result: {result}")
