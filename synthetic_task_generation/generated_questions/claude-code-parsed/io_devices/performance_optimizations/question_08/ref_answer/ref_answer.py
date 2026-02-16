#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 8: Batched Command Submission
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void batch_init(struct batched_queue *q, int max_batch, int max_delay_us) {
    q->max_batch = max_batch;
    q->max_delay_us = max_delay_us;
    q->batch_count = 0;
    q->next_cmd_id = 0;
    q->completed_count = 0;
    q->total_commands = 0;
    q->total_submissions = 0;
    q->total_batch_size = 0;
}

int batch_submit_command(struct batched_queue *q, uint8_t *data, size_t size) {
    if (q->batch_count >= MAX_BATCH_SIZE) {
        batch_flush(q);
    }

    int cmd_id = q->next_cmd_id++;
    q->batch[q->batch_count].cmd_id = cmd_id;
    memcpy(q->batch[q->batch_count].data, data, size < 64 ? size : 64);
    q->batch_count++;
    q->total_commands++;

    /* Auto-flush when batch is full */
    if (q->batch_count >= q->max_batch) {
        batch_flush(q);
    }

    return cmd_id;
}

int batch_flush(struct batched_queue *q) {
    if (q->batch_count == 0) return 0;

    int flushed = q->batch_count;

    /* Submit batch to device */
    int submitted = sim_device_submit(q->batch, q->batch_count);

    /* Track completions */
    for (int i = 0; i < submitted; i++) {
        q->completed[q->completed_count++] = q->batch[i].cmd_id;
    }

    q->total_submissions++;
    q->total_batch_size += q->batch_count;
    q->batch_count = 0;

    return flushed;
}

double batch_get_efficiency(struct batched_queue *q) {
    if (q->total_submissions == 0) return 0.0;
    return 1.0 - ((double)q->total_submissions / q->total_commands);
}

int batch_get_submission_count(struct batched_queue *q) {
    return q->total_submissions;
}

int batch_poll_completions(struct batched_queue *q, int *ids, int max_ids) {
    int count = q->completed_count < max_ids ? q->completed_count : max_ids;
    for (int i = 0; i < count; i++) {
        ids[i] = q->completed[i];
    }
    q->completed_count = 0;  /* Reset after reading */
    return count;
}
'''

def get_reference_answer() -> str:
    """Return the reference implementation."""
    return REFERENCE_IMPLEMENTATION



def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())

if __name__ == "__main__":
    print(get_reference_answer())
