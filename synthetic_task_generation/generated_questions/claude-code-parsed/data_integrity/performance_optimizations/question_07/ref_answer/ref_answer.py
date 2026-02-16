#!/usr/bin/env python3
"""
Reference answer for: Performance Optimizations Question 7: Selective Scrubbing
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
static ScrubZone* find_zone(SelectiveScrubber *ss, u64 zone_id) {
    for (int i = 0; i < ss->zone_count; i++) {
        if (ss->zones[i].zone_id == zone_id) {
            return &ss->zones[i];
        }
    }
    return NULL;
}

void scrub_init(SelectiveScrubber *ss, u64 current_time) {
    ss->zone_count = 0;
    ss->current_time = current_time;

    for (int i = 0; i < MAX_ZONES; i++) {
        ss->zones[i].zone_id = 0;
        ss->zones[i].start_offset = 0;
        ss->zones[i].end_offset = 0;
        ss->zones[i].last_access_time = 0;
        ss->zones[i].last_scrub_time = 0;
        ss->zones[i].error_count = 0;
        ss->zones[i].temp = TEMP_COLD;
        ss->zones[i].needs_scrub = false;
    }
}

bool scrub_add_zone(SelectiveScrubber *ss, u64 zone_id, u64 start_offset, u64 end_offset) {
    if (ss->zone_count >= MAX_ZONES) {
        return false;
    }

    ScrubZone *zone = &ss->zones[ss->zone_count];
    zone->zone_id = zone_id;
    zone->start_offset = start_offset;
    zone->end_offset = end_offset;
    zone->last_access_time = 0;
    zone->last_scrub_time = 0;
    zone->error_count = 0;
    zone->temp = TEMP_COLD;
    zone->needs_scrub = false;

    ss->zone_count++;
    return true;
}

void scrub_record_access(SelectiveScrubber *ss, u64 zone_id) {
    ScrubZone *zone = find_zone(ss, zone_id);
    if (zone) {
        zone->last_access_time = ss->current_time;
    }
}

void scrub_record_error(SelectiveScrubber *ss, u64 zone_id) {
    ScrubZone *zone = find_zone(ss, zone_id);
    if (zone) {
        zone->error_count++;
    }
}

void scrub_categorize_zone(SelectiveScrubber *ss, ScrubZone *zone) {
    /* Error zones take highest priority */
    if (zone->error_count > 0) {
        zone->temp = TEMP_ERROR;
        return;
    }

    u64 age = ss->current_time - zone->last_access_time;

    /* Hot: accessed within 24 hours */
    if (age < DAY_SECS) {
        zone->temp = TEMP_HOT;
        return;
    }

    /* Warm: accessed within 7 days */
    if (age < WEEK_SECS) {
        zone->temp = TEMP_WARM;
        return;
    }

    /* Cold: not accessed in 30+ days or longer */
    zone->temp = TEMP_COLD;
}

bool scrub_should_scrub(SelectiveScrubber *ss, ScrubZone *zone) {
    u64 since_scrub = ss->current_time - zone->last_scrub_time;

    switch (zone->temp) {
        case TEMP_ERROR:
            /* Scrub daily */
            return since_scrub > DAY_SECS;

        case TEMP_COLD:
            /* Scrub weekly */
            return since_scrub > WEEK_SECS;

        case TEMP_WARM:
            /* Scrub monthly */
            return since_scrub > MONTH_SECS;

        case TEMP_HOT:
        default:
            /* Never scrub - verified on access */
            return false;
    }
}

int scrub_get_pending(SelectiveScrubber *ss, u64 *pending_ids, int max_pending) {
    int count = 0;

    for (int i = 0; i < ss->zone_count && count < max_pending; i++) {
        ScrubZone *zone = &ss->zones[i];

        /* Categorize first */
        scrub_categorize_zone(ss, zone);

        /* Check if needs scrub */
        zone->needs_scrub = scrub_should_scrub(ss, zone);

        if (zone->needs_scrub) {
            pending_ids[count++] = zone->zone_id;
        }
    }

    return count;
}

void scrub_mark_complete(SelectiveScrubber *ss, u64 zone_id) {
    ScrubZone *zone = find_zone(ss, zone_id);
    if (zone) {
        zone->last_scrub_time = ss->current_time;
        zone->needs_scrub = false;
    }
}
'''

def get_reference_answer() -> str:
    return REFERENCE_IMPLEMENTATION

def get_reference_answer_response_structure() -> Response_structure:
    """Return the reference answer as a Response_structure object."""
    return Response_structure(code=REFERENCE_IMPLEMENTATION)

if __name__ == "__main__":
    print(get_reference_answer())
