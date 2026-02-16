#!/usr/bin/env python3
"""
Reference answer for: Disk Thermal Management
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void thermal_init(DiskThermalManager *tm, int warning_temp, int critical_temp) {
    memset(tm, 0, sizeof(DiskThermalManager));
    tm->warning_temp = warning_temp;
    tm->critical_temp = critical_temp;
    tm->current_temp = 25;  /* Room temperature */
    tm->profile = PROFILE_PERFORMANCE;
    tm->stats.current_temp = 25;
    tm->stats.max_temp = 25;
    tm->stats.throttle_events = 0;
    tm->stats.io_rejected = 0;
}

void thermal_update_temperature(DiskThermalManager *tm, int current_temp) {
    int was_throttling = (tm->current_temp >= tm->warning_temp);

    tm->current_temp = current_temp;
    tm->stats.current_temp = current_temp;

    if (current_temp > tm->stats.max_temp) {
        tm->stats.max_temp = current_temp;
    }

    int is_throttling = (current_temp >= tm->warning_temp);
    if (is_throttling && !was_throttling) {
        tm->stats.throttle_events++;
    }
}

float thermal_get_throttle_factor(DiskThermalManager *tm) {
    if (tm->current_temp < tm->warning_temp) {
        return 1.0f;
    } else if (tm->current_temp >= tm->critical_temp) {
        return 0.0f;
    } else {
        /* Linear interpolation between warning and critical */
        float range = (float)(tm->critical_temp - tm->warning_temp);
        float over_warning = (float)(tm->current_temp - tm->warning_temp);
        return 1.0f - (over_warning / range);
    }
}

bool thermal_should_io_proceed(DiskThermalManager *tm) {
    if (tm->current_temp >= tm->critical_temp) {
        tm->stats.io_rejected++;
        return false;
    }
    return true;
}

ThermalStats thermal_get_stats(DiskThermalManager *tm) {
    return tm->stats;
}

void thermal_set_profile(DiskThermalManager *tm, int profile) {
    tm->profile = profile;

    switch (profile) {
        case PROFILE_PERFORMANCE:
            tm->warning_temp = 55;
            tm->critical_temp = 65;
            break;
        case PROFILE_QUIET:
            tm->warning_temp = 40;
            tm->critical_temp = 50;
            break;
        case PROFILE_EXTREME_COOL:
            tm->warning_temp = 35;
            tm->critical_temp = 45;
            break;
        default:
            break;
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
