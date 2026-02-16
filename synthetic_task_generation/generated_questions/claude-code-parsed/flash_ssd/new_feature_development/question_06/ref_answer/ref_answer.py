#!/usr/bin/env python3
"""
Reference answer for: Flash SSD New Feature - Question 06
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
#define MAX_NS 16

void nsm_init(NamespaceManager *nm, int total_blocks, int pages_per_block) {
    nm->total_blocks = total_blocks;
    nm->pages_per_block = pages_per_block;
    nm->max_ns = MAX_NS;
    nm->allocated_blocks = 0;
    nm->namespaces = (Namespace *)calloc(MAX_NS, sizeof(Namespace));
    for (int i = 0; i < MAX_NS; i++) {
        nm->namespaces[i].active = false;
        nm->namespaces[i].nsid = 0;
        nm->namespaces[i].data = NULL;
    }
}

int nsm_create(NamespaceManager *nm, int size_blocks, const char *name) {
    if (nm->allocated_blocks + size_blocks > nm->total_blocks) return -1;
    int nsid = -1;
    for (int i = 0; i < nm->max_ns; i++) {
        if (!nm->namespaces[i].active) {
            nsid = i + 1;
            nm->namespaces[i].nsid = nsid;
            nm->namespaces[i].size_blocks = size_blocks;
            strncpy(nm->namespaces[i].name, name, 63);
            nm->namespaces[i].name[63] = 0;
            nm->namespaces[i].active = true;
            nm->namespaces[i].data = (char **)calloc(size_blocks, sizeof(char *));
            nm->allocated_blocks += size_blocks;
            break;
        }
    }
    return nsid;
}

bool nsm_delete(NamespaceManager *nm, int nsid) {
    if (nsid < 1 || nsid > nm->max_ns) return false;
    int idx = nsid - 1;
    if (!nm->namespaces[idx].active) return false;
    nm->allocated_blocks -= nm->namespaces[idx].size_blocks;
    if (nm->namespaces[idx].data) {
        for (int i = 0; i < nm->namespaces[idx].size_blocks; i++) {
            if (nm->namespaces[idx].data[i]) free(nm->namespaces[idx].data[i]);
        }
        free(nm->namespaces[idx].data);
    }
    nm->namespaces[idx].active = false;
    nm->namespaces[idx].data = NULL;
    return true;
}

bool nsm_resize(NamespaceManager *nm, int nsid, int new_size) {
    if (nsid < 1 || nsid > nm->max_ns) return false;
    int idx = nsid - 1;
    if (!nm->namespaces[idx].active) return false;
    int diff = new_size - nm->namespaces[idx].size_blocks;
    if (nm->allocated_blocks + diff > nm->total_blocks) return false;
    nm->namespaces[idx].data = (char **)realloc(nm->namespaces[idx].data, new_size * sizeof(char *));
    nm->namespaces[idx].size_blocks = new_size;
    nm->allocated_blocks += diff;
    return true;
}

bool nsm_write(NamespaceManager *nm, int nsid, int lba, const char *data) {
    if (nsid < 1 || nsid > nm->max_ns) return false;
    int idx = nsid - 1;
    if (!nm->namespaces[idx].active) return false;
    if (lba < 0 || lba >= nm->namespaces[idx].size_blocks) return false;
    if (nm->namespaces[idx].data[lba]) free(nm->namespaces[idx].data[lba]);
    nm->namespaces[idx].data[lba] = strdup(data);
    return true;
}

char* nsm_read(NamespaceManager *nm, int nsid, int lba) {
    if (nsid < 1 || nsid > nm->max_ns) return NULL;
    int idx = nsid - 1;
    if (!nm->namespaces[idx].active) return NULL;
    if (lba < 0 || lba >= nm->namespaces[idx].size_blocks) return NULL;
    return nm->namespaces[idx].data[lba];
}

int* nsm_list(NamespaceManager *nm, int *count) {
    *count = 0;
    for (int i = 0; i < nm->max_ns; i++) {
        if (nm->namespaces[i].active) (*count)++;
    }
    int *list = (int *)malloc((*count) * sizeof(int));
    int j = 0;
    for (int i = 0; i < nm->max_ns; i++) {
        if (nm->namespaces[i].active) {
            list[j++] = nm->namespaces[i].nsid;
        }
    }
    return list;
}

void nsm_destroy(NamespaceManager *nm) {
    for (int i = 0; i < nm->max_ns; i++) {
        if (nm->namespaces[i].active && nm->namespaces[i].data) {
            for (int j = 0; j < nm->namespaces[i].size_blocks; j++) {
                if (nm->namespaces[i].data[j]) free(nm->namespaces[i].data[j]);
            }
            free(nm->namespaces[i].data);
        }
    }
    free(nm->namespaces);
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
