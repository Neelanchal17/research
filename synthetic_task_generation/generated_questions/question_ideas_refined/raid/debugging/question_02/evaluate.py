#!/usr/bin/env python3
#!/usr/bin/env python3
"""
Evaluation script for: RAID-5 Rebuild Bug
"""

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

#define CHUNK_SIZE 4096

typedef struct raid5 {
    int num_disks;
    int num_stripes;
    void **disks;
} raid5_t;

/* Mock state for testing */
static int read_fail_disk = -1;
static int read_count = 0;
static int write_count = 0;
static char disk_data[4][CHUNK_SIZE];

int disk_read(void *disk, uint64_t offset, void *buf, size_t len) {
    (void)offset;
    int disk_idx = (int)(intptr_t)disk;
    read_count++;
    if (disk_idx == read_fail_disk) return -1;
    memcpy(buf, disk_data[disk_idx], len);
    return 0;
}

int disk_write(void *disk, uint64_t offset, const void *buf, size_t len) {
    (void)offset;
    (void)buf;
    (void)len;
    (void)disk;
    write_count++;
    return 0;
}

void xor_buffers(void *dst, const void *src, size_t len) {
    unsigned char *d = (unsigned char *)dst;
    const unsigned char *s = (const unsigned char *)src;
    for (size_t i = 0; i < len; i++) d[i] ^= s[i];
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 3;
    void *disks[4] = {(void*)0, (void*)1, (void*)2, (void*)3};
    raid5_t r = {.num_disks = 4, .num_stripes = 1, .disks = disks};

    /* Initialize test data */
    memset(disk_data[0], 0xAA, CHUNK_SIZE);
    memset(disk_data[1], 0xBB, CHUNK_SIZE);
    memset(disk_data[2], 0xCC, CHUNK_SIZE);
    memset(disk_data[3], 0xDD, CHUNK_SIZE);

    printf("Test 1: Successful rebuild when all reads succeed... ");
    {
        read_fail_disk = -1;
        read_count = 0;
        write_count = 0;
        int ret = raid5_rebuild(&r, 0);
        if (ret == 0 && write_count > 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (ret=%d, writes=%d)\\n", ret, write_count);
        }
    }

    printf("Test 2: Returns error when disk read fails... ");
    {
        read_fail_disk = 1;  /* Disk 1 will fail reads */
        read_count = 0;
        write_count = 0;
        int ret = raid5_rebuild(&r, 0);  /* Rebuild disk 0 */
        if (ret != 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (should return error on read failure)\\n");
        }
    }

    printf("Test 3: Reads from all non-failed disks... ");
    {
        read_fail_disk = -1;
        read_count = 0;
        int ret = raid5_rebuild(&r, 0);
        /* Should read from disks 1, 2, 3 (3 reads per stripe) */
        if (ret == 0 && read_count == 3) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (read_count=%d, expected 3)\\n", read_count);
        }
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
'''

MCQ_ANSWER = "A"

def extract_c_code(response: str) -> str:
    pattern = r'