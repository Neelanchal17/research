#!/usr/bin/env python3
"""
Reference answer for: RAID Adaptive Stripe Size
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void adaptive_init(AdaptiveRAID *array) {
    memset(array, 0, sizeof(AdaptiveRAID));
    array->current_stripe_size = DEFAULT_STRIPE_SIZE;
    array->history_count = 0;
    array->sequential_count = 0;
    array->random_count = 0;
    array->total_ios = 0;
    array->size_changes = 0;
}

void adaptive_record_io(AdaptiveRAID *array, int block, int size) {
    bool is_sequential = false;

    if (array->history_count > 0) {
        IORecord *last = &array->history[(array->history_count - 1) % HISTORY_SIZE];
        /* Sequential if within expected range of last I/O */
        if (block >= last->last_block &&
            block <= last->last_block + last->size + 4) {
            is_sequential = true;
        }
    }

    /* Add to history */
    int idx = array->history_count % HISTORY_SIZE;
    array->history[idx].size = size;
    array->history[idx].sequential = is_sequential;
    array->history[idx].last_block = block;
    array->history_count++;

    if (is_sequential) {
        array->sequential_count++;
    } else {
        array->random_count++;
    }
    array->total_ios++;
}

int adaptive_recommend_size(AdaptiveRAID *array) {
    if (array->total_ios == 0) {
        return DEFAULT_STRIPE_SIZE;
    }

    int seq_ratio = adaptive_seq_ratio(array);

    /* Calculate average I/O size from history */
    int total_size = 0;
    int count = array->history_count < HISTORY_SIZE ?
                array->history_count : HISTORY_SIZE;

    for (int i = 0; i < count; i++) {
        total_size += array->history[i].size;
    }
    int avg_size = count > 0 ? total_size / count : DEFAULT_STRIPE_SIZE;

    int recommended;

    if (seq_ratio > 70) {
        /* Mostly sequential: use larger stripes */
        recommended = avg_size * 4;
        if (recommended < DEFAULT_STRIPE_SIZE * 2) {
            recommended = DEFAULT_STRIPE_SIZE * 2;
        }
    } else if (seq_ratio < 30) {
        /* Mostly random: use smaller stripes */
        recommended = avg_size;
        if (recommended > DEFAULT_STRIPE_SIZE / 2) {
            recommended = DEFAULT_STRIPE_SIZE / 2;
        }
    } else {
        /* Mixed: use default */
        recommended = DEFAULT_STRIPE_SIZE;
    }

    /* Clamp to valid range */
    if (recommended < MIN_STRIPE_SIZE) recommended = MIN_STRIPE_SIZE;
    if (recommended > MAX_STRIPE_SIZE) recommended = MAX_STRIPE_SIZE;

    return recommended;
}

int adaptive_apply_size(AdaptiveRAID *array) {
    int new_size = adaptive_recommend_size(array);
    if (new_size != array->current_stripe_size) {
        array->current_stripe_size = new_size;
        array->size_changes++;
        return 1;
    }
    return 0;
}

int adaptive_current_size(AdaptiveRAID *array) {
    return array->current_stripe_size;
}

int adaptive_seq_ratio(AdaptiveRAID *array) {
    if (array->total_ios == 0) {
        return 50;  /* Unknown, assume mixed */
    }
    return (array->sequential_count * 100) / array->total_ios;
}

void adaptive_reset_stats(AdaptiveRAID *array) {
    array->history_count = 0;
    array->sequential_count = 0;
    array->random_count = 0;
    array->total_ios = 0;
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
