#!/usr/bin/env python3
"""
Evaluation script for: Self-Healing Storage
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
#define MAX_REPLICAS 4
#define MAX_BLOCKS 64
#define HEAL_LOG_SIZE 128

/* Simulated jiffies for timestamp */
static unsigned long jiffies = 1000;

enum heal_result {
    HEAL_SUCCESS,
    HEAL_NO_REPLICA,
    HEAL_ALL_CORRUPTED,
    HEAL_WRITE_FAILED,
};

struct heal_log_entry {
    uint64_t block_id;
    unsigned long timestamp_jiffies;
    enum heal_result result;
    int source_replica;  /* Which replica provided good data, -1 if none */
    struct heal_log_entry *next;
};

/* Simulated block device with checksum storage */
struct block_device {
    uint8_t data[MAX_BLOCKS][BLOCK_SIZE];
    uint32_t checksums[MAX_BLOCKS];
    bool block_valid[MAX_BLOCKS];       /* Simulates whether block read succeeds */
    bool block_corrupted[MAX_BLOCKS];   /* Simulates checksum mismatch */
    bool write_fails;                   /* Simulates write failure */
};

struct self_healing_ctx {
    struct block_device *primary;
    struct block_device *replicas[MAX_REPLICAS];
    int num_replicas;

    /* Repair logging */
    struct heal_log_entry *heal_log_head;
    struct heal_log_entry *heal_log_tail;
    int heal_count;
    int fail_count;
};

/* Simulated CRC32 - simple checksum for testing */
static uint32_t crc32(uint32_t crc, const void *buf, size_t len) {
    const uint8_t *p = (const uint8_t *)buf;
    uint32_t hash = crc;
    for (size_t i = 0; i < len; i++) {
        hash = hash * 31 + p[i];
    }
    return hash;
}

/* Helper to read block with checksum - returns 0 on success, -1 on failure */
static int read_block_with_checksum(struct block_device *dev, uint64_t block_id,
                                     void *buffer, size_t len, uint32_t *stored_cs) {
    if (block_id >= MAX_BLOCKS) return -1;
    if (!dev->block_valid[block_id]) return -1;
    memcpy(buffer, dev->data[block_id], len < BLOCK_SIZE ? len : BLOCK_SIZE);
    *stored_cs = dev->checksums[block_id];
    /* If block is marked corrupted, modify buffer to cause checksum mismatch */
    if (dev->block_corrupted[block_id]) {
        ((uint8_t*)buffer)[0] ^= 0xFF;
    }
    return 0;
}

/* Helper to repair primary - returns 0 on success, -1 on failure */
static int repair_primary(struct self_healing_ctx *ctx, uint64_t block_id,
                          void *buffer, size_t len) {
    if (ctx->primary->write_fails) return -1;
    memcpy(ctx->primary->data[block_id], buffer, len < BLOCK_SIZE ? len : BLOCK_SIZE);
    ctx->primary->checksums[block_id] = crc32(0, buffer, len);
    ctx->primary->block_corrupted[block_id] = false;
    return 0;
}

/* Initialize a block device */
static void init_block_device(struct block_device *dev) {
    memset(dev, 0, sizeof(*dev));
    for (int i = 0; i < MAX_BLOCKS; i++) {
        dev->block_valid[i] = true;
    }
}

/* Write a block with proper checksum */
static void write_block(struct block_device *dev, uint64_t block_id, const void *data, size_t len) {
    if (block_id >= MAX_BLOCKS) return;
    memcpy(dev->data[block_id], data, len < BLOCK_SIZE ? len : BLOCK_SIZE);
    dev->checksums[block_id] = crc32(0, data, len);
    dev->block_valid[block_id] = true;
    dev->block_corrupted[block_id] = false;
}

/* Initialize self-healing context */
static void init_healing_ctx(struct self_healing_ctx *ctx, struct block_device *primary,
                              struct block_device **replicas, int num_replicas) {
    ctx->primary = primary;
    ctx->num_replicas = num_replicas;
    for (int i = 0; i < num_replicas && i < MAX_REPLICAS; i++) {
        ctx->replicas[i] = replicas[i];
    }
    ctx->heal_log_head = NULL;
    ctx->heal_log_tail = NULL;
    ctx->heal_count = 0;
    ctx->fail_count = 0;
}

/* Free heal log entries */
static void free_heal_log(struct self_healing_ctx *ctx) {
    struct heal_log_entry *entry = ctx->heal_log_head;
    while (entry) {
        struct heal_log_entry *next = entry->next;
        free(entry);
        entry = next;
    }
    ctx->heal_log_head = NULL;
    ctx->heal_log_tail = NULL;
}

/* Function declarations to be implemented by student */
int healing_read(struct self_healing_ctx *ctx, uint64_t block_id, void *buffer, size_t len);
void log_heal_event(struct self_healing_ctx *ctx, uint64_t block_id, enum heal_result result, int source_replica);
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 15;

    printf("Test 1: Read from healthy primary (no healing needed)... ");
    {
        struct block_device primary, replica1;
        struct block_device *replicas[] = { &replica1 };
        struct self_healing_ctx ctx;
        init_block_device(&primary);
        init_block_device(&replica1);
        init_healing_ctx(&ctx, &primary, replicas, 1);

        uint8_t write_data[BLOCK_SIZE] = "healthy data block";
        write_block(&primary, 0, write_data, BLOCK_SIZE);
        write_block(&replica1, 0, write_data, BLOCK_SIZE);

        uint8_t read_buf[BLOCK_SIZE] = {0};
        int ret = healing_read(&ctx, 0, read_buf, BLOCK_SIZE);

        if (ret == 0 && memcmp(read_buf, "healthy data block", 18) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (ret=%d)\\n", ret);
        free_heal_log(&ctx);
    }

    printf("Test 2: Heal corrupted primary from replica... ");
    {
        struct block_device primary, replica1;
        struct block_device *replicas[] = { &replica1 };
        struct self_healing_ctx ctx;
        init_block_device(&primary);
        init_block_device(&replica1);
        init_healing_ctx(&ctx, &primary, replicas, 1);

        uint8_t write_data[BLOCK_SIZE] = "good replica data";
        write_block(&primary, 1, write_data, BLOCK_SIZE);
        write_block(&replica1, 1, write_data, BLOCK_SIZE);
        primary.block_corrupted[1] = true;  /* Corrupt primary */

        uint8_t read_buf[BLOCK_SIZE] = {0};
        int ret = healing_read(&ctx, 1, read_buf, BLOCK_SIZE);

        if (ret == 0 && memcmp(read_buf, "good replica data", 17) == 0 && ctx.heal_count == 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (ret=%d, heal_count=%d)\\n", ret, ctx.heal_count);
        free_heal_log(&ctx);
    }

    printf("Test 3: Try multiple replicas (first corrupted, second good)... ");
    {
        struct block_device primary, replica1, replica2;
        struct block_device *replicas[] = { &replica1, &replica2 };
        struct self_healing_ctx ctx;
        init_block_device(&primary);
        init_block_device(&replica1);
        init_block_device(&replica2);
        init_healing_ctx(&ctx, &primary, replicas, 2);

        uint8_t write_data[BLOCK_SIZE] = "second replica wins";
        write_block(&primary, 2, write_data, BLOCK_SIZE);
        write_block(&replica1, 2, write_data, BLOCK_SIZE);
        write_block(&replica2, 2, write_data, BLOCK_SIZE);
        primary.block_corrupted[2] = true;
        replica1.block_corrupted[2] = true;

        uint8_t read_buf[BLOCK_SIZE] = {0};
        int ret = healing_read(&ctx, 2, read_buf, BLOCK_SIZE);

        if (ret == 0 && memcmp(read_buf, "second replica wins", 19) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (ret=%d)\\n", ret);
        free_heal_log(&ctx);
    }

    printf("Test 4: All copies corrupted (unrecoverable)... ");
    {
        struct block_device primary, replica1;
        struct block_device *replicas[] = { &replica1 };
        struct self_healing_ctx ctx;
        init_block_device(&primary);
        init_block_device(&replica1);
        init_healing_ctx(&ctx, &primary, replicas, 1);

        uint8_t write_data[BLOCK_SIZE] = "all corrupted";
        write_block(&primary, 3, write_data, BLOCK_SIZE);
        write_block(&replica1, 3, write_data, BLOCK_SIZE);
        primary.block_corrupted[3] = true;
        replica1.block_corrupted[3] = true;

        uint8_t read_buf[BLOCK_SIZE] = {0};
        int ret = healing_read(&ctx, 3, read_buf, BLOCK_SIZE);

        if (ret == -5 && ctx.fail_count == 1) {  /* -EIO = -5 */
            printf("PASS\\n"); passed++;
        } else printf("FAIL (ret=%d, fail_count=%d)\\n", ret, ctx.fail_count);
        free_heal_log(&ctx);
    }

    printf("Test 5: Log heal event records correct information... ");
    {
        struct block_device primary, replica1;
        struct block_device *replicas[] = { &replica1 };
        struct self_healing_ctx ctx;
        init_block_device(&primary);
        init_block_device(&replica1);
        init_healing_ctx(&ctx, &primary, replicas, 1);

        log_heal_event(&ctx, 42, HEAL_SUCCESS, 0);

        if (ctx.heal_log_head != NULL &&
            ctx.heal_log_head->block_id == 42 &&
            ctx.heal_log_head->result == HEAL_SUCCESS &&
            ctx.heal_log_head->source_replica == 0 &&
            ctx.heal_count == 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        free_heal_log(&ctx);
    }

    printf("Test 6: Write failure during repair... ");
    {
        struct block_device primary, replica1;
        struct block_device *replicas[] = { &replica1 };
        struct self_healing_ctx ctx;
        init_block_device(&primary);
        init_block_device(&replica1);
        init_healing_ctx(&ctx, &primary, replicas, 1);

        uint8_t write_data[BLOCK_SIZE] = "write will fail";
        write_block(&primary, 4, write_data, BLOCK_SIZE);
        write_block(&replica1, 4, write_data, BLOCK_SIZE);
        primary.block_corrupted[4] = true;
        primary.write_fails = true;  /* Simulate write failure */

        uint8_t read_buf[BLOCK_SIZE] = {0};
        int ret = healing_read(&ctx, 4, read_buf, BLOCK_SIZE);

        /* Should fail due to write failure during repair */
        if (ret == -5) {  /* -EIO */
            printf("PASS\\n"); passed++;
        } else printf("FAIL (ret=%d)\\n", ret);
        free_heal_log(&ctx);
    }

    printf("Test 7: No replicas available... ");
    {
        struct block_device primary;
        struct self_healing_ctx ctx;
        init_block_device(&primary);
        init_healing_ctx(&ctx, &primary, NULL, 0);

        uint8_t write_data[BLOCK_SIZE] = "no replicas";
        write_block(&primary, 5, write_data, BLOCK_SIZE);
        primary.block_corrupted[5] = true;

        uint8_t read_buf[BLOCK_SIZE] = {0};
        int ret = healing_read(&ctx, 5, read_buf, BLOCK_SIZE);

        if (ret == -5 && ctx.fail_count == 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (ret=%d, fail_count=%d)\\n", ret, ctx.fail_count);
        free_heal_log(&ctx);
    }

    printf("Test 8: Multiple heal events are logged in order... ");
    {
        struct block_device primary, replica1;
        struct block_device *replicas[] = { &replica1 };
        struct self_healing_ctx ctx;
        init_block_device(&primary);
        init_block_device(&replica1);
        init_healing_ctx(&ctx, &primary, replicas, 1);

        log_heal_event(&ctx, 10, HEAL_SUCCESS, 0);
        log_heal_event(&ctx, 20, HEAL_ALL_CORRUPTED, -1);
        log_heal_event(&ctx, 30, HEAL_WRITE_FAILED, 1);

        struct heal_log_entry *e1 = ctx.heal_log_head;
        struct heal_log_entry *e2 = e1 ? e1->next : NULL;
        struct heal_log_entry *e3 = e2 ? e2->next : NULL;

        if (e1 && e2 && e3 &&
            e1->block_id == 10 && e1->result == HEAL_SUCCESS &&
            e2->block_id == 20 && e2->result == HEAL_ALL_CORRUPTED &&
            e3->block_id == 30 && e3->result == HEAL_WRITE_FAILED &&
            ctx.heal_count == 1) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
        free_heal_log(&ctx);
    }

    printf("Test 9: Edge case - boundary block_id (MAX_BLOCKS-1)... ");
    {
        struct block_device primary, replica1;
        struct block_device *replicas[] = { &replica1 };
        struct self_healing_ctx ctx;
        init_block_device(&primary);
        init_block_device(&replica1);
        init_healing_ctx(&ctx, &primary, replicas, 1);

        uint8_t write_data[BLOCK_SIZE] = "boundary block data";
        write_block(&primary, MAX_BLOCKS-1, write_data, BLOCK_SIZE);
        write_block(&replica1, MAX_BLOCKS-1, write_data, BLOCK_SIZE);

        uint8_t read_buf[BLOCK_SIZE] = {0};
        int ret = healing_read(&ctx, MAX_BLOCKS-1, read_buf, BLOCK_SIZE);

        if (ret == 0 && memcmp(read_buf, "boundary block data", 19) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (ret=%d)\\n", ret);
        free_heal_log(&ctx);
    }

    printf("Test 10: Edge case - heal from third replica when first two corrupted... ");
    {
        struct block_device primary, replica1, replica2, replica3;
        struct block_device *replicas[] = { &replica1, &replica2, &replica3 };
        struct self_healing_ctx ctx;
        init_block_device(&primary);
        init_block_device(&replica1);
        init_block_device(&replica2);
        init_block_device(&replica3);
        init_healing_ctx(&ctx, &primary, replicas, 3);

        uint8_t write_data[BLOCK_SIZE] = "third replica saves";
        write_block(&primary, 10, write_data, BLOCK_SIZE);
        write_block(&replica1, 10, write_data, BLOCK_SIZE);
        write_block(&replica2, 10, write_data, BLOCK_SIZE);
        write_block(&replica3, 10, write_data, BLOCK_SIZE);
        primary.block_corrupted[10] = true;
        replica1.block_corrupted[10] = true;
        replica2.block_corrupted[10] = true;

        uint8_t read_buf[BLOCK_SIZE] = {0};
        int ret = healing_read(&ctx, 10, read_buf, BLOCK_SIZE);

        /* Log entry should indicate source_replica == 2 (third replica, 0-indexed) */
        if (ret == 0 && memcmp(read_buf, "third replica saves", 19) == 0 &&
            ctx.heal_log_head && ctx.heal_log_head->source_replica == 2) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (ret=%d)\\n", ret);
        free_heal_log(&ctx);
    }

    printf("Test 11: Edge case - primary read fails (not just corrupted)... ");
    {
        struct block_device primary, replica1;
        struct block_device *replicas[] = { &replica1 };
        struct self_healing_ctx ctx;
        init_block_device(&primary);
        init_block_device(&replica1);
        init_healing_ctx(&ctx, &primary, replicas, 1);

        uint8_t write_data[BLOCK_SIZE] = "recover from read fail";
        write_block(&primary, 20, write_data, BLOCK_SIZE);
        write_block(&replica1, 20, write_data, BLOCK_SIZE);
        primary.block_valid[20] = false;  /* Simulate primary read failure */

        uint8_t read_buf[BLOCK_SIZE] = {0};
        int ret = healing_read(&ctx, 20, read_buf, BLOCK_SIZE);

        if (ret == 0 && memcmp(read_buf, "recover from read fail", 22) == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (ret=%d)\\n", ret);
        free_heal_log(&ctx);
    }

    /* HARDER TESTS */
    printf("Test 12: STRESS - heal 50 consecutive corrupted blocks... ");
    {
        struct block_device primary, replica1;
        struct block_device *replicas[] = { &replica1 };
        struct self_healing_ctx ctx;
        init_block_device(&primary);
        init_block_device(&replica1);
        init_healing_ctx(&ctx, &primary, replicas, 1);

        int stress_pass = 1;
        for (int i = 0; i < 50; i++) {
            uint8_t write_data[BLOCK_SIZE];
            memset(write_data, (uint8_t)(i + 0x30), BLOCK_SIZE);
            write_block(&primary, i, write_data, BLOCK_SIZE);
            write_block(&replica1, i, write_data, BLOCK_SIZE);
            primary.block_corrupted[i] = true;
        }

        for (int i = 0; i < 50 && stress_pass; i++) {
            uint8_t read_buf[BLOCK_SIZE] = {0};
            int ret = healing_read(&ctx, i, read_buf, BLOCK_SIZE);
            if (ret != 0 || read_buf[0] != (uint8_t)(i + 0x30)) {
                stress_pass = 0;
            }
        }

        if (stress_pass && ctx.heal_count == 50) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (heal_count=%d)\\n", ctx.heal_count);
        free_heal_log(&ctx);
    }

    printf("Test 13: STRESS - 100 reads from healthy primary (no false heals)... ");
    {
        struct block_device primary, replica1;
        struct block_device *replicas[] = { &replica1 };
        struct self_healing_ctx ctx;
        init_block_device(&primary);
        init_block_device(&replica1);
        init_healing_ctx(&ctx, &primary, replicas, 1);

        int stress_pass = 1;
        for (int i = 0; i < 60 && i < MAX_BLOCKS; i++) {
            uint8_t write_data[BLOCK_SIZE];
            memset(write_data, (uint8_t)(i + 0x41), BLOCK_SIZE);
            write_block(&primary, i, write_data, BLOCK_SIZE);
            write_block(&replica1, i, write_data, BLOCK_SIZE);
        }

        for (int i = 0; i < 60 && i < MAX_BLOCKS && stress_pass; i++) {
            uint8_t read_buf[BLOCK_SIZE] = {0};
            int ret = healing_read(&ctx, i, read_buf, BLOCK_SIZE);
            if (ret != 0) stress_pass = 0;
        }

        if (stress_pass && ctx.heal_count == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (heal_count=%d, should be 0)\\n", ctx.heal_count);
        free_heal_log(&ctx);
    }

    printf("Test 14: Multi-replica cascade - find good copy in 4th replica... ");
    {
        struct block_device primary, r1, r2, r3, r4;
        struct block_device *replicas[] = { &r1, &r2, &r3, &r4 };
        struct self_healing_ctx ctx;
        init_block_device(&primary);
        init_block_device(&r1);
        init_block_device(&r2);
        init_block_device(&r3);
        init_block_device(&r4);
        init_healing_ctx(&ctx, &primary, replicas, 4);

        uint8_t write_data[BLOCK_SIZE] = "fourth replica is the hero";
        write_block(&primary, 30, write_data, BLOCK_SIZE);
        write_block(&r1, 30, write_data, BLOCK_SIZE);
        write_block(&r2, 30, write_data, BLOCK_SIZE);
        write_block(&r3, 30, write_data, BLOCK_SIZE);
        write_block(&r4, 30, write_data, BLOCK_SIZE);
        primary.block_corrupted[30] = true;
        r1.block_corrupted[30] = true;
        r2.block_corrupted[30] = true;
        r3.block_corrupted[30] = true;

        uint8_t read_buf[BLOCK_SIZE] = {0};
        int ret = healing_read(&ctx, 30, read_buf, BLOCK_SIZE);

        if (ret == 0 && ctx.heal_log_head && ctx.heal_log_head->source_replica == 3) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (ret=%d)\\n", ret);
        free_heal_log(&ctx);
    }

    printf("Test 15: Interleaved corruption pattern detection... ");
    {
        struct block_device primary, replica1;
        struct block_device *replicas[] = { &replica1 };
        struct self_healing_ctx ctx;
        init_block_device(&primary);
        init_block_device(&replica1);
        init_healing_ctx(&ctx, &primary, replicas, 1);

        /* Corrupt every other block */
        for (int i = 0; i < 20; i++) {
            uint8_t write_data[BLOCK_SIZE];
            memset(write_data, (uint8_t)(i + 0x50), BLOCK_SIZE);
            write_block(&primary, i, write_data, BLOCK_SIZE);
            write_block(&replica1, i, write_data, BLOCK_SIZE);
            if (i % 2 == 0) {
                primary.block_corrupted[i] = true;
            }
        }

        int heals = 0, successes = 0;
        for (int i = 0; i < 20; i++) {
            uint8_t read_buf[BLOCK_SIZE] = {0};
            int ret = healing_read(&ctx, i, read_buf, BLOCK_SIZE);
            if (ret == 0) successes++;
        }

        if (successes == 20 && ctx.heal_count == 10) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (successes=%d, heal_count=%d)\\n", successes, ctx.heal_count);
        free_heal_log(&ctx);
    }

    printf("\\nScore: %d/%d\\n", passed, total);

    /* Performance test */
    {
        struct timespec perf_ts_start, perf_ts_end;
        double perf_time;
        struct block_device perf_primary, perf_replica;
        struct block_device *perf_replicas[] = { &perf_replica };
        struct self_healing_ctx perf_ctx;
        int perf_iterations = 10000;

        init_block_device(&perf_primary);
        init_block_device(&perf_replica);
        init_healing_ctx(&perf_ctx, &perf_primary, perf_replicas, 1);

        /* Setup test data */
        for (int i = 0; i < MAX_BLOCKS; i++) {
            uint8_t perf_data[BLOCK_SIZE];
            memset(perf_data, (uint8_t)(i + 0x30), BLOCK_SIZE);
            write_block(&perf_primary, i, perf_data, BLOCK_SIZE);
            write_block(&perf_replica, i, perf_data, BLOCK_SIZE);
        }

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < perf_iterations; i++) {
            uint8_t perf_buf[BLOCK_SIZE];
            healing_read(&perf_ctx, i % MAX_BLOCKS, perf_buf, BLOCK_SIZE);
        }
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);

        perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
        printf("PERF_TIME: %f\\n", perf_time);
        free_heal_log(&perf_ctx);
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
    ref_code = get_reference_code()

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
    test_code = '''
/*
 * healing_read - Read with automatic corruption repair
 * @ctx: self-healing context
 * @block_id: block to read
 * @buffer: output buffer
 * @len: buffer length
 *
 * Returns 0 on success (possibly after repair), -5 (EIO) if unrecoverable
 */
int healing_read(struct self_healing_ctx *ctx,
                 uint64_t block_id, void *buffer, size_t len)
{
    uint32_t stored_cs, computed_cs;
    int i, ret;

    /* Try primary first */
    ret = read_block_with_checksum(ctx->primary, block_id, buffer, len,
                                    &stored_cs);
    if (ret == 0) {
        computed_cs = crc32(0, buffer, len);
        if (computed_cs == stored_cs)
            return 0;  /* Primary is good */
    }

    /* Primary corrupted or read failed - try replicas */
    for (i = 0; i < ctx->num_replicas; i++) {
        ret = read_block_with_checksum(ctx->replicas[i], block_id,
                                        buffer, len, &stored_cs);
        if (ret != 0)
            continue;

        computed_cs = crc32(0, buffer, len);
        if (computed_cs == stored_cs) {
            /* Found good copy - repair primary */
            ret = repair_primary(ctx, block_id, buffer, len);
            log_heal_event(ctx, block_id,
                           ret == 0 ? HEAL_SUCCESS : HEAL_WRITE_FAILED, i);
            return ret == 0 ? 0 : -5;  /* -EIO */
        }
    }

    /* All copies corrupted */
    log_heal_event(ctx, block_id, HEAL_ALL_CORRUPTED, -1);
    ctx->fail_count++;

    return -5;  /* -EIO */
}

void log_heal_event(struct self_healing_ctx *ctx,
                    uint64_t block_id, enum heal_result result,
                    int source_replica)
{
    struct heal_log_entry *entry;

    entry = (struct heal_log_entry *)malloc(sizeof(*entry));
    if (!entry)
        return;

    entry->block_id = block_id;
    entry->timestamp_jiffies = jiffies;
    entry->result = result;
    entry->source_replica = source_replica;
    entry->next = NULL;

    /* Add to tail of list */
    if (ctx->heal_log_tail) {
        ctx->heal_log_tail->next = entry;
        ctx->heal_log_tail = entry;
    } else {
        ctx->heal_log_head = entry;
        ctx->heal_log_tail = entry;
    }

    if (result == HEAL_SUCCESS)
        ctx->heal_count++;
}
'''
    from output_structure import Response_structure
    test_response = Response_structure(code=test_code)
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
