#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 12: Scatter-Gather DMA List
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void sg_init(struct scatter_gather_list *sg, int max_entries) {
    sg->max_entries = max_entries;
    sg->entry_count = 0;
    sg->entries = (struct sg_entry *)malloc(max_entries * sizeof(struct sg_entry));
}

void sg_destroy(struct scatter_gather_list *sg) {
    if (sg->entries) {
        free(sg->entries);
        sg->entries = NULL;
    }
}

bool sg_add_entry(struct scatter_gather_list *sg, uint64_t address, uint32_t length) {
    if (sg->entry_count >= sg->max_entries) {
        return false;
    }
    sg->entries[sg->entry_count].address = address;
    sg->entries[sg->entry_count].length = length;
    sg->entry_count++;
    return true;
}

struct sg_entry *sg_get_entries(struct scatter_gather_list *sg) {
    if (sg->entry_count == 0) {
        return NULL;
    }
    return sg->entries;
}

uint64_t sg_get_total_length(struct scatter_gather_list *sg) {
    uint64_t total = 0;
    for (int i = 0; i < sg->entry_count; i++) {
        total += sg->entries[i].length;
    }
    return total;
}

int sg_get_entry_count(struct scatter_gather_list *sg) {
    return sg->entry_count;
}

void sg_clear(struct scatter_gather_list *sg) {
    sg->entry_count = 0;
}

int sg_merge_adjacent(struct scatter_gather_list *sg) {
    if (sg->entry_count <= 1) {
        return 0;
    }

    /* First, sort entries by address using bubble sort */
    for (int i = 0; i < sg->entry_count - 1; i++) {
        for (int j = 0; j < sg->entry_count - 1 - i; j++) {
            if (sg->entries[j].address > sg->entries[j + 1].address) {
                struct sg_entry tmp = sg->entries[j];
                sg->entries[j] = sg->entries[j + 1];
                sg->entries[j + 1] = tmp;
            }
        }
    }

    /* Now merge adjacent entries */
    int saved = 0;
    int write_idx = 0;

    for (int i = 1; i < sg->entry_count; i++) {
        uint64_t end = sg->entries[write_idx].address + sg->entries[write_idx].length;
        if (end == sg->entries[i].address) {
            /* Adjacent, merge */
            sg->entries[write_idx].length += sg->entries[i].length;
            saved++;
        } else {
            /* Not adjacent, move to next write position */
            write_idx++;
            if (write_idx != i) {
                sg->entries[write_idx] = sg->entries[i];
            }
        }
    }

    sg->entry_count = write_idx + 1;
    return saved;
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
