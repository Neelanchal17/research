#!/usr/bin/env python3
"""Reference answer for: Basic Implementation Question 8: Inode Table Per Cylinder Group"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

def get_reference_answer() -> str:
    return """
#include <string.h>

void ffs_inode_init(struct ffs_inodes *fi) {
    memset(fi, 0, sizeof(*fi));
    fi->total_free = TOTAL_INODES;
    for (int i = 0; i < NUM_CG; i++) {
        fi->cg_tables[i].free_count = INODES_PER_CG;
        memset(fi->cg_tables[i].bitmap, 0, sizeof(fi->cg_tables[i].bitmap));
        for (int j = 0; j < INODES_PER_CG; j++) {
            fi->cg_tables[i].inodes[j].allocated = false;
        }
    }
}

int ffs_inode_cg(int inum) {
    return inum / INODES_PER_CG;
}

int ffs_inode_alloc(struct ffs_inodes *fi, int preferred_cg) {
    if (preferred_cg < 0 || preferred_cg >= NUM_CG) preferred_cg = 0;
    int cg = preferred_cg;
    for (int tries = 0; tries < NUM_CG; tries++) {
        if (fi->cg_tables[cg].free_count > 0) {
            for (int i = 0; i < INODES_PER_CG; i++) {
                int byte = i / 8;
                int bit = i % 8;
                if (!(fi->cg_tables[cg].bitmap[byte] & (1 << bit))) {
                    fi->cg_tables[cg].bitmap[byte] |= (1 << bit);
                    fi->cg_tables[cg].inodes[i].allocated = true;
                    fi->cg_tables[cg].free_count--;
                    fi->total_free--;
                    return cg * INODES_PER_CG + i;
                }
            }
        }
        cg = (cg + 1) % NUM_CG;
    }
    return -1;
}

void ffs_inode_free(struct ffs_inodes *fi, int inum) {
    int cg = ffs_inode_cg(inum);
    int idx = inum % INODES_PER_CG;
    if (cg < 0 || cg >= NUM_CG || idx < 0 || idx >= INODES_PER_CG) return;
    int byte = idx / 8;
    int bit = idx % 8;
    if (fi->cg_tables[cg].bitmap[byte] & (1 << bit)) {
        fi->cg_tables[cg].bitmap[byte] &= ~(1 << bit);
        fi->cg_tables[cg].inodes[idx].allocated = false;
        fi->cg_tables[cg].free_count++;
        fi->total_free++;
    }
}

struct inode* ffs_inode_get(struct ffs_inodes *fi, int inum) {
    int cg = ffs_inode_cg(inum);
    int idx = inum % INODES_PER_CG;
    if (cg < 0 || cg >= NUM_CG || idx < 0 || idx >= INODES_PER_CG) return 0;
    return &fi->cg_tables[cg].inodes[idx];
}
"""

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
