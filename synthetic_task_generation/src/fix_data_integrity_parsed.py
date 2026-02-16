#!/usr/bin/env python3
"""
Script to fix all data_integrity basic_implementation questions in claude-code-parsed directory.
Creates proper evaluation.py, ref_answer.py, and output_structure.py files.
"""

import os

BASE_DIR = '/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-parsed/data_integrity/basic_implementation'

# Output structure template (same for all)
OUTPUT_STRUCTURE = '''from pydantic import BaseModel


class Response_structure(BaseModel):
    """Structure for C code implementation response."""
    code: str  # The C code implementation
'''

# Question configurations with test harness, header, and reference implementation
QUESTIONS = {
    'question_01': {
        'title': 'XOR Checksum',
        'header': '''
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>

uint32_t xor_checksum(const uint8_t *data, size_t len, size_t chunk_size);
''',
        'test_harness': '''
int main() {
    int passed = 0;

    uint8_t data1[] = {0x00, 0x00, 0x00, 0x00};
    if (xor_checksum(data1, 4, 4) == 0) {
        printf("Test 1 (all zeros): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (all zeros): FAIL\\n");
    }

    uint8_t data2[] = {0xFF, 0xFF, 0xFF, 0xFF};
    if (xor_checksum(data2, 4, 4) == 0xFFFFFFFF) {
        printf("Test 2 (all ones): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (all ones): FAIL\\n");
    }

    uint8_t data3[] = {0x12, 0x34, 0x56, 0x78, 0x9A, 0xBC, 0xDE, 0xF0};
    if (xor_checksum(data3, 8, 4) == (0x12345678 ^ 0x9ABCDEF0)) {
        printf("Test 3 (two chunks): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (two chunks): FAIL\\n");
    }

    uint8_t data4[] = {0x01, 0x02, 0x03, 0x04};
    if (xor_checksum(data4, 4, 2) == (0x0102 ^ 0x0304)) {
        printf("Test 4 (2-byte chunks): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (2-byte chunks): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}
''',
        'reference': '''
uint32_t xor_checksum(const uint8_t *data, size_t len, size_t chunk_size) {
    uint32_t result = 0;
    size_t i = 0;

    while (i + chunk_size <= len) {
        uint32_t chunk = 0;
        for (size_t j = 0; j < chunk_size && j < 4; j++) {
            chunk |= ((uint32_t)data[i + j]) << (8 * (chunk_size - 1 - j));
        }
        result ^= chunk;
        i += chunk_size;
    }

    return result;
}
'''
    },
    'question_02': {
        'title': 'Fletcher-16 Checksum',
        'header': '''
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>

uint16_t fletcher16(const uint8_t *data, size_t len);
''',
        'test_harness': '''
int main() {
    int passed = 0;

    /* Test 1: "abcde" */
    uint8_t data1[] = "abcde";
    if (fletcher16(data1, 5) == 0xC8F0) {
        printf("Test 1 (abcde): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (abcde): FAIL (got 0x%04X)\\n", fletcher16(data1, 5));
    }

    /* Test 2: "abcdef" */
    uint8_t data2[] = "abcdef";
    if (fletcher16(data2, 6) == 0x2057) {
        printf("Test 2 (abcdef): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (abcdef): FAIL (got 0x%04X)\\n", fletcher16(data2, 6));
    }

    /* Test 3: single zero byte */
    uint8_t data3[] = {0x00};
    if (fletcher16(data3, 1) == 0x0000) {
        printf("Test 3 (zero byte): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (zero byte): FAIL\\n");
    }

    /* Test 4: different data gives different checksums */
    uint8_t data4a[] = "hello";
    uint8_t data4b[] = "world";
    if (fletcher16(data4a, 5) != fletcher16(data4b, 5)) {
        printf("Test 4 (different data): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (different data): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}
''',
        'reference': '''
uint16_t fletcher16(const uint8_t *data, size_t len) {
    uint16_t sum1 = 0;
    uint16_t sum2 = 0;

    for (size_t i = 0; i < len; i++) {
        sum1 = (sum1 + data[i]) % 255;
        sum2 = (sum2 + sum1) % 255;
    }

    return (sum2 << 8) | sum1;
}
'''
    },
    'question_03': {
        'title': 'Block Integrity Checker',
        'header': '''
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <string.h>

typedef uint32_t (*checksum_func_t)(const uint8_t *data, size_t len);

struct block_integrity_checker {
    checksum_func_t checksum_func;
};

void checker_init(struct block_integrity_checker *checker, checksum_func_t func);
uint32_t checker_store_block(struct block_integrity_checker *checker, const uint8_t *data, size_t len);
bool checker_verify_block(struct block_integrity_checker *checker, const uint8_t *data, size_t len, uint32_t stored_checksum);
uint32_t checker_detect_corruption(struct block_integrity_checker *checker, const uint8_t *data, size_t len, uint32_t stored_checksum, bool *is_valid);

uint32_t simple_checksum(const uint8_t *data, size_t len) {
    uint32_t sum = 0;
    for (size_t i = 0; i < len; i++) {
        sum += data[i];
    }
    return sum;
}
''',
        'test_harness': '''
int main() {
    int passed = 0;
    struct block_integrity_checker checker;

    checker_init(&checker, simple_checksum);

    /* Test 1: Store and get checksum */
    uint8_t data1[] = "Hello World";
    uint32_t cs = checker_store_block(&checker, data1, 11);
    if (cs == simple_checksum(data1, 11)) {
        printf("Test 1 (store block): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (store block): FAIL\\n");
    }

    /* Test 2: Verify valid block */
    if (checker_verify_block(&checker, data1, 11, cs)) {
        printf("Test 2 (verify valid): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (verify valid): FAIL\\n");
    }

    /* Test 3: Detect corruption */
    uint8_t corrupted[] = "Hello Warld";
    if (!checker_verify_block(&checker, corrupted, 11, cs)) {
        printf("Test 3 (detect corruption): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (detect corruption): FAIL\\n");
    }

    /* Test 4: Detect corruption with details */
    bool is_valid;
    checker_detect_corruption(&checker, corrupted, 11, cs, &is_valid);
    if (!is_valid) {
        printf("Test 4 (corruption details): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (corruption details): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}
''',
        'reference': '''
void checker_init(struct block_integrity_checker *checker, checksum_func_t func) {
    checker->checksum_func = func;
}

uint32_t checker_store_block(struct block_integrity_checker *checker, const uint8_t *data, size_t len) {
    return checker->checksum_func(data, len);
}

bool checker_verify_block(struct block_integrity_checker *checker, const uint8_t *data, size_t len, uint32_t stored_checksum) {
    uint32_t computed = checker->checksum_func(data, len);
    return computed == stored_checksum;
}

uint32_t checker_detect_corruption(struct block_integrity_checker *checker, const uint8_t *data, size_t len, uint32_t stored_checksum, bool *is_valid) {
    uint32_t computed = checker->checksum_func(data, len);
    *is_valid = (computed == stored_checksum);
    return computed;
}
'''
    },
    'question_04': {
        'title': 'Physical ID Storage',
        'header': '''
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <string.h>

#define BLOCK_HEADER_SIZE 12

struct physical_block {
    uint32_t disk_id;
    uint32_t sector;
    uint32_t checksum;
    uint8_t data[4096 - BLOCK_HEADER_SIZE];
    size_t data_len;
};

void physical_block_init(struct physical_block *block, uint32_t disk_id, uint32_t sector, const uint8_t *data, size_t len);
size_t physical_block_serialize(const struct physical_block *block, uint8_t *buffer);
bool physical_block_deserialize(struct physical_block *block, const uint8_t *buffer, size_t len);
bool physical_block_verify_location(const struct physical_block *block, uint32_t expected_disk, uint32_t expected_sector);
bool physical_block_verify_checksum(const struct physical_block *block);
''',
        'test_harness': '''
int main() {
    int passed = 0;
    struct physical_block block, restored;
    uint8_t buffer[4096];

    /* Test 1: Serialize block */
    uint8_t data[] = "test data";
    physical_block_init(&block, 5, 1000, data, 9);
    size_t size = physical_block_serialize(&block, buffer);
    if (size >= BLOCK_HEADER_SIZE + 9) {
        printf("Test 1 (serialize): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (serialize): FAIL\\n");
    }

    /* Test 2: Deserialize block */
    if (physical_block_deserialize(&restored, buffer, size) &&
        memcmp(restored.data, data, 9) == 0) {
        printf("Test 2 (deserialize): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (deserialize): FAIL\\n");
    }

    /* Test 3: Verify correct location */
    if (physical_block_verify_location(&restored, 5, 1000)) {
        printf("Test 3 (correct location): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (correct location): FAIL\\n");
    }

    /* Test 4: Detect misdirected write */
    if (!physical_block_verify_location(&restored, 5, 999)) {
        printf("Test 4 (misdirected write): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (misdirected write): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}
''',
        'reference': '''
static uint32_t compute_block_checksum(const uint8_t *data, size_t len) {
    uint32_t sum = 0;
    for (size_t i = 0; i < len; i++) {
        sum += data[i];
    }
    return sum;
}

void physical_block_init(struct physical_block *block, uint32_t disk_id, uint32_t sector, const uint8_t *data, size_t len) {
    block->disk_id = disk_id;
    block->sector = sector;
    block->data_len = len;
    memcpy(block->data, data, len);
    block->checksum = compute_block_checksum(data, len);
}

size_t physical_block_serialize(const struct physical_block *block, uint8_t *buffer) {
    memcpy(buffer, &block->disk_id, 4);
    memcpy(buffer + 4, &block->sector, 4);
    memcpy(buffer + 8, &block->checksum, 4);
    memcpy(buffer + BLOCK_HEADER_SIZE, block->data, block->data_len);
    return BLOCK_HEADER_SIZE + block->data_len;
}

bool physical_block_deserialize(struct physical_block *block, const uint8_t *buffer, size_t len) {
    if (len < BLOCK_HEADER_SIZE) return false;
    memcpy(&block->disk_id, buffer, 4);
    memcpy(&block->sector, buffer + 4, 4);
    memcpy(&block->checksum, buffer + 8, 4);
    block->data_len = len - BLOCK_HEADER_SIZE;
    memcpy(block->data, buffer + BLOCK_HEADER_SIZE, block->data_len);
    return true;
}

bool physical_block_verify_location(const struct physical_block *block, uint32_t expected_disk, uint32_t expected_sector) {
    return block->disk_id == expected_disk && block->sector == expected_sector;
}

bool physical_block_verify_checksum(const struct physical_block *block) {
    uint32_t computed = compute_block_checksum(block->data, block->data_len);
    return computed == block->checksum;
}
'''
    },
    'question_05': {
        'title': 'Disk Scrubber',
        'header': '''
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <string.h>

#define SCRUB_STATUS_OK        0
#define SCRUB_STATUS_CORRUPTED 1
#define SCRUB_STATUS_ERROR     2

struct scrub_result {
    uint32_t block_id;
    int status;
    char details[64];
};

struct disk_scrubber {
    uint8_t *(*read_block)(uint32_t block_id);
    uint32_t (*get_checksum)(uint32_t block_id);
    uint32_t total_scrubbed;
    uint32_t corrupted_count;
    uint32_t error_count;
};

void scrubber_init(struct disk_scrubber *scrubber, uint8_t *(*read_func)(uint32_t), uint32_t (*checksum_func)(uint32_t));
struct scrub_result scrubber_scrub_block(struct disk_scrubber *scrubber, uint32_t block_id);
void scrubber_scrub_range(struct disk_scrubber *scrubber, uint32_t start, uint32_t end, struct scrub_result *results);
void scrubber_get_report(struct disk_scrubber *scrubber, uint32_t *total, uint32_t *corrupted, uint32_t *errors);

static uint8_t block0[] = "good block 0";
static uint8_t block1[] = "corrupted!";
static uint8_t block2[] = "good block 2";

uint8_t *mock_read(uint32_t block_id) {
    if (block_id == 0) return block0;
    if (block_id == 1) return block1;
    if (block_id == 2) return block2;
    return NULL;
}

uint32_t mock_checksum(uint32_t block_id) {
    if (block_id == 0) { uint32_t s=0; for(int i=0;i<12;i++) s+=block0[i]; return s; }
    if (block_id == 1) { uint32_t s=0; uint8_t orig[]="good block 1"; for(int i=0;i<12;i++) s+=orig[i]; return s; }
    if (block_id == 2) { uint32_t s=0; for(int i=0;i<12;i++) s+=block2[i]; return s; }
    return 0;
}
''',
        'test_harness': '''
int main() {
    int passed = 0;
    struct disk_scrubber scrubber;

    scrubber_init(&scrubber, mock_read, mock_checksum);

    /* Test 1: Scrub good block */
    struct scrub_result r1 = scrubber_scrub_block(&scrubber, 0);
    if (r1.status == SCRUB_STATUS_OK) {
        printf("Test 1 (good block): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (good block): FAIL\\n");
    }

    /* Test 2: Detect corrupted block */
    struct scrub_result r2 = scrubber_scrub_block(&scrubber, 1);
    if (r2.status == SCRUB_STATUS_CORRUPTED) {
        printf("Test 2 (corrupted block): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (corrupted block): FAIL\\n");
    }

    /* Test 3: Scrub range */
    struct scrub_result results[3];
    scrubber_scrub_range(&scrubber, 0, 3, results);
    if (results[0].status == SCRUB_STATUS_OK && results[1].status == SCRUB_STATUS_CORRUPTED) {
        printf("Test 3 (range scrub): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (range scrub): FAIL\\n");
    }

    /* Test 4: Get report */
    uint32_t total, corrupted, errors;
    scrubber_get_report(&scrubber, &total, &corrupted, &errors);
    if (corrupted >= 1) {
        printf("Test 4 (report): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (report): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}
''',
        'reference': '''
static uint32_t compute_checksum(const uint8_t *data, size_t len) {
    uint32_t sum = 0;
    for (size_t i = 0; i < len; i++) {
        sum += data[i];
    }
    return sum;
}

void scrubber_init(struct disk_scrubber *scrubber, uint8_t *(*read_func)(uint32_t), uint32_t (*checksum_func)(uint32_t)) {
    scrubber->read_block = read_func;
    scrubber->get_checksum = checksum_func;
    scrubber->total_scrubbed = 0;
    scrubber->corrupted_count = 0;
    scrubber->error_count = 0;
}

struct scrub_result scrubber_scrub_block(struct disk_scrubber *scrubber, uint32_t block_id) {
    struct scrub_result result;
    result.block_id = block_id;

    uint8_t *data = scrubber->read_block(block_id);
    if (data == NULL) {
        result.status = SCRUB_STATUS_ERROR;
        scrubber->error_count++;
        snprintf(result.details, 64, "Read error");
        return result;
    }

    uint32_t expected = scrubber->get_checksum(block_id);
    uint32_t computed = compute_checksum(data, 12);

    scrubber->total_scrubbed++;

    if (computed == expected) {
        result.status = SCRUB_STATUS_OK;
        snprintf(result.details, 64, "OK");
    } else {
        result.status = SCRUB_STATUS_CORRUPTED;
        scrubber->corrupted_count++;
        snprintf(result.details, 64, "Checksum mismatch");
    }

    return result;
}

void scrubber_scrub_range(struct disk_scrubber *scrubber, uint32_t start, uint32_t end, struct scrub_result *results) {
    for (uint32_t i = start; i < end; i++) {
        results[i - start] = scrubber_scrub_block(scrubber, i);
    }
}

void scrubber_get_report(struct disk_scrubber *scrubber, uint32_t *total, uint32_t *corrupted, uint32_t *errors) {
    *total = scrubber->total_scrubbed;
    *corrupted = scrubber->corrupted_count;
    *errors = scrubber->error_count;
}
'''
    },
    'question_06': {
        'title': 'CRC-32 Implementation',
        'header': '''
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <string.h>

#define CRC32_POLYNOMIAL 0xEDB88320

struct crc32_context {
    uint32_t table[256];
};

void crc32_init(struct crc32_context *ctx);
uint32_t crc32_compute(struct crc32_context *ctx, const uint8_t *data, size_t len);
bool crc32_verify(struct crc32_context *ctx, const uint8_t *data, size_t len, uint32_t expected);
''',
        'test_harness': '''
int main() {
    int passed = 0;
    struct crc32_context ctx;

    crc32_init(&ctx);

    /* Test 1: Standard test vector "123456789" */
    uint8_t data1[] = "123456789";
    uint32_t crc1 = crc32_compute(&ctx, data1, 9);
    if (crc1 == 0xCBF43926) {
        printf("Test 1 (standard vector): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (standard vector): FAIL (got 0x%08X)\\n", crc1);
    }

    /* Test 2: Empty data */
    uint32_t crc2 = crc32_compute(&ctx, NULL, 0);
    if (crc2 == 0x00000000) {
        printf("Test 2 (empty): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (empty): FAIL\\n");
    }

    /* Test 3: Verify correct CRC */
    if (crc32_verify(&ctx, data1, 9, 0xCBF43926)) {
        printf("Test 3 (verify correct): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (verify correct): FAIL\\n");
    }

    /* Test 4: Verify incorrect CRC */
    if (!crc32_verify(&ctx, data1, 9, 0xDEADBEEF)) {
        printf("Test 4 (verify incorrect): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (verify incorrect): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}
''',
        'reference': '''
void crc32_init(struct crc32_context *ctx) {
    for (int i = 0; i < 256; i++) {
        uint32_t crc = i;
        for (int j = 0; j < 8; j++) {
            if (crc & 1)
                crc = (crc >> 1) ^ CRC32_POLYNOMIAL;
            else
                crc >>= 1;
        }
        ctx->table[i] = crc;
    }
}

uint32_t crc32_compute(struct crc32_context *ctx, const uint8_t *data, size_t len) {
    if (len == 0 || data == NULL) return 0;

    uint32_t crc = 0xFFFFFFFF;
    for (size_t i = 0; i < len; i++) {
        crc = (crc >> 8) ^ ctx->table[(crc ^ data[i]) & 0xFF];
    }
    return crc ^ 0xFFFFFFFF;
}

bool crc32_verify(struct crc32_context *ctx, const uint8_t *data, size_t len, uint32_t expected) {
    return crc32_compute(ctx, data, len) == expected;
}
'''
    },
    'question_07': {
        'title': 'Lost Write Detection',
        'header': '''
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <string.h>
#include <stdlib.h>

struct block_info {
    uint32_t checksum;
    uint32_t version;
};

struct lost_write_detector {
    uint8_t *data_blocks[1024];
    size_t block_sizes[1024];
    struct block_info parent_info[1024];
};

void lwd_init(struct lost_write_detector *det);
bool lwd_write_block(struct lost_write_detector *det, uint32_t block_id, const uint8_t *data, size_t len);
bool lwd_read_and_verify(struct lost_write_detector *det, uint32_t block_id, uint8_t **data, size_t *len);
void lwd_simulate_lost_write(struct lost_write_detector *det, uint32_t block_id);
bool lwd_detect_lost_write(struct lost_write_detector *det, uint32_t block_id);
''',
        'test_harness': '''
int main() {
    int passed = 0;
    struct lost_write_detector det;

    lwd_init(&det);

    /* Test 1: Write block */
    uint8_t data[] = "test data";
    if (lwd_write_block(&det, 10, data, 9)) {
        printf("Test 1 (write block): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (write block): FAIL\\n");
    }

    /* Test 2: Read and verify */
    uint8_t *read_data;
    size_t read_len;
    if (lwd_read_and_verify(&det, 10, &read_data, &read_len) && read_len == 9) {
        printf("Test 2 (read verify): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (read verify): FAIL\\n");
    }

    /* Test 3: Simulate and detect lost write */
    lwd_simulate_lost_write(&det, 10);
    if (lwd_detect_lost_write(&det, 10)) {
        printf("Test 3 (detect lost write): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (detect lost write): FAIL\\n");
    }

    /* Test 4: Verify detects the lost write */
    if (!lwd_read_and_verify(&det, 10, &read_data, &read_len)) {
        printf("Test 4 (verify detects lost): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (verify detects lost): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}
''',
        'reference': '''
static uint32_t compute_checksum(const uint8_t *data, size_t len) {
    uint32_t sum = 0;
    for (size_t i = 0; i < len; i++) {
        sum += data[i];
    }
    return sum;
}

void lwd_init(struct lost_write_detector *det) {
    memset(det->data_blocks, 0, sizeof(det->data_blocks));
    memset(det->block_sizes, 0, sizeof(det->block_sizes));
    memset(det->parent_info, 0, sizeof(det->parent_info));
}

bool lwd_write_block(struct lost_write_detector *det, uint32_t block_id, const uint8_t *data, size_t len) {
    if (block_id >= 1024) return false;

    if (det->data_blocks[block_id] != NULL) {
        free(det->data_blocks[block_id]);
    }

    det->data_blocks[block_id] = malloc(len);
    if (det->data_blocks[block_id] == NULL) return false;

    memcpy(det->data_blocks[block_id], data, len);
    det->block_sizes[block_id] = len;
    det->parent_info[block_id].checksum = compute_checksum(data, len);
    det->parent_info[block_id].version++;

    return true;
}

bool lwd_read_and_verify(struct lost_write_detector *det, uint32_t block_id, uint8_t **data, size_t *len) {
    if (block_id >= 1024 || det->data_blocks[block_id] == NULL) return false;

    *data = det->data_blocks[block_id];
    *len = det->block_sizes[block_id];

    uint32_t computed = compute_checksum(*data, *len);
    return computed == det->parent_info[block_id].checksum;
}

void lwd_simulate_lost_write(struct lost_write_detector *det, uint32_t block_id) {
    if (block_id >= 1024 || det->data_blocks[block_id] == NULL) return;
    det->parent_info[block_id].checksum ^= 0xDEADBEEF;
}

bool lwd_detect_lost_write(struct lost_write_detector *det, uint32_t block_id) {
    if (block_id >= 1024 || det->data_blocks[block_id] == NULL) return false;

    uint32_t computed = compute_checksum(det->data_blocks[block_id], det->block_sizes[block_id]);
    return computed != det->parent_info[block_id].checksum;
}
'''
    },
    'question_08': {
        'title': 'Addition-Based Checksum',
        'header': '''
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>

uint32_t addition_checksum(const uint8_t *data, size_t len, size_t word_size);
''',
        'test_harness': '''
int main() {
    int passed = 0;

    /* Test 1: All zeros */
    uint8_t data1[] = {0x00, 0x00, 0x00, 0x00};
    if (addition_checksum(data1, 4, 4) == 0) {
        printf("Test 1 (all zeros): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (all zeros): FAIL\\n");
    }

    /* Test 2: Simple addition (little-endian) */
    uint8_t data2[] = {0x01, 0x00, 0x00, 0x00, 0x02, 0x00, 0x00, 0x00};
    if (addition_checksum(data2, 8, 4) == 3) {
        printf("Test 2 (simple add): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (simple add): FAIL (got %u)\\n", addition_checksum(data2, 8, 4));
    }

    /* Test 3: Overflow wrapping */
    uint8_t data3[] = {0xFF, 0xFF, 0xFF, 0xFF, 0x01, 0x00, 0x00, 0x00};
    if (addition_checksum(data3, 8, 4) == 0) {
        printf("Test 3 (overflow): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (overflow): FAIL\\n");
    }

    printf("Score: %d/3\\n", passed);
    return passed == 3 ? 0 : 1;
}
''',
        'reference': '''
uint32_t addition_checksum(const uint8_t *data, size_t len, size_t word_size) {
    uint32_t sum = 0;
    size_t i = 0;

    while (i + word_size <= len) {
        uint32_t word = 0;
        for (size_t j = 0; j < word_size && j < 4; j++) {
            word |= ((uint32_t)data[i + j]) << (8 * j);
        }
        sum += word;
        i += word_size;
    }

    return sum;
}
'''
    },
    'question_09': {
        'title': '520-Byte Sector Formatter',
        'header': '''
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <string.h>

#define DATA_SIZE 512
#define METADATA_SIZE 8
#define SECTOR_SIZE 520

struct sector_520 {
    uint8_t data[DATA_SIZE];
    uint32_t checksum;
    uint16_t disk_id;
    uint16_t sector_num;
};

void format_sector(struct sector_520 *sector, const uint8_t *data, size_t len, uint16_t disk_id, uint16_t sector_num);
bool parse_sector(const uint8_t *raw, struct sector_520 *sector);
bool verify_sector(const struct sector_520 *sector, uint16_t expected_disk, uint16_t expected_sector, bool *checksum_ok, bool *location_ok);
''',
        'test_harness': '''
int main() {
    int passed = 0;
    struct sector_520 sector;
    uint8_t raw[SECTOR_SIZE];

    /* Test 1: Format sector */
    uint8_t data[] = "Hello";
    format_sector(&sector, data, 5, 1, 100);
    memcpy(raw, sector.data, DATA_SIZE);
    memcpy(raw + DATA_SIZE, &sector.checksum, 4);
    memcpy(raw + DATA_SIZE + 4, &sector.disk_id, 2);
    memcpy(raw + DATA_SIZE + 6, &sector.sector_num, 2);
    if (sector.disk_id == 1 && sector.sector_num == 100) {
        printf("Test 1 (format): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (format): FAIL\\n");
    }

    /* Test 2: Parse sector */
    struct sector_520 parsed;
    if (parse_sector(raw, &parsed) && parsed.disk_id == 1 && parsed.sector_num == 100) {
        printf("Test 2 (parse): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (parse): FAIL\\n");
    }

    /* Test 3: Verify correct location */
    bool cs_ok, loc_ok;
    if (verify_sector(&sector, 1, 100, &cs_ok, &loc_ok) && cs_ok && loc_ok) {
        printf("Test 3 (verify correct): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (verify correct): FAIL\\n");
    }

    /* Test 4: Detect misdirected write */
    verify_sector(&sector, 2, 100, &cs_ok, &loc_ok);
    if (!loc_ok) {
        printf("Test 4 (misdirected): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (misdirected): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}
''',
        'reference': '''
static uint32_t compute_sector_checksum(const uint8_t *data, size_t len) {
    uint32_t sum = 0;
    for (size_t i = 0; i < len; i++) {
        sum += data[i];
    }
    return sum;
}

void format_sector(struct sector_520 *sector, const uint8_t *data, size_t len, uint16_t disk_id, uint16_t sector_num) {
    memset(sector->data, 0, DATA_SIZE);
    if (len > DATA_SIZE) len = DATA_SIZE;
    memcpy(sector->data, data, len);
    sector->disk_id = disk_id;
    sector->sector_num = sector_num;
    sector->checksum = compute_sector_checksum(sector->data, DATA_SIZE);
}

bool parse_sector(const uint8_t *raw, struct sector_520 *sector) {
    memcpy(sector->data, raw, DATA_SIZE);
    memcpy(&sector->checksum, raw + DATA_SIZE, 4);
    memcpy(&sector->disk_id, raw + DATA_SIZE + 4, 2);
    memcpy(&sector->sector_num, raw + DATA_SIZE + 6, 2);
    return true;
}

bool verify_sector(const struct sector_520 *sector, uint16_t expected_disk, uint16_t expected_sector, bool *checksum_ok, bool *location_ok) {
    uint32_t computed = compute_sector_checksum(sector->data, DATA_SIZE);
    *checksum_ok = (computed == sector->checksum);
    *location_ok = (sector->disk_id == expected_disk && sector->sector_num == expected_sector);
    return *checksum_ok && *location_ok;
}
'''
    },
    'question_10': {
        'title': 'LSE Recovery with RAID',
        'header': '''
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <string.h>

#define BLOCK_SIZE 64
#define MAX_DISKS 8
#define MAX_STRIPES 16

struct raid_lse_recovery {
    uint8_t disks[MAX_DISKS][MAX_STRIPES * BLOCK_SIZE];
    bool lse_map[MAX_DISKS][MAX_STRIPES];
    int num_disks;
};

void raid_init(struct raid_lse_recovery *raid, int num_disks);
bool raid_write_stripe(struct raid_lse_recovery *raid, int stripe_num, uint8_t data_blocks[][BLOCK_SIZE], int num_data_blocks);
bool raid_read_block(struct raid_lse_recovery *raid, int disk, int stripe, uint8_t *buffer);
void raid_inject_lse(struct raid_lse_recovery *raid, int disk, int stripe);
bool raid_recover_from_lse(struct raid_lse_recovery *raid, int failed_disk, int stripe, uint8_t *buffer);
''',
        'test_harness': '''
int main() {
    int passed = 0;
    struct raid_lse_recovery raid;
    uint8_t buffer[BLOCK_SIZE];

    /* Test 1: Write stripe */
    raid_init(&raid, 4);
    uint8_t data[3][BLOCK_SIZE];
    memset(data[0], 'A', BLOCK_SIZE);
    memset(data[1], 'B', BLOCK_SIZE);
    memset(data[2], 'C', BLOCK_SIZE);
    if (raid_write_stripe(&raid, 0, data, 3)) {
        printf("Test 1 (write stripe): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (write stripe): FAIL\\n");
    }

    /* Test 2: Read normal */
    if (raid_read_block(&raid, 0, 0, buffer) && buffer[0] == 'A') {
        printf("Test 2 (normal read): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (normal read): FAIL\\n");
    }

    /* Test 3: LSE causes read failure */
    raid_inject_lse(&raid, 0, 0);
    if (!raid_read_block(&raid, 0, 0, buffer)) {
        printf("Test 3 (LSE detected): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (LSE detected): FAIL\\n");
    }

    /* Test 4: Recover using parity */
    if (raid_recover_from_lse(&raid, 0, 0, buffer) && buffer[0] == 'A') {
        printf("Test 4 (recovery): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (recovery): FAIL\\n");
    }

    printf("Score: %d/4\\n", passed);
    return passed == 4 ? 0 : 1;
}
''',
        'reference': '''
void raid_init(struct raid_lse_recovery *raid, int num_disks) {
    raid->num_disks = num_disks;
    memset(raid->disks, 0, sizeof(raid->disks));
    memset(raid->lse_map, 0, sizeof(raid->lse_map));
}

bool raid_write_stripe(struct raid_lse_recovery *raid, int stripe_num, uint8_t data_blocks[][BLOCK_SIZE], int num_data_blocks) {
    if (stripe_num >= MAX_STRIPES || num_data_blocks >= raid->num_disks) return false;

    size_t offset = stripe_num * BLOCK_SIZE;

    for (int i = 0; i < num_data_blocks; i++) {
        memcpy(&raid->disks[i][offset], data_blocks[i], BLOCK_SIZE);
    }

    int parity_disk = raid->num_disks - 1;
    memset(&raid->disks[parity_disk][offset], 0, BLOCK_SIZE);
    for (int i = 0; i < num_data_blocks; i++) {
        for (int j = 0; j < BLOCK_SIZE; j++) {
            raid->disks[parity_disk][offset + j] ^= data_blocks[i][j];
        }
    }

    return true;
}

bool raid_read_block(struct raid_lse_recovery *raid, int disk, int stripe, uint8_t *buffer) {
    if (disk >= raid->num_disks || stripe >= MAX_STRIPES) return false;
    if (raid->lse_map[disk][stripe]) return false;

    memcpy(buffer, &raid->disks[disk][stripe * BLOCK_SIZE], BLOCK_SIZE);
    return true;
}

void raid_inject_lse(struct raid_lse_recovery *raid, int disk, int stripe) {
    if (disk < raid->num_disks && stripe < MAX_STRIPES) {
        raid->lse_map[disk][stripe] = true;
    }
}

bool raid_recover_from_lse(struct raid_lse_recovery *raid, int failed_disk, int stripe, uint8_t *buffer) {
    if (failed_disk >= raid->num_disks || stripe >= MAX_STRIPES) return false;

    size_t offset = stripe * BLOCK_SIZE;
    memset(buffer, 0, BLOCK_SIZE);

    for (int disk = 0; disk < raid->num_disks; disk++) {
        if (disk != failed_disk && !raid->lse_map[disk][stripe]) {
            for (int j = 0; j < BLOCK_SIZE; j++) {
                buffer[j] ^= raid->disks[disk][offset + j];
            }
        }
    }

    return true;
}
'''
    },
    'question_11': {
        'title': 'Incremental Checksum Update',
        'header': '''
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <string.h>

struct incremental_checksum {
    size_t block_size;
};

void inc_cs_init(struct incremental_checksum *ics, size_t block_size);
uint32_t inc_cs_compute_full(struct incremental_checksum *ics, const uint8_t *data, size_t len);
uint32_t inc_cs_compute_incremental(struct incremental_checksum *ics, uint32_t old_checksum, const uint8_t *old_data, size_t old_len, const uint8_t *new_data, size_t new_len, size_t offset);
bool inc_cs_verify_incremental(struct incremental_checksum *ics, const uint8_t *full_data, size_t full_len, uint32_t checksum);
''',
        'test_harness': '''
int main() {
    int passed = 0;
    struct incremental_checksum ics;

    inc_cs_init(&ics, 256);

    /* Create test block */
    uint8_t block[256];
    memset(block, 'A', 256);
    uint32_t full_cs = inc_cs_compute_full(&ics, block, 256);

    /* Modify part of block */
    uint8_t old_part[10];
    memcpy(old_part, &block[10], 10);
    uint8_t new_part[10];
    memset(new_part, 'B', 10);
    memcpy(&block[10], new_part, 10);

    /* Test 1: Incremental update */
    uint32_t inc_cs = inc_cs_compute_incremental(&ics, full_cs, old_part, 10,
                                                  new_part, 10, 10);
    uint32_t new_full_cs = inc_cs_compute_full(&ics, block, 256);
    if (inc_cs == new_full_cs) {
        printf("Test 1 (incremental update): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (incremental update): FAIL\\n");
    }

    /* Test 2: Verify function */
    if (inc_cs_verify_incremental(&ics, block, 256, new_full_cs)) {
        printf("Test 2 (verify): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (verify): FAIL\\n");
    }

    printf("Score: %d/2\\n", passed);
    return passed == 2 ? 0 : 1;
}
''',
        'reference': '''
void inc_cs_init(struct incremental_checksum *ics, size_t block_size) {
    ics->block_size = block_size;
}

uint32_t inc_cs_compute_full(struct incremental_checksum *ics, const uint8_t *data, size_t len) {
    uint32_t sum = 0;
    for (size_t i = 0; i < len; i++) {
        sum += data[i];
    }
    return sum;
}

uint32_t inc_cs_compute_incremental(struct incremental_checksum *ics, uint32_t old_checksum, const uint8_t *old_data, size_t old_len, const uint8_t *new_data, size_t new_len, size_t offset) {
    uint32_t old_sum = 0;
    for (size_t i = 0; i < old_len; i++) {
        old_sum += old_data[i];
    }

    uint32_t new_sum = 0;
    for (size_t i = 0; i < new_len; i++) {
        new_sum += new_data[i];
    }

    return old_checksum - old_sum + new_sum;
}

bool inc_cs_verify_incremental(struct incremental_checksum *ics, const uint8_t *full_data, size_t full_len, uint32_t checksum) {
    return inc_cs_compute_full(ics, full_data, full_len) == checksum;
}
'''
    },
    'question_12': {
        'title': 'Read-After-Write Verification',
        'header': '''
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <string.h>

#define STATUS_OK          0
#define STATUS_LOST_WRITE  1
#define STATUS_FAILED      2

static uint8_t storage_data[1024][64];
static size_t storage_lens[1024];
static uint32_t lost_write_block = 5;

struct storage {
    bool (*write)(uint32_t block_id, const uint8_t *data, size_t len);
    bool (*read)(uint32_t block_id, uint8_t *buffer, size_t *len);
};

struct raw_verifier {
    struct storage *storage;
    uint32_t writes;
    uint32_t verified;
    uint32_t lost;
};

bool mock_write(uint32_t block_id, const uint8_t *data, size_t len) {
    if (block_id != lost_write_block) {
        memcpy(storage_data[block_id], data, len);
        storage_lens[block_id] = len;
    }
    return true;
}

bool mock_read(uint32_t block_id, uint8_t *buffer, size_t *len) {
    *len = storage_lens[block_id];
    memcpy(buffer, storage_data[block_id], *len);
    return true;
}

struct storage mock_storage = { mock_write, mock_read };

void verifier_init(struct raw_verifier *v, struct storage *s);
int verifier_verified_write(struct raw_verifier *v, uint32_t block_id, const uint8_t *data, size_t len);
void verifier_get_stats(struct raw_verifier *v, uint32_t *writes, uint32_t *verified, uint32_t *lost);
''',
        'test_harness': '''
int main() {
    int passed = 0;
    struct raw_verifier v;

    verifier_init(&v, &mock_storage);

    /* Test 1: Normal write succeeds */
    uint8_t data1[] = "test data";
    if (verifier_verified_write(&v, 1, data1, 9) == STATUS_OK) {
        printf("Test 1 (normal write): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (normal write): FAIL\\n");
    }

    /* Test 2: Lost write detected */
    if (verifier_verified_write(&v, 5, data1, 9) == STATUS_LOST_WRITE) {
        printf("Test 2 (lost write): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (lost write): FAIL\\n");
    }

    /* Test 3: Stats reflect lost write */
    uint32_t writes, verified, lost;
    verifier_get_stats(&v, &writes, &verified, &lost);
    if (lost >= 1) {
        printf("Test 3 (stats): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (stats): FAIL\\n");
    }

    printf("Score: %d/3\\n", passed);
    return passed == 3 ? 0 : 1;
}
''',
        'reference': '''
void verifier_init(struct raw_verifier *v, struct storage *s) {
    v->storage = s;
    v->writes = 0;
    v->verified = 0;
    v->lost = 0;
}

int verifier_verified_write(struct raw_verifier *v, uint32_t block_id, const uint8_t *data, size_t len) {
    v->writes++;

    if (!v->storage->write(block_id, data, len)) {
        return STATUS_FAILED;
    }

    uint8_t buffer[64];
    size_t read_len;
    if (!v->storage->read(block_id, buffer, &read_len)) {
        return STATUS_FAILED;
    }

    if (read_len != len || memcmp(buffer, data, len) != 0) {
        v->lost++;
        return STATUS_LOST_WRITE;
    }

    v->verified++;
    return STATUS_OK;
}

void verifier_get_stats(struct raw_verifier *v, uint32_t *writes, uint32_t *verified, uint32_t *lost) {
    *writes = v->writes;
    *verified = v->verified;
    *lost = v->lost;
}
'''
    }
}

