#!/usr/bin/env python3
#!/usr/bin/env python3
"""
Evaluation script for: RAID-5 Write Coalescing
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

#define MAX_STRIPES 64
#define CHUNK_SIZE 64

typedef struct {
    int num_disks;
    uint64_t pending_bitmap[MAX_STRIPES];
    char data[MAX_STRIPES][8][CHUNK_SIZE];
} coalesce_buffer_t;

void init_buffer(coalesce_buffer_t *buf, int num_disks) {
    memset(buf, 0, sizeof(*buf));
    buf->num_disks = num_disks;
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 4;
    coalesce_buffer_t buf;

    printf("Test 1: Add write sets bitmap... ");
    {
        init_buffer(&buf, 4);
        char data[CHUNK_SIZE] = "test";
        add_to_coalesce_buffer(&buf, 0, 1, data);
        if (buf.pending_bitmap[0] & (1ULL << 1)) { printf("PASS\\n"); passed++; }
        else printf("FAIL (bitmap not set)\\n");
    }

    printf("Test 2: Partial stripe not ready... ");
    {
        init_buffer(&buf, 4);
        char data[CHUNK_SIZE] = "test";
        add_to_coalesce_buffer(&buf, 0, 0, data);
        if (!should_flush(&buf, 0)) { printf("PASS\\n"); passed++; }
        else printf("FAIL (should not flush partial)\\n");
    }

    printf("Test 3: Full stripe ready to flush... ");
    {
        init_buffer(&buf, 4);
        char data[CHUNK_SIZE] = "test";
        add_to_coalesce_buffer(&buf, 0, 0, data);
        add_to_coalesce_buffer(&buf, 0, 1, data);
        add_to_coalesce_buffer(&buf, 0, 2, data);
        if (should_flush(&buf, 0)) { printf("PASS\\n"); passed++; }
        else printf("FAIL (should flush full stripe)\\n");
    }

    printf("Test 4: Data stored in buffer... ");
    {
        init_buffer(&buf, 4);
        char data[CHUNK_SIZE] = "stored_data";
        add_to_coalesce_buffer(&buf, 1, 2, data);
        if (memcmp(buf.data[1][2], "stored_data", 11) == 0) { printf("PASS\\n"); passed++; }
        else printf("FAIL (data not stored)\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
'''

def extract_c_code(response: str) -> str:
    pattern = r'