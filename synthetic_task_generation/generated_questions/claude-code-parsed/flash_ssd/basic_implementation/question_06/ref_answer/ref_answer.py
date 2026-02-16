#!/usr/bin/env python3
"""
Reference answer for: Flash SSD Basic Implementation - Question 06
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void trim_handler_init(TRIMHandler *handler, int num_logical_pages) {
    handler->num_logical_pages = num_logical_pages;
    handler->trimmed_count = 0;
    handler->l2p_map = (int32_t *)malloc(num_logical_pages * sizeof(int32_t));
    handler->trimmed = (bool *)malloc(num_logical_pages * sizeof(bool));
    for (int i = 0; i < num_logical_pages; i++) {
        handler->l2p_map[i] = -1;
        handler->trimmed[i] = false;
    }
}

void trim_handler_map_page(TRIMHandler *handler, int logical_page, int physical_page) {
    if (logical_page >= 0 && logical_page < handler->num_logical_pages) {
        handler->l2p_map[logical_page] = physical_page;
        handler->trimmed[logical_page] = false;
    }
}

int trim_handler_get_physical_page(TRIMHandler *handler, int logical_page) {
    if (logical_page < 0 || logical_page >= handler->num_logical_pages) {
        return -1;
    }
    return handler->l2p_map[logical_page];
}

int trim_handler_trim(TRIMHandler *handler, int logical_page) {
    if (logical_page < 0 || logical_page >= handler->num_logical_pages) {
        return -1;
    }
    if (handler->trimmed[logical_page]) {
        return -1;  // Already trimmed
    }
    int freed_page = handler->l2p_map[logical_page];
    handler->l2p_map[logical_page] = -1;
    handler->trimmed[logical_page] = true;
    handler->trimmed_count++;
    return freed_page;
}

int trim_handler_trim_range(TRIMHandler *handler, int start_lpage, int count, int *freed_pages) {
    int freed_count = 0;
    for (int i = 0; i < count; i++) {
        int lpage = start_lpage + i;
        if (lpage >= 0 && lpage < handler->num_logical_pages && !handler->trimmed[lpage]) {
            freed_pages[freed_count] = handler->l2p_map[lpage];
            handler->l2p_map[lpage] = -1;
            handler->trimmed[lpage] = true;
            handler->trimmed_count++;
            freed_count++;
        }
    }
    return freed_count;
}

bool trim_handler_is_trimmed(TRIMHandler *handler, int logical_page) {
    if (logical_page < 0 || logical_page >= handler->num_logical_pages) {
        return false;
    }
    return handler->trimmed[logical_page];
}

int trim_handler_get_trimmed_count(TRIMHandler *handler) {
    return handler->trimmed_count;
}

void trim_handler_destroy(TRIMHandler *handler) {
    if (handler->l2p_map) free(handler->l2p_map);
    if (handler->trimmed) free(handler->trimmed);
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
