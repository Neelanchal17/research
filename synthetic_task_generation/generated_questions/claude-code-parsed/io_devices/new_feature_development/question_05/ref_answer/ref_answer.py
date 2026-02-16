#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 3: DMA Controller
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void dma_init(struct dma_controller *dma, int num_channels,
              uint8_t *memory, size_t memory_size) {
    dma->num_channels = num_channels;
    dma->memory = memory;
    dma->memory_size = memory_size;
    dma->channels = (struct dma_channel *)malloc(num_channels * sizeof(struct dma_channel));
    for (int i = 0; i < num_channels; i++) {
        dma->channels[i].state = DMA_STATE_IDLE;
        dma->channels[i].bytes_transferred = 0;
    }
}

void dma_destroy(struct dma_controller *dma) {
    if (dma->channels) {
        free(dma->channels);
        dma->channels = NULL;
    }
}

int dma_setup_transfer(struct dma_controller *dma, int channel,
                       uint32_t src_addr, uint32_t dst_addr,
                       uint32_t length, int direction) {
    if (channel < 0 || channel >= dma->num_channels) {
        return -1;
    }
    /* Validate source address for MEM_TO_DEV */
    if (direction == DMA_DIR_MEM_TO_DEV) {
        if (src_addr >= dma->memory_size || src_addr + length > dma->memory_size) {
            return -1;
        }
    }
    /* Validate destination address for DEV_TO_MEM */
    if (direction == DMA_DIR_DEV_TO_MEM) {
        if (dst_addr >= dma->memory_size || dst_addr + length > dma->memory_size) {
            return -1;
        }
    }

    dma->channels[channel].src_addr = src_addr;
    dma->channels[channel].dst_addr = dst_addr;
    dma->channels[channel].length = length;
    dma->channels[channel].direction = direction;
    dma->channels[channel].state = DMA_STATE_IDLE;
    dma->channels[channel].bytes_transferred = 0;
    return 0;
}

int dma_start_transfer(struct dma_controller *dma, int channel) {
    if (channel < 0 || channel >= dma->num_channels) {
        return -1;
    }
    struct dma_channel *ch = &dma->channels[channel];
    ch->state = DMA_STATE_ACTIVE;

    /* Simulate immediate transfer completion for testing */
    if (ch->direction == DMA_DIR_MEM_TO_DEV) {
        memcpy(dma->memory + ch->dst_addr, dma->memory + ch->src_addr, ch->length);
    } else {
        memcpy(dma->memory + ch->dst_addr, dma->memory + ch->src_addr, ch->length);
    }
    ch->bytes_transferred = ch->length;
    ch->state = DMA_STATE_COMPLETE;
    return 0;
}

bool dma_is_complete(struct dma_controller *dma, int channel) {
    if (channel < 0 || channel >= dma->num_channels) {
        return false;
    }
    return dma->channels[channel].state == DMA_STATE_COMPLETE;
}

int dma_get_bytes_transferred(struct dma_controller *dma, int channel) {
    if (channel < 0 || channel >= dma->num_channels) {
        return -1;
    }
    return dma->channels[channel].bytes_transferred;
}

int dma_abort_transfer(struct dma_controller *dma, int channel) {
    if (channel < 0 || channel >= dma->num_channels) {
        return -1;
    }
    dma->channels[channel].state = DMA_STATE_IDLE;
    return 0;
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
