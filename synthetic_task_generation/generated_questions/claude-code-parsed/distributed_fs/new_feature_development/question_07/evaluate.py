#!/usr/bin/env python3
"""
Evaluation script for File Checksum Verification Implementation.
Compiles and runs student code with test harness.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure

import subprocess
import tempfile
import re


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

HEADER_CODE = """
#include <stdio.h>
#include <time.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <stdbool.h>

typedef uint8_t u8;
typedef uint16_t u16;
typedef uint32_t u32;
typedef uint64_t u64;

#define MAX_FILES 64
#define MAX_BLOCKS 256
#define MAX_CHECKSUM_LEN 65
#define MAX_FILE_SIZE (1024 * 1024)  /* 1MB max file */

/* Checksum algorithms */
#define ALGO_CRC32  0
#define ALGO_MD5    1
#define ALGO_SHA256 2

typedef struct {
    int block_num;
    char checksum[MAX_CHECKSUM_LEN];
    int algorithm;
} block_checksum_t;

typedef struct {
    int inode_num;
    int block_size;
    int block_count;
    block_checksum_t block_checksums[MAX_BLOCKS];
    char file_checksum[MAX_CHECKSUM_LEN];
    int algorithm;
} file_checksums_t;

typedef struct {
    int inode_num;
    uint8_t data[MAX_FILE_SIZE];
    int data_len;
    bool in_use;
} file_entry_t;

typedef struct {
    int block_size;
    int algorithm;
    file_entry_t files[MAX_FILES];
    file_checksums_t checksums[MAX_FILES];
    int file_count;
} checksum_manager_t;

/* Simple CRC32 implementation */
static uint32_t crc32_table[256];
static int crc32_table_init = 0;

static void init_crc32_table(void) {
    if (crc32_table_init) return;
    for (uint32_t i = 0; i < 256; i++) {
        uint32_t crc = i;
        for (int j = 0; j < 8; j++) {
            crc = (crc >> 1) ^ ((crc & 1) ? 0xEDB88320 : 0);
        }
        crc32_table[i] = crc;
    }
    crc32_table_init = 1;
}

static uint32_t compute_crc32(const uint8_t *data, int len) {
    init_crc32_table();
    uint32_t crc = 0xFFFFFFFF;
    for (int i = 0; i < len; i++) {
        crc = (crc >> 8) ^ crc32_table[(crc ^ data[i]) & 0xFF];
    }
    return crc ^ 0xFFFFFFFF;
}

/* Simple MD5 implementation */
static void md5_transform(uint32_t state[4], const uint8_t block[64]);

static void md5_compute(const uint8_t *data, int len, uint8_t digest[16]) {
    uint32_t state[4] = {0x67452301, 0xefcdab89, 0x98badcfe, 0x10325476};
    uint8_t buffer[64];
    uint32_t count[2] = {0, 0};

    count[0] = len << 3;
    count[1] = len >> 29;

    int idx = 0;
    while (len >= 64) {
        memcpy(buffer, data + idx, 64);
        md5_transform(state, buffer);
        idx += 64;
        len -= 64;
    }

    memset(buffer, 0, 64);
    memcpy(buffer, data + idx, len);
    buffer[len] = 0x80;

    if (len >= 56) {
        md5_transform(state, buffer);
        memset(buffer, 0, 64);
    }

    buffer[56] = count[0] & 0xff;
    buffer[57] = (count[0] >> 8) & 0xff;
    buffer[58] = (count[0] >> 16) & 0xff;
    buffer[59] = (count[0] >> 24) & 0xff;
    buffer[60] = count[1] & 0xff;
    buffer[61] = (count[1] >> 8) & 0xff;
    buffer[62] = (count[1] >> 16) & 0xff;
    buffer[63] = (count[1] >> 24) & 0xff;
    md5_transform(state, buffer);

    for (int i = 0; i < 4; i++) {
        digest[i*4] = state[i] & 0xff;
        digest[i*4+1] = (state[i] >> 8) & 0xff;
        digest[i*4+2] = (state[i] >> 16) & 0xff;
        digest[i*4+3] = (state[i] >> 24) & 0xff;
    }
}

#define F(x, y, z) ((x & y) | (~x & z))
#define G(x, y, z) ((x & z) | (y & ~z))
#define H(x, y, z) (x ^ y ^ z)
#define I(x, y, z) (y ^ (x | ~z))
#define ROTATE_LEFT(x, n) (((x) << (n)) | ((x) >> (32-(n))))

