#!/usr/bin/env python3
"""
Script to fix all data_integrity questions by converting Python to C.
"""

import os

BASE_DIR = '/home/daixuan2/Storage-System-Design-Benchmark/synthetic_task_generation/generated_questions/claude-code-round0/data_integrity'

# Basic Implementation Questions
basic_impl_questions = {
    'question_01.txt': '''# Basic Implementation Question 1: XOR Checksum
**Type:** UNIT_TEST
**Difficulty:** Easy
**Topics:** Checksums, XOR
**Language:** C

**Task:**
Implement an XOR-based checksum function that computes a checksum over a data block.

**Required Implementation:**
```c
#include <stdint.h>
#include <stddef.h>

uint32_t xor_checksum(const uint8_t *data, size_t len, size_t chunk_size);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>

__STUDENT_CODE__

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
```

**Scoring:**
- Each test case: 25%
- Pass threshold: 4/4 (100%)
''',

    'question_02.txt': '''# Basic Implementation Question 2: Fletcher-16 Checksum
**Type:** UNIT_TEST
**Difficulty:** Medium
**Topics:** Checksums, Fletcher
**Language:** C

**Task:**
Implement the Fletcher-16 checksum algorithm.

**Required Implementation:**
```c
#include <stdint.h>
#include <stddef.h>

/*
 * Compute Fletcher-16 checksum.
 * Algorithm:
 * - sum1 = (sum1 + byte) mod 255
 * - sum2 = (sum2 + sum1) mod 255
 * - Return (sum2 << 8) | sum1
 */
uint16_t fletcher16(const uint8_t *data, size_t len);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>

__STUDENT_CODE__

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
```

**Scoring:**
- Each test case: 25%
- Pass threshold: 4/4 (100%)
''',

    'question_03.txt': '''# Basic Implementation Question 3: Block Integrity Checker
**Type:** UNIT_TEST
**Difficulty:** Medium
**Topics:** Data Integrity, Checksums
**Language:** C

**Task:**
Implement a block integrity checker that stores and verifies checksums.

**Required Implementation:**
```c
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>

typedef uint32_t (*checksum_func_t)(const uint8_t *data, size_t len);

struct block_integrity_checker {
    checksum_func_t checksum_func;
};

/* Initialize checker with a checksum function */
void checker_init(struct block_integrity_checker *checker, checksum_func_t func);

/* Store a block and return its checksum */
uint32_t checker_store_block(struct block_integrity_checker *checker,
                             const uint8_t *data, size_t len);

/* Verify a block against a stored checksum */
bool checker_verify_block(struct block_integrity_checker *checker,
                          const uint8_t *data, size_t len, uint32_t stored_checksum);

/* Detect corruption and return computed checksum */
uint32_t checker_detect_corruption(struct block_integrity_checker *checker,
                                   const uint8_t *data, size_t len,
                                   uint32_t stored_checksum, bool *is_valid);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <string.h>

typedef uint32_t (*checksum_func_t)(const uint8_t *data, size_t len);

struct block_integrity_checker {
    checksum_func_t checksum_func;
};

uint32_t simple_checksum(const uint8_t *data, size_t len) {
    uint32_t sum = 0;
    for (size_t i = 0; i < len; i++) {
        sum += data[i];
    }
    return sum;
}

__STUDENT_CODE__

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
```

**Scoring:**
- Each test case: 25%
- Pass threshold: 4/4 (100%)
''',

    'question_04.txt': '''# Basic Implementation Question 4: Physical ID Storage
**Type:** UNIT_TEST
**Difficulty:** Medium
**Topics:** Misdirected Writes, Physical ID
**Language:** C

**Task:**
Implement a block with physical ID for misdirected write detection.

**Required Implementation:**
```c
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>

#define BLOCK_HEADER_SIZE 12

struct physical_block {
    uint32_t disk_id;
    uint32_t sector;
    uint32_t checksum;
    uint8_t data[4096 - BLOCK_HEADER_SIZE];
    size_t data_len;
};

/* Initialize a physical block */
void physical_block_init(struct physical_block *block, uint32_t disk_id,
                         uint32_t sector, const uint8_t *data, size_t len);

/* Serialize block to raw bytes (returns total size) */
size_t physical_block_serialize(const struct physical_block *block, uint8_t *buffer);

/* Deserialize raw bytes to block */
bool physical_block_deserialize(struct physical_block *block, const uint8_t *buffer, size_t len);

/* Verify block is at expected location */
bool physical_block_verify_location(const struct physical_block *block,
                                    uint32_t expected_disk, uint32_t expected_sector);

/* Verify block checksum */
bool physical_block_verify_checksum(const struct physical_block *block);
```

**Test Harness:**
```c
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

__STUDENT_CODE__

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
```

**Scoring:**
- Each test case: 25%
- Pass threshold: 4/4 (100%)
''',

    'question_05.txt': '''# Basic Implementation Question 5: Disk Scrubber
**Type:** UNIT_TEST
**Difficulty:** Hard
**Topics:** Disk Scrubbing, Data Integrity
**Language:** C

**Task:**
Implement a disk scrubber that periodically verifies all blocks.

**Required Implementation:**
```c
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>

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

/* Initialize scrubber */
void scrubber_init(struct disk_scrubber *scrubber,
                   uint8_t *(*read_func)(uint32_t),
                   uint32_t (*checksum_func)(uint32_t));

/* Scrub a single block */
struct scrub_result scrubber_scrub_block(struct disk_scrubber *scrubber, uint32_t block_id);

/* Scrub a range of blocks */
void scrubber_scrub_range(struct disk_scrubber *scrubber,
                          uint32_t start, uint32_t end,
                          struct scrub_result *results);

/* Get corruption report */
void scrubber_get_report(struct disk_scrubber *scrubber,
                         uint32_t *total, uint32_t *corrupted, uint32_t *errors);
```

**Test Harness:**
```c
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
    /* Return checksum for original data */
    if (block_id == 0) { uint32_t s=0; for(int i=0;i<12;i++) s+=block0[i]; return s; }
    if (block_id == 1) { uint32_t s=0; uint8_t orig[]="good block 1"; for(int i=0;i<12;i++) s+=orig[i]; return s; }
    if (block_id == 2) { uint32_t s=0; for(int i=0;i<12;i++) s+=block2[i]; return s; }
    return 0;
}

__STUDENT_CODE__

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
```

**Scoring:**
- Each test case: 25%
- Pass threshold: 4/4 (100%)
''',

    'question_06.txt': '''# Basic Implementation Question 6: CRC-32 Implementation
**Type:** UNIT_TEST
**Difficulty:** Hard
**Topics:** CRC, Checksums
**Language:** C

**Task:**
Implement CRC-32 checksum using a lookup table approach.

**Required Implementation:**
```c
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>

#define CRC32_POLYNOMIAL 0xEDB88320

struct crc32_context {
    uint32_t table[256];
};

/* Initialize CRC-32 context and build lookup table */
void crc32_init(struct crc32_context *ctx);

/* Compute CRC-32 of data */
uint32_t crc32_compute(struct crc32_context *ctx, const uint8_t *data, size_t len);

/* Verify data against expected CRC */
bool crc32_verify(struct crc32_context *ctx, const uint8_t *data, size_t len, uint32_t expected);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <string.h>

#define CRC32_POLYNOMIAL 0xEDB88320

struct crc32_context {
    uint32_t table[256];
};

__STUDENT_CODE__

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
```

**Scoring:**
- Each test case: 25%
- Pass threshold: 4/4 (100%)
''',

    'question_07.txt': '''# Basic Implementation Question 7: Lost Write Detection with Parent Checksums
**Type:** UNIT_TEST
**Difficulty:** Hard
**Topics:** Lost Writes, ZFS-style Checksums
**Language:** C

**Task:**
Implement ZFS-style lost write detection where parent blocks store checksums of child blocks.

**Required Implementation:**
```c
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>

struct block_info {
    uint32_t checksum;
    uint32_t version;
};

struct lost_write_detector {
    uint8_t *data_blocks[1024];
    size_t block_sizes[1024];
    struct block_info parent_info[1024];
};

/* Initialize detector */
void lwd_init(struct lost_write_detector *det);

/* Write a block and update parent checksum */
bool lwd_write_block(struct lost_write_detector *det, uint32_t block_id,
                     const uint8_t *data, size_t len);

/* Read and verify against parent checksum */
bool lwd_read_and_verify(struct lost_write_detector *det, uint32_t block_id,
                         uint8_t **data, size_t *len);

/* Simulate a lost write */
void lwd_simulate_lost_write(struct lost_write_detector *det, uint32_t block_id);

/* Detect if block has lost write */
bool lwd_detect_lost_write(struct lost_write_detector *det, uint32_t block_id);
```

**Test Harness:**
```c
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

__STUDENT_CODE__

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
```

**Scoring:**
- Each test case: 25%
- Pass threshold: 4/4 (100%)
''',

    'question_08.txt': '''# Basic Implementation Question 8: Addition-Based Checksum
**Type:** UNIT_TEST
**Difficulty:** Easy
**Topics:** Checksums
**Language:** C

**Task:**
Implement an addition-based checksum using 2's complement addition.

**Required Implementation:**
```c
#include <stdint.h>
#include <stddef.h>

/*
 * Compute checksum by summing words with overflow ignored.
 * word_size: Size of each word in bytes (default 4)
 * Returns checksum masked to word_size bytes
 */
uint32_t addition_checksum(const uint8_t *data, size_t len, size_t word_size);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>

__STUDENT_CODE__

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
```

**Scoring:**
- Each test case: 33%
- Pass threshold: 3/3 (100%)
''',

    'question_09.txt': '''# Basic Implementation Question 9: 520-Byte Sector Formatter
**Type:** UNIT_TEST
**Difficulty:** Medium
**Topics:** Checksums, Sector Format
**Language:** C

**Task:**
Implement a formatter for 520-byte sectors (512 data + 8 checksum/metadata).

**Required Implementation:**
```c
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>

#define DATA_SIZE 512
#define METADATA_SIZE 8
#define SECTOR_SIZE 520

struct sector_520 {
    uint8_t data[DATA_SIZE];
    uint32_t checksum;
    uint16_t disk_id;
    uint16_t sector_num;
};

/* Format a 520-byte sector */
void format_sector(struct sector_520 *sector, const uint8_t *data, size_t len,
                   uint16_t disk_id, uint16_t sector_num);

/* Parse a 520-byte sector */
bool parse_sector(const uint8_t *raw, struct sector_520 *sector);

/* Verify sector integrity and location */
bool verify_sector(const struct sector_520 *sector,
                   uint16_t expected_disk, uint16_t expected_sector,
                   bool *checksum_ok, bool *location_ok);
```

**Test Harness:**
```c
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

__STUDENT_CODE__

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
```

**Scoring:**
- Each test case: 25%
- Pass threshold: 4/4 (100%)
''',

    'question_10.txt': '''# Basic Implementation Question 10: LSE Recovery with RAID
**Type:** UNIT_TEST
**Difficulty:** Hard
**Topics:** LSE, RAID, Recovery
**Language:** C

**Task:**
Implement LSE (Latent Sector Error) recovery for a RAID-5 like system.

**Required Implementation:**
```c
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>

#define BLOCK_SIZE 64
#define MAX_DISKS 8
#define MAX_STRIPES 16

struct raid_lse_recovery {
    uint8_t disks[MAX_DISKS][MAX_STRIPES * BLOCK_SIZE];
    bool lse_map[MAX_DISKS][MAX_STRIPES];
    int num_disks;
};

/* Initialize RAID (last disk is parity) */
void raid_init(struct raid_lse_recovery *raid, int num_disks);

/* Write data blocks and compute parity for a stripe */
bool raid_write_stripe(struct raid_lse_recovery *raid, int stripe_num,
                       uint8_t data_blocks[][BLOCK_SIZE], int num_data_blocks);

/* Read block (returns false if LSE) */
bool raid_read_block(struct raid_lse_recovery *raid, int disk, int stripe,
                     uint8_t *buffer);

/* Inject LSE at location */
void raid_inject_lse(struct raid_lse_recovery *raid, int disk, int stripe);

/* Recover from LSE using parity */
bool raid_recover_from_lse(struct raid_lse_recovery *raid, int failed_disk,
                           int stripe, uint8_t *buffer);
```

**Test Harness:**
```c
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

__STUDENT_CODE__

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
```

**Scoring:**
- Each test case: 25%
- Pass threshold: 4/4 (100%)
''',

    'question_11.txt': '''# Basic Implementation Question 11: Incremental Checksum Update
**Type:** UNIT_TEST
**Difficulty:** Medium
**Topics:** Checksums, Performance
**Language:** C

**Task:**
Implement incremental checksum update for partial block modifications.

**Required Implementation:**
```c
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>

struct incremental_checksum {
    size_t block_size;
};

/* Initialize */
void inc_cs_init(struct incremental_checksum *ics, size_t block_size);

/* Compute full checksum */
uint32_t inc_cs_compute_full(struct incremental_checksum *ics,
                             const uint8_t *data, size_t len);

/* Update checksum incrementally */
uint32_t inc_cs_compute_incremental(struct incremental_checksum *ics,
                                    uint32_t old_checksum,
                                    const uint8_t *old_data, size_t old_len,
                                    const uint8_t *new_data, size_t new_len,
                                    size_t offset);

/* Verify incremental matches full recompute */
bool inc_cs_verify_incremental(struct incremental_checksum *ics,
                               const uint8_t *full_data, size_t full_len,
                               uint32_t checksum);
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <string.h>

struct incremental_checksum {
    size_t block_size;
};

__STUDENT_CODE__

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
```

**Scoring:**
- Each test case: 50%
- Pass threshold: 2/2 (100%)
''',

    'question_12.txt': '''# Basic Implementation Question 12: Read-After-Write Verification
**Type:** UNIT_TEST
**Difficulty:** Medium
**Topics:** Lost Writes, Verification
**Language:** C

**Task:**
Implement read-after-write verification to detect lost writes.

**Required Implementation:**
```c
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>

#define STATUS_OK          0
#define STATUS_LOST_WRITE  1
#define STATUS_FAILED      2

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

/* Initialize verifier */
void verifier_init(struct raw_verifier *v, struct storage *s);

/* Write with verification */
int verifier_verified_write(struct raw_verifier *v, uint32_t block_id,
                            const uint8_t *data, size_t len);

/* Get statistics */
void verifier_get_stats(struct raw_verifier *v,
                        uint32_t *writes, uint32_t *verified, uint32_t *lost);
```

**Test Harness:**
```c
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
    return true;  /* Reports success even for lost writes */
}

bool mock_read(uint32_t block_id, uint8_t *buffer, size_t *len) {
    *len = storage_lens[block_id];
    memcpy(buffer, storage_data[block_id], *len);
    return true;
}

struct storage mock_storage = { mock_write, mock_read };

__STUDENT_CODE__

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
```

**Scoring:**
- Each test case: 33%
- Pass threshold: 3/3 (100%)
''',
}

