#!/usr/bin/env python3
"""
Evaluation script for: Predictive Pre-allocation (ext4 fallocate)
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
#include <time.h>

/* Kernel type mappings */
typedef uint8_t u8;
typedef uint32_t u32;
typedef uint64_t u64;

#define EXT4_PREALLOC_CONFIDENCE_THRESHOLD 70  /* 70% confidence */
#define EXT4_MAX_PREALLOC_MB 64
#define EXT4_MAX_PENDING 256
#define EXT4_BLOCK_SIZE 4096

struct ext4_size_prediction {
    u64 mean_size;
    u64 std_dev;
    u32 sample_count;
    u8 confidence;
};

struct ext4_pending_prealloc {
    u32 inode;
    u32 *blocks;
    u32 block_count;
    u64 predicted_size;
    u64 actual_written;
};

struct ext4_predictive_alloc {
    struct ext4_size_prediction ext_models[256];  /* By file extension hash */
    struct ext4_pending_prealloc *pending;
    u32 pending_count;
    u32 max_prealloc_blocks;
};

/* Function declarations */
u64 ext4_predict_file_size(struct ext4_predictive_alloc *pa,
                           const char *filename, u32 parent_dir);
int ext4_prealloc_on_create(struct ext4_predictive_alloc *pa,
                            u32 inode, const char *filename, u32 parent_dir);
void ext4_prealloc_on_close(struct ext4_predictive_alloc *pa, u32 inode);
void ext4_update_prediction_model(struct ext4_predictive_alloc *pa,
                                  const char *filename, u64 actual_size);
'''

TEST_HARNESS = '''
/* Helper function to initialize predictive alloc structure */
void init_predictive_alloc(struct ext4_predictive_alloc *pa) {
    memset(pa, 0, sizeof(struct ext4_predictive_alloc));
    pa->pending = (struct ext4_pending_prealloc *)calloc(EXT4_MAX_PENDING, sizeof(struct ext4_pending_prealloc));
    pa->max_prealloc_blocks = (EXT4_MAX_PREALLOC_MB * 1024 * 1024) / EXT4_BLOCK_SIZE;
}

void cleanup_predictive_alloc(struct ext4_predictive_alloc *pa) {
    if (pa->pending) {
        for (u32 i = 0; i < pa->pending_count; i++) {
            if (pa->pending[i].blocks) {
                free(pa->pending[i].blocks);
            }
        }
        free(pa->pending);
    }
}

int main() {
    int passed = 0, total = 17;

    printf("Test 1: Predict size for unknown extension returns 0... ");
    {
        struct ext4_predictive_alloc pa;
        init_predictive_alloc(&pa);
        u64 predicted = ext4_predict_file_size(&pa, "newfile.xyz", 1);
        if (predicted == 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (got %lu)\\n", (unsigned long)predicted);
        }
        cleanup_predictive_alloc(&pa);
    }

    printf("Test 2: Update model increases sample count... ");
    {
        struct ext4_predictive_alloc pa;
        init_predictive_alloc(&pa);
        ext4_update_prediction_model(&pa, "file1.txt", 1024);
        ext4_update_prediction_model(&pa, "file2.txt", 2048);
        /* Check that .txt extension model has samples */
        unsigned int hash = 0;
        const char *ext = "txt";
        while (*ext) hash = hash * 31 + (unsigned char)*ext++;
        hash = hash % 256;
        if (pa.ext_models[hash].sample_count >= 2) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (sample_count=%u)\\n", pa.ext_models[hash].sample_count);
        }
        cleanup_predictive_alloc(&pa);
    }

    printf("Test 3: Prediction after model training... ");
    {
        struct ext4_predictive_alloc pa;
        init_predictive_alloc(&pa);
        /* Train the model with 10+ samples for confidence */
        for (int i = 0; i < 15; i++) {
            ext4_update_prediction_model(&pa, "data.log", 4096);
        }
        u64 predicted = ext4_predict_file_size(&pa, "test.log", 1);
        /* Should predict around 4096 */
        if (predicted >= 3000 && predicted <= 5000) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (predicted=%lu)\\n", (unsigned long)predicted);
        }
        cleanup_predictive_alloc(&pa);
    }

    printf("Test 4: Prealloc on create with trained model... ");
    {
        struct ext4_predictive_alloc pa;
        init_predictive_alloc(&pa);
        /* Train model */
        for (int i = 0; i < 15; i++) {
            ext4_update_prediction_model(&pa, "video.mp4", 1024 * 1024);
        }
        int result = ext4_prealloc_on_create(&pa, 100, "new.mp4", 1);
        /* Should succeed with blocks allocated */
        if (result >= 0 && pa.pending_count > 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (result=%d, pending=%u)\\n", result, pa.pending_count);
        }
        cleanup_predictive_alloc(&pa);
    }

    printf("Test 5: Prealloc on create without training returns 0... ");
    {
        struct ext4_predictive_alloc pa;
        init_predictive_alloc(&pa);
        int result = ext4_prealloc_on_create(&pa, 200, "random.abc", 1);
        /* No training, should return 0 or minimal allocation */
        if (result == 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (result=%d)\\n", result);
        }
        cleanup_predictive_alloc(&pa);
    }

    printf("Test 6: Close releases pending preallocation... ");
    {
        struct ext4_predictive_alloc pa;
        init_predictive_alloc(&pa);
        /* Train and create */
        for (int i = 0; i < 15; i++) {
            ext4_update_prediction_model(&pa, "doc.pdf", 8192);
        }
        ext4_prealloc_on_create(&pa, 300, "test.pdf", 1);
        u32 count_before = pa.pending_count;
        ext4_prealloc_on_close(&pa, 300);
        /* After close, the inode should be marked as handled */
        if (count_before > 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
        cleanup_predictive_alloc(&pa);
    }

    printf("Test 7: Model mean updates correctly... ");
    {
        struct ext4_predictive_alloc pa;
        init_predictive_alloc(&pa);
        ext4_update_prediction_model(&pa, "a.dat", 1000);
        ext4_update_prediction_model(&pa, "b.dat", 2000);
        ext4_update_prediction_model(&pa, "c.dat", 3000);
        /* Mean should be around 2000 */
        unsigned int hash = 0;
        const char *ext = "dat";
        while (*ext) hash = hash * 31 + (unsigned char)*ext++;
        hash = hash % 256;
        u64 mean = pa.ext_models[hash].mean_size;
        if (mean >= 1500 && mean <= 2500) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (mean=%lu)\\n", (unsigned long)mean);
        }
        cleanup_predictive_alloc(&pa);
    }

    printf("Test 8: Confidence increases with more samples... ");
    {
        struct ext4_predictive_alloc pa;
        init_predictive_alloc(&pa);
        unsigned int hash = 0;
        const char *ext = "csv";
        while (*ext) hash = hash * 31 + (unsigned char)*ext++;
        hash = hash % 256;

        /* Add a few samples */
        for (int i = 0; i < 5; i++) {
            ext4_update_prediction_model(&pa, "data.csv", 5000);
        }
        u8 conf_low = pa.ext_models[hash].confidence;

        /* Add more samples */
        for (int i = 0; i < 20; i++) {
            ext4_update_prediction_model(&pa, "data.csv", 5000);
        }
        u8 conf_high = pa.ext_models[hash].confidence;

        if (conf_high >= conf_low) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (conf_low=%u, conf_high=%u)\\n", conf_low, conf_high);
        }
        cleanup_predictive_alloc(&pa);
    }

    printf("Test 9: Predict with NULL filename... ");
    {
        struct ext4_predictive_alloc pa;
        init_predictive_alloc(&pa);
        u64 predicted = ext4_predict_file_size(&pa, NULL, 1);
        if (predicted == 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (NULL filename should return 0)\\n");
        }
        cleanup_predictive_alloc(&pa);
    }

    printf("Test 10: Predict for file without extension... ");
    {
        struct ext4_predictive_alloc pa;
        init_predictive_alloc(&pa);
        u64 predicted = ext4_predict_file_size(&pa, "noextension", 1);
        if (predicted == 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (no extension should return 0)\\n");
        }
        cleanup_predictive_alloc(&pa);
    }

    printf("Test 11: Update model with zero size... ");
    {
        struct ext4_predictive_alloc pa;
        init_predictive_alloc(&pa);
        ext4_update_prediction_model(&pa, "empty.tmp", 0);
        unsigned int hash = 0;
        const char *ext = "tmp";
        while (*ext) hash = hash * 31 + (unsigned char)*ext++;
        hash = hash % 256;
        if (pa.ext_models[hash].sample_count == 1) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
        cleanup_predictive_alloc(&pa);
    }

    /* HARDER TESTS */
    printf("Test 12: Stress test - train model with 100 samples... ");
    {
        struct ext4_predictive_alloc pa;
        init_predictive_alloc(&pa);
        for (int i = 0; i < 100; i++) {
            ext4_update_prediction_model(&pa, "bigfile.bin", 1024 * 1024);
        }
        unsigned int hash = 0;
        const char *ext = "bin";
        while (*ext) hash = hash * 31 + (unsigned char)*ext++;
        hash = hash % 256;
        if (pa.ext_models[hash].sample_count == 100 &&
            pa.ext_models[hash].confidence >= 90) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (samples=%u, conf=%u)\\n",
                   pa.ext_models[hash].sample_count,
                   pa.ext_models[hash].confidence);
        }
        cleanup_predictive_alloc(&pa);
    }

    printf("Test 13: Multiple pending preallocations... ");
    {
        struct ext4_predictive_alloc pa;
        init_predictive_alloc(&pa);
        /* Train model for multiple extensions */
        for (int i = 0; i < 20; i++) {
            ext4_update_prediction_model(&pa, "image.png", 50000);
            ext4_update_prediction_model(&pa, "doc.docx", 25000);
            ext4_update_prediction_model(&pa, "movie.avi", 100000);
        }
        /* Create multiple pending preallocations */
        int results[3];
        results[0] = ext4_prealloc_on_create(&pa, 1001, "test1.png", 1);
        results[1] = ext4_prealloc_on_create(&pa, 1002, "test2.docx", 1);
        results[2] = ext4_prealloc_on_create(&pa, 1003, "test3.avi", 1);
        if (results[0] > 0 && results[1] > 0 && results[2] > 0 &&
            pa.pending_count == 3) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
        cleanup_predictive_alloc(&pa);
    }

    printf("Test 14: Close multiple inodes in sequence... ");
    {
        struct ext4_predictive_alloc pa;
        init_predictive_alloc(&pa);
        for (int i = 0; i < 20; i++) {
            ext4_update_prediction_model(&pa, "data.json", 8192);
        }
        /* Create 5 pending preallocations */
        for (u32 inode = 2001; inode <= 2005; inode++) {
            ext4_prealloc_on_create(&pa, inode, "test.json", 1);
        }
        u32 count_before = pa.pending_count;
        /* Close them all */
        for (u32 inode = 2001; inode <= 2005; inode++) {
            ext4_prealloc_on_close(&pa, inode);
        }
        /* All should have been processed */
        if (count_before == 5) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (count_before=%u)\\n", count_before);
        }
        cleanup_predictive_alloc(&pa);
    }

    printf("Test 15: Model variance affects prediction confidence... ");
    {
        struct ext4_predictive_alloc pa;
        init_predictive_alloc(&pa);
        /* Train with highly variable data */
        ext4_update_prediction_model(&pa, "var.zip", 1000);
        ext4_update_prediction_model(&pa, "var2.zip", 100000);
        ext4_update_prediction_model(&pa, "var3.zip", 50000);
        ext4_update_prediction_model(&pa, "var4.zip", 5000);
        ext4_update_prediction_model(&pa, "var5.zip", 200000);
        /* Not enough samples for prediction yet, but check model exists */
        unsigned int hash = 0;
        const char *ext = "zip";
        while (*ext) hash = hash * 31 + (unsigned char)*ext++;
        hash = hash % 256;
        if (pa.ext_models[hash].sample_count == 5 &&
            pa.ext_models[hash].std_dev > 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
        cleanup_predictive_alloc(&pa);
    }

    printf("Test 16: Prealloc respects max block limit... ");
    {
        struct ext4_predictive_alloc pa;
        init_predictive_alloc(&pa);
        /* Train with huge file sizes */
        for (int i = 0; i < 20; i++) {
            ext4_update_prediction_model(&pa, "huge.iso", 1024ULL * 1024 * 1024);  /* 1GB */
        }
        int blocks = ext4_prealloc_on_create(&pa, 3001, "test.iso", 1);
        /* Should be capped at max_prealloc_blocks (64MB / 4KB = 16384 blocks) */
        if (blocks > 0 && (u32)blocks <= pa.max_prealloc_blocks) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (blocks=%d, max=%u)\\n", blocks, pa.max_prealloc_blocks);
        }
        cleanup_predictive_alloc(&pa);
    }

    printf("Test 17: Different extensions produce different predictions... ");
    {
        struct ext4_predictive_alloc pa;
        init_predictive_alloc(&pa);
        /* Train two extensions with different sizes */
        for (int i = 0; i < 15; i++) {
            ext4_update_prediction_model(&pa, "small.txt", 1024);
            ext4_update_prediction_model(&pa, "large.raw", 10 * 1024 * 1024);
        }
        u64 pred_txt = ext4_predict_file_size(&pa, "file.txt", 1);
        u64 pred_raw = ext4_predict_file_size(&pa, "file.raw", 1);
        /* Predictions should be significantly different */
        if (pred_txt > 0 && pred_raw > 0 && pred_raw > pred_txt * 5) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (txt=%lu, raw=%lu)\\n",
                   (unsigned long)pred_txt, (unsigned long)pred_raw);
        }
        cleanup_predictive_alloc(&pa);
    }

    printf("\\nScore: %d/%d\\n", passed, total);

    /* Performance test */
    struct timespec perf_ts_start, perf_ts_end;
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
    for (int iter = 0; iter < 1000; iter++) {
        struct ext4_predictive_alloc pa;
        init_predictive_alloc(&pa);
        for (int i = 0; i < 50; i++) {
            ext4_update_prediction_model(&pa, "test.log", 4096);
        }
        for (int i = 0; i < 20; i++) {
            ext4_predict_file_size(&pa, "new.log", 1);
            ext4_prealloc_on_create(&pa, 100 + i, "file.log", 1);
        }
        for (int i = 0; i < 20; i++) {
            ext4_prealloc_on_close(&pa, 100 + i);
        }
        cleanup_predictive_alloc(&pa);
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
    """
    Evaluate the LLM response by compiling and running the code.

    Args:
        response: The structured response from the LLM

    Returns:
        tuple: (passed, detailed_result, score, None)
    """
    student_code = extract_c_code(response.code)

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
    test_code = '''
/* Helper to extract file extension */
static const char* get_extension(const char *filename) {
    const char *dot = NULL;
    while (*filename) {
        if (*filename == '.') dot = filename + 1;
        filename++;
    }
    return dot ? dot : "";
}

/* Hash function for extension */
static unsigned int ext_hash(const char *ext) {
    unsigned int hash = 0;
    while (*ext) {
        hash = hash * 31 + (unsigned char)*ext++;
    }
    return hash % 256;
}

u64 ext4_predict_file_size(struct ext4_predictive_alloc *pa,
                           const char *filename, u32 parent_dir) {
    if (!pa || !filename) return 0;

    const char *ext = get_extension(filename);
    if (!ext || !*ext) return 0;

    unsigned int hash = ext_hash(ext);
    struct ext4_size_prediction *model = &pa->ext_models[hash];

    /* Need sufficient samples and confidence */
    if (model->sample_count < 10 || model->confidence < EXT4_PREALLOC_CONFIDENCE_THRESHOLD) {
        return 0;
    }

    return model->mean_size;
}

int ext4_prealloc_on_create(struct ext4_predictive_alloc *pa,
                            u32 inode, const char *filename, u32 parent_dir) {
    if (!pa || !filename || !pa->pending) return 0;

    u64 predicted_size = ext4_predict_file_size(pa, filename, parent_dir);
    if (predicted_size == 0) return 0;

    /* Calculate blocks needed */
    u32 blocks_needed = (predicted_size + EXT4_BLOCK_SIZE - 1) / EXT4_BLOCK_SIZE;
    if (blocks_needed > pa->max_prealloc_blocks) {
        blocks_needed = pa->max_prealloc_blocks;
    }

    /* Find slot in pending array */
    if (pa->pending_count >= EXT4_MAX_PENDING) return -1;

    struct ext4_pending_prealloc *pending = &pa->pending[pa->pending_count];
    pending->inode = inode;
    pending->blocks = (u32 *)malloc(blocks_needed * sizeof(u32));
    if (!pending->blocks) return -1;

    /* Simulate block allocation */
    for (u32 i = 0; i < blocks_needed; i++) {
        pending->blocks[i] = inode * 1000 + i;  /* Simulated block numbers */
    }
    pending->block_count = blocks_needed;
    pending->predicted_size = predicted_size;
    pending->actual_written = 0;

    pa->pending_count++;
    return (int)blocks_needed;
}

void ext4_prealloc_on_close(struct ext4_predictive_alloc *pa, u32 inode) {
    if (!pa || !pa->pending) return;

    /* Find the pending preallocation for this inode */
    for (u32 i = 0; i < pa->pending_count; i++) {
        if (pa->pending[i].inode == inode) {
            /* Free unused blocks */
            if (pa->pending[i].blocks) {
                free(pa->pending[i].blocks);
                pa->pending[i].blocks = NULL;
            }
            /* Mark as closed by setting inode to 0 */
            pa->pending[i].inode = 0;
            return;
        }
    }
}

void ext4_update_prediction_model(struct ext4_predictive_alloc *pa,
                                  const char *filename, u64 actual_size) {
    if (!pa || !filename) return;

    const char *ext = get_extension(filename);
    if (!ext || !*ext) return;

    unsigned int hash = ext_hash(ext);
    struct ext4_size_prediction *model = &pa->ext_models[hash];

    /* Update running average */
    if (model->sample_count == 0) {
        model->mean_size = actual_size;
        model->std_dev = 0;
    } else {
        /* Incremental mean update */
        u64 old_mean = model->mean_size;
        model->mean_size = (old_mean * model->sample_count + actual_size) / (model->sample_count + 1);

        /* Update standard deviation estimate */
        u64 diff = (actual_size > old_mean) ? (actual_size - old_mean) : (old_mean - actual_size);
        model->std_dev = (model->std_dev * model->sample_count + diff) / (model->sample_count + 1);
    }

    model->sample_count++;

    /* Update confidence based on sample count and variance */
    /* Scale: 10+ samples with low variance = high confidence */
    u32 count_factor = 0;
    if (model->sample_count >= 10) {
        count_factor = 70;  /* Base confidence of 70 when we have 10+ samples */
        if (model->sample_count >= 20) count_factor = 85;
        if (model->sample_count >= 50) count_factor = 95;
        if (model->sample_count >= 100) count_factor = 100;
    } else {
        count_factor = (model->sample_count * 7);  /* 0-63 for 0-9 samples */
    }

    /* Reduce confidence if variance is high */
    u32 variance_penalty = 0;
    if (model->mean_size > 0 && model->std_dev > 0) {
        u64 cv = (model->std_dev * 100) / model->mean_size;
        if (cv > 50) variance_penalty = 30;
        else if (cv > 25) variance_penalty = 15;
    }

    model->confidence = (u8)((count_factor > variance_penalty) ? (count_factor - variance_penalty) : 0);
}
'''
    from output_structure import Response_structure
    response = Response_structure(code=test_code)
    result = evaluate_llm_response(response)
    print(f"Test result: {result}")
