#!/usr/bin/env python3
"""
Reference answer for: Write-Ahead Log Writer Implementation
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void wal_init(WALWriter *wal, const char *log_path) {
    wal->record_count = 0;
    wal->last_lsn = 0;
    wal->truncate_lsn = 0;
}

bool wal_write_record(WALWriter *wal, int lsn, const char *record_type, const uint8_t *data, size_t len) {
    if (wal->record_count >= MAX_RECORDS) return false;
    WALRecord *r = &wal->records[wal->record_count++];
    r->lsn = lsn;
    strncpy(r->record_type, record_type, 31);
    r->record_type[31] = 0;
    if (data && len > 0) {
        memcpy(r->data, data, len < MAX_DATA_SIZE ? len : MAX_DATA_SIZE);
        r->data_len = len;
    } else {
        r->data_len = 0;
    }
    if (lsn > wal->last_lsn) wal->last_lsn = lsn;
    return true;
}

bool wal_flush(WALWriter *wal) {
    return true;  // In-memory implementation
}

int wal_get_last_lsn(WALWriter *wal) {
    return wal->last_lsn;
}

int wal_read_from_lsn(WALWriter *wal, int start_lsn, WALRecord *out, int max) {
    int count = 0;
    for (int i = 0; i < wal->record_count && count < max; i++) {
        if (wal->records[i].lsn >= start_lsn && wal->records[i].lsn >= wal->truncate_lsn) {
            if (out) out[count] = wal->records[i];
            count++;
        }
    }
    return count;
}

bool wal_truncate_before(WALWriter *wal, int lsn) {
    wal->truncate_lsn = lsn;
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