def write_file(filepath, content):
    with open(filepath, 'w') as f:
        f.write(content)
    print(f"Written {filepath}")

# Debugging Questions
debugging_questions = {
    'question_01.txt': '''# Debugging Question 1: Checksum Mismatch False Positive
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** Checksums, Endianness
**Language:** C

**Context:**
The system reports false checksum mismatches when reading data written by a different machine.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stddef.h>
  3  #include <stdbool.h>
  4
  5  uint32_t compute_checksum(const void *data, size_t len) {
  6      const uint32_t *words = (const uint32_t*)data;
  7      uint32_t cs = 0;
  8      for (size_t i = 0; i < len / 4; i++) {
  9          cs ^= words[i];
 10      }
 11      return cs;
 12  }
 13
 14  bool verify_block(const void *data, size_t len, uint32_t stored_cs) {
 15      uint32_t computed = compute_checksum(data, len);
 16      return computed == stored_cs;  /* BUG: Works on same machine, fails across different architectures */
 17  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Line 16 (endianness mismatch when comparing stored checksum)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
#include <arpa/inet.h>  /* For htonl/ntohl */

bool verify_block(const void *data, size_t len, uint32_t stored_cs) {
    uint32_t computed = compute_checksum(data, len);
    /* Convert stored checksum from network byte order to host order */
    uint32_t expected = ntohl(stored_cs);
    return computed == expected;
}
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <string.h>
#include <arpa/inet.h>

__STUDENT_CODE__

int main() {
    int passed = 0;

    /* Test 1: Same machine verification */
    uint8_t data1[] = {0x12, 0x34, 0x56, 0x78};
    uint32_t cs1 = compute_checksum(data1, 4);
    uint32_t stored1 = htonl(cs1);  /* Store in network byte order */
    if (verify_block(data1, 4, stored1)) {
        printf("Test 1 (same machine): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (same machine): FAIL\\n");
    }

    /* Test 2: Different data should fail */
    uint8_t data2[] = {0xFF, 0xFF, 0xFF, 0xFF};
    if (!verify_block(data2, 4, stored1)) {
        printf("Test 2 (different data): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (different data): FAIL\\n");
    }

    /* Test 3: Cross-architecture simulation */
    uint32_t cs3 = compute_checksum(data1, 4);
    uint32_t stored3 = htonl(cs3);
    if (verify_block(data1, 4, stored3)) {
        printf("Test 3 (cross-arch): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (cross-arch): FAIL\\n");
    }

    printf("Score: %d/3\\n", passed);
    return passed == 3 ? 0 : 1;
}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
''',

    'question_02.txt': '''# Debugging Question 2: Silent Corruption Not Detected
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Hard
**Topics:** Misdirected Writes, Physical ID
**Language:** C

**Context:**
The system fails to detect some corruptions. What type of corruption will NOT be detected?

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stddef.h>
  3  #include <stdbool.h>
  4
  5  typedef struct {
  6      uint32_t checksum;
  7      char data[4096];
  8  } Block;
  9
 10  uint32_t crc32(const void *data, size_t len);
 11
 12  bool verify_block(Block *block, int expected_block_num) {
 13      /* Only verify checksum, not physical location */
 14      uint32_t computed = crc32(block->data, 4096);
 15      return computed == block->checksum;  /* BUG: Missing physical ID check */
 16  }
 17
 18  void read_and_verify(int block_num) {
 19      Block *block = disk_read(block_num);
 20      if (!verify_block(block, block_num)) {
 21          printf("Corruption detected!\\n");
 22      }
 23  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Line 15 (missing physical block ID verification - allows misdirected writes)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
typedef struct {
    uint32_t checksum;
    uint32_t block_num;  /* Physical location ID */
    char data[4088];     /* Adjusted size */
} Block;

bool verify_block(Block *block, int expected_block_num) {
    /* Verify physical location first */
    if (block->block_num != (uint32_t)expected_block_num) {
        return false;  /* Misdirected write detected */
    }
    /* Then verify checksum */
    uint32_t computed = crc32(block->data, 4088);
    return computed == block->checksum;
}
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <string.h>

typedef struct {
    uint32_t checksum;
    uint32_t block_num;
    char data[4088];
} Block;

uint32_t crc32(const void *data, size_t len) {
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

__STUDENT_CODE__

int main() {
    int passed = 0;

    /* Test 1: Valid block at correct location */
    Block block1;
    memset(block1.data, 'A', 4088);
    block1.block_num = 100;
    block1.checksum = crc32(block1.data, 4088);
    if (verify_block(&block1, 100)) {
        printf("Test 1 (valid block): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (valid block): FAIL\\n");
    }

    /* Test 2: Misdirected write detected */
    if (!verify_block(&block1, 200)) {
        printf("Test 2 (misdirected write): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (misdirected write): FAIL\\n");
    }

    /* Test 3: Corrupted data detected */
    block1.data[0] = 'B';
    if (!verify_block(&block1, 100)) {
        printf("Test 3 (corrupted data): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (corrupted data): FAIL\\n");
    }

    printf("Score: %d/3\\n", passed);
    return passed == 3 ? 0 : 1;
}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
''',

    'question_03.txt': '''# Debugging Question 3: CRC Table Bug
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Hard
**Topics:** CRC, Lookup Table
**Language:** C

**Context:**
What bug causes inconsistent CRC values across different runs?

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stddef.h>
  3
  4  static uint32_t crc_table[256];
  5
  6  void init_crc_table() {
  7      for (int i = 0; i < 256; i++) {
  8          uint32_t crc = i;
  9          for (int j = 0; j < 8; j++) {
 10              if (crc & 1)
 11                  crc = (crc >> 1) ^ 0xEDB88320;
 12              else
 13                  crc >>= 1;
 14          }
 15          crc_table[i] = crc;
 16      }
 17  }
 18
 19  uint32_t compute_crc(const uint8_t *data, size_t len) {
 20      /* BUG: init_crc_table() might not have been called! */
 21      uint32_t crc = 0xFFFFFFFF;
 22      for (size_t i = 0; i < len; i++) {
 23          crc = (crc >> 8) ^ crc_table[(crc ^ data[i]) & 0xFF];
 24      }
 25      return crc ^ 0xFFFFFFFF;
 26  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Line 19-20 (CRC table not guaranteed to be initialized before use)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
#include <pthread.h>
#include <stdbool.h>

static pthread_once_t init_once = PTHREAD_ONCE_INIT;
static bool table_initialized = false;

uint32_t compute_crc(const uint8_t *data, size_t len) {
    pthread_once(&init_once, init_crc_table);

    uint32_t crc = 0xFFFFFFFF;
    for (size_t i = 0; i < len; i++) {
        crc = (crc >> 8) ^ crc_table[(crc ^ data[i]) & 0xFF];
    }
    return crc ^ 0xFFFFFFFF;
}
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <string.h>

static uint32_t crc_table[256];
static bool table_initialized = false;

__STUDENT_CODE__

int main() {
    int passed = 0;

    /* Test 1: Standard CRC test vector */
    uint8_t data1[] = "123456789";
    uint32_t crc1 = compute_crc(data1, 9);
    if (crc1 == 0xCBF43926) {
        printf("Test 1 (standard vector): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (standard vector): FAIL (got 0x%08X)\\n", crc1);
    }

    /* Test 2: Consistent results on multiple calls */
    uint32_t crc2 = compute_crc(data1, 9);
    if (crc1 == crc2) {
        printf("Test 2 (consistency): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (consistency): FAIL\\n");
    }

    /* Test 3: Different data gives different CRC */
    uint8_t data3[] = "abcdefghi";
    uint32_t crc3 = compute_crc(data3, 9);
    if (crc3 != crc1) {
        printf("Test 3 (different data): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (different data): FAIL\\n");
    }

    printf("Score: %d/3\\n", passed);
    return passed == 3 ? 0 : 1;
}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
''',

    'question_04.txt': '''# Debugging Question 4: Scrubber Race Condition
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Hard
**Topics:** Scrubbing, Concurrency
**Language:** C

**Context:**
Why does the scrubber report false corruptions?

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3  #include <pthread.h>
  4
  5  struct scrubber {
  6      pthread_mutex_t lock;
  7  };
  8
  9  bool scrub_block(struct scrubber *s, uint32_t block_id) {
 10      /* Read block */
 11      uint8_t *data = storage_read(block_id);
 12      uint32_t stored_cs = checksum_store_get(block_id);
 13
 14      /* BUG: Block might be modified between read and verification */
 15      /* No lock held during this window */
 16
 17      uint32_t computed_cs = compute_checksum(data);
 18      if (computed_cs != stored_cs) {
 19          report_corruption(block_id);
 20          return false;
 21      }
 22      return true;
 23  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Lines 11-12 (race condition - block may be modified between read and checksum verification)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
bool scrub_block(struct scrubber *s, uint32_t block_id) {
    pthread_mutex_lock(&s->lock);

    /* Read block and checksum atomically */
    uint8_t *data = storage_read(block_id);
    uint32_t stored_cs = checksum_store_get(block_id);
    uint32_t computed_cs = compute_checksum(data);

    pthread_mutex_unlock(&s->lock);

    if (computed_cs != stored_cs) {
        report_corruption(block_id);
        return false;
    }
    return true;
}
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <pthread.h>

static uint8_t block_data[1024][64];
static uint32_t block_checksums[1024];

uint8_t *storage_read(uint32_t block_id) {
    return block_data[block_id];
}

uint32_t checksum_store_get(uint32_t block_id) {
    return block_checksums[block_id];
}

uint32_t compute_checksum(const uint8_t *data) {
    uint32_t sum = 0;
    for (int i = 0; i < 64; i++) sum += data[i];
    return sum;
}

void report_corruption(uint32_t block_id) {}

struct scrubber {
    pthread_mutex_t lock;
};

__STUDENT_CODE__

int main() {
    int passed = 0;
    struct scrubber s;
    pthread_mutex_init(&s.lock, NULL);

    /* Setup test block */
    memset(block_data[0], 'A', 64);
    block_checksums[0] = compute_checksum(block_data[0]);

    /* Test 1: Valid block passes */
    if (scrub_block(&s, 0)) {
        printf("Test 1 (valid block): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (valid block): FAIL\\n");
    }

    /* Test 2: Corrupted block detected */
    block_data[1][0] = 'X';
    block_checksums[1] = compute_checksum(block_data[0]);  /* Wrong checksum */
    if (!scrub_block(&s, 1)) {
        printf("Test 2 (corruption detected): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (corruption detected): FAIL\\n");
    }

    /* Test 3: Lock is used */
    if (pthread_mutex_trylock(&s.lock) == 0) {
        pthread_mutex_unlock(&s.lock);
        printf("Test 3 (lock available): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (lock available): FAIL\\n");
    }

    printf("Score: %d/3\\n", passed);
    return passed == 3 ? 0 : 1;
}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
''',

    'question_05.txt': '''# Debugging Question 5: XOR Checksum Collision
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** XOR Checksum, Collision
**Language:** C

**Context:**
A system using XOR checksum reports data as valid, but the file content is obviously corrupted.

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stddef.h>
  3  #include <stdbool.h>
  4
  5  uint32_t xor_checksum(const uint8_t *data, size_t len) {
  6      uint32_t cs = 0;
  7      for (size_t i = 0; i < len; i += 4) {
  8          uint32_t word = *(uint32_t*)(data + i);
  9          cs ^= word;
 10      }
 11      return cs;  /* BUG: XOR cannot detect swapped bits in same positions */
 12  }
 13
 14  bool verify_data(const uint8_t *data, size_t len, uint32_t expected) {
 15      return xor_checksum(data, len) == expected;
 16  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Lines 9-11 (XOR checksum weakness - symmetric bit flips cancel out)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
/* Use CRC32 instead of XOR for better collision resistance */
uint32_t better_checksum(const uint8_t *data, size_t len) {
    uint32_t crc = 0xFFFFFFFF;
    for (size_t i = 0; i < len; i++) {
        crc ^= data[i];
        for (int j = 0; j < 8; j++) {
            crc = (crc >> 1) ^ (0xEDB88320 & -(crc & 1));
        }
    }
    return ~crc;
}

bool verify_data(const uint8_t *data, size_t len, uint32_t expected) {
    return better_checksum(data, len) == expected;
}
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <string.h>

__STUDENT_CODE__

int main() {
    int passed = 0;

    /* Test 1: Normal verification */
    uint8_t data1[] = "Hello World!";
    uint32_t cs1 = better_checksum(data1, 12);
    if (verify_data(data1, 12, cs1)) {
        printf("Test 1 (normal verify): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (normal verify): FAIL\\n");
    }

    /* Test 2: Detect single bit flip */
    uint8_t data2[] = "Hello World!";
    data2[0] ^= 1;  /* Flip one bit */
    if (!verify_data(data2, 12, cs1)) {
        printf("Test 2 (bit flip detected): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (bit flip detected): FAIL\\n");
    }

    /* Test 3: Detect swapped bytes */
    uint8_t data3[] = "Hello World!";
    uint8_t tmp = data3[0];
    data3[0] = data3[4];
    data3[4] = tmp;
    if (!verify_data(data3, 12, cs1)) {
        printf("Test 3 (swap detected): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (swap detected): FAIL\\n");
    }

    printf("Score: %d/3\\n", passed);
    return passed == 3 ? 0 : 1;
}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
''',

    'question_06.txt': '''# Debugging Question 6: 520-Byte Sector Alignment Bug
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** Sector Format, Alignment
**Language:** C

**Context:**
Why does reading back immediately after writing show checksum mismatches?

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stddef.h>
  3  #include <string.h>
  4
  5  #define SECTOR_SIZE 512
  6  #define CHECKSUM_SIZE 8
  7  #define PHYSICAL_SECTOR 520
  8
  9  void write_with_checksum(int lba, const void *data) {
 10      char buffer[PHYSICAL_SECTOR];
 11
 12      memcpy(buffer, data, SECTOR_SIZE);
 13
 14      uint64_t cs = compute_checksum(data, SECTOR_SIZE);
 15      memcpy(buffer + SECTOR_SIZE, &cs, CHECKSUM_SIZE);
 16
 17      /* BUG: Writing to wrong offset due to LBA calculation */
 18      disk_write(lba, buffer, PHYSICAL_SECTOR);  /* lba should be in 520-byte units! */
 19  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Line 18 (LBA addressing doesn't account for 520-byte physical sectors)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
void write_with_checksum(int lba, const void *data) {
    char buffer[PHYSICAL_SECTOR];

    memcpy(buffer, data, SECTOR_SIZE);

    uint64_t cs = compute_checksum(data, SECTOR_SIZE);
    memcpy(buffer + SECTOR_SIZE, &cs, CHECKSUM_SIZE);

    /* Convert logical LBA to physical offset for 520-byte sectors */
    size_t physical_offset = (size_t)lba * PHYSICAL_SECTOR;
    disk_write_at_offset(physical_offset, buffer, PHYSICAL_SECTOR);
}
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <stdbool.h>

#define SECTOR_SIZE 512
#define CHECKSUM_SIZE 8
#define PHYSICAL_SECTOR 520

static uint8_t disk[520 * 100];

uint64_t compute_checksum(const void *data, size_t len) {
    uint64_t sum = 0;
    const uint8_t *p = data;
    for (size_t i = 0; i < len; i++) sum += p[i];
    return sum;
}

void disk_write_at_offset(size_t offset, const void *data, size_t len) {
    memcpy(disk + offset, data, len);
}

bool disk_read_at_offset(size_t offset, void *buffer, size_t len) {
    memcpy(buffer, disk + offset, len);
    return true;
}

__STUDENT_CODE__

bool read_and_verify(int lba, void *data_out) {
    char buffer[PHYSICAL_SECTOR];
    size_t physical_offset = (size_t)lba * PHYSICAL_SECTOR;
    disk_read_at_offset(physical_offset, buffer, PHYSICAL_SECTOR);

    memcpy(data_out, buffer, SECTOR_SIZE);

    uint64_t stored_cs;
    memcpy(&stored_cs, buffer + SECTOR_SIZE, CHECKSUM_SIZE);
    uint64_t computed_cs = compute_checksum(data_out, SECTOR_SIZE);

    return stored_cs == computed_cs;
}

int main() {
    int passed = 0;

    /* Test 1: Write and read back */
    uint8_t data1[SECTOR_SIZE];
    memset(data1, 'A', SECTOR_SIZE);
    write_with_checksum(0, data1);

    uint8_t read_data[SECTOR_SIZE];
    if (read_and_verify(0, read_data) && memcmp(data1, read_data, SECTOR_SIZE) == 0) {
        printf("Test 1 (write/read LBA 0): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (write/read LBA 0): FAIL\\n");
    }

    /* Test 2: Multiple LBAs */
    memset(data1, 'B', SECTOR_SIZE);
    write_with_checksum(5, data1);
    if (read_and_verify(5, read_data) && memcmp(data1, read_data, SECTOR_SIZE) == 0) {
        printf("Test 2 (write/read LBA 5): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (write/read LBA 5): FAIL\\n");
    }

    /* Test 3: Different LBAs don't conflict */
    memset(data1, 'C', SECTOR_SIZE);
    write_with_checksum(10, data1);
    uint8_t check[SECTOR_SIZE];
    read_and_verify(5, check);
    if (check[0] == 'B') {
        printf("Test 3 (no conflict): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (no conflict): FAIL\\n");
    }

    printf("Score: %d/3\\n", passed);
    return passed == 3 ? 0 : 1;
}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
''',

    'question_07.txt': '''# Debugging Question 7: Lost Write False Negative
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Hard
**Topics:** Lost Writes, Detection Failure
**Language:** C

**Context:**
Why can't this code detect lost writes?

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3
  4  struct lost_write_detector {
  5      uint32_t checksums[1024];
  6  };
  7
  8  void lwd_write(struct lost_write_detector *d, uint32_t block_id,
  9                 const uint8_t *data, size_t len) {
 10      uint32_t new_cs = compute_checksum(data, len);
 11
 12      disk_write(block_id, data, len);
 13
 14      /* BUG: Update checksum even if write was lost! */
 15      d->checksums[block_id] = new_cs;
 16  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Line 15 (checksum is updated before confirming write success)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
bool lwd_write(struct lost_write_detector *d, uint32_t block_id,
               const uint8_t *data, size_t len) {
    uint32_t new_cs = compute_checksum(data, len);

    /* Write data to disk */
    if (!disk_write(block_id, data, len)) {
        return false;
    }

    /* Read back and verify before updating checksum */
    uint8_t verify_buf[4096];
    disk_read(block_id, verify_buf, len);
    uint32_t verify_cs = compute_checksum(verify_buf, len);

    if (verify_cs != new_cs) {
        return false;  /* Lost write detected */
    }

    /* Only update checksum after verified write */
    d->checksums[block_id] = new_cs;
    return true;
}
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

static uint8_t disk_storage[1024][64];
static uint32_t lost_block = 5;

uint32_t compute_checksum(const uint8_t *data, size_t len) {
    uint32_t sum = 0;
    for (size_t i = 0; i < len; i++) sum += data[i];
    return sum;
}

bool disk_write(uint32_t block_id, const uint8_t *data, size_t len) {
    if (block_id != lost_block) {
        memcpy(disk_storage[block_id], data, len);
    }
    return true;  /* Always returns success */
}

void disk_read(uint32_t block_id, uint8_t *buffer, size_t len) {
    memcpy(buffer, disk_storage[block_id], len);
}

struct lost_write_detector {
    uint32_t checksums[1024];
};

__STUDENT_CODE__

int main() {
    int passed = 0;
    struct lost_write_detector d = {0};

    /* Test 1: Normal write succeeds */
    uint8_t data1[] = "test data!";
    if (lwd_write(&d, 1, data1, 10)) {
        printf("Test 1 (normal write): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (normal write): FAIL\\n");
    }

    /* Test 2: Lost write detected */
    if (!lwd_write(&d, 5, data1, 10)) {
        printf("Test 2 (lost write detected): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (lost write detected): FAIL\\n");
    }

    /* Test 3: Checksum not updated on lost write */
    if (d.checksums[5] == 0) {
        printf("Test 3 (checksum not updated): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (checksum not updated): FAIL\\n");
    }

    printf("Score: %d/3\\n", passed);
    return passed == 3 ? 0 : 1;
}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
''',

    'question_08.txt': '''# Debugging Question 8: Fletcher Checksum Overflow
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** Fletcher Checksum, Integer Overflow
**Language:** C

**Context:**
What causes different checksums for identical large data blocks?

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stddef.h>
  3
  4  uint16_t fletcher16(const uint8_t *data, size_t len) {
  5      uint16_t sum1 = 0;
  6      uint16_t sum2 = 0;
  7
  8      for (size_t i = 0; i < len; i++) {
  9          sum1 += data[i];      /* BUG: No modulo operation! */
 10          sum2 += sum1;         /* BUG: Accumulates without modulo! */
 11      }
 12
 13      return (sum2 << 8) | sum1;
 14  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Lines 9-10 (missing modulo 255 operations cause integer overflow)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
uint16_t fletcher16(const uint8_t *data, size_t len) {
    uint16_t sum1 = 0;
    uint16_t sum2 = 0;

    for (size_t i = 0; i < len; i++) {
        sum1 = (sum1 + data[i]) % 255;
        sum2 = (sum2 + sum1) % 255;
    }

    return (sum2 << 8) | sum1;
}
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>

__STUDENT_CODE__

int main() {
    int passed = 0;

    /* Test 1: "abcde" standard test */
    uint8_t data1[] = "abcde";
    uint16_t cs1 = fletcher16(data1, 5);
    if (cs1 == 0xC8F0) {
        printf("Test 1 (abcde): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (abcde): FAIL (got 0x%04X)\\n", cs1);
    }

    /* Test 2: Consistent on large data */
    uint8_t large[1000];
    memset(large, 0xFF, 1000);
    uint16_t cs2a = fletcher16(large, 1000);
    uint16_t cs2b = fletcher16(large, 1000);
    if (cs2a == cs2b) {
        printf("Test 2 (consistency): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (consistency): FAIL\\n");
    }

    /* Test 3: Different data, different checksum */
    uint8_t data3a[] = "hello";
    uint8_t data3b[] = "world";
    if (fletcher16(data3a, 5) != fletcher16(data3b, 5)) {
        printf("Test 3 (different data): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (different data): FAIL\\n");
    }

    printf("Score: %d/3\\n", passed);
    return passed == 3 ? 0 : 1;
}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
''',

    'question_09.txt': '''# Debugging Question 9: Scrubbing Missed Corruption
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** Scrubbing, Coverage
**Language:** C

**Context:**
Why are some blocks never scrubbed?

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3
  4  struct disk_scrubber {
  5      uint32_t total_blocks;
  6      uint32_t current_position;
  7      uint32_t *pending_verify;
  8      uint32_t pending_count;
  9  };
 10
 11  void scrub_batch(struct disk_scrubber *s, uint32_t batch_size) {
 12      uint32_t end = s->current_position + batch_size;
 13      if (end > s->total_blocks) end = s->total_blocks;
 14
 15      for (uint32_t i = s->current_position; i < end; i++) {
 16          verify_block(i);
 17      }
 18
 19      s->current_position = end;
 20
 21      /* BUG: Reset without handling newly allocated blocks */
 22      if (s->current_position >= s->total_blocks) {
 23          s->current_position = 0;
 24      }
 25  }
 26
 27  uint32_t allocate_block(struct disk_scrubber *s) {
 28      /* BUG: New blocks behind scrubber position are skipped! */
 29      return get_free_block();
 30  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Lines 28-29 (newly allocated blocks not tracked for verification)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
uint32_t allocate_block(struct disk_scrubber *s) {
    uint32_t block = get_free_block();

    /* Track newly allocated blocks for priority verification */
    if (block < s->current_position) {
        s->pending_verify[s->pending_count++] = block;
    }

    return block;
}

void scrub_batch(struct disk_scrubber *s, uint32_t batch_size) {
    /* First verify any pending newly-allocated blocks */
    while (s->pending_count > 0 && batch_size > 0) {
        verify_block(s->pending_verify[--s->pending_count]);
        batch_size--;
    }

    /* Then continue normal scrub */
    uint32_t end = s->current_position + batch_size;
    if (end > s->total_blocks) end = s->total_blocks;

    for (uint32_t i = s->current_position; i < end; i++) {
        verify_block(i);
    }

    s->current_position = end;
    if (s->current_position >= s->total_blocks) {
        s->current_position = 0;
    }
}
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

static uint32_t verified_blocks[1000];
static uint32_t verify_count = 0;
static uint32_t next_free_block = 50;

void verify_block(uint32_t block_id) {
    verified_blocks[verify_count++] = block_id;
}

uint32_t get_free_block(void) {
    return next_free_block++;
}

struct disk_scrubber {
    uint32_t total_blocks;
    uint32_t current_position;
    uint32_t pending_verify[100];
    uint32_t pending_count;
};

__STUDENT_CODE__

int main() {
    int passed = 0;
    struct disk_scrubber s = {100, 60, {0}, 0};

    /* Test 1: Normal scrub */
    verify_count = 0;
    scrub_batch(&s, 10);
    if (verify_count == 10) {
        printf("Test 1 (normal scrub): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (normal scrub): FAIL\\n");
    }

    /* Test 2: Allocate block behind position gets tracked */
    s.current_position = 60;
    next_free_block = 30;
    uint32_t new_block = allocate_block(&s);
    if (s.pending_count == 1 && s.pending_verify[0] == 30) {
        printf("Test 2 (track new block): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (track new block): FAIL\\n");
    }

    /* Test 3: Pending blocks verified first */
    verify_count = 0;
    scrub_batch(&s, 5);
    bool found_pending = false;
    for (uint32_t i = 0; i < verify_count; i++) {
        if (verified_blocks[i] == 30) found_pending = true;
    }
    if (found_pending) {
        printf("Test 3 (pending first): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (pending first): FAIL\\n");
    }

    printf("Score: %d/3\\n", passed);
    return passed == 3 ? 0 : 1;
}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
''',

    'question_10.txt': '''# Debugging Question 10: RAID Reconstruction Checksum Failure
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Hard
**Topics:** RAID, Reconstruction, Checksums
**Language:** C

**Context:**
Why might the rebuilt disk contain corrupt data?

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3  #include <string.h>
  4
  5  #define BLOCK_SIZE 4096
  6
  7  struct raid5 {
  8      uint8_t *disks[8];
  9      int num_disks;
 10      int block_size;
 11  };
 12
 13  void reconstruct_block(struct raid5 *r, int failed_disk, int stripe,
 14                         uint8_t *output) {
 15      memset(output, 0, BLOCK_SIZE);
 16
 17      for (int disk = 0; disk < r->num_disks; disk++) {
 18          if (disk != failed_disk) {
 19              uint8_t *block = read_stripe(r, disk, stripe);
 20              /* BUG: Not verifying source block checksums! */
 21              for (int i = 0; i < BLOCK_SIZE; i++) {
 22                  output[i] ^= block[i];
 23              }
 24          }
 25      }
 26  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Lines 19-20 (source blocks not verified before reconstruction)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
bool reconstruct_block(struct raid5 *r, int failed_disk, int stripe,
                       uint8_t *output) {
    memset(output, 0, BLOCK_SIZE);

    for (int disk = 0; disk < r->num_disks; disk++) {
        if (disk != failed_disk) {
            uint8_t *block = read_stripe(r, disk, stripe);

            /* Verify source block before using it */
            if (!verify_block_checksum(r, disk, stripe, block)) {
                return false;  /* Source corruption detected */
            }

            for (int i = 0; i < BLOCK_SIZE; i++) {
                output[i] ^= block[i];
            }
        }
    }
    return true;
}
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#define BLOCK_SIZE 64
#define NUM_DISKS 4

static uint8_t disk_data[NUM_DISKS][16][BLOCK_SIZE];
static uint32_t checksums[NUM_DISKS][16];
static int corrupted_disk = -1;
static int corrupted_stripe = -1;

uint32_t compute_cs(const uint8_t *data) {
    uint32_t sum = 0;
    for (int i = 0; i < BLOCK_SIZE; i++) sum += data[i];
    return sum;
}

uint8_t *read_stripe(void *r, int disk, int stripe) {
    return disk_data[disk][stripe];
}

bool verify_block_checksum(void *r, int disk, int stripe, const uint8_t *block) {
    if (disk == corrupted_disk && stripe == corrupted_stripe) {
        return false;
    }
    return compute_cs(block) == checksums[disk][stripe];
}

struct raid5 {
    uint8_t *disks[8];
    int num_disks;
    int block_size;
};

__STUDENT_CODE__

int main() {
    int passed = 0;
    struct raid5 r = {{NULL}, NUM_DISKS, BLOCK_SIZE};

    /* Setup stripe 0 */
    memset(disk_data[0][0], 'A', BLOCK_SIZE);
    memset(disk_data[1][0], 'B', BLOCK_SIZE);
    memset(disk_data[2][0], 'C', BLOCK_SIZE);
    /* Parity */
    for (int i = 0; i < BLOCK_SIZE; i++) {
        disk_data[3][0][i] = disk_data[0][0][i] ^ disk_data[1][0][i] ^ disk_data[2][0][i];
    }
    for (int d = 0; d < NUM_DISKS; d++) {
        checksums[d][0] = compute_cs(disk_data[d][0]);
    }

    /* Test 1: Normal reconstruction */
    uint8_t output[BLOCK_SIZE];
    if (reconstruct_block(&r, 0, 0, output) && output[0] == 'A') {
        printf("Test 1 (normal reconstruct): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (normal reconstruct): FAIL\\n");
    }

    /* Test 2: Detect source corruption */
    corrupted_disk = 1;
    corrupted_stripe = 0;
    if (!reconstruct_block(&r, 0, 0, output)) {
        printf("Test 2 (source corruption): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (source corruption): FAIL\\n");
    }

    /* Test 3: Clean source works */
    corrupted_disk = -1;
    if (reconstruct_block(&r, 2, 0, output) && output[0] == 'C') {
        printf("Test 3 (clean source): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (clean source): FAIL\\n");
    }

    printf("Score: %d/3\\n", passed);
    return passed == 3 ? 0 : 1;
}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
''',

    'question_11.txt': '''# Debugging Question 11: Timing-Based Checksum Attack
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Hard
**Topics:** Security, Timing Attack
**Language:** C

**Context:**
What vulnerability exists in both verification implementations?

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stdbool.h>
  3  #include <string.h>
  4
  5  bool verify_hmac(const uint8_t *computed, const uint8_t *stored, size_t len) {
  6      /* BUG: Non-constant-time comparison! */
  7      for (size_t i = 0; i < len; i++) {
  8          if (computed[i] != stored[i]) {
  9              return false;  /* Early exit reveals position */
 10          }
 11      }
 12      return true;
 13  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Lines 8-9 (early exit enables timing side-channel attack)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
bool verify_hmac(const uint8_t *computed, const uint8_t *stored, size_t len) {
    /* Constant-time comparison to prevent timing attacks */
    volatile uint8_t diff = 0;
    for (size_t i = 0; i < len; i++) {
        diff |= computed[i] ^ stored[i];
    }
    return diff == 0;
}
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

__STUDENT_CODE__

int main() {
    int passed = 0;

    /* Test 1: Equal HMACs match */
    uint8_t hmac1[] = {0x12, 0x34, 0x56, 0x78, 0x9A, 0xBC, 0xDE, 0xF0};
    uint8_t hmac2[] = {0x12, 0x34, 0x56, 0x78, 0x9A, 0xBC, 0xDE, 0xF0};
    if (verify_hmac(hmac1, hmac2, 8)) {
        printf("Test 1 (equal match): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (equal match): FAIL\\n");
    }

    /* Test 2: Different HMACs don't match */
    uint8_t hmac3[] = {0xFF, 0x34, 0x56, 0x78, 0x9A, 0xBC, 0xDE, 0xF0};
    if (!verify_hmac(hmac1, hmac3, 8)) {
        printf("Test 2 (different fail): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (different fail): FAIL\\n");
    }

    /* Test 3: Last byte difference detected */
    uint8_t hmac4[] = {0x12, 0x34, 0x56, 0x78, 0x9A, 0xBC, 0xDE, 0xFF};
    if (!verify_hmac(hmac1, hmac4, 8)) {
        printf("Test 3 (last byte): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (last byte): FAIL\\n");
    }

    printf("Score: %d/3\\n", passed);
    return passed == 3 ? 0 : 1;
}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
''',

    'question_12.txt': '''# Debugging Question 12: Partial Block Checksum Error
**Type:** LINE_IDENTIFICATION + FIX_IMPLEMENTATION
**Difficulty:** Medium
**Topics:** Checksums, Partial Writes
**Language:** C

**Context:**
Why does reading the block back show checksum mismatch?

**Buggy Code:**
```c
  1  #include <stdint.h>
  2  #include <stddef.h>
  3  #include <string.h>
  4
  5  #define BLOCK_SIZE 4096
  6
  7  void update_block_partial(int block_id, int offset, const void *data, size_t len) {
  8      char buffer[BLOCK_SIZE];
  9      disk_read(block_id, buffer, BLOCK_SIZE);
 10
 11      memcpy(buffer + offset, data, len);
 12
 13      /* BUG: Recompute checksum over wrong data! */
 14      uint32_t new_checksum = compute_crc32(data, len);  /* Only checksums new data! */
 15
 16      disk_write_with_checksum(block_id, buffer, new_checksum);
 17  }
```

**Question 1:** Which line(s) contain the bug?

**Expected Answer:** Line 14 (checksum computed over partial data instead of entire block)

**Question 2:** Provide the corrected code for the buggy section.

**Expected Fix:**
```c
void update_block_partial(int block_id, int offset, const void *data, size_t len) {
    char buffer[BLOCK_SIZE];
    disk_read(block_id, buffer, BLOCK_SIZE);

    memcpy(buffer + offset, data, len);

    /* Compute checksum over entire modified block */
    uint32_t new_checksum = compute_crc32(buffer, BLOCK_SIZE);

    disk_write_with_checksum(block_id, buffer, new_checksum);
}
```

**Test Harness:**
```c
#include <stdio.h>
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#include <string.h>

#define BLOCK_SIZE 64

static uint8_t disk_blocks[100][BLOCK_SIZE];
static uint32_t block_checksums[100];

uint32_t compute_crc32(const void *data, size_t len) {
    uint32_t sum = 0;
    const uint8_t *p = data;
    for (size_t i = 0; i < len; i++) sum += p[i];
    return sum;
}

void disk_read(int block_id, void *buffer, size_t len) {
    memcpy(buffer, disk_blocks[block_id], len);
}

void disk_write_with_checksum(int block_id, const void *data, uint32_t checksum) {
    memcpy(disk_blocks[block_id], data, BLOCK_SIZE);
    block_checksums[block_id] = checksum;
}

bool verify_block(int block_id) {
    uint32_t computed = compute_crc32(disk_blocks[block_id], BLOCK_SIZE);
    return computed == block_checksums[block_id];
}

__STUDENT_CODE__

int main() {
    int passed = 0;

    /* Setup initial block */
    memset(disk_blocks[0], 'A', BLOCK_SIZE);
    block_checksums[0] = compute_crc32(disk_blocks[0], BLOCK_SIZE);

    /* Test 1: Partial update verifies correctly */
    uint8_t new_data[] = "HELLO";
    update_block_partial(0, 10, new_data, 5);
    if (verify_block(0)) {
        printf("Test 1 (partial update): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (partial update): FAIL\\n");
    }

    /* Test 2: Data is actually updated */
    if (disk_blocks[0][10] == 'H' && disk_blocks[0][11] == 'E') {
        printf("Test 2 (data updated): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (data updated): FAIL\\n");
    }

    /* Test 3: Multiple partial updates verify */
    uint8_t more_data[] = "WORLD";
    update_block_partial(0, 20, more_data, 5);
    if (verify_block(0)) {
        printf("Test 3 (multiple updates): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (multiple updates): FAIL\\n");
    }

    printf("Score: %d/3\\n", passed);
    return passed == 3 ? 0 : 1;
}
```

**Scoring:**
- Line identification: 30%
- Compilation: 20%
- Test cases: 50%
''',
}

def main():
    # Write basic implementation questions
    basic_impl_dir = os.path.join(BASE_DIR, 'basic_implementation')
    for filename, content in basic_impl_questions.items():
        filepath = os.path.join(basic_impl_dir, filename)
        write_file(filepath, content)

    # Write debugging questions
    debugging_dir = os.path.join(BASE_DIR, 'debugging')
    for filename, content in debugging_questions.items():
        filepath = os.path.join(debugging_dir, filename)
        write_file(filepath, content)

if __name__ == '__main__':
    main()
