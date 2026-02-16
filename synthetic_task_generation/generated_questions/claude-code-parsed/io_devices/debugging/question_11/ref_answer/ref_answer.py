#!/usr/bin/env python3
"""
Reference answer for: Interrupt Livelock
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

MCQ_ANSWER = "B"

REFERENCE_CODE = '''
void network_interrupt_handler(struct device *dev) {
    int budget = 64;  /* Process up to 64 packets per interrupt */
    int processed = 0;

    uint32_t status = read_reg(dev, INT_STATUS);

    /* Acknowledge interrupts immediately */
    write_reg(dev, INT_STATUS, status);

    while (status & RX_READY && processed < budget) {
        process_rx_packet(dev);
        processed++;
        status = read_reg(dev, INT_STATUS);
    }

    /* If more work remains, rely on next interrupt */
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