def generate_evaluation_script(question_config):
    """Generate evaluation.py content for a question."""
    title = question_config['title']
    header = question_config['header']
    test_harness = question_config['test_harness'].replace('\\n', '\\\\n')
    reference = question_config['reference']

    return f'''#!/usr/bin/env python3
"""
Evaluation script for: {title}
Compiles and runs the student's C code with the test harness.
"""

import subprocess
import tempfile
import os
import re

HEADER_CODE = """{header}"""

TEST_HARNESS = """{test_harness}"""

def extract_c_code(response: str) -> str:
    """Extract C code from markdown code blocks or raw text."""
    pattern = r'```c\\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\\n'.join(matches)

    pattern = r'```\\s*(.*?)```'
    matches = re.findall(pattern, response, re.DOTALL)
    if matches:
        return '\\n'.join(matches)

    return response

def evaluate(response: str) -> dict:
    """Evaluate the student's C code implementation."""
    student_code = extract_c_code(response)

    full_code = HEADER_CODE + '\\n' + student_code + '\\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        src_file = os.path.join(tmpdir, 'solution.c')
        exe_file = os.path.join(tmpdir, 'solution')

        with open(src_file, 'w') as f:
            f.write(full_code)

        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm'],
            capture_output=True,
            text=True,
            timeout=30
        )

        if compile_result.returncode != 0:
            return {{
                "score": 0.0,
                "compiled": False,
                "error": compile_result.stderr
            }}

        try:
            run_result = subprocess.run(
                [exe_file],
                capture_output=True,
                text=True,
                timeout=30
            )
            output = run_result.stdout

            score_match = re.search(r'Score:\\s*(\\d+)/(\\d+)', output)
            if score_match:
                passed = int(score_match.group(1))
                total = int(score_match.group(2))
                return {{
                    "score": passed / total,
                    "passed": passed,
                    "total": total,
                    "compiled": True,
                    "output": output
                }}
            else:
                return {{
                    "score": 0.0,
                    "compiled": True,
                    "error": "Could not parse score from output",
                    "output": output
                }}
        except subprocess.TimeoutExpired:
            return {{
                "score": 0.0,
                "compiled": True,
                "error": "Execution timed out"
            }}
        except Exception as e:
            return {{
                "score": 0.0,
                "compiled": True,
                "error": str(e)
            }}


if __name__ == "__main__":
    test_code = """{reference}"""
    result = evaluate(test_code)
    print(f"Test result: {{result}}")
'''

def generate_ref_answer(question_config):
    """Generate ref_answer.py content for a question."""
    title = question_config['title']
    reference = question_config['reference']

    return f'''#!/usr/bin/env python3
"""
Reference answer for: {title}
"""

REFERENCE_IMPLEMENTATION = """{reference}"""

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION


if __name__ == "__main__":
    print(get_reference_answer())
'''


def main():
    for question_id, config in QUESTIONS.items():
        question_dir = os.path.join(BASE_DIR, question_id)

        # Create output_structure.py
        output_path = os.path.join(question_dir, 'output_structure.py')
        with open(output_path, 'w') as f:
            f.write(OUTPUT_STRUCTURE)
        print(f"Created {output_path}")

        # Create evaluation.py
        eval_path = os.path.join(question_dir, 'evaluation', 'evaluation.py')
        with open(eval_path, 'w') as f:
            f.write(generate_evaluation_script(config))
        print(f"Created {eval_path}")

        # Create ref_answer.py
        ref_path = os.path.join(question_dir, 'ref_answer', 'ref_answer.py')
        with open(ref_path, 'w') as f:
            f.write(generate_ref_answer(config))
        print(f"Created {ref_path}")

        print(f"Completed {question_id}")
        print()

if __name__ == '__main__':
    main()