static void md5_transform(uint32_t state[4], const uint8_t block[64]) {
    uint32_t a = state[0], b = state[1], c = state[2], d = state[3];
    uint32_t x[16];

    for (int i = 0; i < 16; i++) {
        x[i] = block[i*4] | (block[i*4+1] << 8) | (block[i*4+2] << 16) | (block[i*4+3] << 24);
    }

    static const uint32_t S[64] = {
        7, 12, 17, 22, 7, 12, 17, 22, 7, 12, 17, 22, 7, 12, 17, 22,
        5, 9, 14, 20, 5, 9, 14, 20, 5, 9, 14, 20, 5, 9, 14, 20,
        4, 11, 16, 23, 4, 11, 16, 23, 4, 11, 16, 23, 4, 11, 16, 23,
        6, 10, 15, 21, 6, 10, 15, 21, 6, 10, 15, 21, 6, 10, 15, 21
    };
    static const uint32_t K[64] = {
        0xd76aa478, 0xe8c7b756, 0x242070db, 0xc1bdceee,
        0xf57c0faf, 0x4787c62a, 0xa8304613, 0xfd469501,
        0x698098d8, 0x8b44f7af, 0xffff5bb1, 0x895cd7be,
        0x6b901122, 0xfd987193, 0xa679438e, 0x49b40821,
        0xf61e2562, 0xc040b340, 0x265e5a51, 0xe9b6c7aa,
        0xd62f105d, 0x02441453, 0xd8a1e681, 0xe7d3fbc8,
        0x21e1cde6, 0xc33707d6, 0xf4d50d87, 0x455a14ed,
        0xa9e3e905, 0xfcefa3f8, 0x676f02d9, 0x8d2a4c8a,
        0xfffa3942, 0x8771f681, 0x6d9d6122, 0xfde5380c,
        0xa4beea44, 0x4bdecfa9, 0xf6bb4b60, 0xbebfbc70,
        0x289b7ec6, 0xeaa127fa, 0xd4ef3085, 0x04881d05,
        0xd9d4d039, 0xe6db99e5, 0x1fa27cf8, 0xc4ac5665,
        0xf4292244, 0x432aff97, 0xab9423a7, 0xfc93a039,
        0x655b59c3, 0x8f0ccc92, 0xffeff47d, 0x85845dd1,
        0x6fa87e4f, 0xfe2ce6e0, 0xa3014314, 0x4e0811a1,
        0xf7537e82, 0xbd3af235, 0x2ad7d2bb, 0xeb86d391
    };

    for (int i = 0; i < 64; i++) {
        uint32_t f, g;
        if (i < 16) { f = F(b, c, d); g = i; }
        else if (i < 32) { f = G(b, c, d); g = (5*i + 1) % 16; }
        else if (i < 48) { f = H(b, c, d); g = (3*i + 5) % 16; }
        else { f = I(b, c, d); g = (7*i) % 16; }
        uint32_t temp = d;
        d = c;
        c = b;
        b = b + ROTATE_LEFT((a + f + K[i] + x[g]), S[i]);
        a = temp;
    }

    state[0] += a;
    state[1] += b;
    state[2] += c;
    state[3] += d;
}

