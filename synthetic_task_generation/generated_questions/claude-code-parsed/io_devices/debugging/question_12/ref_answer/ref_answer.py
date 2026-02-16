#!/usr/bin/env python3
"""
Reference answer for: DMA Using Virtual Address Instead of Physical
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
int do_dma_read(struct device *dev, void *buffer, size_t size) {
    /* Map buffer for DMA - get physical/bus address */
    dma_addr_t dma_addr = dma_map_single(dev->dma_dev, buffer, size, DMA_FROM_DEVICE);
    if (dma_mapping_error(dev->dma_dev, dma_addr)) {
        return -1;
    }

    dev->dma_addr = dma_addr;
    dev->dma_size = size;

    /* Start DMA */
    write_reg(dev, DMA_CONTROL, DMA_START);

    /* Wait for completion */
    while (!(read_reg(dev, DMA_STATUS) & DMA_COMPLETE)) {
        /* Polling */
    }

    /* Unmap after DMA complete */
    dma_unmap_single(dev->dma_dev, dma_addr, size, DMA_FROM_DEVICE);

    return 0;
}
'''

def get_reference_answer() -> dict:
    """Return the reference answer."""
    return {
        "answer": MCQ_ANSWER,
        "code": REFERENCE_CODE
    }

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(answer=MCQ_ANSWER, code=REFERENCE_CODE)

if __name__ == "__main__":
    ans = get_reference_answer()
    print(f"MCQ Answer: {ans['answer']}")
    print(f"Reference Code:\n{ans['code']}")
