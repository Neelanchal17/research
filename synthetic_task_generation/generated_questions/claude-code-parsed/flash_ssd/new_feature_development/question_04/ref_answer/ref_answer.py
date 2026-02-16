#!/usr/bin/env python3
"""
Reference answer for: Flash SSD New Feature - Question 04
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void se_init(SecureErase *se, int num_blocks, int pages_per_block) {
    se->num_blocks = num_blocks;
    se->pages_per_block = pages_per_block;
    se->block_data = (char **)calloc(num_blocks, sizeof(char *));
    se->erased = (bool *)calloc(num_blocks, sizeof(bool));
    for (int i = 0; i < num_blocks; i++) {
        se->block_data[i] = (char *)malloc(pages_per_block * 4096);
        memset(se->block_data[i], 0xAA, pages_per_block * 4096); // Simulated data
        se->erased[i] = false;
    }
}

bool se_secure_erase_block(SecureErase *se, int block) {
    if (block < 0 || block >= se->num_blocks) return false;
    memset(se->block_data[block], 0xFF, se->pages_per_block * 4096);
    se->erased[block] = true;
    return true;
}

int se_secure_erase_range(SecureErase *se, int start_block, int count) {
    int erased = 0;
    for (int i = start_block; i < start_block + count && i < se->num_blocks; i++) {
        if (i >= 0 && se_secure_erase_block(se, i)) {
            erased++;
        }
    }
    return erased;
}

int se_full_sanitize(SecureErase *se, const char *method) {
    int passes = 1;
    if (strcmp(method, "dod") == 0) {
        passes = 3;
    } else if (strcmp(method, "gutmann") == 0) {
        passes = 35;
    }
    for (int p = 0; p < passes; p++) {
        for (int i = 0; i < se->num_blocks; i++) {
            se_secure_erase_block(se, i);
        }
    }
    return passes;
}

bool se_crypto_erase(SecureErase *se) {
    for (int i = 0; i < se->num_blocks; i++) {
        se->erased[i] = true;
    }
    return true;
}

bool se_verify_sanitization(SecureErase *se, int block) {
    if (block < 0 || block >= se->num_blocks) return false;
    if (!se->erased[block]) return false;
    char *data = se->block_data[block];
    for (int i = 0; i < se->pages_per_block * 4096; i++) {
        if (data[i] != (char)0xFF) return false;
    }
    return true;
}

void se_destroy(SecureErase *se) {
    for (int i = 0; i < se->num_blocks; i++) {
        if (se->block_data[i]) free(se->block_data[i]);
    }
    free(se->block_data);
    free(se->erased);
}
'''

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
