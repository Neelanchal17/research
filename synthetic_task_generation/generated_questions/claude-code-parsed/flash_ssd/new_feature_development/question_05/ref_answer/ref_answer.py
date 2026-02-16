#!/usr/bin/env python3
"""
Reference answer for: Flash SSD New Feature - Question 05
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void tt_init(ThermalThrottler *tt, int max_temp, int throttle_temp, int critical_temp) {
    tt->max_temp = max_temp;
    tt->throttle_temp = throttle_temp;
    tt->critical_temp = critical_temp;
    tt->current_temp = 25;
    tt->throttle_level = 0.0;
    tt->writes_throttled = 0;
    tt->writes_rejected = 0;
}

void tt_update_temperature(ThermalThrottler *tt, int current_temp) {
    tt->current_temp = current_temp;
    if (current_temp >= tt->critical_temp) {
        tt->throttle_level = 1.0;
    } else if (current_temp >= tt->throttle_temp) {
        tt->throttle_level = (double)(current_temp - tt->throttle_temp) / 
                            (tt->critical_temp - tt->throttle_temp);
    } else {
        tt->throttle_level = 0.0;
    }
}

double tt_get_throttle_level(ThermalThrottler *tt) {
    return tt->throttle_level;
}

bool tt_should_accept_write(ThermalThrottler *tt) {
    if (tt->current_temp >= tt->critical_temp) {
        tt->writes_rejected++;
        return false;
    }
    if (tt->throttle_level > 0) {
        tt->writes_throttled++;
    }
    return true;
}

int tt_get_write_delay_ms(ThermalThrottler *tt) {
    return (int)(tt->throttle_level * 100);
}

bool tt_is_critical(ThermalThrottler *tt) {
    return tt->current_temp >= tt->critical_temp;
}

void tt_destroy(ThermalThrottler *tt) {
    // Nothing to free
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
