#!/usr/bin/env python3
#!/usr/bin/env python3
"""Evaluation script for: I/O Request Merging"""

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

typedef struct {
    uint64_t sector;
    uint32_t count;
    void *data;
} io_request_t;
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 4;

    printf("Test 1: Adjacent requests can merge... ");
    {
        io_request_t r1 = {100, 8, NULL};
        io_request_t r2 = {108, 8, NULL};  /* Starts right after r1 */
        if (try_merge(&r1, &r2) == 1) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 2: Non-adjacent requests cannot merge... ");
    {
        io_request_t r1 = {100, 8, NULL};
        io_request_t r2 = {200, 8, NULL};  /* Gap */
        if (try_merge(&r1, &r2) == 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL\\n");
        }
    }

    printf("Test 3: Merge combines sectors... ");
    {
        io_request_t r1 = {100, 8, NULL};
        io_request_t r2 = {108, 4, NULL};
        merge_requests(&r1, &r2);
        if (r1.sector == 100 && r1.count == 12) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (sector=%lu, count=%u)\\n", r1.sector, r1.count);
        }
    }

    printf("Test 4: Cannot merge overlapping requests... ");
    {
        io_request_t r1 = {100, 10, NULL};
        io_request_t r2 = {105, 8, NULL};  /* Overlaps */
        if (try_merge(&r1, &r2) == 0) {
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