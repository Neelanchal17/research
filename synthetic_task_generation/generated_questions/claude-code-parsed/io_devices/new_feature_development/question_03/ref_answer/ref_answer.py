#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 2: Interrupt Handler Registration
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void ic_init(struct interrupt_controller *ic, int num_irq_lines) {
    ic->num_irq_lines = num_irq_lines;
    for (int i = 0; i < MAX_IRQ_LINES; i++) {
        ic->handlers[i] = NULL;
        ic->handler_data[i] = NULL;
        ic->enabled[i] = true;  /* Enable by default */
    }
}

int ic_register_handler(struct interrupt_controller *ic, int irq,
                        irq_handler_t handler, void *data) {
    if (irq < 0 || irq >= ic->num_irq_lines) {
        return -1;
    }
    if (ic->handlers[irq] != NULL) {
        return -1;  /* Already has a handler */
    }
    ic->handlers[irq] = handler;
    ic->handler_data[irq] = data;
    return 0;
}

int ic_unregister_handler(struct interrupt_controller *ic, int irq) {
    if (irq < 0 || irq >= ic->num_irq_lines) {
        return -1;
    }
    if (ic->handlers[irq] == NULL) {
        return -1;  /* No handler to unregister */
    }
    ic->handlers[irq] = NULL;
    ic->handler_data[irq] = NULL;
    return 0;
}

int ic_handle_interrupt(struct interrupt_controller *ic, int irq) {
    if (irq < 0 || irq >= ic->num_irq_lines) {
        return -1;
    }
    if (ic->handlers[irq] == NULL || !ic->enabled[irq]) {
        return -1;
    }
    ic->handlers[irq](irq, ic->handler_data[irq]);
    return 0;
}

int ic_enable_irq(struct interrupt_controller *ic, int irq) {
    if (irq < 0 || irq >= ic->num_irq_lines) {
        return -1;
    }
    ic->enabled[irq] = true;
    return 0;
}

int ic_disable_irq(struct interrupt_controller *ic, int irq) {
    if (irq < 0 || irq >= ic->num_irq_lines) {
        return -1;
    }
    ic->enabled[irq] = false;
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
