#!/usr/bin/env python3
#!/usr/bin/env python3
"""Evaluation for adaptive LFS garbage collection."""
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

#define GC_NONE       0
#define GC_BACKGROUND 1
#define GC_FOREGROUND 2
#define HIGH_WATERMARK 20
#define LOW_WATERMARK  30
#define URGENT_THRESHOLD 5

typedef struct {
    int total_segments;
    int free_segments;
    int cleaning_in_progress;
} lfs_t;

/* Mock - simulates cleaning one segment */
void clean_segment(lfs_t *fs) {
    if (fs->free_segments < fs->total_segments) {
        fs->free_segments++;
    }
}

lfs_t *lfs_create(int total) {
    lfs_t *fs = calloc(1, sizeof(*fs));
    fs->total_segments = total;
    fs->free_segments = total / 2;
    return fs;
}
'''

TEST_HARNESS = '''
int main(void) {
    int passed = 0, total = 4;

    printf("Test 1: No GC when above high watermark... ");
    {
        lfs_t *fs = lfs_create(100);
        fs->free_segments = HIGH_WATERMARK + 5;
        int mode = adaptive_gc_check(fs);
        if (mode == GC_NONE) { printf("PASS\\n"); passed++; }
        else printf("FAIL (mode=%d)\\n", mode);
    }

    printf("Test 2: Background GC below high watermark... ");
    {
        lfs_t *fs = lfs_create(100);
        fs->free_segments = HIGH_WATERMARK - 5;
        int mode = adaptive_gc_check(fs);
        if (mode == GC_BACKGROUND) { printf("PASS\\n"); passed++; }
        else printf("FAIL (mode=%d)\\n", mode);
    }

    printf("Test 3: Foreground GC at urgent threshold... ");
    {
        lfs_t *fs = lfs_create(100);
        fs->free_segments = URGENT_THRESHOLD - 1;
        int mode = adaptive_gc_check(fs);
        if (mode == GC_FOREGROUND) { printf("PASS\\n"); passed++; }
        else printf("FAIL (mode=%d)\\n", mode);
    }

    printf("Test 4: Foreground GC cleans to low watermark... ");
    {
        lfs_t *fs = lfs_create(100);
        fs->free_segments = 3;
        int cleaned = adaptive_gc_foreground(fs);
        if (fs->free_segments >= LOW_WATERMARK && cleaned > 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL (free=%d, cleaned=%d)\\n", fs->free_segments, cleaned);
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
'''

def extract_c_code(response: str) -> str:
    pattern = r'