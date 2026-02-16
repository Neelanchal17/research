#!/usr/bin/env python3
"""
Reference answer for: Disk Zone Bit Recording Simulator
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void zbr_init(ZBRDisk* disk, Zone* zones, int zone_count) {
    disk->zone_count = zone_count;
    for (int i = 0; i < zone_count && i < MAX_ZONES; i++) {
        disk->zones[i] = zones[i];
    }
}

int zbr_get_sectors_per_track(ZBRDisk* disk, int track) {
    for (int i = 0; i < disk->zone_count; i++) {
        if (track >= disk->zones[i].start_track && track <= disk->zones[i].end_track) {
            return disk->zones[i].sectors_per_track;
        }
    }
    return -1;  // Track not found
}

int zbr_track_to_lba_range(ZBRDisk* disk, int track, int64_t* start_lba, int64_t* end_lba) {
    int64_t cumulative_lba = 0;

    for (int i = 0; i < disk->zone_count; i++) {
        Zone* z = &disk->zones[i];
        if (track >= z->start_track && track <= z->end_track) {
            // Tracks before this one in same zone
            int tracks_before = track - z->start_track;
            *start_lba = cumulative_lba + (int64_t)tracks_before * z->sectors_per_track;
            *end_lba = *start_lba + z->sectors_per_track - 1;
            return 0;
        }
        // Add all sectors in this zone
        int tracks_in_zone = z->end_track - z->start_track + 1;
        cumulative_lba += (int64_t)tracks_in_zone * z->sectors_per_track;
    }
    return -1;  // Track not found
}

int zbr_lba_to_track(ZBRDisk* disk, int64_t lba) {
    int64_t cumulative_lba = 0;

    for (int i = 0; i < disk->zone_count; i++) {
        Zone* z = &disk->zones[i];
        int tracks_in_zone = z->end_track - z->start_track + 1;
        int64_t sectors_in_zone = (int64_t)tracks_in_zone * z->sectors_per_track;

        if (lba < cumulative_lba + sectors_in_zone) {
            // LBA is in this zone
            int64_t lba_in_zone = lba - cumulative_lba;
            int track_offset = lba_in_zone / z->sectors_per_track;
            return z->start_track + track_offset;
        }
        cumulative_lba += sectors_in_zone;
    }
    return -1;  // LBA not found
}

int64_t zbr_get_total_capacity(ZBRDisk* disk, int bytes_per_sector) {
    int64_t total_sectors = 0;
    for (int i = 0; i < disk->zone_count; i++) {
        Zone* z = &disk->zones[i];
        int tracks_in_zone = z->end_track - z->start_track + 1;
        total_sectors += (int64_t)tracks_in_zone * z->sectors_per_track;
    }
    return total_sectors * bytes_per_sector;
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
