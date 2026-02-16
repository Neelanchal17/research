#!/usr/bin/env python3
#!/usr/bin/env python3
"""
Evaluation script for: Interrupt Coalescing Bug
"""

import subprocess
import tempfile
import re
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from output_structure import Response_structure


HEADER_CODE = '''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>

typedef enum { IRQ_NONE = 0, IRQ_HANDLED = 1 } irqreturn_t;

struct nvme_queue {
    volatile uint32_t *doorbell;
    uint16_t head;
    uint16_t tail;
    uint32_t irq_count;
    uint32_t poll_count;
};

#define IRQ_BUDGET 64

/* Mock state */
static int completions_pending = 0;
static int completions_processed = 0;

int has_completion(struct nvme_queue *q) {
    (void)q;
    return completions_pending > 0;
}

void process_completion(struct nvme_queue *q) {
    (void)q;
    if (completions_pending > 0) {
        completions_pending--;
        completions_processed++;
    }
}
'''

TEST_HARNESS = '''
int main() {
    int passed = 0, total = 3;
    struct nvme_queue q = {0};

    printf("Test 1: Processing limit enforced... ");
    {
        completions_pending = 100;
        completions_processed = 0;
        irqreturn_t ret = nvme_irq_handler(0, &q);
        if (completions_processed <= IRQ_BUDGET && ret == IRQ_HANDLED) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (processed %d, expected <= %d)\\n", completions_processed, IRQ_BUDGET);
        }
    }

    printf("Test 2: Returns IRQ_NONE when nothing to process... ");
    {
        completions_pending = 0;
        completions_processed = 0;
        irqreturn_t ret = nvme_irq_handler(0, &q);
        if (ret == IRQ_NONE) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (returned %d, expected IRQ_NONE)\\n", ret);
        }
    }

    printf("Test 3: Processes available completions up to budget... ");
    {
        completions_pending = 32;
        completions_processed = 0;
        irqreturn_t ret = nvme_irq_handler(0, &q);
        if (completions_processed == 32 && ret == IRQ_HANDLED) {
            printf("PASS\\n"); passed++;
        } else {
            printf("FAIL (processed %d, expected 32)\\n", completions_processed);
        }
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
'''

MCQ_ANSWER = "D"

def extract_c_code(response: str) -> str:
    pattern = r'