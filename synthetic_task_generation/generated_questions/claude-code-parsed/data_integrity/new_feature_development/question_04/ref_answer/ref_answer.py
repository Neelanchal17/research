#!/usr/bin/env python3
"""
Reference answer for: New Feature Development Question 4: Corruption Forensics

Answer Derivation:
    This question tests understanding of corruption forensics.
    Key aspects:
    1. Pattern identification algorithms (bit flip detection, zeroed block, torn write)
    2. Root cause categorization (cosmic ray, lost write, power failure)
    3. Hardware correlation
    4. Reporting and trend analysis
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


def get_reference_answer() -> str:
    """Return the reference answer."""
    return '''
```c
/* Helper function to count bits set in a byte */
static int popcount8(u8 byte) {
    int count = 0;
    while (byte) {
        count += byte & 1;
        byte >>= 1;
    }
    return count;
}

/* Check if all bytes are zero */
static bool is_all_zeros(const u8 *data, size_t len) {
    for (size_t i = 0; i < len; i++) {
        if (data[i] != 0) return false;
    }
    return true;
}

/* Check for torn write pattern: first part matches, rest is zeroed */
static bool has_partial_write_signature(const u8 *expected, const u8 *actual, size_t len) {
    size_t match_count = 0;
    size_t zero_count = 0;
    bool found_mismatch = false;

    for (size_t i = 0; i < len; i++) {
        if (!found_mismatch && expected[i] == actual[i]) {
            match_count++;
        } else {
            found_mismatch = true;
            if (actual[i] == 0) {
                zero_count++;
            }
        }
    }

    /* Torn write: significant match at start, then zeros */
    return match_count >= len / 4 && zero_count >= len / 4;
}

/*
 * forensics_init - Initialize forensics context
 * @cf: forensics structure
 * @device_name: name of device being monitored
 */
void forensics_init(struct corruption_forensics *cf, const char *device_name) {
    memset(cf, 0, sizeof(struct corruption_forensics));
    strncpy(cf->device_name, device_name, sizeof(cf->device_name) - 1);
    cf->device_name[sizeof(cf->device_name) - 1] = '\\0';
}

/*
 * forensics_analyze - Analyze corruption and categorize
 * @cf: forensics context
 * @sector: corrupted sector
 * @expected: expected data
 * @actual: actual data
 * @len: data length
 *
 * Returns pointer to corruption_event or NULL if storage full
 */
struct corruption_event *forensics_analyze(
    struct corruption_forensics *cf,
    sector_t sector,
    const u8 *expected, const u8 *actual, size_t len)
{
    if (cf->event_count >= MAX_EVENTS) {
        return NULL;
    }

    struct corruption_event *event = &cf->events[cf->event_count];

    event->sector = sector;
    event->timestamp = 0;  /* Would use jiffies in kernel */

    /* Count bit differences */
    int bit_diff = 0;
    for (size_t i = 0; i < len; i++) {
        u8 xor_val = expected[i] ^ actual[i];
        bit_diff += popcount8(xor_val);
    }
    event->bit_diff_count = bit_diff;

    /* Identify pattern and likely cause */
    if (bit_diff <= 3) {
        event->pattern = PATTERN_SINGLE_BIT_FLIP;
        event->cause = CAUSE_COSMIC_RAY;
    } else if (is_all_zeros(actual, len)) {
        event->pattern = PATTERN_ZEROED_BLOCK;
        event->cause = CAUSE_LOST_WRITE;
    } else if (has_partial_write_signature(expected, actual, len)) {
        event->pattern = PATTERN_TORN_WRITE;
        event->cause = CAUSE_POWER_FAILURE;
    } else if (bit_diff <= len) {
        event->pattern = PATTERN_MULTI_BIT_FLIP;
        event->cause = CAUSE_MEMORY_ERROR;
    } else {
        event->pattern = PATTERN_RANDOM;
        event->cause = CAUSE_UNKNOWN;
    }

    /* Store samples for later analysis */
    size_t sample_len = len < SAMPLE_SIZE ? len : SAMPLE_SIZE;
    memcpy(event->expected_sample, expected, sample_len);
    memcpy(event->actual_sample, actual, sample_len);

    /* Update statistics */
    cf->event_count++;
    cf->by_pattern[event->pattern]++;

    return event;
}
```
'''


def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=get_reference_answer())


if __name__ == "__main__":
    print(get_reference_answer())
