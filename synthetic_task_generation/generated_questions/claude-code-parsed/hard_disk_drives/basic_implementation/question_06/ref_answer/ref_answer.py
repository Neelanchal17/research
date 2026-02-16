#!/usr/bin/env python3
"""
Reference answer for: CHS to LBA Address Converter
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from output_structure import Response_structure

REFERENCE_IMPLEMENTATION = '''
void addr_conv_init(DiskAddressConverter* conv, int cylinders, int heads, int sectors_per_track) {
    conv->cylinders = cylinders;
    conv->heads = heads;
    conv->sectors_per_track = sectors_per_track;
}

int64_t addr_conv_chs_to_lba(DiskAddressConverter* conv, int cylinder, int head, int sector) {
    // Validate CHS address
    if (cylinder < 0 || cylinder >= conv->cylinders ||
        head < 0 || head >= conv->heads ||
        sector < 1 || sector > conv->sectors_per_track) {
        return -1;
    }

    // Formula: LBA = (C * heads_total + H) * sectors_per_track + (S - 1)
    int64_t lba = ((int64_t)cylinder * conv->heads + head) * conv->sectors_per_track + (sector - 1);
    return lba;
}

int64_t addr_conv_get_max_lba(DiskAddressConverter* conv) {
    return (int64_t)conv->cylinders * conv->heads * conv->sectors_per_track - 1;
}

int addr_conv_lba_to_chs(DiskAddressConverter* conv, int64_t lba, int* cylinder, int* head, int* sector) {
    int64_t max_lba = addr_conv_get_max_lba(conv);
    if (lba < 0 || lba > max_lba) {
        return -1;
    }

    // Reverse the formula
    int sectors_per_cylinder = conv->heads * conv->sectors_per_track;

    *cylinder = lba / sectors_per_cylinder;
    int remainder = lba % sectors_per_cylinder;
    *head = remainder / conv->sectors_per_track;
    *sector = (remainder % conv->sectors_per_track) + 1;

    return 0;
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
