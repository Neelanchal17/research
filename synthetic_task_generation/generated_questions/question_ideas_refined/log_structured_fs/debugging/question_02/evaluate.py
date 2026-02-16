#!/usr/bin/env python3
#!/usr/bin/env python3
"""
Evaluation script for: LFS Checkpoint Recovery Bug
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

#define MAX_INODES 1024

typedef struct {
    uint64_t cp_timestamp;
    uint64_t cp_imap_addr;
    uint64_t cp_segment_usage;
    uint32_t cp_checksum;
} checkpoint_t;

typedef struct {
    uint64_t im_inode_addr[MAX_INODES];
} imap_t;

typedef struct lfs {
    imap_t *imap;
    void *segment_usage;
} lfs_t;

/* Mock state for testing */
static checkpoint_t mock_cp1 = {100, 1000, 2000, 0};
static checkpoint_t mock_cp2 = {200, 1001, 2001, 0};
static int cp1_valid = 1, cp2_valid = 1;
static imap_t mock_imap;

void read_checkpoint(lfs_t *lfs, int idx, checkpoint_t *cp) {
    (void)lfs;
    if (idx == 0) *cp = mock_cp1;
    else *cp = mock_cp2;
}

int verify_checksum(checkpoint_t *cp) {
    if (cp->cp_timestamp == mock_cp1.cp_timestamp) return cp1_valid ? 0 : -1;
    if (cp->cp_timestamp == mock_cp2.cp_timestamp) return cp2_valid ? 0 : -1;
    return -1;
}

void *read_block(lfs_t *lfs, uint64_t addr) {
    (void)lfs;
    (void)addr;
    return &mock_imap;
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 3;
    lfs_t lfs = {0};

    printf("Test 1: Selects newer valid checkpoint... ");
    {
        cp1_valid = 1; cp2_valid = 1;
        mock_cp1.cp_timestamp = 100;
        mock_cp2.cp_timestamp = 200;
        lfs.imap = NULL;
        int ret = lfs_recover(&lfs);
        if (ret == 0 && lfs.imap != NULL) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (ret=%d, imap=%p)\\n", ret, (void*)lfs.imap);
        }
    }

    printf("Test 2: Falls back to older when newer corrupted... ");
    {
        cp1_valid = 1; cp2_valid = 0;  /* cp2 corrupted */
        mock_cp1.cp_timestamp = 100;
        mock_cp2.cp_timestamp = 200;
        lfs.imap = NULL;
        int ret = lfs_recover(&lfs);
        if (ret == 0 && lfs.imap != NULL) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (should fall back to cp1)\\n");
        }
    }

    printf("Test 3: Returns error when both checkpoints corrupted... ");
    {
        cp1_valid = 0; cp2_valid = 0;  /* Both corrupted */
        lfs.imap = NULL;
        int ret = lfs_recover(&lfs);
        if (ret != 0) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (should return error)\\n");
        }
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
'''

MCQ_ANSWER = "A"

def extract_c_code(response: str) -> str:
    pattern = r'