#!/usr/bin/env python3
"""
Reference answer for: Basic Implementation Question 11: Roll Forward Recovery
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void recovery_init(RecoveryContext *rc, size_t seg_size, size_t blk_size) {
    rc->segment_size = seg_size;
    rc->block_size = blk_size;
    rc->header_size = sizeof(SegmentHeader);
}

uint32_t recovery_checksum(const uint8_t *data, size_t len) {
    uint32_t sum = 0;
    for (size_t i = 0; i < len; i++) {
        sum += data[i];
    }
    return sum;
}

bool recovery_validate_segment(RecoveryContext *rc, const uint8_t *segment,
                               uint32_t expected_seq) {
    SegmentHeader hdr;
    if (!recovery_parse_header(segment, &hdr)) {
        return false;
    }

    /* Check magic number */
    if (hdr.magic != SEGMENT_MAGIC) {
        return false;
    }

    /* Check sequence number */
    if (hdr.seq_num != expected_seq) {
        return false;
    }

    /* Verify checksum of data blocks */
    const uint8_t *data_start = segment + rc->header_size;
    size_t data_len = hdr.num_blocks * rc->block_size;
    uint32_t computed_checksum = recovery_checksum(data_start, data_len);

    if (computed_checksum != hdr.checksum) {
        return false;
    }

    return true;
}

void recovery_create_header(SegmentHeader *hdr, uint32_t seq, uint32_t checksum, uint32_t blocks) {
    hdr->magic = SEGMENT_MAGIC;
    hdr->seq_num = seq;
    hdr->checksum = checksum;
    hdr->num_blocks = blocks;
}

bool recovery_parse_header(const uint8_t *segment, SegmentHeader *hdr) {
    if (segment == NULL || hdr == NULL) {
        return false;
    }

    memcpy(hdr, segment, sizeof(SegmentHeader));
    return true;
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
