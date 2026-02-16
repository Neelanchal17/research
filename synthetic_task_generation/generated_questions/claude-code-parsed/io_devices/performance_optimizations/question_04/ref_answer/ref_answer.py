#!/usr/bin/env python3
"""
Reference answer for: Performance Optimization Question 4: I/O Request Merging
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure


REFERENCE_IMPLEMENTATION = '''
void merger_init(struct io_merger *m, uint32_t max_merge_size, uint32_t max_gap) {
    m->max_merge_size = max_merge_size;
    m->max_gap = max_gap;
    m->pending_count = 0;
    m->next_request_id = 0;
    m->total_submitted = 0;
    m->total_merged = 0;
    m->total_merged_size = 0;
}

void merger_submit(struct io_merger *m, uint64_t offset, uint32_t size, bool is_read) {
    if (m->pending_count < MAX_PENDING_REQUESTS) {
        m->pending[m->pending_count].offset = offset;
        m->pending[m->pending_count].size = size;
        m->pending[m->pending_count].is_read = is_read;
        m->pending[m->pending_count].request_id = m->next_request_id++;
        m->pending_count++;
        m->total_submitted++;
    }
}

static int compare_requests(const void *a, const void *b) {
    const struct io_request *ra = (const struct io_request *)a;
    const struct io_request *rb = (const struct io_request *)b;
    if (ra->is_read != rb->is_read) return ra->is_read ? -1 : 1;
    if (ra->offset < rb->offset) return -1;
    if (ra->offset > rb->offset) return 1;
    return 0;
}

int merger_flush(struct io_merger *m, struct merged_request *output, int max_output) {
    if (m->pending_count == 0) return 0;

    /* Sort by type then offset */
    qsort(m->pending, m->pending_count, sizeof(struct io_request), compare_requests);

    int output_count = 0;

    for (int i = 0; i < m->pending_count && output_count < max_output; ) {
        struct merged_request *mr = &output[output_count];
        mr->offset = m->pending[i].offset;
        mr->size = m->pending[i].size;
        mr->is_read = m->pending[i].is_read;
        mr->original_ids[0] = m->pending[i].request_id;
        mr->original_count = 1;
        i++;

        /* Try to merge consecutive requests */
        while (i < m->pending_count &&
               m->pending[i].is_read == mr->is_read &&
               mr->size + m->pending[i].size <= m->max_merge_size) {
            uint64_t expected_offset = mr->offset + mr->size;
            uint64_t actual_offset = m->pending[i].offset;
            if (actual_offset <= expected_offset + m->max_gap &&
                actual_offset >= expected_offset) {
                /* Merge */
                mr->size = (actual_offset - mr->offset) + m->pending[i].size;
                mr->original_ids[mr->original_count++] = m->pending[i].request_id;
                i++;
            } else {
                break;
            }
        }
        m->total_merged++;
        m->total_merged_size += mr->size;
        output_count++;
    }

    m->pending_count = 0;
    return output_count;
}

double merger_get_merge_ratio(struct io_merger *m) {
    if (m->total_merged == 0) return 1.0;
    return (double)m->total_submitted / m->total_merged;
}

double merger_get_avg_request_size(struct io_merger *m) {
    if (m->total_merged == 0) return 0.0;
    return (double)m->total_merged_size / m->total_merged;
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
