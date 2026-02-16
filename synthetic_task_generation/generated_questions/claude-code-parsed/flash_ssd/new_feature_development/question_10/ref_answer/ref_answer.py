#!/usr/bin/env python3
"""
Reference answer for: Flash SSD New Feature - Question 10
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void zns_init(ZonedNamespace *zns, int num_zones, int zone_size, int max_open) {
    zns->num_zones = num_zones;
    zns->zone_size = zone_size;
    zns->max_open_zones = max_open;
    zns->open_count = 0;
    zns->zone_states = (ZoneState *)calloc(num_zones, sizeof(ZoneState));
    zns->write_pointers = (int *)calloc(num_zones, sizeof(int));
    zns->zone_data = (char ***)calloc(num_zones, sizeof(char **));
    for (int i = 0; i < num_zones; i++) {
        zns->zone_states[i] = ZONE_EMPTY;
        zns->write_pointers[i] = 0;
        zns->zone_data[i] = (char **)calloc(zone_size, sizeof(char *));
    }
}

bool zns_open_zone(ZonedNamespace *zns, int zone_id) {
    if (zone_id < 0 || zone_id >= zns->num_zones) return false;
    if (zns->zone_states[zone_id] == ZONE_OPEN) return true;
    if (zns->zone_states[zone_id] == ZONE_FULL) return false;
    if (zns->open_count >= zns->max_open_zones) return false;
    zns->zone_states[zone_id] = ZONE_OPEN;
    zns->open_count++;
    return true;
}

bool zns_close_zone(ZonedNamespace *zns, int zone_id) {
    if (zone_id < 0 || zone_id >= zns->num_zones) return false;
    if (zns->zone_states[zone_id] != ZONE_OPEN) return false;
    zns->zone_states[zone_id] = ZONE_CLOSED;
    zns->open_count--;
    return true;
}

bool zns_finish_zone(ZonedNamespace *zns, int zone_id) {
    if (zone_id < 0 || zone_id >= zns->num_zones) return false;
    if (zns->zone_states[zone_id] == ZONE_OPEN) zns->open_count--;
    zns->zone_states[zone_id] = ZONE_FULL;
    zns->write_pointers[zone_id] = zns->zone_size;
    return true;
}

bool zns_reset_zone(ZonedNamespace *zns, int zone_id) {
    if (zone_id < 0 || zone_id >= zns->num_zones) return false;
    if (zns->zone_states[zone_id] == ZONE_OPEN) zns->open_count--;
    for (int i = 0; i < zns->zone_size; i++) {
        if (zns->zone_data[zone_id][i]) {
            free(zns->zone_data[zone_id][i]);
            zns->zone_data[zone_id][i] = NULL;
        }
    }
    zns->zone_states[zone_id] = ZONE_EMPTY;
    zns->write_pointers[zone_id] = 0;
    return true;
}

int zns_write(ZonedNamespace *zns, int zone_id, const char *data) {
    if (zone_id < 0 || zone_id >= zns->num_zones) return -1;
    if (zns->zone_states[zone_id] != ZONE_OPEN) return -1;
    int wp = zns->write_pointers[zone_id];
    if (wp >= zns->zone_size) {
        zns->zone_states[zone_id] = ZONE_FULL;
        return -1;
    }
    zns->zone_data[zone_id][wp] = strdup(data);
    zns->write_pointers[zone_id]++;
    if (zns->write_pointers[zone_id] >= zns->zone_size) {
        zns->zone_states[zone_id] = ZONE_FULL;
        zns->open_count--;
    }
    return wp;
}

char* zns_read(ZonedNamespace *zns, int zone_id, int offset) {
    if (zone_id < 0 || zone_id >= zns->num_zones) return NULL;
    if (offset < 0 || offset >= zns->write_pointers[zone_id]) return NULL;
    return zns->zone_data[zone_id][offset];
}

ZoneState zns_get_state(ZonedNamespace *zns, int zone_id) {
    if (zone_id < 0 || zone_id >= zns->num_zones) return ZONE_OFFLINE;
    return zns->zone_states[zone_id];
}

int zns_get_write_pointer(ZonedNamespace *zns, int zone_id) {
    if (zone_id < 0 || zone_id >= zns->num_zones) return -1;
    return zns->write_pointers[zone_id];
}

void zns_destroy(ZonedNamespace *zns) {
    for (int i = 0; i < zns->num_zones; i++) {
        for (int j = 0; j < zns->zone_size; j++) {
            if (zns->zone_data[i][j]) free(zns->zone_data[i][j]);
        }
        free(zns->zone_data[i]);
    }
    free(zns->zone_data);
    free(zns->zone_states);
    free(zns->write_pointers);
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
