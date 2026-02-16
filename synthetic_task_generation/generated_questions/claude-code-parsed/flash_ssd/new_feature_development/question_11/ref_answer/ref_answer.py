#!/usr/bin/env python3
"""
Reference answer for: Flash SSD New Feature - Question 11
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
#define MAX_TXNS 64

void aws_init(AtomicWriteSupport *aws, int max_atomic_size, int num_pages) {
    aws->max_atomic_size = max_atomic_size;
    aws->num_pages = num_pages;
    aws->next_txn_id = 0;
    aws->max_txns = MAX_TXNS;
    aws->transactions = (Transaction *)calloc(MAX_TXNS, sizeof(Transaction));
    aws->committed_data = (char **)calloc(num_pages, sizeof(char *));
    for (int i = 0; i < MAX_TXNS; i++) {
        aws->transactions[i].txn_id = -1;
        aws->transactions[i].pages = NULL;
        aws->transactions[i].data = NULL;
        aws->transactions[i].page_count = 0;
        aws->transactions[i].committed = false;
        aws->transactions[i].aborted = false;
    }
}

int aws_begin_txn(AtomicWriteSupport *aws) {
    for (int i = 0; i < aws->max_txns; i++) {
        if (aws->transactions[i].txn_id < 0) {
            int id = aws->next_txn_id++;
            aws->transactions[i].txn_id = id;
            aws->transactions[i].pages = (int *)calloc(aws->max_atomic_size, sizeof(int));
            aws->transactions[i].data = (char **)calloc(aws->max_atomic_size, sizeof(char *));
            aws->transactions[i].page_count = 0;
            aws->transactions[i].committed = false;
            aws->transactions[i].aborted = false;
            return id;
        }
    }
    return -1;
}

static Transaction* find_txn(AtomicWriteSupport *aws, int txn_id) {
    if (txn_id < 0) return NULL;
    for (int i = 0; i < aws->max_txns; i++) {
        if (aws->transactions[i].txn_id == txn_id) {
            return &aws->transactions[i];
        }
    }
    return NULL;
}

bool aws_add_page(AtomicWriteSupport *aws, int txn_id, int logical_page, const char *data) {
    Transaction *t = find_txn(aws, txn_id);
    if (!t || t->committed || t->aborted) return false;
    if (t->page_count >= aws->max_atomic_size) return false;
    if (logical_page < 0 || logical_page >= aws->num_pages) return false;
    t->pages[t->page_count] = logical_page;
    t->data[t->page_count] = strdup(data);
    t->page_count++;
    return true;
}

bool aws_commit(AtomicWriteSupport *aws, int txn_id) {
    Transaction *t = find_txn(aws, txn_id);
    if (!t || t->committed || t->aborted) return false;
    for (int i = 0; i < t->page_count; i++) {
        int page = t->pages[i];
        if (aws->committed_data[page]) free(aws->committed_data[page]);
        aws->committed_data[page] = strdup(t->data[i]);
    }
    t->committed = true;
    return true;
}

bool aws_abort(AtomicWriteSupport *aws, int txn_id) {
    Transaction *t = find_txn(aws, txn_id);
    if (!t || t->committed || t->aborted) return false;
    t->aborted = true;
    for (int i = 0; i < t->page_count; i++) {
        if (t->data[i]) {
            free(t->data[i]);
            t->data[i] = NULL;
        }
    }
    t->page_count = 0;
    return true;
}

char* aws_read(AtomicWriteSupport *aws, int logical_page) {
    if (logical_page < 0 || logical_page >= aws->num_pages) return NULL;
    return aws->committed_data[logical_page];
}

void aws_simulate_crash(AtomicWriteSupport *aws, int txn_id) {
    Transaction *t = find_txn(aws, txn_id);
    if (t && !t->committed) {
        t->aborted = true;
    }
}

int aws_recover(AtomicWriteSupport *aws) {
    int recovered = 0;
    for (int i = 0; i < aws->max_txns; i++) {
        if (aws->transactions[i].txn_id >= 0 &&
            !aws->transactions[i].committed &&
            !aws->transactions[i].aborted) {
            aws_abort(aws, aws->transactions[i].txn_id);
            recovered++;
        }
    }
    return recovered;
}

void aws_destroy(AtomicWriteSupport *aws) {
    if (aws->transactions) {
        for (int i = 0; i < aws->max_txns; i++) {
            if (aws->transactions[i].txn_id >= 0) {
                if (aws->transactions[i].data) {
                    for (int j = 0; j < aws->max_atomic_size; j++) {
                        if (aws->transactions[i].data[j]) {
                            free(aws->transactions[i].data[j]);
                        }
                    }
                    free(aws->transactions[i].data);
                }
                if (aws->transactions[i].pages) free(aws->transactions[i].pages);
            }
        }
        free(aws->transactions);
    }
    if (aws->committed_data) {
        for (int i = 0; i < aws->num_pages; i++) {
            if (aws->committed_data[i]) free(aws->committed_data[i]);
        }
        free(aws->committed_data);
    }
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
