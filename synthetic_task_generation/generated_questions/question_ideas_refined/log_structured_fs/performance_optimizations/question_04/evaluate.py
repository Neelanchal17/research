#!/usr/bin/env python3
#!/usr/bin/env python3
"""
Evaluation script for: LFS Hot/Cold Data Separation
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

#define HOT 1
#define COLD 0
#define UPDATE_THRESHOLD 3

typedef struct segment {
    int id;
    int temperature;
    struct segment *next;
} segment_t;

typedef struct {
    int update_counts[1024];
    segment_t *hot_segments;
    segment_t *cold_segments;
} lfs_t;

segment_t hot_seg1 = {.id = 1, .temperature = HOT, .next = NULL};
segment_t hot_seg2 = {.id = 2, .temperature = HOT, .next = &hot_seg1};
segment_t cold_seg1 = {.id = 3, .temperature = COLD, .next = NULL};
segment_t cold_seg2 = {.id = 4, .temperature = COLD, .next = &cold_seg1};

void init_lfs(lfs_t *lfs) {
    memset(lfs->update_counts, 0, sizeof(lfs->update_counts));
    lfs->hot_segments = &hot_seg2;
    lfs->cold_segments = &cold_seg2;
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 4;
    lfs_t lfs;

    printf("Test 1: Cold block classification... ");
    {
        init_lfs(&lfs);
        lfs.update_counts[10] = 1;
        int temp = classify_block(&lfs, 10);
        if (temp == COLD) { printf("PASS\\n"); passed++; }
        else printf("FAIL (expected COLD for count=1)\\n");
    }

    printf("Test 2: Hot block classification... ");
    {
        init_lfs(&lfs);
        lfs.update_counts[20] = 5;
        int temp = classify_block(&lfs, 20);
        if (temp == HOT) { printf("PASS\\n"); passed++; }
        else printf("FAIL (expected HOT for count=5)\\n");
    }

    printf("Test 3: Select hot segment... ");
    {
        init_lfs(&lfs);
        segment_t *seg = select_segment(&lfs, HOT);
        if (seg != NULL && seg->temperature == HOT) { printf("PASS\\n"); passed++; }
        else printf("FAIL (should return hot segment)\\n");
    }

    printf("Test 4: Select cold segment... ");
    {
        init_lfs(&lfs);
        segment_t *seg = select_segment(&lfs, COLD);
        if (seg != NULL && seg->temperature == COLD) { printf("PASS\\n"); passed++; }
        else printf("FAIL (should return cold segment)\\n");
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
'''

def extract_c_code(response: str) -> str:
    pattern = r'