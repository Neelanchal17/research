#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 15: Simple DMA Controller Simulator
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void dma_init(struct dma_controller *dma, uint8_t *memory, uint32_t memory_size) {
    dma->memory = memory;
    dma->memory_size = memory_size;
    dma->next_transfer_id = 0;
    dma->active_transfer_id = -1;
    for (int i = 0; i < MAX_TRANSFERS; i++) {
        dma->transfers[i].id = -1;
        dma->transfers[i].state = TRANSFER_IDLE;
        dma->transfers[i].data = NULL;
    }
}

void dma_destroy(struct dma_controller *dma) {
    for (int i = 0; i < MAX_TRANSFERS; i++) {
        if (dma->transfers[i].data) {
            free(dma->transfers[i].data);
            dma->transfers[i].data = NULL;
        }
    }
}

int dma_setup_transfer(struct dma_controller *dma, uint32_t src_addr, int dst_device, uint32_t length) {
    if (src_addr + length > dma->memory_size) {
        return -1;
    }

    /* Find an empty slot */
    int slot = -1;
    for (int i = 0; i < MAX_TRANSFERS; i++) {
        if (dma->transfers[i].state == TRANSFER_IDLE) {
            slot = i;
            break;
        }
    }
    if (slot < 0) return -1;

    int tid = dma->next_transfer_id++;
    struct dma_transfer *t = &dma->transfers[slot];
    t->id = tid;
    t->state = TRANSFER_PENDING;
    t->src_addr = src_addr;
    t->dst_device = dst_device;
    t->length = length;
    t->bytes_transferred = 0;
    t->data = (uint8_t *)malloc(length);
    if (t->data) {
        memcpy(t->data, dma->memory + src_addr, length);
    }
    return tid;
}

static struct dma_transfer *find_transfer(struct dma_controller *dma, int transfer_id) {
    for (int i = 0; i < MAX_TRANSFERS; i++) {
        if (dma->transfers[i].id == transfer_id) {
            return &dma->transfers[i];
        }
    }
    return NULL;
}

bool dma_start_transfer(struct dma_controller *dma, int transfer_id) {
    struct dma_transfer *t = find_transfer(dma, transfer_id);
    if (!t || t->state != TRANSFER_PENDING) {
        return false;
    }
    t->state = TRANSFER_ACTIVE;
    dma->active_transfer_id = transfer_id;
    return true;
}

bool dma_is_complete(struct dma_controller *dma, int transfer_id) {
    struct dma_transfer *t = find_transfer(dma, transfer_id);
    if (!t) return false;
    return t->state == TRANSFER_COMPLETE;
}

uint8_t *dma_get_transferred_data(struct dma_controller *dma, int transfer_id, uint32_t *out_length) {
    struct dma_transfer *t = find_transfer(dma, transfer_id);
    if (!t || t->state != TRANSFER_COMPLETE) {
        if (out_length) *out_length = 0;
        return NULL;
    }
    if (out_length) *out_length = t->length;
    return t->data;
}

void dma_advance_time(struct dma_controller *dma, int cycles) {
    for (int i = 0; i < MAX_TRANSFERS; i++) {
        struct dma_transfer *t = &dma->transfers[i];
        if (t->state == TRANSFER_ACTIVE) {
            t->bytes_transferred += cycles;
            if (t->bytes_transferred >= t->length) {
                t->bytes_transferred = t->length;
                t->state = TRANSFER_COMPLETE;
            }
        }
    }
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
