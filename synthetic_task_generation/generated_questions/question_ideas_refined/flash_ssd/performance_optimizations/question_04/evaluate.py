#!/usr/bin/env python3
#!/usr/bin/env python3
"""Evaluation script for: FTL Write Buffer Optimization"""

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

#define PAGE_SIZE 4096

typedef struct {
    uint8_t wb_data[PAGE_SIZE];
    int wb_used;
    int wb_page_writes;
} write_buffer_t;

int flash_write_count = 0;
void flash_write_page(uint8_t *data) {
    (void)data;
    flash_write_count++;
}

write_buffer_t *buffer_create(void) {
    return calloc(1, sizeof(write_buffer_t));
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 4;

    printf("Test 1: Small writes coalesce... ");
    {
        flash_write_count = 0;
        write_buffer_t *wb = buffer_create();
        uint8_t data[512];
        memset(data, 'A', 512);
        buffer_write(wb, data, 512);
        buffer_write(wb, data, 512);
        /* Should not flush yet - only 1024 bytes */
        if (flash_write_count == 0 && wb->wb_used == 1024) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (writes=%d, used=%d)\\n", flash_write_count, wb->wb_used);
        }
    }

    printf("Test 2: Flushes when buffer full... ");
    {
        flash_write_count = 0;
        write_buffer_t *wb = buffer_create();
        uint8_t data[1024];
        memset(data, 'B', 1024);
        for (int i = 0; i < 4; i++) {
            buffer_write(wb, data, 1024);
        }
        /* 4KB written, should trigger one flush */
        if (flash_write_count >= 1) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (writes=%d)\\n", flash_write_count);
        }
    }

    printf("Test 3: Explicit flush works... ");
    {
        flash_write_count = 0;
        write_buffer_t *wb = buffer_create();
        uint8_t data[100];
        buffer_write(wb, data, 100);
        buffer_flush(wb);
        if (flash_write_count == 1 && wb->wb_used == 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 4: Coalescing reduces writes... ");
    {
        flash_write_count = 0;
        write_buffer_t *wb = buffer_create();
        uint8_t data[512];
        /* Write 8KB in 512-byte chunks */
        for (int i = 0; i < 16; i++) {
            buffer_write(wb, data, 512);
        }
        buffer_flush(wb);
        /* Should need at most 2 page writes for 8KB */
        if (flash_write_count <= 2) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (got %d writes)\\n", flash_write_count);
        }
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
'''

def extract_c_code(response: str) -> str:
    pattern = r'