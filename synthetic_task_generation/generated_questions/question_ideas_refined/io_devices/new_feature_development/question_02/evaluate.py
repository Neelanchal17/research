#!/usr/bin/env python3
#!/usr/bin/env python3
"""Evaluation for hybrid polling/interrupt mode."""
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

#define MODE_INTERRUPT 0
#define MODE_POLLING   1
#define HIGH_THRESHOLD 32
#define LOW_THRESHOLD  8

typedef struct {
    int mode;                /* Current mode */
    int outstanding_ios;     /* Number of in-flight I/Os */
    int completions_ready;   /* Completions waiting */
    int poll_count;          /* Stats */
    int irq_count;           /* Stats */
} hybrid_queue_t;

void process_one_completion(hybrid_queue_t *q) {
    if (q->completions_ready > 0) {
        q->completions_ready--;
        q->outstanding_ios--;
    }
}

hybrid_queue_t *queue_create(void) {
    return calloc(1, sizeof(hybrid_queue_t));
}
'''

TEST_HARNESS = '''
int main(void) {
    int passed = 0, total = 4;

    printf("Test 1: Polling processes all completions... ");
    {
        hybrid_queue_t *q = queue_create();
        q->mode = MODE_POLLING;
        q->completions_ready = 5;
        q->outstanding_ios = 10;
        int processed = hybrid_poll(q);
        if (processed == 5 && q->completions_ready == 0) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 2: Switches to polling at high load... ");
    {
        hybrid_queue_t *q = queue_create();
        q->mode = MODE_INTERRUPT;
        q->outstanding_ios = HIGH_THRESHOLD + 10;
        hybrid_check_mode(q);
        if (q->mode == MODE_POLLING) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 3: Switches to interrupt at low load... ");
    {
        hybrid_queue_t *q = queue_create();
        q->mode = MODE_POLLING;
        q->outstanding_ios = LOW_THRESHOLD - 2;
        hybrid_check_mode(q);
        if (q->mode == MODE_INTERRUPT) {
            printf("PASS\\n"); passed++;
        } else printf("FAIL\\n");
    }

    printf("Test 4: hybrid_process uses current mode... ");
    {
        hybrid_queue_t *q = queue_create();
        q->mode = MODE_POLLING;
        q->completions_ready = 3;
        q->outstanding_ios = 5;
        int processed = hybrid_process(q);
        if (processed == 3) { printf("PASS\\n"); passed++; }
        else printf("FAIL (processed %d, expected 3)\\n", processed);
    }

    printf("\\nScore: %d/%d\\n", passed, total);
    return 0;
}
'''

def extract_c_code(response: str) -> str:
    pattern = r'