/* Simple SHA256 implementation */
static void sha256_compute(const uint8_t *data, int len, uint8_t digest[32]) {
    uint32_t h[8] = {
        0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
        0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19
    };
    static const uint32_t k[64] = {
        0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
        0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
        0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
        0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
        0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
        0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
        0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
        0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2
    };

    uint8_t buffer[64];
    uint64_t total_len = len;

    while (len >= 64) {
        memcpy(buffer, data, 64);

        uint32_t w[64];
        for (int i = 0; i < 16; i++) {
            w[i] = (buffer[i*4] << 24) | (buffer[i*4+1] << 16) | (buffer[i*4+2] << 8) | buffer[i*4+3];
        }
        for (int i = 16; i < 64; i++) {
            uint32_t s0 = ((w[i-15] >> 7) | (w[i-15] << 25)) ^ ((w[i-15] >> 18) | (w[i-15] << 14)) ^ (w[i-15] >> 3);
            uint32_t s1 = ((w[i-2] >> 17) | (w[i-2] << 15)) ^ ((w[i-2] >> 19) | (w[i-2] << 13)) ^ (w[i-2] >> 10);
            w[i] = w[i-16] + s0 + w[i-7] + s1;
        }

        uint32_t a = h[0], b = h[1], c = h[2], d = h[3];
        uint32_t e = h[4], f = h[5], g = h[6], hh = h[7];

        for (int i = 0; i < 64; i++) {
            uint32_t S1 = ((e >> 6) | (e << 26)) ^ ((e >> 11) | (e << 21)) ^ ((e >> 25) | (e << 7));
            uint32_t ch = (e & f) ^ (~e & g);
            uint32_t temp1 = hh + S1 + ch + k[i] + w[i];
            uint32_t S0 = ((a >> 2) | (a << 30)) ^ ((a >> 13) | (a << 19)) ^ ((a >> 22) | (a << 10));
            uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
            uint32_t temp2 = S0 + maj;

            hh = g; g = f; f = e; e = d + temp1;
            d = c; c = b; b = a; a = temp1 + temp2;
        }

        h[0] += a; h[1] += b; h[2] += c; h[3] += d;
        h[4] += e; h[5] += f; h[6] += g; h[7] += hh;

        data += 64;
        len -= 64;
    }

    memset(buffer, 0, 64);
    memcpy(buffer, data, len);
    buffer[len] = 0x80;

    if (len >= 56) {
        uint32_t w[64];
        for (int i = 0; i < 16; i++) {
            w[i] = (buffer[i*4] << 24) | (buffer[i*4+1] << 16) | (buffer[i*4+2] << 8) | buffer[i*4+3];
        }
        for (int i = 16; i < 64; i++) {
            uint32_t s0 = ((w[i-15] >> 7) | (w[i-15] << 25)) ^ ((w[i-15] >> 18) | (w[i-15] << 14)) ^ (w[i-15] >> 3);
            uint32_t s1 = ((w[i-2] >> 17) | (w[i-2] << 15)) ^ ((w[i-2] >> 19) | (w[i-2] << 13)) ^ (w[i-2] >> 10);
            w[i] = w[i-16] + s0 + w[i-7] + s1;
        }
        uint32_t a = h[0], b = h[1], c = h[2], d = h[3];
        uint32_t e = h[4], f = h[5], g = h[6], hh = h[7];
        for (int i = 0; i < 64; i++) {
            uint32_t S1 = ((e >> 6) | (e << 26)) ^ ((e >> 11) | (e << 21)) ^ ((e >> 25) | (e << 7));
            uint32_t ch = (e & f) ^ (~e & g);
            uint32_t temp1 = hh + S1 + ch + k[i] + w[i];
            uint32_t S0 = ((a >> 2) | (a << 30)) ^ ((a >> 13) | (a << 19)) ^ ((a >> 22) | (a << 10));
            uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
            uint32_t temp2 = S0 + maj;
            hh = g; g = f; f = e; e = d + temp1;
            d = c; c = b; b = a; a = temp1 + temp2;
        }
        h[0] += a; h[1] += b; h[2] += c; h[3] += d;
        h[4] += e; h[5] += f; h[6] += g; h[7] += hh;
        memset(buffer, 0, 64);
    }

    uint64_t bits = total_len * 8;
    buffer[56] = (bits >> 56) & 0xff;
    buffer[57] = (bits >> 48) & 0xff;
    buffer[58] = (bits >> 40) & 0xff;
    buffer[59] = (bits >> 32) & 0xff;
    buffer[60] = (bits >> 24) & 0xff;
    buffer[61] = (bits >> 16) & 0xff;
    buffer[62] = (bits >> 8) & 0xff;
    buffer[63] = bits & 0xff;

    uint32_t w[64];
    for (int i = 0; i < 16; i++) {
        w[i] = (buffer[i*4] << 24) | (buffer[i*4+1] << 16) | (buffer[i*4+2] << 8) | buffer[i*4+3];
    }
    for (int i = 16; i < 64; i++) {
        uint32_t s0 = ((w[i-15] >> 7) | (w[i-15] << 25)) ^ ((w[i-15] >> 18) | (w[i-15] << 14)) ^ (w[i-15] >> 3);
        uint32_t s1 = ((w[i-2] >> 17) | (w[i-2] << 15)) ^ ((w[i-2] >> 19) | (w[i-2] << 13)) ^ (w[i-2] >> 10);
        w[i] = w[i-16] + s0 + w[i-7] + s1;
    }
    uint32_t a = h[0], b = h[1], c = h[2], d = h[3];
    uint32_t e = h[4], f = h[5], g = h[6], hh = h[7];
    for (int i = 0; i < 64; i++) {
        uint32_t S1 = ((e >> 6) | (e << 26)) ^ ((e >> 11) | (e << 21)) ^ ((e >> 25) | (e << 7));
        uint32_t ch = (e & f) ^ (~e & g);
        uint32_t temp1 = hh + S1 + ch + k[i] + w[i];
        uint32_t S0 = ((a >> 2) | (a << 30)) ^ ((a >> 13) | (a << 19)) ^ ((a >> 22) | (a << 10));
        uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
        uint32_t temp2 = S0 + maj;
        hh = g; g = f; f = e; e = d + temp1;
        d = c; c = b; b = a; a = temp1 + temp2;
    }
    h[0] += a; h[1] += b; h[2] += c; h[3] += d;
    h[4] += e; h[5] += f; h[6] += g; h[7] += hh;

    for (int i = 0; i < 8; i++) {
        digest[i*4] = (h[i] >> 24) & 0xff;
        digest[i*4+1] = (h[i] >> 16) & 0xff;
        digest[i*4+2] = (h[i] >> 8) & 0xff;
        digest[i*4+3] = h[i] & 0xff;
    }
}

