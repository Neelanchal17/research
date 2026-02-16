#!/usr/bin/env python3
"""Evaluation for logical journaling new feature."""
import subprocess
import tempfile
import re
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

HEADER_CODE = '''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

#define LOGICAL_JOURNAL_MAGIC 0x4C4F474A
#define OP_CREATE    1
#define OP_RENAME    2
#define OP_TRUNCATE  3
#define OP_COMMIT    99

typedef struct {
    uint32_t magic;
    uint32_t len;
    uint64_t sequence;
    uint32_t op_type;
    uint32_t checksum;
} log_record_header_t;

typedef struct {
    uint64_t parent_ino;
    uint32_t mode;
    uint32_t name_len;
} create_payload_t;

typedef struct {
    uint64_t old_dir_ino;
    uint64_t new_dir_ino;
    uint64_t target_ino;
    uint16_t old_name_len;
    uint16_t new_name_len;
} rename_payload_t;

typedef struct {
    uint64_t ino;
    uint64_t old_size;
    uint64_t new_size;
} truncate_payload_t;

typedef struct {
    uint8_t *buffer;
    size_t buf_used;
    size_t buf_size;
    uint64_t sequence;
    int record_count;
} logical_journal_t;

/* Mock storage for verification */
static uint8_t storage[65536];
static size_t storage_used = 0;

uint32_t compute_crc32(const void *data, size_t len) {
    uint32_t crc = 0xFFFFFFFF;
    const uint8_t *p = data;
    for (size_t i = 0; i < len; i++) {
        crc ^= p[i];
        for (int j = 0; j < 8; j++) {
            crc = (crc >> 1) ^ (0xEDB88320 & -(crc & 1));
        }
    }
    return ~crc;
}

int buffer_append(logical_journal_t *j, const void *data, size_t len) {
    if (j->buf_used + len > j->buf_size) return -1;
    memcpy(j->buffer + j->buf_used, data, len);
    j->buf_used += len;
    return 0;
}

int flush_buffer(logical_journal_t *j) {
    if (storage_used + j->buf_used > sizeof(storage)) return -1;
    memcpy(storage + storage_used, j->buffer, j->buf_used);
    storage_used += j->buf_used;
    j->buf_used = 0;
    return 0;
}

logical_journal_t *journal_init(void) {
    logical_journal_t *j = calloc(1, sizeof(*j));
    j->buf_size = 4096;
    j->buffer = malloc(j->buf_size);
    j->sequence = 1;
    return j;
}
'''

TEST_HARNESS = '''
int verify_record(size_t offset, uint32_t expected_op, size_t *next_offset) {
    if (offset >= storage_used) return 0;
    log_record_header_t *hdr = (log_record_header_t *)(storage + offset);
    if (hdr->magic != LOGICAL_JOURNAL_MAGIC) return 0;
    if (hdr->op_type != expected_op) return 0;

    /* Verify checksum */
    uint32_t stored_crc = hdr->checksum;
    hdr->checksum = 0;
    uint32_t computed = compute_crc32(storage + offset, hdr->len);
    hdr->checksum = stored_crc;
    if (stored_crc != computed) return 0;

    *next_offset = offset + hdr->len;
    return 1;
}

int main(void) {
    int passed = 0, total = 4;

    printf("Test 1: CREATE record format... ");
    {
        storage_used = 0;
        logical_journal_t *j = journal_init();
        logical_log_create(j, 2, "test.txt", 0644);
        logical_txn_commit(j);

        size_t next;
        if (verify_record(0, OP_CREATE, &next) && verify_record(next, OP_COMMIT, &next)) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: RENAME record format... ");
    {
        storage_used = 0;
        logical_journal_t *j = journal_init();
        logical_log_rename(j, 2, "old.txt", 3, "new.txt", 100);
        logical_txn_commit(j);

        size_t next;
        if (verify_record(0, OP_RENAME, &next) && verify_record(next, OP_COMMIT, &next)) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: TRUNCATE record format... ");
    {
        storage_used = 0;
        logical_journal_t *j = journal_init();
        logical_log_truncate(j, 50, 1000, 500);
        logical_txn_commit(j);

        size_t next;
        if (verify_record(0, OP_TRUNCATE, &next) && verify_record(next, OP_COMMIT, &next)) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: Multiple operations in transaction... ");
    {
        storage_used = 0;
        logical_journal_t *j = journal_init();
        logical_log_create(j, 2, "file1.txt", 0644);
        logical_log_rename(j, 2, "file1.txt", 3, "file2.txt", 10);
        logical_log_truncate(j, 10, 0, 1024);
        logical_txn_commit(j);

        size_t next = 0;
        int ok = verify_record(next, OP_CREATE, &next);
        ok = ok && verify_record(next, OP_RENAME, &next);
        ok = ok && verify_record(next, OP_TRUNCATE, &next);
        ok = ok && verify_record(next, OP_COMMIT, &next);
        if (ok) { printf("PASS\\n"); passed++; }
        else printf("FAIL\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
'''

def extract_c_code(response: str) -> str:
    pattern = r'```c\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)
    pattern = r'```\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\n'.join(matches)
    return response

def evaluate_llm_response(response: Response_structure):
    student_code = extract_c_code(response.code)
    if not student_code.strip():
        return (False, {"error": "No code found", "score": 0.0}, 0.0, None)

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
            return (False, {"compiled": False, "error": compile_result.stderr, "score": 0.0}, 0.0, None)

        try:
            run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=30)
            output = run_result.stdout
            score_match = re.search(r'Score:\s*(\d+)/(\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                score = passed / total
                return (score >= 0.5, {"compiled": True, "passed": passed, "total": total, "output": output, "score": score}, score, None)
            return (False, {"compiled": True, "error": "Could not parse score", "output": output, "score": 0.0}, 0.0, None)
        except subprocess.TimeoutExpired:
            return (False, {"compiled": True, "error": "Execution timed out", "score": 0.0}, 0.0, None)