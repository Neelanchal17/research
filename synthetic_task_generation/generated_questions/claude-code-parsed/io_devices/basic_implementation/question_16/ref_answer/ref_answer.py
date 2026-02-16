#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 16: Interrupt Vector Table Manager
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void irq_init(struct irq_controller *ic, int num_vectors) {
    ic->num_vectors = (num_vectors > MAX_VECTORS) ? MAX_VECTORS : num_vectors;
    ic->registered_count = 0;
    for (int i = 0; i < MAX_VECTORS; i++) {
        ic->handlers[i] = NULL;
    }
}

bool irq_register_handler(struct irq_controller *ic, int vector, irq_handler_t handler) {
    if (vector < 0 || vector >= ic->num_vectors) {
        return false;
    }
    if (ic->handlers[vector] != NULL) {
        return false;  /* Already registered */
    }
    ic->handlers[vector] = handler;
    ic->registered_count++;
    return true;
}

bool irq_unregister_handler(struct irq_controller *ic, int vector) {
    if (vector < 0 || vector >= ic->num_vectors) {
        return false;
    }
    if (ic->handlers[vector] == NULL) {
        return false;
    }
    ic->handlers[vector] = NULL;
    ic->registered_count--;
    return true;
}

int irq_trigger(struct irq_controller *ic, int vector) {
    if (vector < 0 || vector >= ic->num_vectors) {
        return -1;
    }
    if (ic->handlers[vector] == NULL) {
        return -1;
    }
    return ic->handlers[vector](vector);
}

int irq_get_registered_count(struct irq_controller *ic) {
    return ic->registered_count;
}

bool irq_has_handler(struct irq_controller *ic, int vector) {
    if (vector < 0 || vector >= ic->num_vectors) {
        return false;
    }
    return ic->handlers[vector] != NULL;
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