"""

TEST_HARNESS = """

/* Static allocation to avoid stack overflow */
static checksum_manager_t mgr;
static checksum_manager_t mgr2;
static checksum_manager_t mgr3;
static checksum_manager_t mgr_md5;
static checksum_manager_t mgr_sha;

int main() {
    int passed = 0;
    char checksum1[MAX_CHECKSUM_LEN], checksum2[MAX_CHECKSUM_LEN], checksum3[MAX_CHECKSUM_LEN];

    /* Test 1: Compute checksum - same data produces same checksum */
    checksum_manager_init(&mgr, 4096, ALGO_SHA256);
    const uint8_t test_data[] = "test data";
    const uint8_t diff_data[] = "different";
    compute_checksum(&mgr, test_data, 9, -1, checksum1);
    compute_checksum(&mgr, test_data, 9, -1, checksum2);
    compute_checksum(&mgr, diff_data, 9, -1, checksum3);
    if (strcmp(checksum1, checksum2) == 0 && strcmp(checksum1, checksum3) != 0) {
        printf("Test 1 (Compute checksum): PASS\\n");
        passed++;
    } else {
        printf("Test 1 (Compute checksum): FAIL\\n");
    }

    /* Test 2: Store with checksums */
    uint8_t data[13000];
    for (int i = 0; i < 13000; i++) {
        data[i] = "Hello World! "[i % 13];
    }
    file_checksums_t *fc = store_file_with_checksums(&mgr, 100, data, 13000);
    if (fc && fc->block_count > 0 && fc->file_checksum[0] != '\\0') {
        printf("Test 2 (Store with checksums): PASS\\n");
        passed++;
    } else {
        printf("Test 2 (Store with checksums): FAIL\\n");
    }

    /* Test 3: Read and verify - no corruption */
    uint8_t read_data[MAX_FILE_SIZE];
    int read_len = 0;
    int corrupted_blocks[MAX_BLOCKS];
    int corrupted_count = 0;
    int ret = read_file_with_verification(&mgr, 100, read_data, &read_len, corrupted_blocks, &corrupted_count);
    if (ret == 0 && read_len == 13000 && memcmp(read_data, data, 13000) == 0 && corrupted_count == 0) {
        printf("Test 3 (Read and verify): PASS\\n");
        passed++;
    } else {
        printf("Test 3 (Read and verify): FAIL\\n");
    }

    /* Test 4: Verify block */
    int block_len = (13000 >= mgr.block_size) ? mgr.block_size : 13000;
    if (verify_block(&mgr, 100, 0, data, block_len)) {
        printf("Test 4 (Verify block): PASS\\n");
        passed++;
    } else {
        printf("Test 4 (Verify block): FAIL\\n");
    }

    /* Test 5: Detect corruption */
    corrupt_block(&mgr, 100, 0);
    int is_valid = verify_file(&mgr, 100, corrupted_blocks, &corrupted_count);
    int found_block_0 = 0;
    for (int i = 0; i < corrupted_count; i++) {
        if (corrupted_blocks[i] == 0) found_block_0 = 1;
    }
    if (!is_valid && found_block_0) {
        printf("Test 5 (Detect corruption): PASS\\n");
        passed++;
    } else {
        printf("Test 5 (Detect corruption): FAIL\\n");
    }

    /* Test 6: Get file checksum */
    checksum_manager_init(&mgr2, 4096, ALGO_SHA256);
    const uint8_t test_file_data[] = "checksum test data";
    store_file_with_checksums(&mgr2, 200, test_file_data, 18);
    char file_cs[MAX_CHECKSUM_LEN];
    if (get_file_checksum(&mgr2, 200, file_cs) == 0 && file_cs[0] != '\\0') {
        printf("Test 6 (Get file checksum): PASS\\n");
        passed++;
    } else {
        printf("Test 6 (Get file checksum): FAIL\\n");
    }

    /* Test 7: Update block */
    uint8_t new_block_data[4096];
    memset(new_block_data, 'X', 4096);
    if (update_block(&mgr2, 200, 0, new_block_data, 4096)) {
        if (verify_block(&mgr2, 200, 0, new_block_data, 4096)) {
            printf("Test 7 (Update block): PASS\\n");
            passed++;
        } else {
            printf("Test 7 (Update block): FAIL - verification failed\\n");
        }
    } else {
        printf("Test 7 (Update block): FAIL - update failed\\n");
    }

    /* Test 8: Different algorithms */
    checksum_manager_init(&mgr_md5, 4096, ALGO_MD5);
    checksum_manager_init(&mgr_sha, 4096, ALGO_SHA256);
    char cs_md5[MAX_CHECKSUM_LEN], cs_sha[MAX_CHECKSUM_LEN];
    const uint8_t algo_test[] = "test";
    compute_checksum(&mgr_md5, algo_test, 4, -1, cs_md5);
    compute_checksum(&mgr_sha, algo_test, 4, -1, cs_sha);
    if (strcmp(cs_md5, cs_sha) != 0 && strlen(cs_md5) == 32 && strlen(cs_sha) == 64) {
        printf("Test 8 (Different algorithms): PASS\\n");
        passed++;
    } else {
        printf("Test 8 (Different algorithms): FAIL\\n");
    }

    /* Test 9: Block count */
    checksum_manager_init(&mgr3, 1024, ALGO_SHA256);
    uint8_t block_test_data[3000];
    memset(block_test_data, 'X', 3000);
    store_file_with_checksums(&mgr3, 300, block_test_data, 3000);
    if (get_block_count(&mgr3, 300) == 3) {
        printf("Test 9 (Block count): PASS\\n");
        passed++;
    } else {
        printf("Test 9 (Block count): FAIL\\n");
    }

    /* Test 10: Empty file */
    file_checksums_t *fc_empty = store_file_with_checksums(&mgr, 400, NULL, 0);
    if (fc_empty && fc_empty->file_checksum[0] != '\\0') {
        printf("Test 10 (Empty file): PASS\\n");
        passed++;
    } else {
        printf("Test 10 (Empty file): FAIL\\n");
    }

    /* Test 11: Large file - many blocks */
    static checksum_manager_t mgr_large;
    checksum_manager_init(&mgr_large, 256, ALGO_SHA256);
    static uint8_t large_data[4000];
    for (int i = 0; i < 4000; i++) {
        large_data[i] = (i * 17) % 256;
    }
    file_checksums_t *fc_large = store_file_with_checksums(&mgr_large, 500, large_data, 4000);
    int expected_blocks = (4000 + 255) / 256;  /* ceil(4000/256) = 16 */
    if (fc_large && fc_large->block_count == expected_blocks) {
        printf("Test 11 (Large file blocks): PASS\\n");
        passed++;
    } else {
        printf("Test 11 (Large file blocks): FAIL - blocks=%d\\n", fc_large ? fc_large->block_count : -1);
    }

    /* Test 12: Multiple corruptions */
    static checksum_manager_t mgr_multi_corrupt;
    checksum_manager_init(&mgr_multi_corrupt, 256, ALGO_SHA256);
    static uint8_t multi_data[1024];
    for (int i = 0; i < 1024; i++) multi_data[i] = i % 256;
    store_file_with_checksums(&mgr_multi_corrupt, 600, multi_data, 1024);

    /* Corrupt multiple blocks */
    corrupt_block(&mgr_multi_corrupt, 600, 0);
    corrupt_block(&mgr_multi_corrupt, 600, 2);

    int corrupted[MAX_BLOCKS];
    int corrupt_count;
    int verify_result = verify_file(&mgr_multi_corrupt, 600, corrupted, &corrupt_count);

    if (verify_result == 0 && corrupt_count == 2) {
        int found_0 = 0, found_2 = 0;
        for (int i = 0; i < corrupt_count; i++) {
            if (corrupted[i] == 0) found_0 = 1;
            if (corrupted[i] == 2) found_2 = 1;
        }
        if (found_0 && found_2) {
            printf("Test 12 (Multiple corruptions): PASS\\n");
            passed++;
        } else {
            printf("Test 12 (Multiple corruptions): FAIL - wrong blocks\\n");
        }
    } else {
        printf("Test 12 (Multiple corruptions): FAIL - result=%d, count=%d\\n", verify_result, corrupt_count);
    }

    /* Test 13: Store 10 files and verify each */
    static checksum_manager_t mgr_stress;
    checksum_manager_init(&mgr_stress, 512, ALGO_SHA256);
    int stress_ok = 1;
    for (int i = 0; i < 10; i++) {
        static uint8_t stress_data[512];
        for (int j = 0; j < 512; j++) stress_data[j] = (i + j) % 256;
        file_checksums_t *stress_fc = store_file_with_checksums(&mgr_stress, 700 + i, stress_data, 512);
        if (!stress_fc) {
            stress_ok = 0;
            break;
        }
        int corr_blocks[MAX_BLOCKS];
        int corr_count;
        if (verify_file(&mgr_stress, 700 + i, corr_blocks, &corr_count) != 1 || corr_count != 0) {
            stress_ok = 0;
            break;
        }
    }
    if (stress_ok) {
        printf("Test 13 (Store 10 files stress): PASS\\n");
        passed++;
    } else {
        printf("Test 13 (Store 10 files stress): FAIL\\n");
    }

    /* Test 14: CRC32 checksum consistency */
    static checksum_manager_t mgr_crc;
    checksum_manager_init(&mgr_crc, 1024, ALGO_CRC32);
    static uint8_t crc_data[100];
    for (int i = 0; i < 100; i++) crc_data[i] = 'A';
    char crc1[MAX_CHECKSUM_LEN], crc2[MAX_CHECKSUM_LEN];
    compute_checksum(&mgr_crc, crc_data, 100, ALGO_CRC32, crc1);
    compute_checksum(&mgr_crc, crc_data, 100, ALGO_CRC32, crc2);
    if (strcmp(crc1, crc2) == 0 && strlen(crc1) == 8) {
        printf("Test 14 (CRC32 consistency): PASS\\n");
        passed++;
    } else {
        printf("Test 14 (CRC32 consistency): FAIL\\n");
    }

    /* Test 15: Update and verify multiple times */
    static checksum_manager_t mgr_update_multi;
    checksum_manager_init(&mgr_update_multi, 256, ALGO_SHA256);
    static uint8_t update_data[512];
    for (int i = 0; i < 512; i++) update_data[i] = 'X';
    store_file_with_checksums(&mgr_update_multi, 800, update_data, 512);

    int update_ok = 1;
    for (int round = 0; round < 5; round++) {
        static uint8_t new_data[256];
        for (int i = 0; i < 256; i++) new_data[i] = round + i;
        if (!update_block(&mgr_update_multi, 800, 0, new_data, 256)) {
            update_ok = 0;
            break;
        }
        if (!verify_block(&mgr_update_multi, 800, 0, new_data, 256)) {
            update_ok = 0;
            break;
        }
    }
    if (update_ok) {
        printf("Test 15 (Multiple updates): PASS\\n");
        passed++;
    } else {
        printf("Test 15 (Multiple updates): FAIL\\n");
    }

    printf("Score: %d/15\\n", passed);

    /* Performance test - use static allocation to avoid stack overflow */
    {
        static checksum_manager_t perf_mgr;
        static uint8_t perf_data[1024];
        char perf_cs[MAX_CHECKSUM_LEN];
        struct timespec perf_ts_start, perf_ts_end;

        checksum_manager_init(&perf_mgr, 256, ALGO_CRC32);
        for (int i = 0; i < 1024; i++) perf_data[i] = (i * 17) % 256;

        clock_gettime(CLOCK_MONOTONIC, &perf_ts_start);
        for (int i = 0; i < 10000; i++) {
            compute_checksum(&perf_mgr, perf_data, 1024, ALGO_CRC32, perf_cs);
        }
        clock_gettime(CLOCK_MONOTONIC, &perf_ts_end);

        double perf_time = (perf_ts_end.tv_sec - perf_ts_start.tv_sec) + (perf_ts_end.tv_nsec - perf_ts_start.tv_nsec) / 1e9;
        printf("PERF_TIME: %f\\n", perf_time);
    }

    return 0;
}

