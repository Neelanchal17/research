#!/usr/bin/env python3
#!/usr/bin/env python3
"""
Evaluation script for: LFS Segment Victim Selection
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

typedef struct segment {
    uint32_t s_num;
    uint32_t s_valid_blocks;
    uint32_t s_total_blocks;
    uint64_t s_age;
} segment_t;

double segment_cost_benefit(segment_t *seg) {
    if (seg->s_valid_blocks == seg->s_total_blocks) return -1.0;
    double utilization = (double)seg->s_valid_blocks / seg->s_total_blocks;
    double free_space = 1.0 - utilization;
    double age = (double)seg->s_age;
    return (free_space * age) / (1.0 + seg->s_valid_blocks);
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 4;

    printf("Test 1: Selects segment with highest cost-benefit... ");
    {
        segment_t segs[3] = {
            {0, 50, 100, 10},   /* 50% full, age 10 */
            {1, 20, 100, 100},  /* 20% full, age 100 - best candidate */
            {2, 80, 100, 5}     /* 80% full, age 5 */
        };
        segment_t *victim = select_victim(segs, 3);
        if (victim && victim->s_num == 1) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (got seg %d)\\n", victim ? victim->s_num : -1);
        }
    }

    printf("Test 2: Returns NULL when all segments full... ");
    {
        segment_t segs[2] = {
            {0, 100, 100, 10},
            {1, 100, 100, 20}
        };
        segment_t *victim = select_victim(segs, 2);
        if (victim == NULL) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 3: Prefers old empty segments... ");
    {
        segment_t segs[2] = {
            {0, 0, 100, 1000},   /* Empty, very old */
            {1, 50, 100, 10}     /* Half full, young */
        };
        segment_t *victim = select_victim(segs, 2);
        if (victim && victim->s_num == 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 4: Handles single segment... ");
    {
        segment_t segs[1] = {{0, 30, 100, 50}};
        segment_t *victim = select_victim(segs, 1);
        if (victim && victim->s_num == 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
'''

def extract_c_code(response: str) -> str:
    pattern = r'