"""

def extract_c_code(response: str) -> str:
    """Extract C code from response."""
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



def compile_and_run(code: str, tmpdir: str, exe_name: str) -> tuple:
    """Compile and run C code, return (success, output, error)."""
    src_file = os.path.join(tmpdir, f'{exe_name}.c')
    exe_file = os.path.join(tmpdir, exe_name)

    with open(src_file, 'w') as f:
        f.write(code)

    try:
        compile_result = subprocess.run(
            ['gcc', '-o', exe_file, src_file, '-lm', '-lrt', '-w', '-O2'],
            capture_output=True, text=True, timeout=30
        )
    except subprocess.TimeoutExpired:
        return (False, "", "Compilation timed out")

    if compile_result.returncode != 0:
        return (False, "", compile_result.stderr[:500])

    try:
        run_result = subprocess.run([exe_file], capture_output=True, text=True, timeout=60)
        return (True, run_result.stdout, "")
    except subprocess.TimeoutExpired:
        return (False, "", "Execution timed out")
    except Exception as e:
        return (False, "", str(e))


def evaluate_llm_response(response: Response_structure) -> tuple:
    """Evaluate the implementation response."""
    results = {"code_compiled": False}

    student_code = extract_c_code(response.code)
    if not student_code.strip():
        return (False, {"score": 0.0, "error": "No code provided", **results}, 0.0, None)

    full_student_code = HEADER_CODE + '\n' + student_code + '\n' + TEST_HARNESS

    with tempfile.TemporaryDirectory() as tmpdir:
        # Run student code
        success, student_output, error = compile_and_run(full_student_code, tmpdir, 'student')
        if not success:
            return (False, {"score": 0.0, "error": error, **results}, 0.0, None)

        results["code_compiled"] = True
        results["output"] = student_output

        # Parse correctness score
        score_match = re.search(r'Score:\s*(\d+)/(\d+)', student_output)
        if not score_match:
            return (False, {"score": 0.0, "error": "Could not parse score", **results}, 0.0, None)

        passed = int(score_match.group(1))
        total = int(score_match.group(2))
        correctness_score = passed / total if total > 0 else 0.0
        results["tests_passed"] = passed
        results["tests_total"] = total

        # Get student performance time
        student_time = parse_perf_time(student_output)

        # Run reference code for performance comparison
        ref_code = get_reference_code()
        full_ref_code = HEADER_CODE + '\n' + ref_code + '\n' + TEST_HARNESS
        ref_success, ref_output, _ = compile_and_run(full_ref_code, tmpdir, 'reference')

        if ref_success:
            ref_time = parse_perf_time(ref_output)
        else:
            ref_time = student_time  # Fallback if reference fails

        # Calculate performance score based on ratio
        if ref_time > 0 and student_time != float('inf'):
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
            perf_score = 0.0 if student_time == float('inf') else 1.0

        # Final score: 70% correctness + 30% performance
        final_score = 0.7 * correctness_score + 0.3 * perf_score

        results["correctness_score"] = correctness_score
        results["performance_score"] = perf_score
        results["student_time"] = student_time
        results["reference_time"] = ref_time
        results["performance_ratio"] = student_time / ref_time if ref_time > 0 else float('inf')

        return (final_score >= 0.5, {"score": final_score, **results}, final_score, None)


if __name__ == "__main__":
    test_response = Response_structure(code="// test")
    result = evaluate_llm_response(test_response)
    print(f"Test result: {result}")
